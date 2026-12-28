# Does it actually help?

**Question:** do tested rules help AI more than examples alone?

1. Collect 1,000 verb forms, each confirmed by three speakers. CSV columns: `id,lemma,task,form` (separate accepted forms with `|`).
2. `langrules split forms.csv private/ --seed 7`. This hides whole verbs, so no form of a hidden verb leaks.
3. Publish the printed sha256. **Never commit `hidden.csv`:** a public "hidden" set is not hidden.
4. Write rules using `open.csv` only.
5. Give the same model the hidden words three ways: alone, with examples, and with examples plus rules.
6. `langrules score hidden.csv answers.csv` for each. Repeat each run three times.

**Decide first:** continue only if rules cut errors by at least 20% compared with examples alone. Publish the result either way.
