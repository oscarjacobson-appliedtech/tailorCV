# Career notes

The fuller story behind the CV: what the applicant did, how, with what result, and what to be careful with. The agent reads this before every application and may use only what is written here and in `profile.yaml`. Every number in a letter must appear in one of the two files.

`/cv-personalize` fills this file following `docs/PERSONALIZE_GUIDE.md`, and it grows whenever the applicant says something new. Keep the headings: the agent finds things by them.

> **How this file relates to the CV build.** The tool picks bullets and skills per job ad from keyword lists (`setup.py keywords`, `setup.py track`), not from a fixed ranking. The section below records the applicant's intent for each kind of job: what to lead with. Use it to write the keyword lists and when overriding a choice with `cv_bullets`.

## What to lead with per kind of job

One line per track in use. Item numbers refer to the work items below.

**Track name:** 1 Item title, 3 Item title, 2 Item title, then the rest.

Rule of thumb: lead with 2 to 4 items, one line each. Keep a CV to one page.

## Work items (current or main job: title, employer, how it came about)

One section per piece of work, numbered. Write what the applicant stated in their own words first, then what is missing.

### N. Short name of the work
- What was done, with which tools, for whom (facts as stated).
- What came of it: a number, a decision, a user, a saving. Quote the number exactly as stated.
- CV wording: the one-line version that goes on the CV.
- Phrasing for other kinds of ad, for example `"labelling pipeline"` for a data ad, `"experiment evaluation"` for a product ad. Only honest matches.
- Caution: client internal, unconfirmed, do not name the client, and so on.
- Missing: the questions that would make this item stronger (what data, what scale, what result, who used it).

### N+1. Next piece of work

## Earlier jobs, projects and education

One section per item, with the dates, the place and the tracks it suits in brackets.

### Employer, role (Mon YYYY to Mon YYYY, place) [default]
- What was done and what came of it.
- Missing: ...

### School, degree (YYYY to YYYY; specialisation) [all]
- Thesis topic and result, courses that matter for the tracks, honours.

### Other items, tagged by how early-career the CV is
- Volunteering, sports, side projects, part-time work: `[optional]` or `[skip unless a very early-career CV]`.

## Skills pool

- Skills the applicant has, by group, as they want them printed (these become `skills:` in `profile.yaml`).
- Skills seen on old CVs that need confirming before reuse.

## Claims from old cover letters (check before reuse)
- Sentences from earlier letters that make a factual claim, so each can be confirmed or dropped.

## Personal traits (for cover letters)

Stated by the applicant, never inferred. One short section each, with an example from real life and the tracks it helps.

**What to lead with per kind of job:** one line per track, trait letters in order.

### A. Trait (for example: delves deep into anything)
- The story or evidence behind it, in the applicant's words.

### Work style (stated by the applicant)
- How they work with others, what they need, what they avoid.

## Motivation and story (for cover letters)
- Why this field, why this employer or kind of employer, what the applicant wants next. In their words, with the facts a "why this company" sentence can draw on.

## Preferences
- Roles, places, work setup (hybrid, remote, short stints abroad), notice period, anything that decides which ads to take on.

## Open questions
- Things the agent must ask about before using them: unconfirmed dates, numbers, results, whether a project may be named.
