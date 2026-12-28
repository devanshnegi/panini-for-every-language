# Panini for Every Language

**Open, tested grammar rules for any language, usable by people and any AI assistant.**

AI proposes. Code tests. Speakers decide. Communities own their data.

> **Status: early prototype.** It builds and checks word forms. An AI does the translating, and the rules have not yet been shown to improve it.

Every language gets its own rulebook in a shared format. We borrow Panini's method (short rules, named exceptions, constant testing), not Sanskrit's categories. All 3,983 sutras are included as the [shared reference](method/README.md).

## Language registry

8,623 language entries and 13,773 dialects from Glottolog 5.4, including sign, extinct and constructed languages. Being listed does not mean the grammar can be checked.

```bash
langrules find Garhwali
langrules language gbm
```

Data files, credits and rebuild notes: [docs/api](docs/api/README.md) and `tools/import_registry.py`.

## Free data for apps and AI

Plain JSON files for 8,623 language entries, with grammar data for 124 codes. No key or server is needed. See [docs/api](docs/api/README.md), and [llms.txt](docs/llms.txt) for AI systems. After changing any language data, run:

```bash
python tools/build_api.py
```

## AI-to-AI handoffs

A small format that keeps the original request, limits, evidence and unknowns intact when work passes between Claude, ChatGPT, DeepSeek or any other AI. See [the specification](handoff/ai-handoff-v1.txt).

```bash
python handoff/validate_handoff.py handoff/example-request.json
python handoff/compare_handoffs.py before.json after.json
```

It has not yet been shown to beat a simple checklist. The [relay test](handoff/testkit/run.md) is ready but has not been run. See also [how it fits with MCP and A2A](handoff/STANDARDS.md).

## Two kinds of rules

|            | Learned rules (`docs/data`)                                   | Speaker rulebooks (`languages`) |
| ---------- | ------------------------------------------------------------- | ------------------------------- |
| Coverage   | 99 languages now                                              | Demos, plus a Garhwali draft    |
| Made by    | Code, from [UniMorph](https://github.com/unimorph) word lists | People, with AI drafts allowed  |
| Checked by | Scored on hidden dictionary words                             | Three speakers per rule         |

The web page also checks doer, object and verb order, using counts from 54 openly licensed Universal Dependencies collections. See [every source checked](docs/SOURCES.md).

Learned scores vary widely, from 1% to 100%. Below 70% the checker declines to judge.
Rebuild them with `python tools/learn_rules.py LISTS docs/data` (needs `pycountry`).

## Publish the web page

On GitHub, open **Settings > Pages**, choose **Deploy from a branch**, then your main branch and the `/docs` folder.

## Try it

```bash
pip install -e ".[server]"
langrules make hin करना perfective.m.sg
langrules check tur saat plural saatlar
langrules validate
langrules sutra 1.4.2
langrules new zul "Zulu"     # start any language
```

## Use it with an AI assistant

| Assistant                    | How                                                                                                           |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------- |
| Claude Code                  | `claude mcp add langrules -- langrules serve`                                                                 |
| Claude or ChatGPT on the web | Host `langrules serve --http`, then add `https://YOUR-HOST/mcp` as a custom connector. See [docs](HOSTING.md) |
| Any other MCP app            | Run `langrules serve`                                                                                         |
| Any chatbot at all           | `langrules prompt hin "He went home"`, then paste the result                                                  |

## Take part

You don't need to code. Open an issue and choose **Add a word**, **Suggest a rule** or **Start a language**. See [CONTRIBUTING.md](CONTRIBUTING.md) and [GOVERNANCE.md](GOVERNANCE.md).

## How rules are chosen

1. A rule for a named word beats a general pattern.
2. A rule can list others it `overrides`.
3. If two rules still disagree, the engine reports a conflict and does not guess.

A rule becomes **validated** only after three different reviewers approve it. Any rejection marks it **disputed**. Several accepted forms and dialects are supported.

## Current limits

- Rules act on dictionary words by changing endings or listing forms. Prefixes, tones, templates and sentence structure are not supported yet.
- Checking a form does not show that a translation is accurate or natural.

## Related projects

[Apertium](https://github.com/apertium), [GiellaLT](https://github.com/giellalt), [Grammatical Framework](https://github.com/GrammaticalFramework) and [UniMorph](https://github.com/unimorph) already do important parts of this. Check for existing work in your language first.

## Support PANINI

PANINI is free and open to everyone. If you find this project useful and would like to support its independent development, you can make a voluntary contribution through UPI.

**UPI ID: `devansh.negi-2@okhdfcbank`

To contribute:

1. Open any UPI payment app, such as Google Pay, PhonePe, Paytm or BHIM.
2. Choose **Pay to UPI ID**.
3. Enter `devansh.negi-2@okhdfcbank`
4. Verify the recipient name displayed by your payment app before paying.
5. Contribute any amount you wish.

Your voluntary contributions help support:

- Open-source development and maintenance.
- Language research and documentation.
- Data collection, testing and validation.
- Building PANINI as a resource for people, researchers and AI systems worldwide.

**Every contribution, big or small, makes a difference.**

Contributions are entirely optional. PANINI remains free to use, and no feature, data or access is locked behind payment.

Thank you for supporting PANINI and the vision of making language knowledge accessible to everyone.

## Licence

Code: MIT. Registry: see [its credits](docs/api/README.md). Learned rules in `docs/data` and `docs/api/v1/rules`: CC BY-SA 3.0 (one language CC BY 4.0, see `docs/data/licences.json`), derived from UniMorph, largely from Wiktionary; changes: rules and exceptions extracted, some forms omitted. Sutra file: see [its credits](method/README.md). Language data: set by each community in its `pack.json`.
