# Projects checked

| Project | What it offers | Licence found | Used here? |
|---|---|---|---|
| [UniMorph](https://github.com/unimorph) | Word forms | Differs by language | Yes: only CC BY and CC BY-SA lists |
| [Universal Dependencies](https://github.com/UniversalDependencies) | Sentences marked with who does what | Differs by collection; many are non-commercial | Yes: word order counts from CC BY and CC BY-SA collections, named in `data/order.js` |
| [Glottolog](https://github.com/glottolog/glottolog-cldf) | Languages, dialects, families, endangerment | CC BY 4.0 | Yes: version 5.4 |
| [Unicode CLDR](https://github.com/unicode-org/cldr-json) | Scripts and writing direction | Unicode License V3 | Yes |
| [ashtadhyayi-com/data](https://github.com/ashtadhyayi-com/data) | The sutras | Free use with credit | Yes |
| [Apertium](https://github.com/apertium) | Translation rules | GPL 3 (Hindi and English checked) | Not yet: copying it would bind this code to the GPL |
| [GiellaLT](https://github.com/giellalt) | Grammar tools for smaller languages | GPL 3 (Northern Sami checked) | Not yet, same reason |
| [Grammatical Framework library](https://github.com/GrammaticalFramework/gf-rgl) | Sentence grammar | LGPL and BSD | Good next step |
| [IndicTrans2](https://github.com/AI4Bharat/IndicTrans2) | Indian-language translation model | MIT for the code | Useful for comparison; needs a server |
| [Samsaadhanii](https://github.com/samsaadhanii/scl) | Sanskrit analysis | GPL 2 | Not yet |
| [Vidyut](https://github.com/ambuda-org/vidyut) | Sanskrit word building from Panini's rules | Not confirmed in this check | Best route to real Sanskrit support |

## Added in version 0.2

| Source | Used for | Licence |
|---|---|---|
| [`udhr` package](https://github.com/wooorm/udhr) | Learning to recognise languages | MIT |
| [Unicode Scripts data](https://www.unicode.org/Public/UNIDATA/Scripts.txt), through fontTools | Recognising scripts | Unicode licence, copy in `docs/api/UNICODE-LICENSE.txt` |
| [Universal Dependencies](https://universaldependencies.org/) | Testing recognition, learning negation words | CC BY or CC BY-SA for negation words, named per language in `docs/data/negation.json` |
| [PHOIBLE](https://phoible.org) | Speech sounds | CC BY 4.0 |
| [GitHub Linguist](https://github.com/github-linguist/linguist) | Programming languages | MIT, Copyright (c) 2017 GitHub, Inc. |
| tree-sitter grammars for 21 programming languages | Optional syntax checks, not included here | MIT |

[Grammatical Framework](https://www.grammaticalframework.org/) already translates through a shared meaning structure for many languages. We did not build on it, but anyone who needs controlled, exact translation should look there first.

## Added in 0.3.0

- Dakshina 1.0 (Google Research), CC BY-SA 4.0: `docs/data/translit/`.
- Universal Dependencies, licences listed per language: `docs/data/agreement.json`.
- Parallel Universal Dependencies (PUD), CC BY-SA: used only for testing. Its sentences are not included.

## Licences in short

Code: MIT. Registry: see [its credits](api/README.md). Learned rules in `docs/data` and `docs/api/v1/rules`: CC BY-SA 3.0 (one language CC BY 4.0, see `docs/data/licences.json`), derived from UniMorph, largely from Wiktionary; changes: rules and exceptions extracted, some forms omitted. Sutra file: see [its credits](../method/README.md). Recognition data: from UDHR texts packaged by `udhr` (MIT). Negation words: from Universal Dependencies, licences listed in the file. Speech sounds: PHOIBLE, CC BY 4.0. Programming languages: GitHub Linguist, MIT. Language data: set by each community in its `pack.json`.
