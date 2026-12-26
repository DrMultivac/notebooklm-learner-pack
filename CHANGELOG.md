# Changelog

## 2.3.0 (2026-12-26)

### Changed
- Audio Overview, Site, Comic, Infographic and Slide Deck are now part of every light or full core. In 2.1.0, comics and sites were optional
- Packs lean toward visuals, with a different idea for each
- ELI5 uses the original version 1 wording again, with its own wording for audio, slides, video and quizzes. Comics and sites have new ELI5 wording
- The agent instruction handles connectors that can't read sources back

### Added
- A light version in ELI5 and a full lesson in parts, built from one set of checked facts and linked to each other
- Briefings, with each line tied to a passage
- Where to paste each prompt, which settings to choose and a fallback, on the page and in `references/studio-guide.md`
- Two setup paths on the page: on your own, and plus MCP
- A status box: what a script checked, who has reviewed the pack, and how many questions are open
- `--version`, a check that prompts on proposed or draft sources say so, and `examples/light-and-full/`

## 2.2.0 (not released on its own)

### Changed
- The agent finds and opens sources, loads the notebook and runs the core prompts by default, where its tools allow. Manual prompts stay as a fallback or for changes
- Learner time and setup time are separate. Minutes are now optional, and the checker flags any without a stated basis
- The agent that made an output shouldn't be its only reviewer

### Added
- Recommended sources on the page, with publisher, version, date, status, access and why each is there
- One agent instruction per pack, built from the same sources, limits and prompts the page shows
- `references/agent-workflow.md`: which tool to try, what to ask first, and known limits. It says plainly that Google's notebook connector lists no tool for Studio outputs
- A sources table in the reading list, before the facts

## 2.1.0 (2026-12-26)

### Changed
- Guidance favors a small, sequenced set in which each output has its own job, over near-duplicate versions
- Output review confirms the primary sources are still current and labels differences they don't settle
- Misleading or replaced outputs stay out of the showcase. A narrow replacement keeps the useful idea and gets its own full review

### Added
- Comics, interactive sites and immersive audio as optional formats, with when to use or skip each
- `comic` and `site` as kinds in the output log

## 2.0.0 (2026-12-26)

### Changed
- The default is now a sequenced core of 3 to 7 steps, about an hour or less. The fixed set of 29 prompts is gone. The range is a default, not a new quota.
- The pack starts from a named learner and objectives, and the default audience follows the learner. It was always Operator.
- Extra prompts sit in a closed, optional library grouped by task. Ask for a comprehensive pack to get a large one, open by default.
- Infographic, deck, audio, video and quiz prompts target the notebook's own Studio outputs.
- The clinical audience no longer asks for "incorrect clinical decisions" as wrong answers. It separates clinical decisions, reporting and claims calculations.
- Techy Surgeon colors and type are updated, and pages work offline.

### Added
- Estimated minutes, a pretest, recall after main steps, a mixed quiz and a later review
- Source inventory with versions, dates and rank
- Claim-to-passage map with exact quotes
- Open conflicts with a status
- Guards for claims that are easy to misread
- Review and a decision log before generated outputs are shared. Audio and video need the full narration and on-screen content checked against the sources and each other, the log shows what wasn't checked, and each review is tied to a file hash or a cloud id and version. Each logged output is judged on its own, and a missing, unknown or malformed field is flagged, never counted as reviewed
- `build_pack.py`, `check_pack.py`, a page template, a sample pack and tests
- Regression rules for known errors, with an invented example set, and `--rules` for optional sets kept outside the skill
- `default_exceptions` for leaving a learning default with a stated reason. Core size, time, formats, recall and later review give warnings. Source, accuracy and objective checks still give errors
- `make_pack.py`: one command that checks the whole pack, builds the page and lists only what still needs a person's reading. `--facts` checks sources and claims before any prompt is written
- Work in passes by default: facts, then the core, then optional prompts when asked

### Removed
- `references/prompt-architecture.md`, replaced by `prompt-patterns.md`, a menu with no quota
- `references/html-template.md`, replaced by a working template and `pack-format.md`
- Permission to write a pack from general knowledge with no sources
- Links and save locations that only worked in one old session

### Upgrading
Version 2 is more than SKILL.md. Replace the whole folder. With only SKILL.md replaced, the old audience file stays, and its Operations and Finance wording mentions target prices and post-acute networks that your topic may not have.

Packs made with version 1 still open. To rebuild one, choose a core, check its sources and move the remaining prompts to the library.

## 1.0.0

First release: 29 prompts in five formats, with six audiences.
