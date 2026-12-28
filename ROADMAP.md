# Roadmap

Built: a first version of all 19 planned jobs. What remains needs people, not more features.

1. **Prove it helps.** Run `benchmark/README.md` and the relay test with real AIs. Publish the result either way. A first small word test is done; whole sentences, repeats and other AIs are not.
2. **One language, properly.** Three speakers, one dialect, 1,000 verb forms.
3. **Expert review** of the animal, plant and sacred entries.
4. **Fix the weak spots** listed on the test results page.

## What to remove if it does not earn its place

- **Meaning format** (`meaning/`), if nobody uses it within six months. Universal Dependencies and Grammatical Framework already cover much of this.
- **Instruction reader** (`actions/`): keep the check, drop the reader. AI models read instructions better than its fixed patterns do.
- **Unknown-signal toolkit** (`signals/unknown_signal.py`): interesting, but it helps few people.
- **AI handoff format**, if the relay test shows no gain over a plain checklist.

## The long view

The aim is shared language infrastructure that any AI system, university or community can inspect, call and correct. The parts worth relying on are the rule database, the checks and the benchmark, so they come first.

1. **Works:** a stranger can install it and use it.
2. **Trusted:** someone outside the project repeats the results.
3. **Useful:** a developer builds on it.
4. **Adopted:** a university or team depends on it.

Research questions, not features: signals of animals, plants, fungi and microbes, and unknown signals. Each needs its own experts and data. Molecular signalling is not assumed to be language. How traditions understand sacred speech is recorded with sources, and never judged true or false.
