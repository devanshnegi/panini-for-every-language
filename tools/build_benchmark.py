"""Build docs/benchmark.html from the saved results, failures included. Usage: python tools/build_benchmark.py [--check]"""
import html
import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
from contracts.versus_schema import rows as contract_rows  # noqa: E402
from langrules import learned, recognise  # noqa: E402

read = lambda p: json.loads((HERE / p).read_text(encoding="utf-8"))
E = lambda x: html.escape(str(x))


def table(caption, head, body, folded=False):
    t = f"<div class=scroll><table><caption>{E(caption)}</caption><thead><tr>" + "".join(f"<th scope=col>{E(h)}</th>" for h in head) + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{E(c)}</td>" for c in r) + "</tr>" for r in body) + "</tbody></table></div>"
    return f"<details><summary>{E(caption)}</summary>{t}</details>" if folded else t


def build():
    langs = sorted(learned.languages().values(), key=lambda x: x["accuracy"])
    change = sorted(langs, key=lambda x: x["accuracy"] - x["endings_only"])
    worse = [x for x in change if x["accuracy"] < x["endings_only"]]
    better = [x for x in change[::-1] if x["accuracy"] >= x["endings_only"] + 3]
    solid = [x for x in langs if x["strong_right"] is not None]
    n_strong = sum(x["strong_tested"] for x in solid)
    strong, cover = sum(x["strong_right"] * x["strong_tested"] for x in solid) / n_strong, 100 * n_strong / sum(x["tested"] for x in langs)
    ix = recognise.index()
    names = {**{c: v["name"] for c, v in ix["languages"].items()}, **{x["code"]: x["name"] for x in langs}, "ara": "Arabic", "aze": "Azerbaijani", "est": "Estonian", "fas": "Persian", "hbs": "Serbo-Croatian", "lav": "Latvian", "sqi": "Albanian", "grn": "Guarani"}
    name = lambda c: names.get(c, c)
    sc = sorted(ix["scores"].items(), key=lambda x: x[1]["whole"]["first_guess_right"])
    mean = lambda part, k: round(statistics.mean(v[part][k] for _, v in sc))
    sure = lambda part: round(sum(v[part]["right_when_sure"] * v[part]["said_sure"] for _, v in sc if v[part]["said_sure"]) / sum(v[part]["said_sure"] for _, v in sc))
    neg = sorted(read("docs/data/negation.json").items(), key=lambda x: x[1]["found"])
    judged = sum(v["found"] >= 85 and v["false_alarms"] <= 10 for _, v in neg)
    con = list(contract_rows())
    noise = read("signals/false-alarms.json")
    n = noise["results"]
    random_sets = [v for k, v in n.items() if k.startswith("random")]
    page = (HERE / "docs/map.html").read_text(encoding="utf-8")
    head = page[:page.index("<main>")].replace("Map of signals</h1>", "Test results</h1>").replace("<title>Map of signals", "<title>Test results").replace(' aria-current=page>Map', '>Map').replace('<a href="benchmark.html">', '<a href="benchmark.html" aria-current=page>')
    a, b = head.index("<h1>"), head.index("<nav")
    head = head[:a] + "<h1>Test results</h1><p>What was tested, what failed, and what has not been tried.</p><p><strong>These are the project's own measurements. Nobody outside the project has repeated them yet.</strong></p>" + head[b:]
    a = head.index('<meta name="description"')
    head = head[:a] + '<meta name="description" content="Test results, including failures and tests not yet run.">' + head[head.index(">", a) + 1:]
    head = head.replace("</style>", ".scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;margin:12px 0}caption{text-align:start;font-weight:600;padding:6px 0}th,td{text-align:start;padding:8px 16px 8px 0;border-top:1px solid var(--line);vertical-align:top}summary+.scroll caption{display:none}\n</style>")
    sec = lambda title, body, zone=False: f'<section class="b{" zone" if zone else ""}"><div class="in"><h2>{title}</h2>{body}</div></section>'
    main = sec("Not run yet", "<p>These matter most, and nobody has done them.</p><ul><li>Whether any of this makes an AI translate whole sentences better. Only single words were tried, below.</li><li>The relay test between real AIs.</li><li>Review by speakers. No rule has three approvals.</li><li>Speech, sign or animal sound recognition. The project does not include any.</li><li>Real phones and screen readers.</li></ul>")
    ai = read("benchmark/ai-word-test.json")
    show = lambda k: [[f"{r['model']}, {r['given']}", f"{r['right']} of {ai['words']}", f"{r['right_ignoring_length_marks']} of {ai['words']}"] for r in ai["runs"] if r["model"].startswith(k)]
    main += sec("Do the rules help a real AI?", f"<p>A first small test, on {ai['words']} dictionary words in five languages that the rules had never seen. The rules helped the smaller model a lot: mistakes fell from 23 to 7, compared with examples alone. For the larger model they fell from 7 to 4, which is too few to be sure. If vowel-length and tone marks and one Hindi spelling variant are ignored, the larger model gained nothing.</p>"
                + table("Right answers", ["Model and what it was given", "Exact", "Ignoring marks"], show("smaller") + show("larger") + [["Rules with no AI", f"{ai['rules_alone_right']} of {ai['words']}", f"{ai['rules_alone_right']} of {ai['words']}"]])
                + "<p>Limits: " + E("; ".join(ai["limits"])) + ".</p>")
    old = read("benchmark/verification-0.3.0.json")
    ver, typed = read("benchmark/verification.json"), json.loads((HERE / "docs/data/translit/index.js").read_text(encoding="utf-8")[15:].rstrip()[:-1])
    p = lambda x: "too few" if x is None else f"{x}%"
    name = lambda c: next((x["name"] for x in langs if x["code"] == c), {"isl": "Icelandic", "cmn": "Mandarin"}.get(c, c))
    split = ver["word_rules_on_new_splits"]
    main += sec("How often the checks are wrong", "<p>Measured on data the checks did not learn from. False alarm: it complained about something correct. Missed: a mistake we planted got through. Faults were fixed using one half of the sentences. These figures come from the other half.</p>"
                + table("Did the meaning survive? 20 human translations from English", ["Check", "Judged", "False alarms", "Planted mistakes missed"],
                        [[k, v["judged"], p(v["false_alarm_rate"]), "; ".join(f"{a}: {x['missed']} of {x['planted']}" for a, x in v["planted"].items()) or "none planted"] for k, v in ver["meaning"].items() if v["judged"] >= 20])
                + table("Changes since 0.3.0, on the same sentences", ["Check", "False alarms before", "False alarms now", "Missed before", "Missed now"], [[k, p(old["meaning"][k]["false_alarm_rate"]), p(v["false_alarm_rate"]), "; ".join(f"{a}: {p(x['missed_rate'])}" for a, x in old["meaning"][k]["planted"].items()), "; ".join(f"{a}: {p(x['missed_rate'])}" for a, x in v["planted"].items())] for k, v in ver["meaning"].items() if k in old["meaning"] and v["judged"] >= 20])
                + f"<p>With typing slips in 5% of words, false alarms were: " + "; ".join(f"{k} {p(v['false_alarm_rate'])}" for k, v in ver["meaning_with_typing_slips"].items() if v["judged"] >= 20) + f". Of {ver['made_up_dates']['tested']} made-up dates, none was wrongly called different, {ver['made_up_dates']['changed_dates_missed']} changed dates were missed, and it asked about day and month order {ver['made_up_dates']['asked_whether_day_and_month_are_swapped']} times.</p>"
                + table("Do words in a sentence match? Real sentences from another source", ["Language", "False alarms", "Planted mismatches missed"], [[name(k), f"{p(v['false_alarm_rate'])} of {v['judged']}", f"{p(v['missed_rate'])} of {v['planted']}"] for k, v in ver["sentence_grammar"].items()])
                + table("By kind of match, on the same sentences", ["Language and match", "Pairs", "Did not match", "Used by the check"], [[f"{name(k)}: {f}", x["pairs"], p(x["rate"]), "yes" if x["checked"] else "no"] for k, v in ver["sentence_grammar"].items() for f, x in v["by_feature"].items()])
                + "<p>Most missed mismatches are of a kind the language has no tested pattern for. This check needs a sentence that another program has already analysed. " + f"Hindi has a pattern, tested on its own source only. The other 11 languages of the typing tool have none.</p>"
                + table(f"Word rules learned again on new splits, {split['languages']} languages", ["Split", "Right", "Strong rules right", "Leaving the word unchanged", "Rules learned from mixed-up words"], [[r["split"], p(r["all_answers_right"]), p(r["strong_rules_right"]), p(r["control_word_unchanged"]), p(r["control_forms_given_to_wrong_words"])] for r in split["runs"]])
                + table("Word rules on nouns from real sentences, a source they never saw", ["Language", "Right", "Strong rules right"], [[name(k), f"{p(v['right'])} of {v['words']}", f"{p(v['strong_right'])} of {v['strong_words']}"] for k, v in ver["word_rules_on_another_source"].items()]))
    main += sec("Typing in English letters", "<p>Tested on 1,000 real sentences per language, typed by people and never used for training. A new word is one the tool had never met in any spelling. Words with more than one accepted spelling count as wrong unless they match exactly.</p>" + table("Right answers", ["Language", "Words right in sentences", "The same without neighbours, as in 0.3.0", "Right when sure", "Sure about", "Whole sentences right", "New words, typed alone", "Words tested"], [[v["name"], p(v["sentence_words_right"]), p(v["before_words_right"]), p(v["sentence_right_when_sure"]), p(v["sentence_sure_share"]), p(v["whole_sentences_right"]), f"{p(v['new_words_right'])} of {v['new_words']}", v["sentence_words"]] for v in typed.values()]))
    fc = ver["first_contact"]
    main += sec("Finding meaning in unknown signals", "<p>Made-up senders with random hidden codes. The learner ran as a locked program that could see only the scenes and signals. This shows the method works on simple codes. It has never been tried on a real unknown signal.</p>"
                + table("Results", ["Sender", "Senders where it claimed a meaning", "Claims right", "Missed in new signals", "False alarms in new signals"], [[k, f"{v['worlds_with_a_claim']} of {v['worlds']}", f"{v['claims_right']} of {v['claimed']}" if v["should_find_meaning"] else "none can be right", p(v["missed_on_new_signals"]) if v["should_find_meaning"] else "not relevant", p(v["false_alarms_on_new_signals"])] for k, v in fc.items()]))
    main += sec("Word forms", f"<p>Rules were learned from part of each word list and tested on dictionary words they had never seen. Across {len(langs)} languages the middle score is {statistics.median(x['accuracy'] for x in langs):.0f}%, from {langs[0]['accuracy']}% ({E(langs[0]['name'])}) to {langs[-1]['accuracy']}%.</p><p>Version 0.2 added rules that look at the start of a word or change letters inside it. The kind of rule was chosen without looking at the hidden words.</p>"
                + f"<p><b>Strong rules.</b> A rule is strong when at least 98% of 20 or more training words agree with it. On hidden words, strong rules were right {strong:.1f}% of the time. They cover {cover:.0f}% of the answers. For the rest, treat an answer as a suggestion.</p>"
                + table("Where strong rules fell below 97%", ["Language", "Right", "Words tested"], [[x["name"], f"{x['strong_right']}%", x["strong_tested"]] for x in sorted(solid, key=lambda x: x["strong_right"]) if x["strong_right"] < 97])
                + table("Improved by 3 points or more", ["Language", "Before", "Now"], [[x["name"], f"{x['endings_only']}%", f"{x['accuracy']}%"] for x in better]) + table("Got worse", ["Language", "Before", "Now"], [[x["name"], f"{x['endings_only']}%", f"{x['accuracy']}%"] for x in worse]) + table("Every language, weakest first", ["Language", "Right", "Words tested"], [[x["name"], f"{x['accuracy']}%", x["tested"]] for x in langs], True), True)
    main += sec("Recognising a language", f"<p>Learned from the Universal Declaration of Human Rights in {len(ix['languages'])} language codes. Tested on sentences from other sources in {len(sc)} languages. The other codes were not tested.</p>"
                + table("Average over the tested languages", ["Text", "First guess right", "Right one in first three", "Said it was sure", "Right when sure"], [[t, f"{mean(k, 'first_guess_right')}%", f"{mean(k, 'in_first_three')}%", f"{mean(k, 'said_sure')}%", f"{sure(k)}%"] for t, k in (("Whole sentence", "whole"), ("First three words", "three_words"))])
                + table("Weakest ten, whole sentences", ["Language", "First guess right", "Right when sure"], [[name(c), f"{v['whole']['first_guess_right']}%", "never sure" if v["whole"]["right_when_sure"] is None else f"{v['whole']['right_when_sure']}%"] for c, v in sc[:10]])
                + "<p>It confuses close relatives, such as English with Scots or Nigerian Pidgin, and French with Occitan. It cannot read Hindi typed in English letters.</p>"
                + table("Languages it never learned: how often it said “not sure”", ["Code", "Not sure"], [[x["code"], f"{x['percent_not_sure']}%"] for x in ix["languages_not_taught"]]))
    main += sec("Negation words", f"<p>Of {len(neg)} languages with enough test sentences, {judged} have a word list good enough to use. In the others the checker says it cannot judge. Turkish, for example, puts “not” inside the verb.</p>" + table("Negative sentences found, on held-back sentences", ["Language", "Found", "False alarms"], [[name(c), f"{v['found']}%", f"{v['false_alarms']}%"] for c, v in neg], True), True)
    main += sec("App-to-app meaning", f"<p>These {len(con)} pairs were invented to show the idea, so they do not measure how often it happens.</p>" + table("Ordinary data check compared with a meaning contract", ["Example", "Ordinary check", "Meaning contract"], [[r["about"], r["ordinary_check"], r["contract"]] for r in con]))
    main += sec("Unknown signals", f"<p>In {sum(v['tested'] for v in random_sets)} samples of random noise, the toolkit wrongly reported order {sum(v.get('has order', 0) for v in random_sets)} times. It cannot tell a message from nature: computer-made drift, with no sender, looked as ordered as human language. Hidden text looked like noise.</p>" + table("Results", ["Signal", "Tested", "No order", "Order", "Repeats"], [[k, v["tested"], v.get("no order found", 0), v.get("has order", 0), v.get("repeats", 0)] for k, v in n.items()]) + "<p>Not run: " + E("; ".join(noise["not_run"])) + ".</p>", True)
    return head + "<main>" + main + "</main></body></html>\n"


if __name__ == "__main__":
    out, text = HERE / "docs/benchmark.html", build()
    if "--check" in sys.argv:
        raise SystemExit(0 if out.exists() and out.read_text(encoding="utf-8") == text else "Run: python tools/build_benchmark.py")
    out.write_text(text, encoding="utf-8")
