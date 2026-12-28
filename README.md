# Panini for Every Language

**Open language rules and checks that people, apps and AI systems can use, with our own test results shown, failures included.**

An AI can write fluent text and still get a word ending, a price or a "not" wrong. This project gives you small, free checks for that, and rules you can inspect. It is named after Panini, who described Sanskrit about 2,500 years ago with short rules, named exceptions and constant testing. We borrow his method, not Sanskrit's grammar.

> **Status: early.** All results are our own measurements, made by code on data held back from training. **Nobody outside the project has repeated them yet.** **No fluent speaker has reviewed the learned rules yet.** It does not translate by itself.

## Try it in a minute

**In a browser:** open the web page (see [Publish the page](#publish-the-page)). Nothing to install, no account, and typing and word checks stay on your device.

**In Python 3.10 or later:**

```bash
pip install git+https://github.com/devanshnegi/panini-for-every-language
```

```bash
langrules type hin "kal meeting hai, mujhe office jana hai"
```

```bash
langrules translation "Budget is 5 lakh" "Budget is 5 million" --from eng --to eng
```

```bash
langrules find Garhwali
```

**From your own code:**

```python
from langrules import checks, learned, translit

checks.check("It costs $20", "यह ₹20 का है", "eng", "hin")["needs_review"]   # True
translit.text("hin", "aap kaise hain")["text"]                              # आप कैसे हैं
learned.evidence("tur", "kitap", "N;ACC;PL")["words_that_break_it"]         # the exceptions, not hidden
```

**From an AI assistant:** see [QUICKSTART.md](QUICKSTART.md). **From JavaScript or any other language:** use `docs/lib` or the plain [data files](docs/api/README.md). No key or server is needed.

<!-- results -->

## What it does

| Part | State | Coverage | Main limit |
|---|---|---|---|
| Word forms, with the proof behind each rule | Self-tested | 99 languages | Weak for some, such as Arabic |
| Translation checks: numbers, dates, money, units, "not", more or less, before or after | Self-tested | Numbers in any language. "Not" in 37 (8 measured), opposites in 8 | Not word choice, tone or overall accuracy |
| Typing in English letters | Self-tested | 12 South Asian languages | Rare words and names are often wrong |
| Recognise a language | Self-tested | 446 codes, 72 of them tested | Weak on short text and close relatives |
| Code syntax | Basic self-tests | 24 programming languages | Does not test whether code works |
| Words that must match in a sentence | Experimental | 27 languages | Needs an analysed sentence, and misses many mistakes |
| [App-to-app meaning](contracts/REVIEW.md) and [AI-to-AI handoffs](handoff/ai-handoff-v1.txt) | Experimental | Any system | Not tried with real partners |
| Language registry and speech sounds | Reference | 8,623 and 2,027 languages | Being listed does not mean it can be checked |

Without the optional speech add-on, it cannot recognise speech or sign. With the add-on, Whisper does the listening, not PANINI, and speech is not tested yet. It cannot translate animals or decode undeciphered scripts. Not everything that carries information is a language. Work on [unknown signals](signals/README.md) is early research on made-up data, and is on the [roadmap](ROADMAP.md), not a feature of this release.

## Check our work

These numbers are release evidence, not independent validation. The 279 automatic tests show that the code does what we intended. The benchmark shows how often it is right on the data we chose. Neither replaces a fluent speaker or an outside team. **Outside repeats so far: none.** If you repeat a result, whether it matches or not, please open an issue with your numbers.

The [results page](docs/benchmark.html) shows false alarms and missed mistakes. `python benchmark/verify.py` measures them again. Its notes say which open files it needs. [PROJECT_STATE.md](PROJECT_STATE.md) lists every known failure, and what was tried and dropped.

## Help your language

You don't need to code. Open an issue and choose **Add a word**, **Suggest a rule**, **Correct something** or **Start a language**. A rule counts as reviewed only when three different speakers approve it. See [CONTRIBUTING.md](CONTRIBUTING.md) and [GOVERNANCE.md](GOVERNANCE.md).

## Publish the page

On GitHub, open **Settings > Pages**, choose **Deploy from a branch**, then **main** and the **/docs** folder.

## Related projects

[Apertium](https://github.com/apertium), [GiellaLT](https://github.com/giellalt), [Grammatical Framework](https://github.com/GrammaticalFramework), [UniMorph](https://github.com/unimorph) and [Universal Dependencies](https://universaldependencies.org) already do important parts of this. Check for existing work in your language first.

## Support PANINI

PANINI is free and open to everyone. If you find it useful, you can make a voluntary contribution through any UPI app:

```text
devansh.negi-2@okhdfcbank
```

Check the recipient name your app shows before you pay. Contributions support development, language research and testing. They are entirely optional, and nothing is locked behind payment.

## Licence and citation

Code: MIT. Data keeps the licence of its source, and some of it is share-alike, so read [SOURCES.md](docs/SOURCES.md) before reusing it in a product. To cite the project, use [CITATION.cff](CITATION.cff). All 3,983 sutras are included as a [reference](method/README.md).
