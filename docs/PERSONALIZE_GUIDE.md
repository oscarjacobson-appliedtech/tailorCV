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
- **Ranks.** Each bullet carries `rank: {track: n}`, best first. See "Ranks: what decides a CV" below.
- **Headlines.** One per track in use, each worded for that kind of job, built only from facts in the profile.
- **Summary.** Two or three sentences, ending on the strongest fact. Every claim in it needs a visible bullet.
- **Skills.** Groups the way ads group them (for example Languages, Methods, Tools: the applicant's own field decides). Items exactly as they should print. Order inside a group: strongest first.
- **Custom languages.** English is built in. For every other language in `config.yaml`, write natural text in that language for every field next to the English one, not a word-for-word copy, and keep job titles and tool names as people use them in that country. A custom language also needs: the 7 CV section titles (`section_titles`), the words for I, my and and (`language_rules`), and a letter wording section rewritten from the applicant's old letters in that language. `setup.py check` fails while any of these is still the English copy.

## `CAREER_NOTES.md`: the standard

Keep the headings of the blank `CAREER_NOTES.md` exactly. The work items are the heart of the file:

```
### 3. Model comparison framework
- Built a framework for comparing model performance across the team's forecasting models (stated by the applicant).
- CV wording: "framework for comparing model performance".
- Phrasing: use the field's own term for a kind of work, and a term that implies a method (an experiment, a certification, a tool) only if the applicant confirmed it.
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
A track is one kind of job the applicant applies for. It has a layout (section order, bullets per job), optional always-show skills and a "wider field" for the letter. Tracks come from the applicant's files, not from a shipped list.
1. Run `setup.py track --suggest`. Code reads the headline line of each old CV, the role titles in `profile.yaml` and the titles of saved ads, and prints each kind of job it finds with a ready command.
2. Ask the user, in one message, about every kind of job it found ("create this track: yes or no"). Create only the ones they confirm, with `setup.py track NAME`.
3. A starter in `tracks/` is only a layout. Copy one with `--from STARTER` when it fits (`--first education` for a student CV, `--bullets N` for a longer or shorter CV).
4. Give each track `--wider-field "the wider field of ..."` (the words after "a broad understanding of" in the letter, from how the applicant's own material names the field), and a headline in `profile.yaml` (`headline: <name>:`, worded for that kind of job).
5. Show `setup.py track` and ask which of the listed presets the user wants deleted. `setup.py track NAME --delete` removes the file, a starter included (in a git checkout `git checkout -- tracks/NAME.yaml` brings it back). It is refused while a headline or an application still uses the track.
6. `setup.py track OLD --rename NEW` renames one of the applicant's tracks in its preset, its headline and its applications. A change to a track only touches the values passed, so hand edits stay.

Never create or delete a track without the user's answer.

## Ranks: what decides a CV
A bullet in `profile.yaml` carries a rank per track: `rank: {ds: 1, cons: 3}`. A track shows the bullets ranked for it, in rank order, at most `max_bullets_per_entry` per job (and at most `max_prio`, default 3, for the older `tracks: [...]` with `prio: N` form). A bullet ranked only for other tracks is left out. A skills line carries its own `rank`, and a line without one for the track is not shown. For every ad the agent decides the order: it reads the ad against `personal/CAREER_NOTES.md` and the written bullets and writes `cv_bullets` for every job in `profile.yaml` that has bullets (experience, education and projects), the ids to show in the order that fits this ad. The ranks in `profile.yaml` are only the applicant's general preference for a track: they apply to a job the agent left out of `cv_bullets`, and break ties. It writes the skills line (`cv_skills`) the same way.
1. Give every bullet a rank for each track it belongs in, best first, from the applicant's own priorities in the old CVs and in `CAREER_NOTES.md` (the section "What to lead with per kind of job"). Do not invent priorities.
2. Give each skills line a rank per track the same way.
3. Keep `max_bullets_per_entry` of the track (3 to 8) for how many a job may show.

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

## What a finished setup looks like

This is the anatomy of a setup that has been used for a while. Use it to see what is still missing, not as a length to reach. Never pad a file to match it: a short, true file is better than a long one.

**`profile.yaml`**
- The main job holds more bullets than a CV will ever show (the CV picks the best 4 to 6 per ad). Earlier jobs, education and projects hold only what is worth showing.
- Every bullet says what was done, with the tool or method named, and a number or scale where the applicant has one. Things not yet confirmed are kept as `hold: true` and never shown.
- Every bullet of the main job has a rank for each track: 1 is the best, and no two bullets share a rank in the same track. Older entries are tagged with the tracks they suit.
- Skills are a few lines grouped the way ads in the field group them. Each line carries a rank per track, so a track can show the lines that matter to it first.
- There is a headline and a short summary for every track in every language.

**Tracks (`personal/tracks/`)**
- One for each kind of job the applicant really applies for, and no more. Each has a headline in `profile.yaml` and a limit on bullets per job.

**`CAREER_NOTES.md`**
- It opens with a ranking per kind of job: which pieces of work to lead with, best first.
- Then one numbered work item for each real piece of work in the main job. Each item says what was done, with detail the CV has no room for, and ends in `Missing:`, what is still not known (the data, the result, how it was used).
- Then the research or side work, the earlier jobs, projects and education, and the pool of skills the applicant has.
- Then the applicant's traits for letters, each with an example, and the motivation behind the career: why this field, what they want next. These are the raw material for `why_company`.
- Anything private or client-internal is marked, so the agent keeps it out of documents.

**`STYLE.md`**
- Sections for voice, the company paragraph, what to never signal, the skills sentence, the experience paragraphs and the CV.
- Each rule has a No and a Yes example taken from the applicant's own feedback. The measured voice block (from old letters) sits at the end.

**`config.yaml`**
- The languages, the `always_skills` that suit almost every ad, the main job under `lead`, and the writing rules revised from the applicant's own documents.

If a part is missing from this picture (a track with no ranked bullet, a work item with no `Missing:` line, a skills line with no ranks), ask the applicant about that part first.

## The choices a setup holds, and where the information comes from

These are the kinds of choice a well-used setup contains. They show the agent what to look for in the applicant's material and what to ask when it is missing. The values are always the applicant's own, never invented.

**Where the information is found, strongest first**
1. What the applicant says in chat. It wins over every document. Record it dated and marked as stated by the applicant, for example "Applicant, Dec 2026".
2. An up-to-date LinkedIn export, when the applicant gives one (`setup.py linkedin`). It is their current description of themself, so it wins over the CVs and letters below where it is newer. Check its date against the latest CV.
3. The latest CV. It wins over older CVs and over old letters where they differ.
4. Older CVs: skills seen across them, courses, dates and titles. Where two disagree, the dates and titles go on a "check" list and are never guessed.
5. Old cover letters: the applicant's voice, the stories and claims they used, and the wording they would not use again. Claims from letters are written down as "check before reuse".
6. Transcripts and degree certificates: courses, degree wording and academic signals. Grades and personal identity numbers are never copied anywhere.
7. Saved job ads and past applications: the kinds of job applied for, and how past drafts were framed.

**Choices recorded in `CAREER_NOTES.md`**
- **What leads for each kind of job.** Work that shows the core method leads for a specialist track. Work on reliability, tooling and platforms leads for an engineering track. Work with a visible effect on stakeholders leads for a client-facing track. The same ordering is made for the personal traits used in letters.
- **Precision corrections.** The applicant corrects wording that claims too much: the exact employer when a project was a collaboration, a verb that says more than they did, a domain term that is only worth naming when the ad needs it. Each correction is recorded with its date, and it overrides the document it came from.
- **What stays out.** Grades, identity numbers, anything private or client-internal (internal funding, internal negotiations), personal reasons for a move, template phrases and apologies for lacking experience.
- **What is not yet confirmed.** Every claim the material does not back is listed as "check before using" and stays out of documents until the applicant confirms it.
- **The story behind the career.** Why this field, what the applicant liked about the time in the main job, what they want next. It is the raw material for the "why this company" paragraph.
- **Job search preferences.** The kinds of employer and role the applicant wants, and the ones to skip.

**Choices recorded in `profile.yaml`**
- Which jobs, projects and courses are shown at all. Early or unrelated jobs are kept only for the kinds of job where they help.
- How each bullet is worded: the verb, the tool named, the number or scale if there is one. Wording is the applicant's, taken from their CV and then corrected by what they said.
- The ranks per track, and the skills lines with their order. Skills the applicant added in chat go into the pool and are shown only for the ads that need them.

**Choices recorded in `STYLE.md`**
- Voice: plain and humble, never a learner when the applicant already works in the field, no list of adjectives about themself, no corporate language.
- The company paragraph: personal and from something they did, never the ad's words and never a compliment taken from the ad.
- What never to signal: lack of experience, being held back, a contact's advice.
- Small habits: how links are shown, how often "and" is stacked, how the closing field is worded.
- Each rule comes from a piece of feedback and carries a No and a Yes example.

**Choices recorded in `config.yaml`**
- Languages, paper size, font sizes, photo on or off.
- The skills shown on every CV, and which skills count as AI items.
- The employers to name in letters, and the main job with how many bullets it gets.
- How the applicant likes to work: a fixed letter skeleton with small changes only, a polish at the end, no questions during a run, and every file a draft until they sign it off.

## Depth targets (what `setup.py status` reports)

| Part | Target |
|---|---|
| Main job | at least 5 bullets, most with a result or scale |
| Ranks | a rank per track on every bullet and skills line |
| Tracks | one per kind of job the user confirmed, each with a headline and a wider field |
| Headlines | one per track in use |
| `CAREER_NOTES.md` | a work item per main piece of work, each with `Missing:`; a line per track on what to lead with |
| `STYLE.md` | at least 6 rules |
| `skeleton.yaml` | letter sentences written by `setup.py letter` from the profile |
| `config.yaml` | `always_skills` set |

`status` prints these as "Depth" lines. They never block a build, but a profile below target gets weaker applications, so name the gaps to the applicant in the final summary and offer to close them.

## Running again

Read what is already in each file first. Add new entries, bullets and rules; do not duplicate; keep existing ids stable (applications refer to them). Ask before changing a fact the applicant has already confirmed. After the run, `status` must still show no open placeholders.
