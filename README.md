# NotebookLM Learner Pack

A Claude skill that turns a topic and its sources into a learner pack for [NotebookLM](https://notebooklm.google.com), now called Gemini Notebook. Choose a **light** version in plain ELI5 words, a **full** lesson, or both. The agent finds the sources, sets up the notebook and runs the prompts where its tools allow. You also get one HTML page with the sources, the steps, every prompt and the passages behind them.

**Version 2.** The first version made 29 prompts every time. That was too many to start with. Version 2 starts with 3 to 7 steps by default. Version 2.3 adds a fuller lesson for people who want one. See the [changelog](CHANGELOG.md).

> **Companion article:** [How I Turned NotebookLM Into a Lifelong Learning Engine](https://techysurgeon.substack.com/p/how-i-turned-notebooklm-into-a-lifelong) *(Techy Surgeon). It describes version 1.*

## Light or full

| | Light | Full |
|---|---|---|
| Feels like | A quick, plain explanation | A lesson in parts, with a briefing for each |
| Opens in | ELI5 | The learner's own level |
| Core | 5 to 7 steps | 8 to 16 steps |
| Sources | The few that control the answer | Those, plus proposals and older material people still quote |

Both have specific, copy-ready prompts for an **Audio Overview, Site, Comic, Infographic and Slide Deck**, with the Studio settings to choose and a fallback if your account doesn't have a format.

## What you get

- **Objectives** for a named learner
- **A core path** with a briefing, a pretest, the five formats, practice and a later review
- **Recommended sources** with publisher, version, date, status and why each is there
- **Where the pack stands**: what a script checked, who has reviewed it, and what's still open
- **Two ways to set up**: on your own, or plus MCP, with an agent instruction that carries the sources, limits, prompts and review steps in one copy
- **Learner time** kept apart from setup time, and left out when nothing supports it
- **An optional library**, grouped by what you're trying to do
- **A source list** with versions and dates, and an exact quote for each claim
- **Open questions** where the sources disagree
- **A review step** for anything the notebook generates
- **A reading list** of the facts and prompts that are new or changed since your last review

The core comes first, with optional prompts kept apart.

## Install

**Claude app:** download `dist/notebooklm-learner-pack.skill` and add it in your skills settings.

**Claude Code:**

```bash
git clone https://github.com/DrMultivac/notebooklm-learner-pack.git ~/.claude/skills/notebooklm-learner-pack
```

The scripts need Python 3 and Node. Checking PDF quotes also needs `pdftotext` or `pypdf`.

## Use

```
Make a learner pack on this rule for a surgeon who is new to it. They have 45 minutes. Sources attached.
```

```
Build the full lesson on these three papers for our journal club, and a light version to send ahead.
```

The agent tells you which steps it can run with the tools in your session. For the rest, load the sources and copy the prompts yourself. Google's notebook connector can create a notebook and add sources, but it has no tool that makes an Audio Overview, Site, Comic, Infographic or Slide Deck, and [Google says](https://developers.google.com/notebook/docs/mcp) it doesn't support Workspace accounts yet. An agent run from start to finish hasn't been tested. See `references/studio-guide.md` and `references/agent-workflow.md`. Generated pictures, slides, audio and video can be wrong even when the prompt is right. Check the whole output against the sources before you share it, including the full narration, everything on screen, and whether the two agree.

## Examples

- `examples/light-and-full/` has a light pack and a full lesson built from the same invented rules. Open either page to see the format.
- `examples/sample-pack/` is a small single-version pack with invented rules. The tests use both.
- `examples/cjrx-techy-surgeon-learner-pack.html` is a version 1 pack on the proposed CJR-X rule, kept for reference. It hasn't been checked against later rules.

## Test

```bash
python -m unittest discover tests
python scripts/check_pack.py --self-test
```

The regression rules catch known errors by matching words. They can't confirm that a pack is right. The set included here covers the invented sample pack.

You can keep your own rules elsewhere and load them when you need them. They're optional:

```bash
python scripts/check_pack.py pack.json --rules path/to/my-rules
```

## Why This Exists

Every time I ingested a new source corpus into NotebookLM, I found myself re-writing the same prompts from scratch — infographic briefs, audio overview specs, deck outlines. The prompts needed to name the specific constructs in the source to produce good output. That meant real writing every time, which meant I ran fewer asset types per corpus, which meant I got less out of each one.

This skill codifies that workflow. A learner and their sources in, a short learning path out. One abstraction I can apply to any new policy rule, research corpus, abstract book, or meeting transcript.

The Knowledge Tests addition is inspired by [Wyndo at AI Maker](https://wyndo.substack.com) and his observation that testing is where the gap between "I think I know this" and "I actually know this" gets exposed. NotebookLM's native Flashcards and Quiz features deserve first-class treatment in a learning workflow.

---

## Contributing

Pull requests welcome. A few directions I'd love help with:

- Additional brand voices (AOA, MSK Access, Margolis, and others)
- Regression rules for other topics, each with a passage and examples
- Workflow playbooks for specific trigger events (policy drop, meeting debrief, conference abstract book)

---

## License

MIT. See [LICENSE](LICENSE).

---

## Credits

- **Skill design and iteration:** Christian Pean, MD
- **Built with:** [Claude](https://claude.ai), [skill-creator](https://github.com/anthropics/skills)
- **Inspired by:** [Wyndo's viral NotebookLM tutorial](https://wyndo.substack.com)

Questions, feedback, or war stories from your own Learner Pack runs: open an issue or reply to the companion article on Substack.
