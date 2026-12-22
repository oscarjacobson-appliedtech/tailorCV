"""init, placeholders, languages, letter wording, keywords, tracks, rules, intake and voice. Every test uses a temporary data folder."""
import yaml

from helpers import ROOT, Workspace

CV = """Jane Doe
Clinical Nurse Specialist
Experience
Cared for patients on a surgical ward and trained new nurses on patient safety routines. Patient safety audits every month.
Education
BSc Nursing. National id 850101-1234.
Skills
Triage, wound care, patient safety
"""
LETTER = """Dear hiring manager,

I am writing to apply for the nurse educator position at your hospital. I have trained new nurses on patient safety routines for six years and I enjoy it.
At my current ward I teach every new colleague the same routines. Patients are safer when everyone follows them. I want to do this for a whole hospital.
Training is the part of my work I do best. I plan the sessions, I run them and I follow up with each nurse afterwards. The ward has fewer incidents each year.
I would welcome the chance to talk about the position and how I can contribute to your teaching programme.

Best regards,
Jane Doe
"""


class Init(Workspace):
    def test_init_makes_the_structure_config_and_own_skeleton(self):
        self.init()
        for folder in ("applications", "archive/cover_letters", "documents/photo", "inbox", "intake", "output/in_progress", "tracks", "variants"):
            self.assertTrue((self.data / folder).is_dir(), folder)
        self.assertTrue((self.data / "skeleton.yaml").exists())
        cfg = yaml.safe_load((self.data / "config.yaml").read_text(encoding="utf-8"))
        self.assertEqual((cfg["languages"], cfg["paper"], cfg["cv_font_size"], cfg["photo"]), (["en"], "a4", 10, False))
        self.assertIn("Jane Doe", (self.data / "profile.yaml").read_text(encoding="utf-8"))

    def test_init_twice_changes_nothing_that_was_written(self):
        self.init()
        self.setup("set", "EMAIL=jane@example.com")
        self.init()
        self.assertIn("jane@example.com", (self.data / "profile.yaml").read_text(encoding="utf-8"))

    def test_set_fills_the_applicants_files_not_the_shipped_letter(self):
        self.init()
        self.setup("set", "PHONE=123")   # the shipped skeleton is checked unchanged by tearDown
        self.assertNotIn("__PHONE__", (self.data / "profile.yaml").read_text(encoding="utf-8"))

    def test_a_second_language_is_a_custom_language_and_check_fails_until_it_is_written(self):
        self.init("--languages", "en,fi")
        sk = yaml.safe_load((self.data / "skeleton.yaml").read_text(encoding="utf-8"))
        self.assertIn("fi", sk)
        cfg = yaml.safe_load((self.data / "config.yaml").read_text(encoding="utf-8"))
        self.assertIn("fi", cfg["section_titles"])
        _, out = self.setup("check", ok=False)
        self.assertIn("fi", out)

    def test_bad_language_codes_and_font_sizes_are_refused(self):
        self.assertNotEqual(self.setup("init", "--languages", "english", ok=False)[0], 0)
        self.assertNotEqual(self.setup("init", "--font-size", "14", ok=False)[0], 0)

    def test_the_photo_default_is_no_and_can_be_switched(self):
        self.init()
        self.setup("init", "--photo")
        self.assertTrue(yaml.safe_load((self.data / "config.yaml").read_text(encoding="utf-8"))["photo"])


class Letter(Workspace):
    def paragraphs(self):
        return yaml.safe_load((self.data / "skeleton.yaml").read_text(encoding="utf-8"))["en"]["paragraphs"]

    def test_an_empty_profile_gives_a_letter_that_claims_nothing(self):
        self.init()
        self.setup("letter")
        text = " ".join(self.paragraphs()).lower()
        for claim in ("graduate", "hold", "now working", "extensive", "past employers", "technical"):
            self.assertNotIn(claim, text)

    def test_a_filled_profile_gives_clauses_the_profile_backs_up(self):
        self.persona()
        self.setup("letter")
        text = " ".join(self.paragraphs())
        self.assertIn("Holding a BSc in Physics from Test University", text)
        self.assertIn("working as an analyst at Acme", text)
        self.assertIn("Extensive experience", text)
        self.assertIn("Past employers include Acme and Oldco", text)

    def test_a_single_short_job_does_not_say_extensive_or_list_employers(self):
        self.persona()
        p = self.profile()
        p["experience"] = p["experience"][:1]
        p["experience"][0]["dates"] = {"start": "2025-01", "end": "present"}
        self.save_profile(p)
        self.setup("letter")
        text = " ".join(self.paragraphs())
        self.assertNotIn("Extensive", text)
        self.assertNotIn("Past employers", text)

    def test_no_education_means_no_degree_clause(self):
        self.persona()
        p = self.profile()
        p["education"] = []
        self.save_profile(p)
        self.setup("letter")
        text = " ".join(self.paragraphs())
        self.assertNotIn("Holding", text)
        self.assertNotIn("Education", text)

    def test_most_sentences_do_not_start_with_i(self):
        self.persona()
        self.setup("letter")
        starts = [p.split()[0] for p in self.paragraphs()]
        self.assertLessEqual(sum(w in ("I", "My") for w in starts), 1)


class Keywords(Workspace):
    def material(self, text="forecasting demand planning forecasting demand planning backtesting backtesting\n"):
        (self.data / "intake").mkdir(exist_ok=True)
        (self.data / "intake" / "cv__old.txt").write_text(text, encoding="utf-8")

    def test_a_keyword_must_come_from_the_applicants_material(self):
        self.init()
        self.material()
        code, out = self.setup("keywords", "--add", "blockchain", ok=False)
        self.assertNotEqual(code, 0)
        self.assertIn("blockchain", out)
        self.setup("keywords", "--add", "forecasting,backtesting")
        cfg = yaml.safe_load((self.data / "config.yaml").read_text(encoding="utf-8"))
        self.assertEqual(cfg["keywords"], ["forecasting", "backtesting"])

    def test_suggest_lists_recurring_terms_and_needs_material(self):
        self.init()
        self.assertNotEqual(self.setup("keywords", "--suggest", ok=False)[0], 0)
        self.material()
        _, out = self.setup("keywords", "--suggest")
        self.assertIn("forecasting", out)

    def test_suggest_filters_filler_in_any_language_and_merges_forms(self):
        self.init()
        self.material(("Jag arbetade som sjuksköterska och utbildade nya sjuksköterskor. " * 8) + ("Det var på en avdelning. " * 8))
        _, out = self.setup("keywords", "--suggest")
        self.assertIn("sjukskötersk (16)", out)   # one stem covers sjuksköterska and sjuksköterskor
        self.assertNotIn("sjuksköterskor (", out)
        self.setup("keywords", "--exclude", "utbildade")
        self.assertNotIn("utbildade", self.setup("keywords", "--suggest")[1])

    def test_learn_lists_ad_terms_no_list_matches_and_shrinks_after_add(self):
        self.init()
        self.material("simulation training simulation training patient safety patient safety\n")
        (self.data / "applications" / "a.ad.txt").write_text("Simulation training each term. Simulation training and patient safety audits. Patient safety matters.", encoding="utf-8")
        _, out = self.setup("keywords", "--learn")
        self.assertIn("simulation training", out)
        self.setup("keywords", "--add", "simulation training")
        self.assertNotIn("simulation training (", self.setup("keywords", "--learn")[1])

    def test_always_skills_must_be_skills_of_the_profile(self):
        self.persona()
        self.assertNotEqual(self.setup("keywords", "--always", "Cobol", ok=False)[0], 0)
        self.setup("keywords", "--always", "Python,SQL")

    def test_check_asks_for_enough_keywords(self):
        self.persona()
        self.setup("track", "ds", "--from", "data-science")
        self.setup("track", "cons", "--from", "consulting")
        self.assertIn("at least 5 general", self.setup("check", ok=False)[1])
        self.assertIn("track ds: list at least 3 keywords", self.setup("check", ok=False)[1])


class Tracks(Workspace):
    def preset(self, name):
        return (self.data / "tracks" / f"{name}.yaml").read_text(encoding="utf-8")

    def test_a_track_from_a_starter_copies_layout_only(self):
        self.init()
        self.setup("track", "mine", "--from", "statistics")
        text = self.preset("mine")
        self.assertIn("section_order: [summary, education, projects, experience, skills]", text)
        self.assertIn("keywords: []", text)

    def test_a_change_touches_only_the_values_given_and_keeps_hand_edits(self):
        self.init()
        self.material = self.data / "intake"
        self.material.mkdir(exist_ok=True)
        (self.material / "cv__a.txt").write_text("forecasting demand planning forecasting demand planning\n", encoding="utf-8")
        self.setup("track", "mine", "--from", "consulting")
        path = self.data / "tracks" / "mine.yaml"
        path.write_text(path.read_text(encoding="utf-8").replace("show_photo: false", "show_photo: true   # my edit"), encoding="utf-8")
        self.setup("track", "mine", "--keywords", "forecasting,demand planning,planning")
        self.setup("track", "mine", "--bullets", "7")
        self.setup("track", "mine", "--from", "statistics")   # the layout changes, the keywords stay
        text = self.preset("mine")
        self.assertIn("show_photo: true   # my edit", text)
        self.assertIn('keywords: ["forecasting", "demand planning", "planning"]', text)
        self.assertIn("max_bullets_per_entry: 6", text)   # statistics layout replaced the 7

    def test_keywords_must_be_in_the_material(self):
        self.init()
        self.assertNotEqual(self.setup("track", "mine", "--keywords", "quantum", ok=False)[0], 0)

    def test_rename_updates_the_preset_the_headline_and_the_applications(self):
        self.persona()
        self.setup("track", "ds")
        (self.data / "applications" / "x_y.yaml").write_text("company: X\nrole: Y\ntrack: ds\n", encoding="utf-8")
        self.setup("track", "ds", "--rename", "planner")
        self.assertFalse((self.data / "tracks" / "ds.yaml").exists())
        self.assertIn("track: planner", self.preset("planner"))
        self.assertIn("planner", self.profile()["headline"])
        self.assertNotIn("ds", self.profile()["headline"])
        self.assertIn("track: planner", (self.data / "applications" / "x_y.yaml").read_text(encoding="utf-8"))

    def test_rename_refuses_a_taken_name_a_bad_name_and_a_starter(self):
        self.init()
        self.setup("track", "mine")
        self.setup("track", "other")
        self.assertNotEqual(self.setup("track", "mine", "--rename", "other", ok=False)[0], 0)
        self.assertNotEqual(self.setup("track", "mine", "--rename", "Bad Name", ok=False)[0], 0)
        self.assertNotEqual(self.setup("track", "finance", "--rename", "money", ok=False)[0], 0)

    def test_a_track_in_use_cannot_be_deleted_until_it_is_free(self):
        self.persona()
        self.setup("track", "ds")
        self.assertNotEqual(self.setup("track", "ds", "--delete", ok=False)[0], 0)
        p = self.profile()
        del p["headline"]["ds"]
        self.save_profile(p)
        self.setup("track", "ds", "--delete")
        self.assertFalse((self.data / "tracks" / "ds.yaml").exists())

    def test_suggest_finds_the_kinds_of_job_in_the_files(self):
        self.init()
        (self.data / "intake").mkdir(exist_ok=True)
        (self.data / "intake" / "cv__old.txt").write_text("Jane Doe\nClinical Nurse Specialist\nOslo\nExperience\nCared for patients.\n", encoding="utf-8")
        (self.data / "applications" / "c_nurse-educator.ad.txt").write_text("Nurse Educator\nTeach patient safety.\n", encoding="utf-8")
        _, out = self.setup("track", "--suggest")
        self.assertIn("Clinical Nurse Specialist", out)
        self.assertIn("Nurse Educator", out)
        self.assertNotIn("- Oslo", out)
        self.assertNotIn("- Experience", out)

    def test_the_starters_carry_no_keywords(self):
        for f in (ROOT / "tracks").glob("*.yaml"):
            self.assertEqual(yaml.safe_load(f.read_text(encoding="utf-8"))["keywords"], [], f.name)


class Rules(Workspace):
    def test_a_rule_change_needs_a_reason_and_a_valid_value_and_is_logged(self):
        self.init()
        self.assertNotEqual(self.setup("rules", "letter_max_words=300", ok=False)[0], 0)
        self.assertNotEqual(self.setup("rules", "ad_quote_words=2", "--reason", "x", ok=False)[0], 0)
        self.setup("rules", "letter_max_words=300", "--reason", "my letters are short")
        self.assertIn("my letters are short", (self.data / "STYLE.md").read_text(encoding="utf-8"))
        self.assertEqual(yaml.safe_load((self.data / "config.yaml").read_text(encoding="utf-8"))["rules"]["letter_max_words"], 300)


class Intake(Workspace):
    def test_personalize_needs_at_least_one_file_but_init_does_not(self):
        self.init()
        self.assertNotEqual(self.setup("intake", ok=False)[0], 0)
        self.assertFalse((self.data / ".personalizing").exists())
        self.setup("intake", "--sort-only")

    def test_files_are_sorted_read_and_stripped_of_id_numbers(self):
        self.init()
        (self.data / "inbox" / "old_cv.txt").write_text(CV, encoding="utf-8")
        (self.data / "inbox" / "cover_letter.txt").write_text(LETTER, encoding="utf-8")
        self.setup("intake")
        self.assertTrue((self.data / "archive" / "cv_versions" / "old_cv.txt").exists())
        self.assertTrue((self.data / "archive" / "cover_letters" / "cover_letter.txt").exists())
        text = (self.data / "intake" / "cv__old_cv.txt").read_text(encoding="utf-8")
        self.assertNotIn("850101-1234", text)
        self.assertIn("ID number removed", text)
        self.assertTrue((self.data / ".personalizing").exists())

    def test_voice_is_measured_from_the_letters_and_sets_the_letter_rules(self):
        self.init()
        (self.data / "inbox" / "cover_letter.txt").write_text(LETTER, encoding="utf-8")
        self.setup("intake")
        self.setup("voice")
        voice = yaml.safe_load((self.data / "voice.yaml").read_text(encoding="utf-8"))
        self.assertEqual(voice["letters"], 1)
        self.assertIn("Best regards,", voice["closing"].values())
        self.assertIn("measured-voice:start", (self.data / "STYLE.md").read_text(encoding="utf-8"))
        sk = yaml.safe_load((self.data / "skeleton.yaml").read_text(encoding="utf-8"))
        self.assertEqual(sk["en"]["closing"], "Best regards,")

    def test_voice_without_a_letter_needs_the_none_flag(self):
        self.init()
        self.assertNotEqual(self.setup("voice", ok=False)[0], 0)
        self.setup("voice", "--none")

    def test_notes_are_kept_word_for_word_and_count_as_a_source_for_numbers(self):
        self.persona()
        p = self.profile()
        p["experience"][0]["bullets"][0]["en"] = "Built a forecasting model that cut errors by 37 percent for planners."
        self.save_profile(p)
        self.assertIn("37", self.setup("check", ok=False)[1])
        self.setup("note", "The forecasting model cut errors by 37 percent.")
        self.assertNotIn("the number '37'", self.setup("check", ok=False)[1])

    def test_check_enforces_bullet_rules(self):
        self.persona()
        p = self.profile()
        p["experience"][0]["bullets"][0]["en"] = "I built a forecasting model for weekly demand used by planners everywhere."
        self.save_profile(p)
        self.assertIn("pronoun", self.setup("check", ok=False)[1].lower())

    def test_gaps_writes_a_report_and_never_blocks(self):
        self.persona()
        self.setup("gaps")
        self.assertTrue((self.data / "GAPS.md").exists())


class LinkedIn(Workspace):
    def export(self):
        import zipfile
        z = self.tmp / "export.zip"
        with zipfile.ZipFile(z, "w") as f:
            f.writestr("Profile.csv", "First Name,Last Name,Headline,Summary,Geo Location\nJane,Doe,Clinical Nurse Specialist,Ward nurse and trainer,Oslo\n")
            f.writestr("Positions.csv", "Company Name,Title,Description,Location,Started On,Finished On\nCity Hospital,Nurse,Cared for patients and trained nurses,Oslo,Jan 2020,\n")
            f.writestr("Education.csv", "School Name,Start Date,End Date,Notes,Degree Name,Activities\nOslo University,2015,2018,,BSc Nursing,\n")
            f.writestr("Skills.csv", "Name\nTriage\nWound care\n")
            f.writestr("Messages.csv", "FROM,TO,CONTENT\nsomeone,jane,PRIVATE-MESSAGE-SENTINEL\n")
            f.writestr("Connections.csv", "First Name,Last Name,Email Address\nA,B,PRIVATE-CONNECTION-SENTINEL\n")
        return z

    def test_the_export_is_read_from_the_applicants_file_and_only_the_career_files(self):
        self.init()
        self.setup("linkedin", self.export())
        text = (self.data / "inbox" / "linkedin_cv.txt").read_text(encoding="utf-8")
        for expected in ("Jane Doe", "Clinical Nurse Specialist", "City Hospital", "BSc Nursing", "Triage"):
            self.assertIn(expected, text)
        self.assertNotIn("SENTINEL", text)
        self.setup("intake")   # and it is then read like any other file, as a CV
        self.assertTrue((self.data / "intake" / "cv__linkedin_cv.txt").exists())

    def test_a_link_or_a_missing_path_is_refused_and_nothing_is_fetched(self):
        self.init()
        self.assertNotEqual(self.setup("linkedin", "https://www.linkedin.com/in/someone", ok=False)[0], 0)
        self.assertNotEqual(self.setup("linkedin", self.tmp / "missing.zip", ok=False)[0], 0)
        self.assertFalse((self.data / "inbox" / "linkedin_cv.txt").exists())


class HandingOverFiles(Workspace):
    def test_a_folder_is_copied_into_the_inbox_and_read_and_the_originals_stay(self):
        self.init()
        src = self.tmp / "Documents"
        src.mkdir()
        (src / "old_cv.txt").write_text("Jane Doe\nAnalyst\nBuilt forecasting models.\n", encoding="utf-8")
        (src / "cover_letter.txt").write_text("Dear team,\nI am applying.\nBest regards\n", encoding="utf-8")
        out = self.setup("intake", src)[1]
        self.assertIn("Copied 2 file(s)", out)
        self.assertTrue((src / "old_cv.txt").exists() and (src / "cover_letter.txt").exists())
        self.assertTrue(any((self.data / "archive" / "cv_versions").iterdir()))

    def test_a_missing_path_is_skipped_with_a_message(self):
        self.init()
        code, out = self.setup("intake", self.tmp / "missing.pdf", ok=False)
        self.assertIn("Not found, skipped", out)


class Layout(Workspace):
    def test_the_defaults_keep_a_cv_and_a_letter_on_one_page(self):
        self.init()
        cfg = yaml.safe_load((self.data / "config.yaml").read_text(encoding="utf-8"))
        self.assertEqual((cfg["cv_font_size"], cfg["letter_font_size"]), (10, 11))
        import config
        self.assertEqual(config.RULES["cv_margin_cm"], [1.5, 1.0])

    def test_the_cv_margin_is_one_number_or_a_pair_and_nothing_else(self):
        self.init()
        self.setup("rules", "cv_margin_cm=2.0", "--reason", "my CV has little text")
        self.setup("rules", "cv_margin_cm=[1.4, 1.2]", "--reason", "my CV has a lot of text")
        self.assertNotEqual(self.setup("rules", "cv_margin_cm=[1.5]", "--reason", "one number only", ok=False)[0], 0)
        self.assertNotEqual(self.setup("rules", "cv_margin_cm=9", "--reason", "far too wide", ok=False)[0], 0)
