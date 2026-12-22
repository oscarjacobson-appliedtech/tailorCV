# Personalize guide: how `/cv-personalize` turns raw material into a tool that sounds like the applicant

Read this before drafting the files in `/cv-personalize`. The sequence itself (intake, voice, gaps, check, finish) is fixed by commands in `src/intake.py`, not by this guide: this guide only says what a good draft looks like. The goal is the level of detail, voice and care of a tool that has been tuned for months, reached from the material the applicant hands over, without interviewing the applicant. Companies and people in the examples are made up.

## Principles

1. **Extract, don't interview.** Read everything handed over and write the first draft of every file from it. What is missing goes into `Missing:` lines and the gaps report. Questions are asked only in refine mode (`/cv-personalize --refine`), each a short, concrete question the applicant can answer in one line.
2. **Gaps never block, refine batches.** Write `Missing: ...` under the item in `CAREER_NOTES.md`, or put `hold: true` on a bullet that depends on an unknown number, and move on. In refine mode ask at most five questions at a time, most valuable first, and let the applicant skip any.
3. **Never invent.** A fact, number, tool, date or trait must come from a document, a note or an answer. A number the applicant did not state is a gap, not an estimate.
4. **The applicant's words win.** Keep their sentences and terms where they are good. Rewrite only to fit a slot, shorten, or fix tense.
5. **Everything personal goes in `personal/`.** Nothing about the applicant goes into `src/`, `layouts/`, `tracks/`, `letters/`, `docs/` or `.claude/`.

## What to take from each kind of material

| Material | Facts | Voice |
|---|---|---|
| Old CVs (newest first; PDF, .docx and text files are read) | jobs, dates, bullets, skills, languages, extras | bullet style: how long, tense, verb first or not |
| Old cover letters | claims worth checking, employers named, motives | the main source of voice: see "Voice" below |
| LinkedIn data export (`setup.py linkedin <zip>`) or portfolio | titles, dates, projects, skills, languages, links | headline phrasing |
| Transcripts, certificates | degree name, specialisation, thesis, dates. Never an ID number, never grades | none |
| Pasted text or interview | anything stated, with the date it was stated | how they phrase things when speaking |

When sources disagree: what the applicant says now, then the newest document, then older ones. Record the disagreement under "Open questions" if it changes a fact.

## `profile.yaml`: the standard for entries and bullets

- **Entries.** One per job, degree, project. Short unique lower-case `id` (`acme`, `thesis`). Dates as `YYYY-MM`. `end: present` only for a role the applicant confirms is ongoing.
- **Bullets.** One claim each, 12 to 25 words, verb first, past tense for finished work and present for ongoing. Say what was done, with which tool, and what came of it. Take the result from the material when there is one.
  - Weak: "Responsible for dashboards and reporting."
  - Good: "Built a sales dashboard used by 40 colleagues, cutting weekly reporting from a day to an hour."
- **Count.** Give the main job 6 to 10 candidate bullets so each ad can pick the best 3 to 6. Older jobs 2 to 4. Degrees: the thesis and one or two more. Do not pad.
- **Keywords.** No ranking is stored. See "Keywords: what decides a CV" below. A bullet may list `keywords: [...]` for terms its text does not contain.
- **Headlines.** One per track in use, each worded for that kind of job, built only from facts in the profile.
- **Summary.** Two or three sentences, ending on the strongest fact. Every claim in it needs a visible bullet.
- **Skills.** Groups the way ads group them (Programming, Data and cloud, ML and statistics, Tools). Items exactly as they should print. Order inside a group: strongest first.
- **Custom languages.** English is built in. For every other language in `config.yaml`, write natural text in that language for every field next to the English one, not a word-for-word copy, and keep job titles and tool names as people use them in that country. A custom language also needs: the 7 CV section titles (`section_titles`), the words for I, my and and (`language_rules`), and a letter wording section rewritten from the applicant's old letters in that language. `setup.py check` fails while any of these is still the English copy.

## `CAREER_NOTES.md`: the standard

Keep the headings of the blank `CAREER_NOTES.md` exactly. The work items are the heart of the file:

```
### 3. Model comparison framework
- Built a framework for comparing model performance across the team's forecasting models (stated by the applicant).
- CV wording: "framework for comparing model performance".
- Phrasing: "model evaluation framework" for statistics ads, "experimentation tooling" only if A/B testing is confirmed.
- Caution: the client's name is not to be used.
- Missing: which metrics, how many models, what it decided.
```

- One section per distinct piece of work, numbered, and listed in the "What to lead with per kind of job" section in the order each kind of job should lead with them.
- Every item ends with `Missing:` listing what would make it stronger. These lines are the agenda for later runs of `/cv-personalize`.
- Fill "Personal traits", "Motivation and story" and "Preferences" only from what the applicant stated or wrote in old letters. A trait with no evidence is left out.
- "Claims from old cover letters" lists sentences from old letters that assert something checkable, each to confirm or drop.

## `skeleton.yaml`: the letter wording
`personal/skeleton.yaml` is a copy of the neutral `letters/skeleton.yaml` made by `/cv-init`. It has the paragraph order and the slots the agent fills per application: `why_company`, `skills`, `experience`, `field`. Everything else comes from code and from the applicant:
1. `setup.py voice` sets the greeting and closing from the old letters, and the length and "I" limits.
2. `setup.py letter` writes the English sentences that state facts about the applicant from `profile.yaml`: the degree and school only if there is one, the current job only if one ends in `present`, "extensive" only from three years of dated experience, the employers only if there are two or more, "education and professional background" only for what exists, and the wider field only if one is given (per track with `track NAME --wider-field`, or for all with `letter --wider-field`). Whatever the profile cannot back up is left out, and the command lists what it left out. The sentences avoid starting with "I" so the letter stays under the first-person limit. Rerun it after the profile changes.
3. A custom language has no code-written sentences: rewrite its section from the applicant's old letters in that language, keeping every slot used once and the `wider_clause`, and `setup.py check` rejects a copy of the English.
4. Word limits (`limits:`) start as shipped. Raise a limit only if the old letters clearly needed more room. A letter is one page: stay near the old word count.
5. Check the result against `docs/STYLE.md`. When the applicant's own wording breaks a general rule, keep their wording and add a line to `personal/STYLE.md` saying it is deliberate.

## `STYLE.md`: extract the voice

From the old letters and anything the applicant says about their writing, write rules in the format of the blank `STYLE.md` (rule, then No and Yes example from their real sentences, with confidential details removed):

- **Sentence shape**: average length, short or long, how often "and" joins clauses.
- **Register**: formal or plain, warm or dry, first person or not, humour or none.
- **Openers and closers**: how letters start and end, and which phrases recur.
- **"Why this company"**: how they justify interest (a product they used, a person, a value). Copy the pattern, not the sentence.
- **Never**: phrases they avoid, claims they would not make, anything they say they dislike about their old letters.
- **Facts easy to get wrong**: exact names of employers, schools and programmes, and what each was.

Aim for 8 to 15 specific rules from real material, not generic advice. A rule that would fit any applicant belongs in `docs/STYLE.md`, not here.

## `config.yaml`: derive the rules from the documents

- `always_skills`: skills that appear on at least four in five of the old CVs, plus any the applicant insists on. Five to eight.
- `ai_skills`: skills that are AI items, so a non-AI role shows at most two.
- `employers`: employer names that the letter paragraphs mention (each may appear in only one paragraph).
- `lead`: the entry that leads the letter (usually the current job): its `id`, the employer name, two or three keywords that must be in its paragraph, `bullets: [min, max]`, and a `role_focus` entry when one kind of role should always open with one kind of work.

## Tracks: the kinds of job
A track is one kind of job the applicant applies for. It has a layout (section order, bullets per job), keywords that signal that kind of job in an ad, optional always-show skills and a "wider field" for the letter. Tracks come from the applicant's files, not from a shipped list.
1. Run `setup.py track --suggest`. Code reads the headline line of each old CV, the role titles in `profile.yaml` and the titles of saved ads, and prints each kind of job it finds with a ready command.
2. Ask the user, in one message, about every kind of job it found ("create this track: yes or no"). Create only the ones they confirm, with `setup.py track NAME --keywords a,b,c`. Drop noise terms from the suggested keywords. Each track needs 3 or more, and each must appear in the applicant's own material.
3. A starter in `tracks/` is only a layout. Copy one with `--from STARTER` when it fits (`--first education` for a student CV, `--bullets N` for a longer or shorter CV). Starters carry no keywords.
4. Give each track `--wider-field "the wider field of ..."` (the words after "a broad understanding of" in the letter, from how the applicant's own material names the field), and a headline in `profile.yaml` (`headline: <name>:`, worded for that kind of job).
5. Show `setup.py track` and ask which of the listed presets the user wants deleted. `setup.py track NAME --delete` removes the file, a starter included (in a git checkout `git checkout -- tracks/NAME.yaml` brings it back). It is refused while a headline or an application still uses the track.
6. `setup.py track OLD --rename NEW` renames one of the applicant's tracks in its preset, its headline and its applications. A change to a track only touches the values passed, so hand edits stay.

Never create or delete a track without the user's answer.

## Keywords: what decides a CV
No ranking is stored. For each ad the tool matches the ad's words against the general keywords (and every skill item), the track's keywords (they count double) and the bullet's own `keywords:`, and shows the best bullets and skills. Terms are stems: "forecast" matches "forecasting".
1. `setup.py keywords --suggest` lists the terms that recur in the applicant's own material. It leaves out names, employers, the English filler list, words that make up more than 1.2 percent of the text in any language, and the `stop_words` of `config.yaml`. Word forms of one word are merged into their shared stem. Add the filler of the applicant's language with `setup.py keywords --exclude a,b`.
2. `setup.py keywords --add a,b,c`: 5 or more terms the applicant's field uses in ads (methods, tools, kinds of work). It refuses any term not in their files, notes, answers, saved ads or profile.
3. `setup.py keywords --always "X,Y"` for skills shown on every CV (each must be a skill item), and `--always-skills` per track.
4. A bullet may carry its own `keywords: [...]` for terms its text does not contain.
5. After a few applications, `setup.py keywords --learn` lists the terms in the saved ads that none of the lists matches. Ask the user which to add (`keywords --add`, or `track NAME --keywords` for one kind of job). `apply.py --check` prints the same hint for each ad.

## Revising the defaults (mandatory)
The defaults in `docs/STYLE.md` and `config.yaml` (`rules:`) are a starting point from the Harvard guides. Revise them from the applicant's own material, with the commands, never by editing `config.yaml` by hand:
1. `setup.py rules` lists every rule, its value and where the default comes from.
2. `setup.py voice` already sets `letter_first_person_share` and `letter_max_words` from the old letters. Keep those.
3. For each other rule the material contradicts (CV bullets that are clearly longer or shorter than 8 to 30 words, a field whose letters need other filler words banned, an applicant who needs a second page for a PhD or long career), run `setup.py rules KEY=VALUE --reason "<which file or fact>"`. No reason, no change. A rule the material does not contradict stays at its default.

## Questions

The questions and their order are fixed by `setup.py questions`, which derives them from what is missing, and are asked only in refine mode. The default run lists the same items, once, in `GAPS.md`.

1. Current or latest role, employer, start date. Is it still ongoing?
2. Which kinds of job are you applying for, in which languages?
3. For the main job: the three things you are proudest of, and a number for each if you have one.
4. Anything confidential or not to be named?
5. One sentence on why you do this work, and what you want next.
6. Which of these suit you: hybrid, remote, relocation, travel? Notice period?
7. Three adjectives a colleague would use about you, with a short example for each (traits for letters).
8. Anything you dislike about your old letters or CVs?

## Depth targets (what `setup.py status` reports)

| Part | Target |
|---|---|
| Main job | at least 5 bullets, most with a result or scale |
| Keywords | 5 or more general, 3 or more per track in use |
| Tracks | one per kind of job the user confirmed, each with a headline and a wider field |
| Headlines | one per track in use |
| `CAREER_NOTES.md` | a work item per main piece of work, each with `Missing:`; a line per track on what to lead with |
| `STYLE.md` | at least 6 rules |
| `skeleton.yaml` | letter sentences written by `setup.py letter` from the profile |
| `config.yaml` | `always_skills` set |

`status` prints these as "Depth" lines. They never block a build, but a profile below target gets weaker applications, so name the gaps to the applicant in the final summary and offer to close them.

## Running again

Read what is already in each file first. Add new entries, bullets and rules; do not duplicate; keep existing ids stable (applications refer to them). Ask before changing a fact the applicant has already confirmed. After the run, `status` must still show no open placeholders.
