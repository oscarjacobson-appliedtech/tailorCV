#!/usr/bin/env python
"""Strict application build: fixed skeletons + a few named slots.

  python src/apply.py personal/applications/<company>_<role-words>.yaml [--check]
  python src/apply.py --pack <name> [--version N]   make the send pack (on command)
  python src/apply.py --sent <name> [--date D]      the applicant confirms it was sent
  python src/apply.py --log <name> --event TYPE --text TEXT [--date D]
  python src/apply.py --mark <name> [--status S] [--comment TEXT] [--follow-up D|none]
  python src/apply.py --list | --view [--no-open]   --view opens the tracker board in your default browser

The application file may contain ONLY: company, role, lang, track, slots, details, review (needed to publish), and optionally cv_skills and cv_bullets
(extras and overrides: the tool picks skills and bullets from the ad and the keyword lists).
Publishing is refused unless the same application passed --check first and has a review whose quotes are found in the ad and in the built documents.
The details are checked against the saved ad and written to <name>.notes.md by this script.
Every published version is recorded in applications/registry.yaml (only tracking.py writes it).
An application is identified by its file name: the same name again makes the next version.
The newest version is marked latest and copied to personal/output/latest/<name>/.
Published PDFs are never overwritten: a repeat gets _v2, _v3 and so on, and its inputs are copied to applications/versions/.
Any broken rule stops the run before anything reaches personal/output/in_progress/.
--check builds into personal/output/build/ only.
"""
import argparse, datetime, hashlib, json, re, subprocess, sys
from pathlib import Path
import yaml

from build import suffix, title_words
from config import file_prefix, readiness, settings, warning_block
from paths import APPLICATIONS, CONFIG, LETTERS, NOTES, OUTPUT, PROFILE, SKELETON, VARIANTS, preset_for, track_names, track_path
from ranking import balanced_bullets, select_bullets, select_skills, track_fit, weights as ad_weights
from intake import VOICE
from tracking import STATUSES, add, clean_build, fail, load, log, mark, scrap, staged, unlog, unsent, pack, register, report, save, sent, show, show_report, url_of, view

HERE = Path(__file__).parent
ALLOWED = {"company", "role", "lang", "track", "slots", "cv_bullets", "cv_skills", "details", "review"}
DETAILS = {"link": "Link", "deadline": "Deadline", "start": "Start date", "location": "Location and remote",
           "how_to_apply": "How to apply", "attach": "What to attach", "reference": "Reference number"}
CONTACT = ("name", "role", "email", "phone")
# Per applicant, from personal/config.yaml: always_skills (on every CV, in profile.yaml order), ai_skills, min_per_rubric.


def validate(app, slug, skeleton, profile):
    errors = []
    tracks = track_names()
    if not re.fullmatch(r"[a-z0-9-]+_[a-z0-9-]+", slug):
        fail([f"file name must be <company>_<role-words>.yaml in lower case, got '{slug}'"])
    if set(app) - ALLOWED:
        errors.append(f"keys not allowed: {sorted(set(app) - ALLOWED)}")
    for key in ("company", "role", "lang", "track", "slots"):
        if not app.get(key):
            errors.append(f"missing: {key}")
    if errors:
        fail(errors)
    cfg = settings()
    if app["lang"] not in cfg["languages"] or app["lang"] not in skeleton:
        fail([f"lang must be one of {cfg['languages']} (set in config.yaml, and the letter wording needs that language)"])
    if app["track"] not in tracks:
        fail([f"track must be one of {tracks}"])

    wanted = skeleton[app["lang"]]["slots"]
    if set(app["slots"]) != set(wanted):
        errors.append(f"slots must be exactly {wanted}, got {sorted(app['slots'])}")
    sources = PROFILE.read_text(encoding="utf-8") + (NOTES.read_text(encoding="utf-8") if NOTES.exists() else "")
    experience = app["slots"].get("experience")
    if not isinstance(experience, list) or not 2 <= len(experience) <= 4:
        errors.append("slot experience must be a list of 2 to 4 paragraphs, one per experience")
    elif experience:
        paragraphs = [str(x) for x in experience]
        lead = cfg["lead"]
        if lead["employer"] and lead["employer"] not in paragraphs[0]:
            errors.append(f"slot experience: the first paragraph is about {lead['employer']}")
        if lead["keywords"] and not any(k.lower() in paragraphs[0].lower() for k in lead["keywords"]):
            errors.append(f"slot experience: the first paragraph includes one of {lead['keywords']}")
        first = re.split(r"(?<=[.!?]) +", paragraphs[0])[0].lower()
        for focus in lead["role_focus"]:
            if focus["role_contains"].lower() in app["role"].lower() and not any(k.lower() in first for k in focus["first_sentence_keywords"]):
                errors.append(f"slot experience: for a role with '{focus['role_contains']}' the first sentence mentions one of {focus['first_sentence_keywords']}")
        for employer in cfg["employers"]:
            if sum(employer in x for x in paragraphs) > 1:
                errors.append(f"slot experience: one paragraph per experience, {employer} is in more than one")
    voice_limit = ((load(VOICE) if VOICE.exists() else None) or {}).get("max_sentence_words")
    texts = [(name, item) for name, value in app["slots"].items() for item in (value if isinstance(value, list) else [value])]
    for name, text in texts:
        text = str(text or "").strip()
        if not text:
            errors.append(f"slot {name} is empty")
        limit = skeleton["limits"].get(name, 0)
        if len(text.split()) > limit:
            errors.append(f"slot {name} is {len(text.split())} words (max {limit})")
        errors += [f"slot {name} contains '{b}'" for b in cfg["rules"]["banned_words"] if re.search(rf"\b{b}\b" if b.isalpha() else re.escape(b), text.lower())]
        errors += [f"slot {name}: a sentence of {len(s.split())} words, the applicant's own letters keep to {voice_limit} (voice.yaml)" for s in re.split(r"(?<=[.!?]) +", text) if voice_limit and len(s.split()) > voice_limit]
        errors += [f"slot {name}: number '{n}' is not in profile.yaml or CAREER_NOTES.md" for n in re.findall(r"\d+", text) if not re.search(rf"\b{n}\b", sources)]

    ad_file = APPLICATIONS / f"{slug}.ad.txt"
    if not ad_file.exists():
        errors.append(f"missing the saved ad text: {ad_file.name}")
    else:
        COPY_RUN = cfg["rules"]["ad_quote_words"]
        words = lambda s: re.findall(r"[^\W_]+", s.lower())
        ad = f" {' '.join(words(ad_file.read_text(encoding='utf-8')))} "
        why = words(str(app["slots"].get("why_company", "")))
        copied = [" ".join(why[i:i + COPY_RUN]) for i in range(len(why) - COPY_RUN + 1) if f" {' '.join(why[i:i + COPY_RUN])} " in ad]
        errors += [f"slot why_company quotes the ad: '{c}'" for c in copied[:3]]
    first_person = (cfg["language_rules"].get(app["lang"]) or {}).get("first_person") or []
    if first_person and not re.search(r"\b(" + "|".join(re.escape(w) for w in first_person) + r")\b", str(app["slots"].get("why_company", "")), re.I):
        errors.append("slot why_company must be about the applicant (first person), not a description of the company")

    known = [i for line in profile.get("skills") or [] for i in line["items"]]
    chosen = app.get("cv_skills") or []   # optional extras: the tool already picks skills and bullets from the ad and the keyword lists
    if not isinstance(chosen, list) or any(i not in known for i in chosen):
        errors.append(f"cv_skills: only items from profile.yaml, not {[i for i in chosen if i not in known]}")

    ai = [i for i in chosen if i in cfg["ai_skills"]]
    if len(ai) > 2 and not re.search(r"\bAI\b", app["role"]):
        errors.append(f"cv_skills: at most 2 AI items unless the role is an AI role (default AI engineering, AI coding agents), got {ai}")

    ids = {e["id"]: {b["id"] for b in e["bullets"] if "id" in b and not b.get("hold")} for key in ("experience", "education", "projects") for e in profile.get(key) or []}
    for entry, picked in (app.get("cv_bullets") or {}).items():
        if entry not in ids:
            errors.append(f"cv_bullets: unknown entry '{entry}'")
        elif not isinstance(picked, list) or any(not isinstance(i, str) or i not in ids[entry] for i in picked):
            errors.append(f"cv_bullets.{entry}: only these ids, no rewording: {sorted(ids[entry])}")
        elif entry == cfg["lead"]["entry"] and len(cfg["lead"]["bullets"]) == 2 and not cfg["lead"]["bullets"][0] <= len(picked) <= cfg["lead"]["bullets"][1]:
            errors.append(f"cv_bullets.{entry}: pick {cfg['lead']['bullets'][0]} to {cfg['lead']['bullets'][1]} bullets")
    lead_bullets = (app.get("cv_bullets") or {}).get(cfg["lead"]["entry"]) if cfg["lead"]["entry"] else None
    for focus in cfg["lead"]["role_focus"]:
        if focus.get("first_bullet") and focus["role_contains"].lower() in app["role"].lower() and lead_bullets and lead_bullets[0] != focus["first_bullet"]:
            errors.append(f"cv_bullets.{cfg['lead']['entry']}: for a role with '{focus['role_contains']}' start with {focus['first_bullet']}")
    if errors:
        fail(errors)


def check_details(details, ad_file):
    """Every field must be answered (null if the ad does not say), and identifiers must be copied from the ad."""
    keys = [*DETAILS, "contacts", "requirements"]
    if not isinstance(details, dict) or set(details) != set(keys):
        fail([f"details must have exactly {keys} (null or [] when the ad does not say)"])
    contacts, requirements = details["contacts"], details["requirements"]
    if not isinstance(contacts, list) or any(not isinstance(c, dict) or set(c) != set(CONTACT) or not (c["name"] or c["email"] or c["phone"]) for c in contacts):
        fail([f"details.contacts: a list of entries with exactly {list(CONTACT)}, and at least a name, email or phone"])
    if not isinstance(requirements, list):
        fail(["details.requirements must be a list"])
    ad = " ".join(ad_file.read_text(encoding="utf-8").split()).lower()
    copied = [(f"details.{k}", details[k]) for k in ("link", "reference")]
    copied += [(f"details.contacts.{k}", c[k]) for c in contacts for k in ("name", "email", "phone")]
    errors = [f"{name}: '{v}' is not in the saved ad" for name, v in copied if v and " ".join(str(v).split()).lower() not in ad]
    listed = {str(c["email"]).lower() for c in contacts}
    errors += [f"details.contacts: the ad has {e}, which is not listed" for e in re.findall(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", ad) if e not in listed]
    if errors:
        fail(errors)


def notes(app):
    d, missing = app["details"], "not stated"
    lines = [f"# {app['company']}: {app['role']}", "", "## Contacts"]
    lines += ["- " + ", ".join(f"{k}: {c[k] or missing}" for k in CONTACT) for c in d["contacts"]] or [f"- {missing}"]
    lines += ["", "## Application"] + [f"- {label}: {d[k] or missing}" for k, label in DETAILS.items()]
    lines += ["", "## Requirements and other notes"] + ([f"- {r}" for r in d["requirements"]] or [f"- {missing}"])
    return "\n".join(lines) + "\n"


def next_version(slug, lang):
    """First version number with no published CV or letter, drafts and signed-off files alike."""
    out = OUTPUT
    label, n = title_words(slug), 1
    while any(list((out / folder).glob(f"*{file_prefix()}_{kind}_{label}_{lang.upper()}{suffix(n)}.pdf"))
              for folder in ("in_progress", "finished") for kind in ("CV", "Cover_Letter")):
        n += 1
    return n


def fingerprint(app, ad_file):
    """Changes when anything that shapes the documents changes. The review itself does not count."""
    data = json.dumps({k: v for k, v in app.items() if k != "review"}, sort_keys=True, ensure_ascii=False).encode()
    for source in (ad_file, PROFILE, SKELETON, CONFIG, track_path(app["track"])):
        data += source.read_bytes()
    return hashlib.sha256(data).hexdigest()


def plain(text):
    text = re.sub(r"\\(?:href)\{[^}]*\}|\\[a-zA-Z]+\*?|\\(?=\W)", " ", text)
    return " ".join(re.findall(r"[^\W_]+", text.lower()))


def check_review(review, ad_file, documents):
    """At least three ad requirements, each quoted from the ad, with the line in the CV or letter that shows it (or null)."""
    if not isinstance(review, list) or len(review) < 3 or any(not isinstance(r, dict) or set(r) != {"ad", "shown_by"} for r in review):
        fail(["review: a list of at least 3 entries with exactly ad and shown_by (null if not covered). Run --check, read the built documents, then write it"])
    ad, built = f" {plain(ad_file.read_text(encoding='utf-8'))} ", f" {plain(documents)} "
    errors, seen = [], set()
    for r in review:
        for key, haystack, where in (("ad", ad, "the saved ad"), ("shown_by", built, "the built CV or letter")):
            if r[key] is None and key == "shown_by":
                continue
            quote = plain(str(r[key] or ""))
            if len(quote.split()) < 2 or f" {quote} " not in haystack:
                errors.append(f"review.{key}: quote at least 2 words exactly as they stand in {where}, got '{r[key]}'")
        seen.add(plain(str(r["ad"])))
    if len(seen) < len(review):
        errors.append("review: each entry is about a different requirement")
    if errors:
        fail(errors)


def fill_rubrics(profile, chosen, role):
    """Every skills rubric shows at least min_per_rubric items (config.yaml). The agent's picks stay, and the rest come from
    profile.yaml in its order (AI items last, and never beyond the limit of 2 unless the role is an AI role)."""
    cfg = settings()
    ai_skills, minimum = set(cfg["ai_skills"]), cfg["min_per_rubric"]
    ai_allowed = 2 if not re.search(r"\bAI\b", role) else 99
    result = list(dict.fromkeys(cfg["always_skills"] + list(chosen)))
    for line in profile["skills"]:
        have = [i for i in line["items"] if i in result]
        spare = [i for i in line["items"] if i not in result]
        for item in sorted(spare, key=lambda i: i in ai_skills):   # stable: profile order, AI items after the others
            if len(have) >= min(minimum, len(line["items"])):
                break
            if item in ai_skills and sum(i in ai_skills for i in result) >= ai_allowed:
                continue
            have.append(item)
            result.append(item)
    return result


def build(args, check):
    run = subprocess.run([sys.executable, str(HERE / "build.py"), *args, *(["--check"] if check else [])],
                         capture_output=True, text=True, errors="replace")
    warnings = [line for line in run.stdout.splitlines() if line.startswith(("WARNING", "No LaTeX"))]
    if run.returncode or warnings:
        fail(warnings or [(run.stderr or run.stdout)[-1500:]])
    return [line for line in run.stdout.splitlines() if line.startswith("Wrote ")]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("file", type=Path, nargs="?")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--list", action="store_true", help="show the registry in the terminal")
    ap.add_argument("--clean", action="store_true", help="empty personal/output/build/ of everything that can be rebuilt (done automatically after every publish and send)")
    ap.add_argument("--view", action="store_true", help="write personal/output/registry.html and open it in your default browser")
    ap.add_argument("--no-open", action="store_true", help="with --view: only write the page, do not open the browser")
    ap.add_argument("--pack", metavar="NAME", help="make personal/output/ready/NAME/ with the files to send and INFO.md")
    ap.add_argument("--version", type=int, help="with --pack: version to send (default the latest)")
    ap.add_argument("--report", metavar="NAME", help="rebuild and open the report of the latest published version")
    ap.add_argument("--sent", metavar="NAME", help="record that you sent it, and archive the pack")
    ap.add_argument("--log", metavar="NAME", help="add an event (interview, email, rejection, note)")
    ap.add_argument("--event")
    ap.add_argument("--text")
    ap.add_argument("--undo-sent", dest="unsent", metavar="NAME", help="undo the send record: files back to personal/output/ready, entry back to drafted")
    ap.add_argument("--scrap", metavar="NAME", help="remove an application completely: record, files and drafts (not a sent one). Lists first; add --yes to delete")
    ap.add_argument("--yes", action="store_true")
    ap.add_argument("--unlog", metavar="NAME", help="remove one event (with --number N)")
    ap.add_argument("--number", type=int)
    ap.add_argument("--add", metavar="NAME", help="record an application sent without files from this tool (with --company, --role, --link, --lang)")
    ap.add_argument("--company")
    ap.add_argument("--role")
    ap.add_argument("--link")
    ap.add_argument("--lang", default=settings()["languages"][0])   # one of the languages in config.yaml
    ap.add_argument("--mark", metavar="NAME", help="change status, comment or follow-up date")
    ap.add_argument("--status", nargs="?", const="show", choices=["show"] + [x for x in STATUSES if x != "applied"],
                    help="on its own: list every application that is not sent yet. With --mark: set the status (applied is set only by --sent)")
    ap.add_argument("--date", help="YYYY-MM-DD, default today")
    ap.add_argument("--follow-up", dest="follow_up", help="YYYY-MM-DD or none (default 7 days after --sent)")
    ap.add_argument("--comment")
    a = ap.parse_args()
    for flag, action in ((a.list, show), (a.view, lambda: view(open_page=not a.no_open))):
        if flag:
            return action()
    if a.report:
        return show_report(a.report)
    if a.clean:
        return clean_build()
    if a.pack:
        return pack(a.pack, a.version)
    if a.sent:
        sent(a.sent, a.date, a.follow_up, a.comment)
        return clean_build(quiet=True)
    if a.log:
        return log(a.log, a.event, a.text, a.date)
    if a.status == "show" and not a.mark:
        return staged()
    if a.scrap:
        return scrap(a.scrap, a.yes)
    if a.unsent:
        return unsent(a.unsent)
    if a.unlog:
        return unlog(a.unlog, a.number)
    if a.add:
        if a.lang not in settings()["languages"]:
            ap.error(f"--lang must be one of {settings()['languages']} (set in config.yaml)")
        return add(a.add, a.company, a.role, a.link, a.lang, a.date, a.comment)
    if a.mark:
        return mark(a.mark, None if a.status == "show" else a.status, a.comment, a.follow_up)
    if not a.file:
        ap.error("give an application file or one of --pack, --sent, --clean, --log, --mark, --list, --view")
    if not PROFILE.exists() or not SKELETON.exists():
        fail(["There is no data folder yet, so there is nothing to build from. Run /cv-init (uv run src/setup.py init), then /cv-personalize."])
    setup_warnings = readiness()
    if setup_warnings:
        print(warning_block(setup_warnings))
    slug, app = a.file.stem, load(a.file)
    skeleton, profile = load(SKELETON), load(PROFILE)
    validate(app, slug, skeleton, profile)
    ad_file = APPLICATIONS / f"{slug}.ad.txt"
    check_details(app.get("details"), ad_file)
    (APPLICATIONS / f"{slug}.notes.md").write_text(notes(app), encoding="utf-8")
    print(f"Saved {slug}.notes.md:\n\n{notes(app)}")

    lang = app["lang"]
    part = skeleton[lang]
    experience = [str(x).strip() for x in app["slots"]["experience"]]
    values = {**{k: str(v).strip() for k, v in app["slots"].items()}, "role": app["role"], "company": app["company"], "experience": experience[0]}
    field = str(preset_for(app["track"]).get("wider_field") or settings()["wider_field"] or "").strip()   # the track's own field, else the general one
    values["wider"] = str(part.get("wider_clause", "")).format(wider_field=field) if field and part.get("wider_clause") else ""
    paragraphs = []
    for p in part["paragraphs"]:
        paragraphs.append(p.format(**values))
        if "{experience}" in p:   # first experience follows the fixed lead-in, the others get their own paragraph
            paragraphs += experience[1:]
    joiner = str((settings()["language_rules"].get(lang) or {}).get("and_word") or "").strip()
    stacked = [s for p in paragraphs for s in re.split(r"(?<=[.!?]) +", p) if joiner and len(re.findall(rf"\b{re.escape(joiner)}\b", s)) > 2]
    if stacked:
        fail([f"three or more '{joiner}' in one sentence, split it: {s}" for s in stacked])
    words = len(" ".join(paragraphs).split())
    rules = settings()["rules"]
    if words > rules["letter_max_words"]:
        fail([f"letter is {words} words (max {rules['letter_max_words']}, in config.yaml rules): shorten the slots"])
    first_person = [w.lower() for w in ((settings()["language_rules"].get(lang) or {}).get("first_person") or [])]
    sentences = [s for p in paragraphs for s in re.split(r"(?<=[.!?]) +", p) if s.strip()]
    starts = [s for s in sentences if s.split()[0].strip(",.;:").lower() in first_person]
    if first_person and sentences and len(starts) / len(sentences) > rules["letter_first_person_share"]:
        fail([f"{len(starts)} of {len(sentences)} sentences start with {', '.join(first_person)}: the limit is {rules['letter_first_person_share']:.0%} (Harvard: do not overuse I). Rephrase some"])

    preset = load(track_path(app['track']))
    if isinstance(preset["headline"], str) and preset["headline"] not in (profile.get("headline") or {}):
        print(f"WARNING: profile.yaml has no headline '{preset['headline']}' for the track {app['track']}, so the CV has an empty headline. Add it under headline:")
    preset["bullets"] = {**preset.get("bullets", {}), **(app.get("cv_bullets") or {})}
    cfg = settings()
    ad_text = (APPLICATIONS / f"{slug}.ad.txt").read_text(encoding="utf-8")
    skill_items = [i for g in profile.get("skills") or [] for i in g.get("items") or []]
    weight = ad_weights(ad_text, cfg["keywords"], preset.get("keywords") or [], skill_items)
    always = list(dict.fromkeys(cfg["always_skills"] + (preset.get("always_skills") or [])))
    auto_skills, scores = select_skills(profile, weight, always, set(cfg["ai_skills"]), app["role"])
    preset["bullets"] = {**select_bullets(profile, weight, preset.get("max_bullets_per_entry", 5)), **(app.get("cv_bullets") or {})}
    print("Chosen from the ad and the keyword lists: " + (", ".join(t for t, _ in sorted(weight.items(), key=lambda x: -x[1])[:10]) or "no keyword of yours appears in the ad, so profile order is used"))
    from intake import learn
    missed = learn([APPLICATIONS / f"{slug}.ad.txt"], 6)[1]
    if missed:
        print("Ad terms none of your keyword lists matches: " + ", ".join(w for w, _ in missed) + ". If they name what the job asks for: setup.py keywords --learn")
    fit = track_fit(ad_text, {k: (preset_for(k) or {}).get("keywords") or [] for k in (profile.get("headline") or {})})
    if fit:
        best = max(fit, key=fit.get)
        print("Track fit (keywords the ad names): " + ", ".join(f"{k} {v}" for k, v in sorted(fit.items(), key=lambda x: -x[1])))
        if fit[best] > fit.get(preset["track"], 0):
            print(f"WARNING: the ad fits the track {best} better than {preset['track']}. Check the track in the application file.")
    lines = sorted(profile["skills"], key=lambda g: -sum(scores.get(i, 0) for i in g["items"]))
    shown = fill_rubrics(profile, list(dict.fromkeys(auto_skills + (app.get("cv_skills") or []))), app["role"])
    picked = [dict(label=line["label"], items=[i for i in line["items"] if i in shown]) for line in lines]
    preset["skills"] = [line for line in picked if line["items"]]
    VARIANTS.mkdir(parents=True, exist_ok=True)
    save(VARIANTS / f"{slug}.yaml", preset)
    LETTERS.mkdir(parents=True, exist_ok=True)
    letter = LETTERS / f"{slug}_{lang}.yaml"
    save(letter, dict(lang=lang, date=datetime.date.today().isoformat(), company=app["company"],
                      role=part["role_line"].format(**values), greeting=part["greeting"],
                      paragraphs=paragraphs, closing=part["closing"]))

    # the CV must be one page: the bullets are spread over the jobs by how well they match the ad, and as many are shown as fit
    cap = preset.get("max_bullets_per_entry", 5)
    hand = app.get("cv_bullets") or {}
    def fits(total):
        preset["bullets"] = balanced_bullets(profile, weight, total, cap, hand)
        save(VARIANTS / f"{slug}.yaml", preset)
        probe = subprocess.run([sys.executable, str(HERE / "build.py"), "cv", "--variant", slug, "--for", slug, "--lang", lang, "--check"], capture_output=True, text=True, errors="replace")
        return "pages (it must be 1)" not in probe.stdout
    entries = [e for key in ("experience", "education", "projects") for e in profile.get(key) or []]
    most = sum(min(cap if e["id"] not in hand else max(cap, len(hand[e["id"]])), len([b for b in e.get("bullets") or [] if not b.get("hold") and b.get("id")] if e["id"] not in hand else hand[e["id"]])) for e in entries)
    fewest = sum(1 for e in entries if e["id"] in hand and hand[e["id"]] or any(not b.get("hold") and b.get("id") for b in e.get("bullets") or []))
    if most > fewest and not fits(most):
        low, high = fewest, most - 1   # the most bullets that still fit one page lies between these
        while low < high:
            mid = (low + high + 1) // 2
            if fits(mid):
                low = mid
            else:
                high = mid - 1
        fits(low)
        print(f"The CV was more than one page: showing {low} bullets in total, spread over the jobs by how well they match the ad.")
    steps = [["cv", "--variant", slug, "--for", slug, "--lang", lang], ["letter", "--file", str(letter)]]
    for step in steps:   # test both first, so a failure never leaves one new and one old document
        build(step, check=True)
    stamp = OUTPUT / "build" / f"{slug}.checked"
    if a.check:
        stamp.write_text(fingerprint(app, ad_file), encoding="utf-8")
        print(f"Read these before writing the review: {OUTPUT / 'build'}/DRAFT_*_{title_words(slug)}_{lang.upper()}.pdf")
        print(f"OK (check only): CV 1 page, letter 1 page, {words} words.")
        if setup_warnings:
            print(warning_block(setup_warnings))
        return
    if not stamp.exists() or stamp.read_text(encoding="utf-8") != fingerprint(app, ad_file):
        fail(["run with --check first: this exact application has not been test built"])
    label = f"{title_words(slug)}_{lang.upper()}.tex"
    built = [OUTPUT / "build" / f"DRAFT_{file_prefix()}_{kind}_{label}" for kind in ("CV", "Cover_Letter")]
    check_review(app.get("review"), ad_file, " ".join(t.read_text(encoding="utf-8") for t in built))
    version = next_version(slug, lang)
    written = []
    for step in steps:
        wrote = build([*step, "--version", str(version)], check=False)
        print("\n".join(wrote))
        written += [Path(line.split(" ", 1)[1]).name for line in wrote]
    history = APPLICATIONS / "versions"
    history.mkdir(exist_ok=True)
    for source in (a.file, ad_file):   # what this version was built from
        ext = "".join(source.suffixes)
        (history / f"{slug}_{lang}_v{version}{ext}").write_bytes(source.read_bytes())
    register(slug, app, version, written)
    page = report(slug, app, version, written)
    (stamp.parent / f"{slug}.published").write_text(fingerprint(app, ad_file), encoding="utf-8")
    clean_build(quiet=True)   # the test builds are not needed any more
    print(f"OK: CV 1 page, letter 1 page, {words} words.")
    print(f"Report: {page}\nOpen it at {url_of(page)}")
    missing = [r["ad"] for r in app["review"] if r["shown_by"] is None]
    print(f"why_company: {values['why_company']}")
    print("Not covered:" + ("".join(f"\n- {m}" for m in missing) or " nothing listed"))
    if setup_warnings:
        print(warning_block(setup_warnings))
    print(f"\nTo apply: first read both PDFs and the report. When they are right, two commands that only the applicant runs:\n  1. copy CV and letter to the send folder:  uv run src/apply.py --pack {slug}\n"
          f"  2. after you have sent it:               uv run src/apply.py --sent {slug}")


if __name__ == "__main__":
    main()
