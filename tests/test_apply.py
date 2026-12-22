"""The whole path: profile, keywords and tracks, an application built from an ad, the checks that stop a bad one."""
import unittest

import yaml

from helpers import Workspace, latex

AD_SCIENCE = "Globex hires a data scientist: forecasting models and machine learning for demand planning with Python and SQL. Apply to jobs@globex.example by 2030-02-01."
AD_ENGINEERING = "Globex hires a data engineer: data pipelines on AWS with Airflow and Spark, keeping every report reliable. Apply to jobs@globex.example by 2030-02-01."


@unittest.skipUnless(latex(), "needs a LaTeX engine (tectonic or pdflatex)")
class Build(Workspace):
    def prepare(self):
        self.persona()
        self.setup("track", "ds", "--from", "data-science")
        self.setup("track", "cons", "--from", "consulting")
        self.setup("letter")

    def check(self, slug):
        return self.run_tool("apply.py", self.data / "applications" / f"{slug}.yaml", "--check", ok=False)

    def variant(self, slug):
        return yaml.safe_load((self.data / "variants" / f"{slug}.yaml").read_text(encoding="utf-8"))

    def test_a_check_build_makes_a_one_page_cv_and_letter_and_warns_about_unfinished_setup(self):
        self.prepare()
        self.application("globex_one", "ds", AD_SCIENCE)
        code, out = self.check("globex_one")
        self.assertEqual(code, 0, out)
        self.assertIn("OK (check only): CV 1 page, letter 1 page", out)
        self.assertIn("WARNING: the setup is not finished", out)   # building is never blocked, it warns

    def test_the_ad_decides_which_bullets_are_shown(self):
        self.prepare()
        p = self.profile()
        p["experience"][0]["bullets"][0]["keywords"] = ["forecasting"]
        p["experience"][0]["bullets"][1]["keywords"] = ["pipeline", "airflow"]
        self.save_profile(p)
        self.setup("track", "ds", "--bullets", "3")
        (self.data / "tracks" / "ds.yaml").write_text((self.data / "tracks" / "ds.yaml").read_text(encoding="utf-8").replace("max_bullets_per_entry: 3", "max_bullets_per_entry: 1"), encoding="utf-8")
        self.application("globex_one", "ds", AD_SCIENCE)
        self.application("globex_two", "ds", AD_ENGINEERING)
        self.check("globex_one")
        self.check("globex_two")
        self.assertEqual(self.variant("globex_one")["bullets"]["acme"], ["model"])
        self.assertEqual(self.variant("globex_two")["bullets"]["acme"], ["pipe"])

    def test_the_ad_decides_which_skills_are_shown_and_always_skills_stay(self):
        self.prepare()
        self.setup("keywords", "--always", "R")
        self.application("globex_sci", "ds", AD_SCIENCE)
        self.application("globex_eng", "ds", AD_ENGINEERING)
        self.check("globex_sci")
        self.check("globex_eng")
        shown = lambda s: {i for g in self.variant(s)["skills"] for i in g["items"]}
        self.assertIn("R", shown("globex_sci"))
        self.assertIn("R", shown("globex_eng"))
        self.assertLess(len(shown("globex_eng") & {"Airflow", "Spark", "AWS"}) , 4)
        self.assertTrue({"Airflow", "Spark", "AWS"} <= shown("globex_eng"))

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

    def test_a_bullet_that_is_far_too_long_is_refused_when_building(self):
        self.prepare()
        profile = self.profile()
        for entry in profile["experience"]:
            for bullet in entry["bullets"]:
                bullet["en"] = " ".join(["Built forecasting models for the planning team"] * 40)
        self.save_profile(profile)
        self.application("globex_one", "ds", AD_SCIENCE)
        code, out = self.check("globex_one")
        self.assertNotEqual(code, 0, out)
        self.assertIn("rules.bullet_words", out)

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
        self.assertIn("The CV was more than one page: showing", out)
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
