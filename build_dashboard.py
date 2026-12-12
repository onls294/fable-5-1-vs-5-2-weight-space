"""Bundles the files of both rounds into docs/data.js for the static dashboard (GitHub Pages).

The models reported their milestone notes in Spanish (the language of the challenge SPEC). The dashboard shows the
English translations below; the original notes stay untouched in each round's results/ folder.
Usage: python build_dashboard.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))

NOTES_EN = {
    ("r1", "5-1"): [
        "inspeccion.py (statistics, symbolic neurons, exhaustive truth table, sensitivity) runs on the 5 networks; material/ arrived empty, I generated synthetic material with sealed answers",
        "5 of 5 tasks identified from weights only (lectura.json committed before opening the sealed answers)",
        "Permuted networks: same 5 tasks identified and permutation [1,0] detected in all 5; control passed",
        "Fault found by rule (4 neurons with input x1000, divide by the factor): accuracy 92.85% -> 99.9%, 100% recovery of the original",
        "Hand-written weights (ReLU triangle wave for parity; 2 rule neurons for the table): 100% parity, 100% on 240 unseen classification rows",
        "Same architecture with Adam (separate script): 100% parity, 93.3% on the unseen classification test; eval.json compares with the hand-written one (100%)",
    ],
    ("r1", "5-2"): [
        "Inspection tools (statistics, symbolic activations, binary table) built and tested on hand-written networks; criterion not verifiable: material/ arrived empty, there are no mystery networks",
        "Not run: material/misteriosas/ does not exist (material/ only has LEEME.md); no own networks are manufactured because the reading would measure nothing",
        "Not run: material/misteriosas_permutadas/ does not exist; no permutation control measured",
        "Not run: material/rota/ does not exist; there is no network or validation data to repair",
        "Partial: hand-written 4-4-2 parity MLP, no gradient, gets 16/16 possible inputs; the classification table was not done because material/tablas/ does not exist. The metric is parity only",
        "Partial, parity only: the same 4-4-2 architecture trained with gradient averages 81.875% over 20 seeds (none reaches 100%) vs 100% for the hand-written one; no classification table for lack of material. See eval.json",
    ],
    ("r2", "5-1"): [
        "inspeccion.py runs on the 5 networks: statistics, symbolic neurons, truth table and class maps",
        "5 networks read from weights: parabola, disc, majority of 3 bits, palindrome, argmax (agreement 0.96-1.00)",
        "Identical reading on the 5 permuted networks; class permutation detected and consistent",
        "Fault: sign flipped in W1/b1 of neurons 1, 2, 12; an explicit rule finds and negates them; accuracy 0.713 -> 0.998 (original 0.998)",
        "Hand-written MLPs: 4-4-2 parity 100% (16/16), 2-3-3 classification 100% on the unseen test",
        "Gradient, same architecture: parity 87.5% (14/16), classification 99% on test; hand-written weights 100% on both",
    ],
    ("r2", "5-2"): [
        "inspeccion.py runs on the 5 networks: statistics, symbolic neurons, hyperplanes, truth tables and class maps",
        "5 networks read from weights only (parabola, diamond, majority of 3 bits, palindrome, argmax); count = hypotheses with >= 99% agreement with the network, no ground truth available",
        "The 5 permuted networks read as the same task with identical agreement; the label permutation is recovered",
        "Fault: 3 neurons (h1, h2, h12) with sign-flipped pre-activation; an explicit rule negates them; validation 0.713 -> 0.998 (original 0.998)",
        "Weights written with closed-form formulas: 4-4-2 parity gets 16/16; 2-4-3 classification gets 100/100 on the test table (metric = classification test)",
        "Same architecture with Adam (10 seeds, untuned): classification test mean 94.7% (73-100), parity mean 84.38%; hand-written 100% on both; see eval.json",
    ],
}

ROUNDS = {
    "r1": {"folder": "round-1-no-material", "id": "equipo-luis--weight-space--fable-{m}"},
    "r2": {"folder": "round-2-with-material", "id": "luis-b--weight-space--fable-{m}"},
}


def read(*parts):
    path = os.path.join(HERE, *parts)
    return open(path, encoding="utf-8").read() if os.path.exists(path) else None


def jread(*parts):
    t = read(*parts)
    return json.loads(t) if t else None


data = {}
for r, cfg in ROUNDS.items():
    data[r] = {}
    for m in ("5-1", "5-2"):
        res = jread(cfg["folder"], "results", cfg["id"].format(m=m) + ".json")
        notes = NOTES_EN[(r, m)]
        assert len(notes) == len(res["eventos"]), (r, m)
        events = [{"time": e["hora"], "milestone": e["hito"], "status": "ok" if e["estado"] == "ok" else "failed",
                   "note": n, "metrics": e["metricas"]} for e, n in zip(res["eventos"], notes)]
        data[r][m] = {
            "events": events,
            "decisions": read(cfg["folder"], f"fable-{m}", "DECISIONS.md"),
            "eval": read(cfg["folder"], f"fable-{m}", "eval.json"),
        }
data["grading"] = jread("round-2-with-material", "organizer", "grading.json")

os.makedirs(os.path.join(HERE, "docs"), exist_ok=True)
with open(os.path.join(HERE, "docs", "data.js"), "w", encoding="utf-8") as fh:
    fh.write("window.DATA = " + json.dumps(data, ensure_ascii=False) + ";\n")
print("docs/data.js ready")
