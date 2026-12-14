# CLAUDE.md — working rules for the swagger-to-client repo

Every session in this repo follows these rules.

## Repo layout

- `skills/swagger-to-client/` — the install target. Holds only `SKILL.md` and `references/`.
- `scripts/check-skill-frontmatter.py` — checks the `SKILL.md` frontmatter.
- Do not put a `SKILL.md` at the repo root, and put nothing else inside `skills/swagger-to-client/`.

## Language

- Everything in the repo is written in English: `SKILL.md`, `references/`, README, this file, script comments and output messages, and every newly created file.
- Exception: the `SKILL.md` description includes the actual phrases Korean users type (e.g. "스웨거 주소", "api-docs") as they are.
- Exception: quotations of user phrases may stay in the original language.
- In README.md, test inputs (for example prompts written in Korean) appear as English translations; the Korean originals are kept in README.ko.md.
- README.ko.md is the Korean README and is the exception to the English rule. README.md and README.ko.md must state the same facts and use the same images; when you change one, change the other in the same commit.

## Status markers

- Use fixed English wording: "not verified", "based on repo test resources, not a live server", "measured", "not measured", "candidate".
- Do not claim anything before measuring it. Mark what has not been checked as "not verified", and keep results from repo test resources separate from live-server results.

## Rules

- Do not use overstated phrases such as "runs only official tools", "reverted with one command", or "0 warnings".
- Do not put the names of other reference repos in the skill body.
- After every change to `SKILL.md`, run `python3 scripts/check-skill-frontmatter.py` (needs Python 3 with PyYAML) and make sure it prints `OK`. A `: ` inside the description breaks YAML parsing, and the skills CLI then skips the skill.
- The user commits and pushes. The agent only creates files and summarizes the changes.
- Never ask for or write keys or tokens.
