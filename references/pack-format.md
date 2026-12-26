# pack.json

`examples/sample-pack/pack.json` in the public repository is a complete small pack. All text is plain text; the page doesn't render HTML or Markdown from it.

| Field | Contents |
|---|---|
| `title`, `subtitle`, `brand` | Page heading, one-line summary and brand name |
| `learner` | `who`, `minutes_available` |
| `objectives` | List of `id`, `text` |
| `setup` | Steps to create the notebook |
| `path_title`, `path_lead`, `library_lead` | Section text |
| `default_audience`, `audiences` | Each audience has `name`, `all`, and optional wording by kind such as `quiz` |
| `guards` | Named limits, added to a prompt by listing the name in its `guards` |
| `rule` | Source instructions added to every prompt except the pretest |
| `formats` | Output instructions for each kind: `pretest`, `infographic`, `deck`, `audio`, `video`, `quiz`, and `comic` or `site` if used. Immersive audio uses `audio` |
| `briefings` | Short reading before the steps: `title`, `points` (each with `text` and `claims`) and `sitting`. One whose `sitting` matches a step's appears at the start of that part |
| `versions` | Optional `light` and `full`. See below |
| `agent` | Optional instruction the learner can give an agent: `prompt`, and `limits`, a list of what hasn't been tested or may not work. See below |
| `time_basis` | What supports each time shown: `learner` for `minutes`, `setup` for `setup_minutes` |
| `setup_minutes` | Optional time to build and load the notebook. Needs `time_basis.setup` |
| `source_check` | Prompt that asks the notebook to list and date its sources |
| `core` | Ordered prompts |
| `default_exceptions` | Optional reasons for leaving a learning default, by name: `steps`, `time`, `formats`, `recall`, `later_review`. For example `{"formats": "The learner asked for audio only"}`. The checker still shows the departure |
| `library` | Groups with `need` and `items`; use `[]` for none, the usual start |
| `library_open` | `true` opens the library, for a comprehensive pack |
| `conflicts` | `title`, `status`, `text`, `claims` |
| `review` | `steps`, `prompt`, and optional `outputs` |
| `sources`, `claims` | See below |
| `audit_note` | What was checked, when, and what wasn't |
| `changes` | Optional rows of older and current |
| `theme` | `css` colors and fonts; optional `logo`, `hero`, `hero_alt`, `fonts_css` file paths |
| `footer` | Lines of text |
| `regression_rules` | Optional extra rules for this pack |
| `rule_sets` | Optional names of rule sets this pack expects. The checker warns when one isn't loaded |

**Prompt:** `id`, `kind`, `format`, `title`, `core`, `claims`, `guards`, optional `look` and `minutes`. `minutes` is the learner's own time, shown as approximate; leave it out when nothing supports it. A core prompt also needs `sitting`, `objectives`, `why` and `after`, with an optional `answer`; use `recall: false` when `after` isn't a memory task, and `delay_days` for a later review. A library prompt needs `use_when`.

**Studio help:** the page shows where to paste each prompt, from `scripts/compose.js`. Add `settings` with the choices for this prompt, or for a site the values to test and the right results, and `fallback` to replace the built-in one. Kinds: `pretest`, `chat`, `audio`, `site`, `comic`, `infographic`, `deck`, `video` and `quiz`, which also covers flashcards.

**Light and full versions:** put what differs under `versions.light` and `versions.full`: `title`, `subtitle`, `learner`, `objectives`, `setup`, `path_title`, `path_lead`, `core`, `library`, `library_lead`, `briefings`, `default_audience`, `agent`, times, `default_exceptions` and `source_ids`, the sources that version uses. Everything else stays at the top level and is shared: sources, claims, guards, formats, audiences, open questions and review. A version can't change a shared part. Leave `source_ids` out to use every source.

- Each version needs a `core` with `audio`, `site`, `comic`, `infographic` and `deck`, at least one briefing, and a `why` line on every source. To leave a format out at the learner's request, give the reason in `default_exceptions.required_formats`.
- The light version needs an `eli5` audience.
- Open questions appear in both versions, even when one side's source is only in the full one.
- The extra defaults are `visuals`, `eli5` and `source_count`, and like the others they never fail a pack.

**Source:** `id`, `short`, `title`, `file`, `url`, `version`, `date`, `status`, `tier`, `checked`, and `page_offset` when the PDF page number differs from the printed one. To show it under "Recommended sources", add `why` (one line), `publisher` and `access`: `open`, `sign-in` or `file` (the learner supplies it).

**Agent instruction:** when `agent` is present, the page shows one instruction to copy. `scripts/compose.js` builds it from `agent.prompt`, the source list, fixed working rules, the source check, the core prompts for the chosen audience, the open questions and the output review. Don't repeat those in `agent.prompt`. The prompts stay on each step, folded, for doing it by hand.

**Claim:** `id`, `claim`, `source`, `quote`, and `page` or `section`. Put ` ... ` between parts of a quote that aren't adjacent. Use `pdf_page` when one page breaks the offset.

**Review output:** `name`, `kind`, `reviewed_by`, `reviewed_on`, `decision`, `notes`, `checked` and `gaps`. Every entry needs its own `name`.

| `kind` | List in `checked` what was covered in full |
|---|---|
| `video` | `narration`, `screen`, `match` (narration compared with screen) |
| `audio` | `narration` |
| `deck` | `screen`, `notes` |
| `infographic` | `screen` |
| `comic` | `screen` (every panel, caption and line of dialogue) |
| `site` | `screen` (every view), `controls` (each control tried and its result checked) |
| `quiz`, `flashcards`, `report`, `mind map`, `table` | `content` |

Put anything missed in `gaps`, as text, and leave it out when there's nothing. `decision` is `Approved`, `Needs correction` or `Rejected`; only `Approved` counts as approved. For a replaced output, use `Rejected` and name the replacement in `notes`. Dates are YYYY-MM-DD. The checker flags anything missing, unknown or in the wrong form, and never treats it as reviewed.

List every output when it's made, even before review. The checker can't find one nobody listed, on disk or in the cloud, and says so on every run. Before delivery, compare the log with the notebook's own list of outputs. This log stays in pack.json and is left out of the page.

Tie each review to the exact thing reviewed:

- **A file you have:** `file` (path from pack.json) and `sha256`. When you review, run `python scripts/check_pack.py --file-id FILE` and log the result. The checker flags a missing, empty or changed file.
- **A cloud-only item:** `cloud`, with `id`, a `version` that stays fixed (a version number, revision or creation time, not "latest"), and `identity`. Use `"manually verified"` with `verified_by` and `verified_on` only when someone opened the item and compared its id and version. Otherwise use `"unverified"`, which the checker flags.

The checker compares bytes and reads the log. It never opens a cloud item, plays anything or confirms that a review took place.

**Files made beside pack.json:** `to-review.md` is the current reading list, or `to-review-light.md` and `to-review-full.md`. `reviewed.json` records who reviewed each item and when. Keep both out of what learners get.

For `make_pack.py --facts`, only `title`, `sources` and `claims` are needed.
