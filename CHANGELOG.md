# Changes

## 0.5.0

- Optional speech add-on: faster-whisper turns audio into text, then the existing translation checks compare it with a script. Whisper does the listening, not PANINI. Speech is not tested yet.
- New: `python -m langrules.batch` checks a whole spreadsheet of translations.
- New: `benchmark/speech_score.py` measures speech errors on your own recordings. No scores are published yet.
- New: a page for developers. The language list can be filtered by kind, family and risk, and finds two-letter codes.

## 0.4.0 (28 December 2026)

All figures are the project's own measurements. Nobody outside it has repeated them yet.

- Typing in English letters now uses the words next to each other, and is tested on real sentences. Joining marks for Sinhala and Malayalam are put back for common words.
- Negation: false alarms fell from 7.3% to 5.0%, with the same 13.3% of removed negations missed, because "never", "without" and similar words are recognised as other ways to say no.
- New check for opposites in 8 languages: more than or less than, at least or at most, before or after, increase or decrease.
- Word rules learn from up to twice as many words. Better in 16 languages, worse in none.
- Fixed: a normal `pip install` left out the language data, so most commands failed outside the project folder.
- `langrules translation` checks a translation from the command line.
- The website opens with typing. The checker is now called “Check a translation” and says that it does not translate. It has the new negation and opposites checks too.
- A support page and README section for voluntary UPI contributions.
- Tried and dropped: wider grammar patterns. They traded false alarms for misses.

## 0.3.0 (28 December 2026)

- `benchmark/verify.py` measures false alarms and misses on data the checks did not learn from. See the results page.
- Typing in English letters for 12 South Asian languages. Weak on new words.
- Checks for money, units and size words such as lakh and crore. Fewer false alarms on numbers.
- `langrules evidence` shows the proof behind a learned rule, and the words that break it.
- Sentence agreement patterns for 27 languages.
- An unknown-signal learner, tested on made-up senders whose code it cannot see.
- Syntax checks for 24 programming languages.

## 0.2.1 (28 December 2026)

- Word rules now say when they are strong. Strong rules were right 99.4% of the time on hidden words and cover half the answers.
- Syntax checks for 13 more programming languages, 18 in all.

## 0.2.0 (28 December 2026)

- Word engine: rules can now depend on the start of a word or change letters inside it.
- New: language recognition, translation checks, sentence meaning format, instruction reader, programming languages, meaning contracts, speech and sign formats, signal registry, unknown-signal toolkit.
- New pages: Find a language, Map of signals, Test results.
- First test with real AI models, on single words.
- Connector: 17 tools, up from 11.
- Two languages score slightly lower than before: Azerbaijani and Swiss German.

## 0.1.0

- First version: registry, word rules, public data files and AI handoffs.
