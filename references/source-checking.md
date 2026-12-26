# Source checking

## Record each source

Title, publisher, version, publication date, effective date, link, date checked, file name, status, rank and why it's recommended. Status is current, older or proposed. Keep older text only when some of it still applies, and say which part.

Watch for consolidated text that lags behind an amendment. A page can be "current as of" yesterday and still omit a change that takes effect next week.

## Rank sources

| Rank | Rules and policy | Research |
|---|---|---|
| 1 | Regulation or statute, as amended | The study, its protocol and data |
| 2 | The final rule's explanation | Systematic reviews |
| 3 | Measure or technical specification | Guidelines and consensus statements |
| 4 | Agency guides, FAQs and fact sheets | Editorials |
| 5 | Commentary and news | News |

Quote a rule's adopting sentence for what was adopted. Use its responses for why.

## Map claims

One row per fact: claim, exact quote, source, page or section. Quote enough to include the condition. If the claim is broader than the quote, narrow the claim.

## Errors to look for

Read the prompt, then the passage, and ask:

1. **Direction.** Does the source tell someone to do this, or does it only measure or pay for it?
2. **Presence or absence.** Does the measure count something, or count missing evidence of it?
3. **Unit.** People, visits, items, events, places or staff? Can one person count twice?
4. **Conditions.** Who qualifies for the bonus, exception, exclusion or full credit?
5. **Level.** Is it about one case, or a pattern across many?
6. **Dates.** The period measured, the reporting deadline, the effective date and any look-back period can all differ. Is any date inferred?
7. **Version.** Is a linked specification the one for this year?
8. **Adopted or explained.** Is the wording in the adopted rule, or only in a comment or guide?
9. **Headings.** Would a title such as "Borrowing requirements" change what the list below means?

## Report conflicts

State both quotes, their ranks and a status. A higher-ranked source can settle a wording difference. It can't settle a question it doesn't address. Say who could answer it.

## Regression rules

When a pack or generated output gets something wrong, add a rule to `references/regression/<topic>.json` with the reason, the passage, a bad example and a good one. `check_pack.py --self-test` runs every example. Set `prompt_only` on a rule that applies to prompts and not to finished visuals. `library-loans.json` shows the format with an invented library policy. It applies only to the sample pack.

Keep private or topic-specific rules outside this folder and load them with `--rules FILE_OR_FOLDER`. List the set's file name, without `.json`, under `rule_sets` in pack.json so the checker says when it's missing. The add-on is optional: without it, the source, structure and quote checks still run.

Rules match words. They miss paraphrases, arrows and layout, so they add to a reading and don't replace it.
