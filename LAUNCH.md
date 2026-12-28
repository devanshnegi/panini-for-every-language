# Launch checklist

Everything here needs the owner. Nothing in this project publishes itself.

## 1. GitHub

- [ ] Push this version.
- [ ] **Settings > Pages**: deploy from **main**, folder **/docs**. Open the address it gives on a phone and try all six pages.
- [ ] On the main page, select the gear beside **About**. Add the page address and this description: `Open language rules and checks: word forms, translation checks and typing in English letters, with our own test results shown.`
- [ ] **Settings > General > Features**: turn on **Sponsorships**, which shows a Sponsor button that opens the support page. Turn Pages on first.
- [ ] Add these topics: `linguistics`, `computational-linguistics`, `natural-language-processing`, `morphology`, `transliteration`, `translation-quality`, `language-identification`, `low-resource-languages`, `hindi`, `mcp-server`.
- [ ] **Settings > General**: turn on **Discussions**.
- [ ] **Releases > Draft a new release**: tag `v0.5.0`, and paste the 0.5.0 notes from `CHANGELOG.md`.

## 2. First real people, before any wide post

- [ ] Ask five people to try the typing page, and note where they stop.
- [ ] Ask three fluent speakers of one language to review rules.

## 3. Then

- [ ] Post one working example, not a vision, where language technologists and Indian-language developers meet.
- [ ] Write to one university language department with one clear request.

## Later, when needed

- PyPI: the package builds and installs. The name `langrules` has not been checked or reserved.
- Hugging Face: `docs/data` could be a dataset. Keep each source's licence. Not prepared or tested.

## Say and do not say

Say: "free checks for word forms and translations, with our own test results and failures shown". Do not call the results independent, validated or proven until someone outside repeats them. Do not say it understands every language, translates animals or aliens, or is used by any company.
