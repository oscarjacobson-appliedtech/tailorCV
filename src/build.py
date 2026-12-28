#!/usr/bin/env python
"""Build CV / cover letter .tex (and PDF if a LaTeX engine is installed).
  python build.py cv --variant default --lang en [--photo]
  python build.py letter --file letters/<file>.yaml
Applications are built with apply.py, which calls this script.
Deps: uv sync (see pyproject.toml).  PDF: install tectonic (easiest) or MiKTeX/TeX Live."""
import argparse, re, shutil, subprocess, sys
from pathlib import Path
import yaml
from jinja2 import Environment, FileSystemLoader

from config import file_prefix, lang_suffix, settings
from paths import LAYOUTS, OUTPUT as OUT, PHOTO, PROFILE, VARIANTS, track_path

HERE = Path(__file__).parent
BUILD = OUT / "build"          # .tex/.aux/.log scratch; only final PDFs live directly in personal/output/
T = settings()["section_titles"]   # CV section titles per language: English is built in, other languages come from config.yaml
ESC = {"&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_"}

def esc(s):
    return "".join(ESC.get(c, c) for c in str(s))

def env():
    return Environment(loader=FileSystemLoader(LAYOUTS), block_start_string="<%", block_end_string="%>",
                       variable_start_string="<<", variable_end_string=">>", comment_start_string="<#",
                       comment_end_string="#>", trim_blocks=True, lstrip_blocks=True, autoescape=False)

def _margins(cfg):
    """The CV margins in cm as (left and right, top and bottom): one number applies all round."""
    m = cfg["rules"]["cv_margin_cm"]
    return (m, m) if isinstance(m, (int, float)) else (m[0], m[1])

def pick(d, lang):  # bilingual field: the language asked for, else English, else the value as it is
    if isinstance(d, dict):
        return d[lang] if lang in d else d.get("en") or next(iter(d.values()), "")
    return d

def dates(d):
    return " -- ".join(str(d[k]) for k in ("start", "end") if d.get(k)) if d.get("start") else ""   # unknown dates are left blank

def link(url, text=None):
    """Clickable link (shown without colour or box, see hidelinks in the layouts)."""
    full = url if url.startswith(("http", "mailto:")) else "https://" + url
    return r"\href{" + full.replace("%", r"\%") + "}{" + esc(text or url) + "}"

def contact_lines(pe, L=None, with_location=True):
    first = [pick(pe["location"], L)] if with_location and L else []
    first = [esc(x) for x in first]
    if pe.get("email"): first.append(link("mailto:" + pe["email"], pe["email"]) if "TODO" not in pe["email"] else esc(pe["email"]))
    if pe.get("phone"): first.append(esc(pe["phone"]))
    names = {"linkedin": "LinkedIn", "github": "GitHub", "publications": "Publications"}   # shown text; the full URL stays as the link target
    web = [link(pe[k], names[k]) if "TODO" not in str(pe[k]) else esc(pe[k]) for k in ("linkedin", "github", "publications") if pe.get(k)]
    out = r" $\cdot$ ".join(first)
    if web: out += r" \\ " + r" $\cdot$ ".join(web)
    return out

def skill_text(items):   # multi-word skills never break across lines
    return ", ".join(r"\mbox{" + esc(i) + "}" if " " in i else esc(i) for i in items)

def title_words(s):
    return "_".join(w.capitalize() for w in re.split(r"[-_\s]+", s) if w)

def suffix(version):
    return f"_v{version}" if version > 1 else ""

def is_draft(rendered, raw_texts=(), force=False):
    """Every build is a DRAFT until the applicant signs it off by moving it to personal/output/finished/ (and dropping the prefix).
    Unresolved TODO / [bracket] placeholders are only reported, they no longer decide the name."""
    if "TODO" in rendered or any("[" in t for t in raw_texts):
        print("Note: unresolved TODO or [bracket] placeholders remain in this document.")
    return True

def compile_pdf(tex, final_name, publish=True):
    """Compile in personal/output/build/, then publish to personal/output/in_progress/. The human moves a file to personal/output/finished/
    by hand when satisfied; the build never writes there. DRAFT_ prefix = unresolved TODO/[bracket] left."""
    for cmd in (["tectonic", tex.name], ["pdflatex", "-interaction=nonstopmode", tex.name]):
        if shutil.which(cmd[0]):
            subprocess.run(cmd, cwd=tex.parent, check=True)
            log = tex.with_suffix(".log")
            if log.exists():   # TeX wraps log lines, so join them before looking for the page count
                for w in re.findall(r"Overfull .hbox .([0-9.]+)pt too wide", log.read_text(errors="ignore")):
                    if float(w) > 1: print(f"WARNING: {final_name} has a line {float(w):.0f}pt past the margin. A long word or link cannot break, so it runs over the page edge. Find the longest unbroken word or link in that document and shorten or rephrase it.")
            from pypdf import PdfReader   # count the pages of the PDF itself: tectonic writes no log to read them from
            pages = len(PdfReader(str(tex.with_suffix(".pdf"))).pages)
            if pages != 1:
                print(f"WARNING: {final_name} is {pages} pages (it must be 1). A CV and a letter are one page each. For a CV, apply.py leaves out the lowest ranked bullets until it fits. Otherwise shorten the text, or lower cv_font_size or the margins in config.yaml.")
            if not publish: return   # --check: layout test only, PDF stays in personal/output/build/
            dest = OUT / "in_progress"; dest.mkdir(exist_ok=True)
            shutil.copy(tex.with_suffix(".pdf"), dest / f"{final_name}.pdf")
            if not final_name.startswith("DRAFT_"):   # draft became clean: park the stale DRAFT_ copy, don't delete
                stale = dest / f"DRAFT_{final_name}.pdf"
                if stale.exists():
                    (BUILD / "superseded").mkdir(parents=True, exist_ok=True)
                    shutil.move(str(stale), str(BUILD / "superseded" / stale.name))
            print(f"Wrote {dest / (final_name + '.pdf')}"); return
    print(f"No LaTeX engine found, so no PDF was made (the .tex file is {tex}). Install tectonic (tectonic-typesetting.github.io) or MiKTeX, then run it again.")

def build_cv(a):
    p = yaml.safe_load(PROFILE.read_text(encoding="utf-8"))
    preset = VARIANTS / f"{a.variant}.yaml"   # an application preset, else a track preset
    v = yaml.safe_load((preset if preset.exists() else track_path(a.variant)).read_text(encoding="utf-8"))
    L, tr, mp = a.lang, v["track"], v.get("max_prio", 3)
    if L not in T or L not in settings()["languages"]:
        sys.exit(f"Language {L} is not set up. Languages in config.yaml: {settings()['languages']}. Add it with: uv run src/setup.py init --languages en,{L}")
    def entries(key, title):
        items = []
        for e in p[key]:
            cand = []   # ranked bullets use rank[track]; older bullets use tracks/prio (after all ranked ones); a bullet with neither follows in profile order
            for k, b in enumerate(e["bullets"]):
                if b.get("hold"): continue   # waiting for the applicant's OK, never shown
                if "rank" in b:
                    if tr in b["rank"]: cand.append((b["rank"][tr], b))
                elif "tracks" in b:
                    if tr in b["tracks"] and b.get("prio", 3) <= mp: cand.append((50 + b.get("prio", 3), b))
                else: cand.append((100 + k, b))
            bl = [b for _, b in sorted(cand, key=lambda x: x[0])][:v.get("max_bullets_per_entry", 6)]
            if e["id"] in v.get("bullets", {}):   # preset hand-picks bullets by id, in order ([] hides the entry)
                by_id = {b["id"]: b for b in e["bullets"] if "id" in b}
                bl = []
                for i in v["bullets"][e["id"]]:   # id, or a reworded/merged bullet {from: [ids], en:, <lang>:}
                    if isinstance(i, dict): [by_id[x] for x in i["from"]]   # sources must exist
                    b = i if isinstance(i, dict) else by_id[i]   # unknown id = KeyError, on purpose
                    if not b.get("hold") and not any(by_id[x].get("hold") for x in b.get("from", [])): bl.append(b)
            if bl: items.append(dict(org=esc(pick(e["org"], L)), role=esc(pick(e["role"], L)), place=esc(pick(e["place"], L)),
                                     dates=dates(e["dates"]), bullets=[esc(pick(b, L)) for b in bl]))
        return dict(kind="entries", title=T[L][title], entries=items)
    ranked = any("rank" in s or "tracks" in s for s in p["skills"])   # a skills line with rank: or tracks: is shown for those tracks only, in rank order
    lines = sorted((s for s in p["skills"] if tr in s.get("rank", {}) or tr in s.get("tracks", [])), key=lambda s: s.get("rank", {}).get(tr, 99)) if ranked else p["skills"]
    sk = [dict(label=esc(pick(s["label"], L)), text=skill_text(s["items"])) for s in lines]
    if "skills" in v:   # preset hand-picks skill lines. Items must already be in profile.yaml
        known = {i for s in p["skills"] for i in s["items"]}
        bad = [i for s in v["skills"] for i in s["items"] if i not in known]
        if bad: sys.exit(f"Preset skills not in profile.yaml: {bad}")
        sk = [dict(label=esc(pick(s["label"], L)), text=skill_text(s["items"])) for s in v["skills"]]
    secs = {"summary": dict(kind="summary", title=T[L]["summary"], text=esc((v.get("summary") or p.get("summary") or {}).get(L, ""))),
            "experience": entries("experience", "experience"), "education": entries("education", "education"),
            "projects": entries("projects", "projects"),
            "skills": dict(kind="skills", title=T[L]["skills"], items=sk, lang_label=T[L]["langs"], lang=esc((p.get("languages") or {}).get(L, "")))}
    for key, title in v.get("titles", {}).items():
        if key != "extras": secs[key]["title"] = title[L]
    order = [s for s in v["section_order"] if (s != "summary" or (v["show_summary"] and not a.no_summary))]
    pe = p["personal"]
    contact = contact_lines(pe, L)
    extras = v.get("extras") or sorted(p["extras"], key=lambda x: x["prio"])   # preset may give its own lines
    extras = [esc(pick(x, L)) for x in extras] if v["show_extras"] else []
    cfg = settings()
    photo = a.photo or v["show_photo"] or cfg["photo"]
    out = env().get_template("cv.tex.j2").render(
        paper=cfg["paper"], font_size=cfg["cv_font_size"], margin_h=_margins(cfg)[0], margin_v=_margins(cfg)[1], entry_gap=v.get("entry_gap", 0), name=esc(pe["name"]), headline=esc(pick(v["headline"] if isinstance(v["headline"], dict) else (p.get("headline") or {}).get(v["headline"], ""), L)), contact=contact, photo=photo,
        sections=[secs[s] for s in order if secs[s].get("entries", True)], extras=extras, extras_title=esc(v.get("titles", {}).get("extras", {}).get(L) or T[L]["extras"]))
    if ";" in out: print(f"WARNING: the CV text contains a semicolon. House style has none in a CV: use a comma or a colon, or split it into two short phrases. Look in the bullets and summary in profile.yaml.")
    BUILD.mkdir(parents=True, exist_ok=True)
    if photo:
        if not PHOTO.exists(): sys.exit(f"The CV is set to show a photo, but {PHOTO} does not exist. Add the file or set photo: false in config.yaml.")
        shutil.copy(PHOTO, BUILD / "headshot.jpg")
    # Naming: [DRAFT_]<Name>_CV_<Track>_<LANG>
    label = title_words(lang_suffix().sub("", a.for_app)) if a.for_app else title_words(a.variant)
    name = f"{'DRAFT_' if is_draft(out, force=a.draft) else ''}{file_prefix()}_CV_{label}_{L.upper()}{suffix(a.version)}"
    tex = BUILD / f"{name}.tex"; tex.write_text(out, encoding="utf-8")
    compile_pdf(tex, name, not a.check)

def build_letter(a):
    p = yaml.safe_load(PROFILE.read_text(encoding="utf-8"))["personal"]
    l = yaml.safe_load(Path(a.file).read_text(encoding="utf-8"))
    L = l["lang"]
    contact = contact_lines(p, L, with_location=False)
    out = env().get_template("cover_letter.tex.j2").render(
        paper=settings()["paper"], font_size=settings()["letter_font_size"] or settings()["cv_font_size"], margin_cm=settings()["rules"]["letter_margin_cm"], name=esc(p["name"]), contact=contact, date=esc(l["date"]), company=esc(l["company"]), role_line=esc(l["role"]),
        greeting=esc(l["greeting"]), paragraphs=[esc(x) for x in l["paragraphs"]], closing=esc(l["closing"]))
    BUILD.mkdir(parents=True, exist_ok=True)
    # Naming: [DRAFT_]<Name>_Cover_Letter_<Company>_<Role>_<LANG>  (from the letter file name, minus the _<lang> ending)
    stem = lang_suffix().sub("", Path(a.file).stem)
    draft = is_draft(out, raw_texts=l["paragraphs"], force=a.draft)
    name = f"{'DRAFT_' if draft else ''}{file_prefix()}_Cover_Letter_{title_words(stem)}_{L.upper()}{suffix(a.version)}"
    tex = BUILD / f"{name}.tex"; tex.write_text(out, encoding="utf-8")
    compile_pdf(tex, name, not a.check)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="cmd", required=True)
    c = sp.add_parser("cv"); c.add_argument("--variant", required=True); c.add_argument("--lang", default=settings()["languages"][0])
    c.add_argument("--for", dest="for_app", help="application name, e.g. lovable_data-scientist-product (names the file)"); c.add_argument("--photo", action="store_true"); c.add_argument("--no-summary", action="store_true")
    k = sp.add_parser("letter"); k.add_argument("--file", required=True)
    for s in (c, k): s.add_argument("--version", type=int, default=1, help="set by apply.py so a published PDF is never overwritten")
    for s in (c, k): s.add_argument("--draft", action="store_true", help="force a DRAFT_ prefix"); s.add_argument("--check", action="store_true", help="test build only, nothing in personal/output/in_progress/")
    a = ap.parse_args(); OUT.mkdir(parents=True, exist_ok=True)
    build_cv(a) if a.cmd == "cv" else build_letter(a)
