"""The scoring that decides, per ad, which bullets and skills a CV shows. Pure functions: no files."""
import unittest

from helpers import ROOT  # noqa: F401  (puts src/ on the path)
import ranking as r

PROFILE = {
    "experience": [{"id": "acme", "bullets": [
        {"id": "model", "en": "Built a forecasting model for weekly demand."},
        {"id": "pipe", "en": "Maintained the data pipeline feeding every report."},
        {"id": "dash", "en": "Created a sales dashboard for colleagues.", "keywords": ["reporting"]},
        {"id": "held", "en": "Secret forecasting work.", "hold": True}]}],
    "skills": [{"label": {"en": "A"}, "items": ["Python", "SQL", "R"]}, {"label": {"en": "B"}, "items": ["Airflow", "Spark", "AWS", "Prompting"]}],
}


class Matching(unittest.TestCase):
    def test_a_term_matches_words_that_start_with_it(self):
        self.assertEqual(r.count("forecast", "forecasting and forecasts"), 2)

    def test_short_terms_match_whole_words_only(self):
        self.assertEqual(r.count("R", "R and Rust and rapid"), 1)
        self.assertEqual(r.count("SQL", "NoSQL and SQL"), 1)

    def test_phrases_match_across_spaces_and_hyphens(self):
        self.assertEqual(r.count("machine learning", "Machine-learning, machine learning"), 2)

    def test_an_ad_counts_a_term_at_most_three_times_and_a_track_term_double(self):
        w = r.weights("model " * 10, ["model"], ["model"])
        self.assertEqual(w["model"], 6)
        self.assertEqual(r.weights("model", ["model"], [])["model"], 1)


class Selection(unittest.TestCase):
    def test_different_ads_pick_different_bullets(self):
        science = r.weights("forecasting model demand", ["forecast", "model"], [])
        engineering = r.weights("data pipeline for reports", ["pipeline", "report"], [])
        self.assertEqual(r.select_bullets(PROFILE, science, 1)["acme"], ["model"])
        self.assertEqual(r.select_bullets(PROFILE, engineering, 1)["acme"], ["pipe"])

    def test_a_bullet_keyword_counts_when_the_ad_names_it(self):
        w = r.weights("we need reporting", ["reporting"], [])
        self.assertEqual(r.select_bullets(PROFILE, w, 1)["acme"], ["dash"])

    def test_held_bullets_are_never_selected(self):
        w = r.weights("secret forecasting", ["secret", "forecast"], [])
        self.assertNotIn("held", r.select_bullets(PROFILE, w, 5)["acme"])

    def test_with_no_match_the_profile_order_is_kept(self):
        self.assertEqual(r.select_bullets(PROFILE, {}, 2)["acme"], ["model", "pipe"])

    def test_always_skills_are_always_shown(self):
        chosen, _ = r.select_skills(PROFILE, {}, ["R"], set(), "Analyst", minimum=2)
        self.assertIn("R", chosen)

    def test_skills_the_ad_names_are_shown(self):
        w = r.weights("Spark and Airflow", ["spark", "airflow"], [], ["Spark", "Airflow", "AWS"])
        chosen, scores = r.select_skills(PROFILE, w, [], set(), "Analyst", minimum=1)
        self.assertEqual({"Spark", "Airflow"}, set(chosen))
        self.assertGreater(scores["Spark"], 0)

    def test_ai_skills_are_capped_unless_the_role_is_an_ai_role(self):
        profile = {"skills": [{"label": {"en": "AI"}, "items": ["A1", "A2", "A3"]}]}
        w = {"a1": 3, "a2": 3, "a3": 3}
        self.assertEqual(len(r.select_skills(profile, w, [], {"A1", "A2", "A3"}, "Analyst", minimum=1)[0]), 2)
        self.assertEqual(len(r.select_skills(profile, w, [], {"A1", "A2", "A3"}, "AI Engineer", minimum=1)[0]), 3)

    def test_track_fit_counts_keywords_the_ad_names(self):
        fit = r.track_fit("forecasting models and a pipeline", {"ds": ["forecast", "model"], "de": ["pipeline", "warehouse"]})
        self.assertEqual(fit, {"ds": 2, "de": 1})


if __name__ == "__main__":
    unittest.main()


class Balanced(unittest.TestCase):
    PROFILE = {"experience": [
        {"id": "new", "bullets": [{"id": "n1", "en": "Built forecasting models."}, {"id": "n2", "en": "Wrote reports."}, {"id": "n3", "en": "Ran meetings."}]},
        {"id": "old", "bullets": [{"id": "o1", "en": "Built forecasting models."}, {"id": "o2", "en": "Filed papers."}]}]}

    def test_every_job_keeps_its_best_bullet_and_the_rest_go_to_what_matches(self):
        w = r.weights("forecasting", ["forecast"], [], [])
        two = r.balanced_bullets(self.PROFILE, w, 2, 5)
        self.assertEqual((two["new"], two["old"]), (["n1"], ["o1"]))
        four = r.balanced_bullets(self.PROFILE, w, 4, 5)
        self.assertEqual(sum(len(v) for v in four.values()), 4)
        self.assertEqual(four["new"][0], "n1")

    def test_a_job_never_gets_more_than_its_limit_and_a_tie_goes_to_the_more_recent_job(self):
        w = r.weights("nothing matches", [], [], [])
        three = r.balanced_bullets(self.PROFILE, w, 3, 1)
        self.assertEqual((three["new"], three["old"]), (["n1"], ["o1"]))
        tie = r.balanced_bullets(self.PROFILE, w, 3, 5)
        self.assertEqual(len(tie["new"]), 2)

    def test_a_hand_picked_list_outranks_the_automatic_choice(self):
        w = r.weights("forecasting", ["forecast"], [], [])
        got = r.balanced_bullets(self.PROFILE, w, 2, 5, {"old": ["o2", "o1"]})
        self.assertEqual(got["old"][0], "o2")
