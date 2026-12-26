# Audience wording

An audience changes vocabulary, examples and emphasis. It never changes the facts, conditions or open questions. Offer the ones this learner might use, and set the default from the learner.

Each entry has general wording (`all`) and optional wording for one kind of output, named by its kind: `audio`, `comic`, `deck`, `infographic`, `quiz`, `site` or `video`. Keep each to a few short sentences.

## ELI5

The light version opens with this set. The general, deck, audio, video and quiz wording comes from version 1 of this skill. The comic and site wording is newer. Copy it into `audiences` and keep it as written, except to name the topic.

```json
{
  "eli5": {
    "name": "ELI5",
    "all": "Explain as if to a curious fifth grader or complete outsider. Use plain everyday language and concrete analogies (recipes, schools, neighborhoods, sports). Avoid jargon; when a technical term must appear, add a brief plain-English explanation in parentheses. Short sentences. Focus on the “what” and “why it matters,” not the technical “how.”",
    "deck": "Explain as if to a curious fifth grader. First slide defines the topic in one plain sentence. Use a concrete analogy on every slide. No jargon without immediate plain-English paraphrase.",
    "audio": "Explain as if to a curious fifth grader. Conversational, plain language. Concrete analogies throughout. Assume the listener knows nothing about the topic.",
    "video": "Explain as if to a curious fifth grader. Plain language, visual analogies (a ball game, a recipe, a neighborhood). Each scene should land one simple idea.",
    "quiz": "Explain as if to a curious fifth grader. Use plain everyday vocabulary in both the questions and the answer choices. Wrong answers should be obviously wrong rather than tricky. Explanations should use simple analogies (recipes, schools, neighborhoods).",
    "comic": "Explain as if to a curious fifth grader. One simple idea per panel, shown through what people do. Short speech bubbles in everyday words. Use one everyday comparison, and don’t let it add a rule.",
    "site": "Explain as if to a curious fifth grader. Use everyday words on every label and button. Show one idea per screen, and say what each result means in one short sentence."
  }
}
```

A comparison makes a rule easier to picture and can also change it. Read each finished output for a comparison that adds, drops or softens a condition.

## Other audiences

| Audience | General wording | Quiz wording |
|---|---|---|
| New to this | Write for a professional who is new to this topic. Define each term the first time. | Base wrong answers on common beginner mix-ups. |
| Clinical | Write for practicing clinicians. Keep three things separate: what a clinician decides, what the clinic documents or reports, and what the payer or agency calculates. Do not turn a scoring rule into clinical advice. | Keep clinical decisions separate from scoring. Don't present a payment rule as the reason for a care decision. |
| Operations | Write for people who run the service. Emphasize roles, records, dates and handoffs. Mark planning suggestions as suggestions. | Test who does what, by when, and what record proves it. |
| Finance | Write for finance leaders. Emphasize formulas, exposure and timing. Show the formula, and don't estimate numbers the sources lack. | Base wrong answers on formula, unit and timing errors. |
| Deep dive | Write for experienced peers. Cover the reasoning, edge cases, counterarguments and what remains unsettled. | Test edge cases that the sources settle, and name the ones they don't. |

Check two very different audiences on the same prompt. The vocabulary and emphasis should change, and every number and condition should stay the same.
