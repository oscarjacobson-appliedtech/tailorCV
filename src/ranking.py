"""What a CV shows is decided per job ad, by code, from keyword lists. Nothing is ranked in advance.

Three lists decide it:
  general keywords   config.yaml `keywords:` plus every item of the skills in profile.yaml: the whole vocabulary of the applicant
  track keywords     `keywords:` in the track preset: the terms that signal this kind of job (they count double)
  always show        config.yaml `always_skills:` for every CV, `always_skills:` in the track preset for that kind of job

A term matches the words of a text that start with it ("forecast" matches "forecasting"). A term of three letters or fewer
(R, SQL, Go) matches the whole word only. The ad decides which terms count, and the more often it names one the more it counts (up to 3).
"""
import re


def pattern(term):
    words = [re.escape(w) for w in str(term).lower().split()]
    tail = r"(?![^\W_])" if len(str(term).strip()) <= 3 else ""
    return re.compile(r"(?<![^\W_])" + r"[\s\-]+".join(words) + tail, re.I)


def count(term, text):
    return len(pattern(term).findall(text))


def weights(ad, general, track_keywords, items=()):
    """term -> weight, for every term of the lists that the ad names. A track term counts double."""
    out = {}
    for term, factor in [(t, 1) for t in [*general, *items]] + [(t, 2) for t in track_keywords]:
        n = min(count(term, ad), 3)
        if n:
            out[str(term).lower()] = max(out.get(str(term).lower(), 0), n * factor)
    return out


def score(text, weight, extra=()):
    """The weights of the ad terms found in the text (each term once), plus the bullet's own listed keywords that the ad names."""
    hit = {t for t in weight if pattern(t).search(text)} | {str(t).lower() for t in extra if str(t).lower() in weight}
    return sum(weight[t] for t in hit)


def bullet_text(b):
    return " ".join(str(v) for k, v in b.items() if k not in ("id", "hold", "keywords") and isinstance(v, str))


def select_bullets(profile, weight, per_entry):
    """{entry id: [bullet ids]}: the best bullets of each entry for this ad, best first. Ties keep the order of profile.yaml."""
    out = {}
    for key in ("experience", "education", "projects"):
        for e in profile.get(key) or []:
            cands = [(i, b) for i, b in enumerate(e.get("bullets") or []) if not b.get("hold") and b.get("id")]
            cands.sort(key=lambda x: (-score(bullet_text(x[1]), weight, x[1].get("keywords") or []), x[0]))
            out[e["id"]] = [b["id"] for _, b in cands[:per_entry]]
    return out


def balanced_bullets(profile, weight, total, per_entry, hand=None):
    """{entry id: [bullets]} with `total` bullets spread over the entries by how well they match the ad.
    Every entry that has a bullet gets its best one first. The rest go to the best-scoring bullets of any entry (a tie goes to the more recent entry,
    which comes first in profile.yaml), up to `per_entry` for one entry. A hand-picked list (`hand`, in priority order) outranks the automatic choice."""
    hand = hand or {}
    ordered, pool, first = [], [], {}
    for key in ("experience", "education", "projects"):
        for e in profile.get(key) or []:
            if e["id"] in hand:
                cands = [(1e6 - k, b) for k, b in enumerate(hand[e["id"]])]
                limit = max(per_entry, len(cands))
            else:
                items = [(i, b) for i, b in enumerate(e.get("bullets") or []) if not b.get("hold") and b.get("id")]
                items.sort(key=lambda x: (-score(bullet_text(x[1]), weight, x[1].get("keywords") or []), x[0]))
                cands = [(score(bullet_text(b), weight, b.get("keywords") or []), b["id"]) for _, b in items]
                limit = per_entry
            cands = cands[:limit]
            ordered.append(e["id"])
            if cands:
                first[e["id"]] = cands[0]
            pool += [(-s, len(ordered), k, e["id"], b) for k, (s, b) in enumerate(cands) if k > 0]
    chosen = {eid: [] for eid in ordered}
    for eid, (_, b) in first.items():
        chosen[eid].append(b)
    for _, _, _, eid, b in sorted(pool, key=lambda x: x[:3]):
        if sum(len(v) for v in chosen.values()) >= total:
            break
        chosen[eid].append(b)
    return chosen


def select_skills(profile, weight, always, ai_skills, role, minimum=10, cap=25):
    """(chosen items, {item: score}): always-show first, then every item the ad names by score, then profile order up to the minimum."""
    items = [i for g in profile.get("skills") or [] for i in g.get("items") or []]
    scores = {i: score(i, weight) for i in items}
    ai_room = 99 if re.search(r"\bAI\b", role or "") else 2
    chosen = [i for i in items if i in always]

    def add(i):
        if i in chosen or (i in ai_skills and sum(x in ai_skills for x in chosen) >= ai_room):
            return
        chosen.append(i)
    for i in sorted((i for i in items if scores[i] > 0), key=lambda i: (-scores[i], items.index(i))):
        add(i)
    for i in items:
        if len(chosen) >= min(minimum, len(items)):
            break
        add(i)
    keep = [i for i in chosen if i in always]
    keep += [i for i in sorted((i for i in chosen if i not in always), key=lambda i: (-scores[i], items.index(i)))][:max(cap - len(keep), 0)]
    return [i for i in items if i in keep], scores


def track_fit(ad, tracks):
    """{track: how many of its keywords the ad names}, for {track: [keywords]}."""
    return {name: sum(min(count(k, ad), 3) for k in kws) for name, kws in tracks.items() if kws}
