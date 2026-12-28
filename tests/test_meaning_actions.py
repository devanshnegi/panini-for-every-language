import copy

import pytest

from actions.read_instruction import check, read
from langrules import checks
from meaning.from_ud import sentence

# text, action, forbidden, condition kinds, limits
GOOD = [
    ("Do not open the door until the light is green.", "open", True, ["until"], 0),
    ("Don't send the email to Asha.", "send", True, [], 0),
    ("If the room is empty, turn off the light.", "turn", False, ["if"], 0),
    ("Please pay at most 500 rupees.", "pay", False, [], 1),
    ("Never touch the wire unless the power is off.", "touch", True, ["unless"], 0),
    ("Ravi, bring the box to the kitchen.", "bring", False, [], 0),
    ("Turn left when you reach the bridge.", "turn", False, ["when"], 0),
    ("Transfer up to 1,200 dollars to my savings after Monday.", "transfer", False, ["after"], 1),
    ("Restart the server only if the test fails.", "restart", False, ["only if"], 0),
    ("Close the window", "close", False, [], 0),
]


@pytest.mark.parametrize("text,action,forbidden,kinds,limits", GOOD)
def test_instructions(text, action, forbidden, kinds, limits):
    r = read(text)
    assert not r["not_understood"] and len(r["requests"]) == 1, r
    q = r["requests"][0]
    assert (q["action"], q["forbidden"], [c["kind"] for c in q["conditions"]], len(q["limits"])) == (action, forbidden, kinds, limits)
    assert r["status"] == "described, not carried out" and check(r)["lost"] == []


def test_two_requests_and_details():
    r = read("Lock the door and do not open the window.")["requests"]
    assert [(x["action"], x["forbidden"]) for x in r] == [("lock", False), ("open", True)]
    assert read("Send it.")["requests"][0]["missing"] == ["where or to whom", "what 'it' refers to"]
    assert "whether to open" in str(read("Do not open the door until noon.")["requests"][0]["missing"])


@pytest.mark.parametrize("text", ["Open the door and lock the window if it rains.", "Can you open the door?", "The light is green.", "Send everything except the invoice.",
                                  "Do not fail to never send it.", "दरवाज़ा मत खोलो", "Open or close the door.", "Go without me."])
def test_unclear_is_not_guessed(text):
    r = read(text)
    assert r["requests"] == [] and r["not_understood"] == [text] and check(r)["lost"] == []


def test_lost_meaning_is_caught():
    good = read("Do not pay more than 500 rupees until the goods arrive.")
    assert check(good)["lost"] == []
    for change, word in ((lambda q: q.update(forbidden=False), "negation"), (lambda q: q.update(conditions=[]), "until"), (lambda q: q.update(target="rupees", limits=["more than 5000 rupees"]), "500")):
        bad = copy.deepcopy(good)
        change(bad["requests"][0])
        assert word in " ".join(check(bad)["lost"]), bad
    assert check({**good, "status": "done"})["well_formed"] is False


UD = """# text = Did the cook not cut two apples with a knife if it rained?
1\tDid\tdo\tAUX\t_\tMood=Ind|Tense=Past\t5\taux\t_\t_
2\tthe\tthe\tDET\t_\t_\t3\tdet\t_\t_
3\tcook\tcook\tNOUN\t_\t_\t5\tnsubj\t_\t_
4\tnot\tnot\tPART\t_\tPolarity=Neg\t5\tadvmod\t_\t_
5\tcut\tcut\tVERB\t_\tVerbForm=Inf\t0\troot\t_\t_
6\ttwo\ttwo\tNUM\t_\t_\t7\tnummod\t_\t_
7\tapples\tapple\tNOUN\t_\t_\t5\tobj\t_\t_
8\twith\twith\tADP\t_\t_\t10\tcase\t_\t_
9\ta\ta\tDET\t_\t_\t10\tdet\t_\t_
10\tknife\tknife\tNOUN\t_\t_\t5\tobl\t_\t_
11\tif\tif\tSCONJ\t_\t_\t13\tmark\t_\t_
12\tit\tit\tPRON\t_\t_\t13\tnsubj\t_\t_
13\trained\train\tVERB\t_\t_\t5\tadvcl\t_\t_
14\t?\t?\tPUNCT\t_\t_\t5\tpunct\t_\t_"""


def test_sentence_meaning():
    r = sentence(UD, "eng")["readings"][0]
    main = r["events"][0]
    assert r["kind"] == "question" and main["negated"] and main["links"] == [{"kind": "condition", "event": "e13", "marker": "if"}]
    parts = {p["role"]: p for p in main["parts"]}
    assert parts["object"]["quantity"] == "two"
    assert parts["other"] == {"role": "other", "words": "a knife", "marker": "with"}  # tool or companion: not guessed


def result(a, b, part, x="eng", y="deu"):
    return next(r["result"] for r in checks.check(a, b, x, y)["checks"] if r["part"] == part)


@pytest.mark.parametrize("a,b,part,want", [
    ("The dose is 2.5 ml.", "Die Dosis ist 2,5 ml.", "numbers", "ok"),
    ("The dose is 2.5 ml.", "Die Dosis ist 25 ml.", "numbers", "review"),
    ("Pay 1,200 now.", "Zahlen Sie jetzt 1.200.", "numbers", "ok"),
    ("Pay 120000.", "१,२०,००० दें।", "numbers", "ok"),
    ("Pay 1200.", "Zahlen Sie 1 200.", "numbers", "ok"),
    ("Room 12, floor 3", "Etage 3, Zimmer 12", "numbers", "ok"),
    ("Due 28/12/2026", "Fällig 2026-12-28", "dates", "ok"),
    ("Due 03/04/2027", "Fällig 03/04/2027", "dates", "review"),
    ("It is not safe.", "Es ist nicht sicher.", "negation", "ok"),
    ("It isn’t safe.", "Es ist nicht sicher.", "negation", "ok"),
    ("It is not safe.", "Es ist sicher.", "negation", "review"),
    ("I met Maria.", "Ich traf Maria.", "names", "ok"),
    ("I met Maria.", "Ich traf Anna.", "names", "review")])
def test_translation_checks(a, b, part, want):
    assert result(a, b, part) == want


def test_checks_admit_limits():
    assert result("It is not safe.", checks.negation_data()["tur"]["words"][0], "negation", y="tur") == "ok"
    assert result("It is safe.", "Bilmiyorum.", "negation", y="tur") == "cannot judge"
    assert result("I met Maria.", "मैं मारिया से मिला।", "names", y="hin") == "cannot judge"
