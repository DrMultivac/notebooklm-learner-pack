---
name: notebooklm-learner-pack
description: Build a short, source-checked learning path for NotebookLM (Gemini Notebook) on any topic. Use for a learner pack, prompt pack or learner site, or to learn from a new rule, paper or meeting.
metadata:
  version: "2.2.0"
---

# NotebookLM Learner Pack

Take a named learner through a topic in a few short steps. You find the sources, set up the notebook and run the prompts where your tools allow. You also give the learner one HTML page with the sources, the steps and every prompt, so they can run or adapt any of it by hand. Every prompt rests on passages you checked in the sources.

**Default: 3 to 7 core steps that fit the learner's time.** This is a starting point, not a quota. Use fewer or more when the learner needs it or the person asks, and say why. If an older reference file in this folder mentions 24 or 29 fixed slots, ignore that count. If a reference file named below is missing, this page is enough to work from.

NotebookLM is now called Gemini Notebook. Use the name the person uses, and mention the other once.

## Run it for the learner

Do the setup yourself by default. Use the connector, browser or computer tools you have to find, open and add sources, then generate the core outputs. The learner's effort should go to learning, not to copying prompts. Read `references/agent-workflow.md` before you start. It covers which tool to try, what to ask first and the known limits.

- **Check your tools first.** Say which parts you'll run and which the person will. A tool that lists or adds sources isn't a tool that generates audio, video or slides.
- **Report only what happened.** Name a notebook, source or output as done after you've seen it. If you couldn't run a step, say so and give the prompt.
- **Keep prompts as the fallback.** They're for a missing tool, or for a learner who wants to change something. If the person asks for prompts only, do that.
- **Leave the thinking to the learner.** Don't answer pretests, quizzes or recall questions for them.

## Work in small passes

A wrong fact is quick to fix in one line and slow to fix once it's in thirty prompts. By default:

1. **Facts first.** Do sections 1 and 2, then run `make_pack.py --facts`. Show the person the recommended sources with publisher, version, date and status. For rules, payment, clinical or safety topics, show the facts list too, before you write prompts. If they aren't available or want it all at once, carry on and say the facts haven't been reviewed.
2. **Core only.** Write and check the core with no library, then load the notebook and generate from it. Offer more depth in one line, and name two or three prompts that would suit this learner.
3. **More when asked.** Add optional prompts in the group the person needs. If they asked for a comprehensive pack at the start, build it, but still check the facts first.

Skip a pass when the request calls for it. Never skip the source checks.

## 1. Set the learner and goal

Work out these from the request, and ask one question only if a wrong guess would change the pack:

- Who is learning, and what they already know
- What they need to do afterward, written as 2 to 5 objectives with verbs such as explain, calculate, decide or name
- How much time they have (assume 60 minutes over a few sittings)
- Brand voice, if any (see `references/brand-voices.md`)

Set the default audience from the learner. Don't default to operators.

## 2. Check the sources before writing prompts

Find and open the sources yourself where you can, starting with primary documents. Tell the person which ones you couldn't reach. Don't write rules, numbers or dates from memory.

1. **Inventory.** For each source record the title, publisher, version, date, effective date, link, the day you checked it, and whether it's current, older or proposed. Add one line on why it's recommended. Take these from the document itself, not a search result.
2. **Rank.** For rules: regulation text as amended, then the rule's explanation, then specifications, then guidance, then commentary. For research: the study itself, then reviews, then news. A lower source can explain a higher one but can't override it.
3. **Map claims.** For every fact a prompt will rely on, save the claim, the exact quote, and the page or section. If you can't find a passage, remove the claim.
4. **List conflicts.** Quote both sides and give a status: unresolved, waiting on the publisher, follow the higher source, wording differs, or settled by a named passage. Never settle one by guessing. Don't fill a missing date or definition.

Then reread each prompt against its passages for the errors in `references/source-checking.md`. The most common:

- A payment, quality or claims measure written as a clinical step, requirement or approval
- A measure of missing evidence described as a measure of the thing itself
- A bonus, exception or full-credit rule without its conditions
- A percentage moved to a different group (branches to members, members to visits)
- An explanation's word quoted as the adopted rule

When a topic invites one of these errors, write a **guard**: a sentence or two inside the prompt that states the limit.

## 3. Build the core path

Order the steps so each prepares the next. A good default for an hour:

| Step | Format | Purpose |
|---|---|---|
| Guess first | Chat | Five questions before studying |
| Overview | Audio | The whole topic once |
| Hardest calculation or process | Infographic | One worked example |
| Most misread idea | Video or infographic | What it means and what it doesn't |
| Mixed quiz | Quiz | Recall across all objectives |
| Later review | Flashcards | Two or three days later, then about two weeks later |

Change it to fit the learner. In every core, each step serves a named objective and every objective is covered.

Start with these defaults too:

- 3 to 7 steps that fit the learner's time
- At least two formats that do different jobs, not the same content restyled
- Learner time kept apart from setup time, and either one left out when nothing supports it
- Something to recall or do without looking after each main step
- One review on a later day

Leave a default when the learner's needs or a direct request call for it, such as 2 steps, 10 steps or audio only. Record the reason in `default_exceptions` in `pack.json`, and tell the person in one line what they give up, such as a core that runs past their time. Don't drop a default just to save work, and don't talk the person out of a clear request.

**Make a small set, not a gallery.** Give each output one job the others don't do, and place it in the order the learner needs it. If two outputs would teach the same thing, keep the clearer one. Restyled versions of one image or several cuts of one overview don't add learning.

Comics, interactive sites and immersive audio are options, never required. Suggest one only when you can finish the sentence "this helps the learner because". See `references/prompt-patterns.md` for when each fits.

See `references/learning-design.md` for the reasons.

## 4. Offer depth without pushing it

Start with an empty library (`[]`). When the person wants more, put extra prompts in an optional library, closed by default and grouped by what the person is trying to do ("Brief leadership", "Check a rule"). Each one says when to use it and how long it takes. Include only prompts that earn their place. `references/prompt-patterns.md` is a menu to draw from.

If the person asks for the full or comprehensive set, build a large library and open it by default. Keep the short core at the top.

## 5. Write the prompts

- Two to six plain sentences that name the topic's real terms, groups and numbers
- If a prompt would work for another topic after swapping the name, make it more specific
- Label invented examples as invented
- No dramatic openings or hype
- Tell the notebook to use only its sources, cite page or section, quote both sides of a conflict and say "not stated in the sources" when an answer is missing
- Use the audience wording in `references/audience-lenses.md`. An audience changes vocabulary and emphasis, never the facts
- Match the prompt to the output: images need few words, audio needs no layout notes

## 6. Build and check

Fill in `pack.json` (see `references/pack-format.md`), then run one command:

```bash
python scripts/make_pack.py pack.json --sources SOURCE_FOLDER --out learner-pack.html
```

It checks the whole pack every time, builds the page, and writes `to-review.md`: the facts, prompts and page changes nobody has reviewed in their current form.

- Fix every ERROR; those cover sources, accuracy, objectives and missing parts. Nothing is built until they're gone.
- For each DEFAULT, change the core or record the reason. An OVERRIDE is a default you left on purpose, so mention it when you deliver.
- Trace every CHECK by hand.
- Read everything in `to-review.md` yourself. When it lists the page, open it, copy a prompt in each audience, and look at it on a phone width.

When a person says they reviewed something, record it with `--reviewed-by "Name"`, adding `--only id,id` for a partial review. Never record your own reading as theirs. Reviewed items come back if their words, limits, quotes or source file change.

**Corrections.** Fix the claim or guard once, then search the pack for other wordings of the same mistake. Add a regression rule if the error could come back. Run the command again and read only the new list. Reply with what changed. Don't keep counts or file lists by hand; copy them from the command's output.

If the scripts aren't in this folder, write one self-contained HTML file with the same parts: objectives, setup, source check prompt, core steps, open questions, optional library, review step, source list and claim map. Do each check by hand and say so.

A passing check shows that the quotes exist and known errors are absent. It doesn't prove that a claim follows from its quote. Read both.

## 7. Review generated outputs before sharing

A correct prompt can still produce a wrong picture, slide, audio or video. In a video, the narration can be wrong while the visual is right, or the other way round. Before anything the notebook makes is shared:

1. **Cover all of it.** Read every slide with its notes. For audio, check the narration from start to finish. For video, check the full narration and everything on screen, scene by scene. A transcript with timestamps helps, but listen to any name, number or key term it may have misheard.
2. **Match it to the sources.** Confirm the primary sources are still current, then list every spoken or shown number, date, name, heading, label, arrow and claim, with its timestamp or slide. Match each to an exact passage, including the conditions and exceptions that go with it. Label any difference the sources don't settle as unresolved.
3. **Compare sound and picture.** Flag any scene where the narration and the screen disagree, or where one drops a condition the other states.
4. **Check what it implies**, such as a gate, an order, a requirement, or an open question told as settled.
5. **Log what was covered.** List every output when it's made, by you or by the learner, because the checker can't find one nobody listed. Record the reviewer, date, decision and what was checked in full. List the gaps. Log the file's `--file-id`, or a cloud item's id and fixed version, so a later change shows (see `references/pack-format.md`).

Checking the prompt, a summary, a few still frames or a short clip is not a full review. If you can't play or transcribe the whole output, say which parts you didn't check and call the review partial. Never fill a gap by assuming.

Generating an output isn't reviewing it, and the agent that made one shouldn't be its only reviewer. A fresh reader catches more: use a new chat with only the output and the sources, or a person who didn't make it. This is a check, not an extra approval step. Report what you found, and ask the person only when a finding needs their decision or they want to sign off. Keep an output that is unreviewed, partly reviewed or marked "Needs correction" out of the core, and label it that way wherever it appears.

**Keep the showcase clean.** Only outputs that passed this full review belong in the set you show learners. When one misleads, make a narrow replacement: keep the idea that worked, change only the wrong words or parts, and review the whole new output. Take the old one out of the showcase and log it as "Rejected" with the name of its replacement. A replacement isn't approved because the original was close.

For an output with an error, record what's wrong and add a regression rule. Don't claim which model or step caused it unless you have evidence.

You can check transcribed text against saved rules with `python scripts/check_pack.py --review-text words.txt --topic NAME`, where NAME is a rule set. It checks only the words you give it, so transcribe the full narration and the on-screen text. It can't see the picture or tell whether the two agree.

Rule sets for a topic can live outside this folder as an optional add-on: pass `--rules FILE_OR_FOLDER`. Without one, every other check still runs. If a pack names a rule set that isn't loaded, tell the person those known errors weren't checked, and read for them by hand.

## 8. Deliver

Give the person the notebook if you made one, the page, the source files or links, and a short note with the open conflicts, any default you left and why, and what you didn't test. Say which steps you ran, which they still need to run, and which outputs are unreviewed. Don't call the notebook verified; you checked named passages and prompts. Keep the work private unless they ask you to publish it.
