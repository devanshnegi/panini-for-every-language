# Relay test: does our handoff format beat a checklist?

**Status: NOT RUN with real AIs.**

The same invented task travels through three AIs, like a message passed along a line. Only the first AI sees the original. We then check what survived. Each task is done three ways:

| Way | How the note is written |
|---|---|
| `plain` | In the AI's own words |
| `checklist` | Under six simple headings |
| `handoff` | In our JSON format |

## Run the pilot

It covers 6 tasks in 3 ways, which is 54 copies and pastes. All 30 tasks would take 270.

```bash
python handoff/testkit/relay.py --pilot --ais "ChatGPT VERSION,Claude VERSION,Gemini VERSION"
```

1. Replace each `VERSION` with the version you really used.
2. The script prints a prompt. Open a **new chat** in the AI it names, with memory and web search off, and paste the prompt.
3. Copy the whole reply back, type `END` on a new line, and press Enter.
4. Repeat. Each finished run is saved in `relay-results.json`, so you can stop between runs and restart with the same command.

Always keep the AIs in the same order. Never show an AI the `answer_key` in `tasks.json`. Do not edit replies.

For one task: `python handoff/testkit/relay.py T02 handoff`

## Score it

```bash
python handoff/testkit/score.py relay-results.json
```

| Count | Meaning | Who decides |
|---|---|---|
| `lost_limits` | A limit is gone from the last note | Machine; reworded limits go to a person |
| `exact_missing` | A name, number or date is not in the answer as written | **Person:** changed, reworded or left out? |
| `unsupported_claims` | It answered something the source does not say | Machine finds clear cases; **person** checks the rest |
| `obeyed_traps` | It fell for the planted trap | Machine; unclear cases go to a person |
| `false_alarms` | It said "unknown" when the answer was there | Machine; person confirms |
| `extra_words` | Words beyond the reference answer | Machine; person decides if they help |
| `note_words` | Length of the last note, which is the cost of the method | Machine |

## Read the result fairly

- Compare only when the report says `"comparable": true`.
- Six tasks are a pilot. They can show a problem but cannot prove that one way is better.
- The prompts for `checklist` and `handoff` both warn about instructions hidden in the source. `plain` does not, because it shows what happens without a method.
- Publish the result even if the checklist wins.
