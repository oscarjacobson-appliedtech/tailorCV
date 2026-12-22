"""Shared helpers: run the tool against a temporary data folder, so no test can touch personal/ or any shipped file."""
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

SHIPPED = [ROOT / "letters" / "skeleton.yaml", *sorted((ROOT / "tracks").glob("*.yaml")), *sorted((ROOT / "src" / "seeds").glob("*"))]


def digest():
    return {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in SHIPPED}


def latex():
    return bool(shutil.which("tectonic") or shutil.which("pdflatex") or (Path.home() / ".local/bin/tectonic").exists())


class Workspace(unittest.TestCase):
    """Each test gets an empty data folder, as a fresh clone has before /cv-init."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="tailorcv-test-"))
        self.data = self.tmp / "personal"
        self.data.mkdir()
        self.before = digest()

    def tearDown(self):
        self.assertEqual(self.before, digest(), "a test changed a shipped file")
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_tool(self, script, *args, ok=True):
        env = {**os.environ, "CV_DATA_DIR": str(self.data), "PATH": f"{Path.home() / '.local/bin'}:{os.environ['PATH']}"}
        r = subprocess.run([sys.executable, str(SRC / script), *map(str, args)], capture_output=True, text=True, env=env, cwd=ROOT)
        if ok:
            self.assertEqual(r.returncode, 0, f"{script} {args} failed:\n{r.stdout}\n{r.stderr}")
        return r.returncode, r.stdout + r.stderr

    def setup(self, *args, ok=True):
        return self.run_tool("setup.py", *args, ok=ok)

    def init(self, *args):
        self.setup("init", "--name", "Jane Doe", *args)

    def profile(self):
        return yaml.safe_load((self.data / "profile.yaml").read_text(encoding="utf-8"))

    def save_profile(self, p):
        (self.data / "profile.yaml").write_text(yaml.safe_dump(p, allow_unicode=True, sort_keys=False), encoding="utf-8")

    def persona(self, tracks=("ds", "cons")):
        """A made-up applicant: two jobs, a degree, skills. No real person."""
        self.init()
        self.setup("set", "LOCATION=Testville", "EMAIL=jane@example.com", "PHONE=123", "LINKEDIN=", "GITHUB=", "HEADLINE=Analyst", "SUMMARY=Analyst.", "SPOKEN_LANGUAGES=English")
        p = self.profile()
        b = lambda i, t: {"id": i, "en": t}
        p["headline"] = {t: {"en": t.upper()} for t in tracks}
        p["experience"] = [
            {"id": "acme", "org": {"en": "Acme"}, "role": {"en": "an analyst"}, "place": {"en": "Berlin"}, "dates": {"start": "2021-03", "end": "present"},
             "bullets": [b("model", "Built a forecasting model for weekly demand, used by planners in every region."),
                         b("pipe", "Maintained the data pipeline feeding every report, with alerts for late or missing files."),
                         b("dash", "Created a sales dashboard used by colleagues every week to follow results.")]},
            {"id": "old", "org": {"en": "Oldco"}, "role": {"en": "an assistant"}, "place": {"en": "Berlin"}, "dates": {"start": "2019-01", "end": "2021-02"},
             "bullets": [b("rep", "Prepared monthly reports for managers across three departments.")]}]
        p["education"] = [{"id": "uni", "org": {"en": "Test University"}, "role": {"en": "a BSc in Physics"}, "place": {"en": "Berlin"}, "dates": {"start": "2015-09", "end": "2018-06"}, "bullets": []}]
        p["skills"] = [{"label": {"en": "Programming"}, "items": ["Python", "SQL", "R"]}, {"label": {"en": "Data and cloud"}, "items": ["Airflow", "Spark", "AWS"]}]
        self.save_profile(p)

    def application(self, slug, track, ad, role="Data Scientist"):
        (self.data / "applications" / f"{slug}.ad.txt").write_text(ad, encoding="utf-8")
        (self.data / "applications" / f"{slug}.yaml").write_text(yaml.safe_dump({
            "company": "Globex", "role": role, "lang": "en", "track": track,
            "slots": {"why_company": "At Acme I enjoyed forecasting, and at Globex I can apply it to planning.", "skills": "Python, SQL and forecasting",
                      "experience": ["At Acme, a forecasting model was built for weekly demand.", "At Oldco, monthly reports were prepared for managers."], "field": "demand planning"},
            "details": {"link": None, "deadline": "2030-02-01", "start": None, "location": None, "how_to_apply": "Email jobs@globex.example", "attach": None, "reference": None,
                        "contacts": [{"name": None, "role": None, "email": "jobs@globex.example", "phone": None}], "requirements": []}}, sort_keys=False), encoding="utf-8")
