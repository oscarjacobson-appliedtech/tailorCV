# TODO

- The letter sentences about the applicant are written in code only for English. For a custom language the agent writes them, and `setup.py check` only rejects an untouched English copy. Deriving them from the applicant's old letters in that language would remove the last agent-written part.
- The notes and bullets have depth targets (`setup.py status`), not hard limits. `finish` could fail below them unless the applicant states the material is thin.
- Per-track letter paragraphs (today only the "wider field" clause differs by track).
