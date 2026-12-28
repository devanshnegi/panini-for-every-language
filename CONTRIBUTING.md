# Contributing

**Speakers:** open an issue with one word, sentence or correction. Say which dialect you speak.

**Linguists and developers:**
1. Copy `languages/_template` to `languages/<ISO 639-3 code>`.
2. Add one small task, such as one verb tense.
3. Give each rule examples, its source and, where you can, a form speakers reject.
4. Run `python tools/build_api.py`, `langrules validate` and `pytest`, then open a pull request.

**Rules for everyone**
- Mark AI-written material `ai-draft`. It never counts as a review.
- Only add a review for someone who has agreed to it. An alias is fine.
- Record dialect differences. Don't correct one dialect into another.
- Don't add recordings, personal details, or text copied from books or websites without permission.
- Git keeps history forever. Never commit anything a community may want withdrawn.
