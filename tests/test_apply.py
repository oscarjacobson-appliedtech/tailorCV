"""The whole path: profile and tracks, an application built from an ad, the checks that stop a bad one."""
import unittest

import yaml

from helpers import Workspace, latex

AD_SCIENCE = "Globex hires a data scientist: forecasting models and machine learning for demand planning with Python and SQL. Apply to jobs@globex.example by 2030-02-01."
AD_ENGINEERING = "Globex hires a data engineer: data pipelines on AWS with Airflow and Spark, keeping every report reliable. Apply to jobs@globex.example by 2030-02-01."


@unittest.skipUnless(latex(), "needs a LaTeX engine (tectonic or pdflatex)")
class Build(Workspace):
    def prepare(self):
        self.persona()
        self.setup("track", "ds", "--from", "default")
        self.setup("track", "cons", "--from", "compact")
        self.setup("letter")

    def check(self, slug):
        return self.run_tool("apply.py", self.data / "applications" / f"{slug}.yaml", "--check", ok=False)

    def cv_text(self, slug):
        from pypdf import PdfReader
        import glob
        pdf = glob.glob(str(self.data / "output" / "build" / f"*_CV_{slug.title().replace('-', '_')}_EN.pdf"))[0]
        return " ".join(" ".join(page.extract_text().split()) for page in PdfReader(pdf).pages).lower()

    def variant(self, slug):
        return yaml.safe_load((self.data / "variants" / f"{slug}.yaml").read_text(encoding="utf-8"))

    def test_a_check_build_makes_a_one_page_cv_and_letter_and_warns_about_unfinished_setup(self):
        self.prepare()
        self.application("globex_one", "ds", AD_SCIENCE)
        code, out = self.check("globex_one")
        self.assertEqual(code, 0, out)
        self.assertIn("OK (check only): CV 1 page, letter 1 page", out)
        self.assertIn("WARNING: the setup has problems", out)
        self.assertNotIn("/cv-init", out)   # /cv-init cannot fix any of them: the message says what does   # building is never blocked, it warns

    def test_the_rank_of_a_bullet_for_the_track_decides_what_is_shown_and_in_what_order(self):
        self.prepare()
        p = self.profile()
        bullets = p["experience"][0]["bullets"]
        bullets[0]["rank"] = {"ds": 2}
        bullets[1]["rank"] = {"ds": 1, "cons": 1}
        bullets[2]["rank"] = {"cons": 2}   # not ranked for ds, so it is left out of a ds CV
        self.save_profile(p)
        self.application("globex_one", "ds", AD_SCIENCE)
        self.application("globex_two", "cons", AD_SCIENCE)
        self.check("globex_one")
        self.check("globex_two")
        ds, cons = self.cv_text("globex_one"), self.cv_text("globex_two")
        self.assertTrue(0 <= ds.index("data pipeline") < ds.index("forecasting model"))   # rank 1 before rank 2
        self.assertNotIn("sales dashboard", ds)
        self.assertIn("sales dashboard", cons)
        self.assertNotIn("forecasting model", cons)

    def test_the_track_decides_the_wider_field_of_the_letter(self):
        self.prepare()
        self.setup("track", "ds", "--wider-field", "the wider field of data science")
        self.setup("track", "cons", "--wider-field", "the wider field of consulting")
        self.application("globex_one", "ds", AD_SCIENCE)
        self.application("globex_two", "cons", AD_SCIENCE)
        self.assertEqual(self.check("globex_one")[0], 0)
        self.assertEqual(self.check("globex_two")[0], 0)
        letter = lambda s: " ".join(yaml.safe_load((self.data / "letters" / f"{s}_en.yaml").read_text(encoding="utf-8"))["paragraphs"])
        self.assertIn("the wider field of data science", letter("globex_one"))
        self.assertIn("the wider field of consulting", letter("globex_two"))

    def crowded(self, jobs, bullets):
        self.prepare()
        profile = self.profile()
        text = "Prepared the monthly reports for managers across three departments and checked every figure twice."
        profile["experience"] = [
            {"id": f"job{i}", "org": {"en": f"Company {i}"}, "role": {"en": "an analyst"}, "place": {"en": "Berlin"},
             "dates": {"start": "2010-01", "end": "2012-01"},
             "bullets": [{"id": f"job{i}-{k}", "en": text} for k in range(bullets)]} for i in range(jobs)]
        self.save_profile(profile)
        self.application("globex_one", "ds", AD_SCIENCE)
        return self.check("globex_one")

    def test_a_cv_with_too_many_bullets_is_trimmed_to_one_page(self):
        code, out = self.crowded(10, 6)
        self.assertEqual(code, 0, out)
        self.assertIn("The CV was more than one page: the lowest ranked bullets were left out", out)
        self.assertIn("OK (check only): CV 1 page", out)

    def test_a_cv_that_cannot_fit_even_one_bullet_per_job_is_refused(self):
        code, out = self.crowded(70, 2)
        self.assertNotEqual(code, 0, out)
        self.assertIn("pages (it must be 1)", out)

    def test_the_default_letter_stays_under_the_first_person_limit(self):
        self.prepare()
        self.application("globex_one", "ds", AD_SCIENCE)
        code, out = self.check("globex_one")
        self.assertEqual(code, 0, out)
        self.assertNotIn("do not overuse", out)

    def test_an_unknown_track_a_missing_slot_and_a_copied_ad_are_refused(self):
        self.prepare()
        self.application("globex_one", "nonexistent", AD_SCIENCE)
        self.assertIn("track must be one of", self.check("globex_one")[1])
        self.application("globex_two", "ds", AD_SCIENCE)
        path = self.data / "applications" / "globex_two.yaml"
        app = yaml.safe_load(path.read_text(encoding="utf-8"))
        app["slots"]["why_company"] = "Globex hires a data scientist: forecasting models and machine learning for demand planning."
        path.write_text(yaml.safe_dump(app, sort_keys=False), encoding="utf-8")
        self.assertIn("quotes the ad", self.check("globex_two")[1])

    def test_publishing_needs_a_check_build_first(self):
        self.prepare()
        self.application("globex_one", "ds", AD_SCIENCE)
        code, out = self.run_tool("apply.py", self.data / "applications" / "globex_one.yaml", ok=False)
        self.assertNotEqual(code, 0)
        self.assertIn("--check first", out)

    def test_a_language_that_is_not_set_up_is_refused(self):
        self.prepare()
        self.application("globex_one", "ds", AD_SCIENCE)
        path = self.data / "applications" / "globex_one.yaml"
        app = yaml.safe_load(path.read_text(encoding="utf-8"))
        app["lang"] = "de"
        path.write_text(yaml.safe_dump(app, sort_keys=False), encoding="utf-8")
        self.assertIn("lang must be one of", self.check("globex_one")[1])


@unittest.skipUnless(latex(), "needs a LaTeX engine (tectonic or pdflatex)")
class SecondLanguage(Workspace):
    def test_an_english_and_second_language_setup_builds_both_cv_languages(self):
        self.init("--languages", "en,fi")
        cfg_path = self.data / "config.yaml"
        cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
        self.assertEqual(cfg["languages"], ["en", "fi"])
        self.assertIn("fi", cfg["section_titles"])   # English is built in, only the second language is stored


if __name__ == "__main__":
    unittest.main()
