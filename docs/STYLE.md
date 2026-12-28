# Style guide: how the documents should sound

Applies to the text the agent writes into an application file. Fixed wording lives in `personal/skeleton.yaml`, hard checks in `src/apply.py`.
These are the general rules. The applicant's own taste goes in `personal/STYLE.md`, and every new piece of feedback goes there too, with a No and a Yes example.
A rule that would help every applicant belongs here instead, and its check belongs in `apply.py` where code can do it.

## Defaults and where they come from
The rules below and in `config.yaml` (`rules:`) start from the Harvard Office of Career Services guides to resumes and cover letters (the undergraduate and the master's guide), paraphrased here. Where Harvard gives no number, the value is a tool default and is marked so. `/cv-personalize` revises every one of them from the applicant's own material with `setup.py rules KEY=VALUE --reason "..."`, which logs each change in `personal/STYLE.md`.

| Rule | Default | Source |
|---|---|---|
| CV length | one page | Harvard (the norm for bachelor's, master's and MBA candidates) |
| CV font | a common font, 10 pt by default (allowed 10 to 12), one size throughout; no text boxes, underlining or shading | tool default |
| CV margins | 1.5 cm left and right, 1.0 cm top and bottom, so a CV stays on one page | tool default |
| CV bullets | start with an action verb, a phrase not a full sentence, no personal pronouns, active not passive, quantify where possible, no abbreviations | Harvard |
| CV bullet length | at most 30 words, no minimum | tool default |
| CV order | headings in order of importance, entries newest first, no gaps left unexplained | Harvard |
| Left out of a CV | photo, age or gender, references | Harvard |
| Tailoring | each CV is aimed at the kind of job (a track) and the reader | Harvard |
| Letter length | one page, at most 400 words, 11 pt, 2.5 cm margins | tool default |
| Letter shape | an opening (why you write, the position), one or two middle paragraphs (skills with an example, why this employer), a closing (interest in talking, thanks) | Harvard |
| Letter tone | concise and factual, specific to the organization, skills tied to the job description, same font and size as the CV, "I" not overused | Harvard |
| "I" at sentence start | at most 34 percent of the sentences | tool default |
| Quoting the ad | four words in a row copied from the ad are rejected | tool default |
| Filler | the banned words in `rules.banned_words` | tool default (Harvard: no flowery language or slang) |

The examples show the style. Do not copy their sentences. Companies and people in them are made up.

## Voice
- Personal, plain and humble, not a flourish. The applicant already works in the field, so no "learner" language.
  - No: "allowing me to learn the field of analytics". Yes: "which I look forward to putting to work in ..."
  - No: "I have worked at large companies". Yes: "I have had the opportunity to work at large companies ..."
- No corporate language, no list of adjectives about themself.
  - No: "I am dynamic, driven and a team player on the pitch and off it".
- Do not string clauses together with "and". Never three in a sentence, and avoid one in nearly every clause of a paragraph. `apply.py` rejects three.
  - No: "such as Acme, Globex and Initech, and have experience in talking to and presenting for ..."
  - Yes: "such as Acme, Globex and Initech. I am used to working with, and presenting for, all levels of management."
- Do not dodge the "and" rule with "as well as". Restructure the sentence.
  - No: "I have implemented tests as well as safety mechanisms." Yes: "I have implemented tests and safety mechanisms."
- Everyday words over formal ones. Phrases from `personal/CAREER_NOTES.md` are raw material, not finished wording.
  - No: "Having a part in Acme's data journey has inspired me". Yes: "Being part of Acme's data journey has inspired me".

## Why this company
- Start from one thing the applicant has experienced or is like, and connect it to the company in one natural thought, in first person.
- Never quote the ad back. `apply.py` rejects four or more words in a row from the ad.
  - No: "I am drawn to your small, high-performing teams which put new technology at the centre of how they work." (the ad quoted back)
  - Yes: "At Acme I have loved working with talented people and the latest tools, and I want even more of that in a company as ambitious as yours."
- A light, self-aware touch is welcome when the applicant really has used the company's product, followed by what interests them about the problem the company solves.
- Do not turn a line from the ad into a compliment about the applicant or a claim about their taste. Say what they actually did, from `personal/CAREER_NOTES.md`, and what in the company's work connects to it.
  - No: "My degree taught me to enjoy hard problems with numbers in them." (it came from "ratios and numbers" in the ad)
  - Yes: "At Acme my time series models help catch failures early, and my thesis used Bayesian optimisation."

## Never signal weakness to the reader
Nothing in a letter may suggest the applicant lacks experience or was held back: no "I was told to come back with more experience", no "I am still learning", no excuses. A previous visit or contact can be mentioned, but only positively.
  - No: "After meeting Sam Lee, I was told to reach out once I had more experience."
  - Yes: "A visit to your Berlin office made me admire how much responsibility Globex trusts people with."
Contacts the applicant mentions are background for the notes, not for the letter: do not name them or quote what they said unless asked.

## Role focus when the ad is generic
If the applicant says which role they are applying as and the ad is broader (an ad for a general "Consultant" that lists several specialities), tailor to the applicant's role, not the ad title: the matching track, the matching skills first in the skills sentence and experience, and the "why" about that role. Keep the ad's title in the heading.

## Closing field ("putting to work in ...")
- Keep it general: the company or the team, not a narrow area guessed from the ad.
  - No: "putting to work in revenue and payments analytics". Yes: "putting to work in your department at Globex".

## Skills sentence
- Name the strongest areas for this ad. The skeleton adds the broader understanding, so the applicant does not sound narrow.

## Experience
- One paragraph per experience, the most relevant first. The `lead` rules in `personal/config.yaml` can fix which experience leads.
- The job ad decides the focus, in the letter and in the choice and order of CV bullets. Experience that matches the role gets more room and comes first. The rest stays, shorter, to show overall proficiency.
  - The job title sets the lead, even when the ad's task list opens with something else.
- What the applicant did and the tools they used matter more than the subject area. Name the area only when it is very relevant to the ad, or the rest of the paragraph needs it to make sense. Name a tool only where the sources tie it to that work.
- What was done and what came of it. No process steps, no filler.
  - No: "After studying which models could apply, I developed ..." Yes: "I developed ..."
- Full sentences with some context, not CV bullets joined by commas.

## Readers abroad
- Explain what is only known in the applicant's country: "Acme is the national rail operator".

## CV
- About five or six bullets for the main job, chosen by the agent for each ad, from the ad, the career notes and the written bullets (the ranks in `profile.yaml` are only the default). Merge overlaps, not unrelated things. Present tense for ongoing duties, past for finished work.
- Only the skills that matter for the ad. The agent picks them for each ad from the skills in `profile.yaml` (always-show skills included), so a new skill is added to `profile.yaml`, not placed by hand. Every skills line shows at least `min_per_rubric` items, because a line with one entry looks empty: `apply.py` tops it up from `profile.yaml` in its order.
  - No: "Tools: Power BI". Yes: "Tools: Power BI, Excel, Tableau".
- No semicolons in CV text (`build.py` warns). Colons are fine.
- Keep the link words "LinkedIn" and "GitHub" even if a checker asks for full URLs.

## Length
- One page each. The limits in `apply.py` and `personal/skeleton.yaml` are ceilings, not targets.
