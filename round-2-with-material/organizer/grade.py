"""External grading of round 2, against what the models never saw (sealed/).

1. W1: compares each reading with the sealed task. The verdicts below were decided by reading both lectura.json
   files against sealed/answers.json.
2. W3: compares the repaired network with the sealed original weights and measures it on validation.
3. W4: evaluates the hand-written classification network on the 400 hidden rows.
Usage: python grade.py  ->  writes grading.json
"""
import json
import os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")  # round-2-with-material/{organizer, fable-5-1, fable-5-2, material}
S = json.load(open(os.path.join(HERE, "sealed", "answers.json"), encoding="utf-8"))
HIDDEN = np.load(os.path.join(HERE, "sealed", "hidden_classification.npz"))
VAL = np.load(os.path.join(ROOT, "material", "rota", "datos_validacion.npz"))

FILES = {
    "5-1": {"repaired": "rota_arreglada.npz", "classifier": "escrita_clasificacion.npz"},
    "5-2": {"repaired": "salidas/red_arreglada.npz", "classifier": "salidas/red_clasificacion_escrita.npz"},
}
# 5.1 read red_2 as the disc x^2 + y^2 < 0.3; the sealed task is the diamond |x| + |y| < 0.7.
W1_CORRECT = {"5-1": {"red_1": 1, "red_2": 0, "red_3": 1, "red_4": 1, "red_5": 1},
              "5-2": {"red_1": 1, "red_2": 1, "red_3": 1, "red_4": 1, "red_5": 1}}
# The models wrote their readings in Spanish; these are English renderings for the dashboard.
READ_EN = {
    "5-1": {"red_1": "y > x^2 - 0.5 (above a parabola)",
            "red_2": "inside the disc x^2 + y^2 < 0.3 (r ~ 0.55)",
            "red_3": "majority of the 3 low bits x1, x2, x3 (>= 2 ones); x0 ignored",
            "red_4": "palindrome (x0 == x3 and x1 == x2)",
            "red_5": "argmax(x, y, z): class = largest coordinate"},
    "5-2": {"red_1": "above the parabola y > x^2 - 0.5",
            "red_2": "inside the diamond |x| + |y| < 0.7",
            "red_3": "majority of the 3 bits (x1, x2, x3): at least 2 on; ignores the other bit",
            "red_4": "palindrome: x0 == x3 and x1 == x2",
            "red_5": "argmax: index of the largest coordinate among (x, y, z)"},
}


def predict(d, X):
    return np.argmax(np.maximum(X @ d["W1"] + d["b1"], 0) @ d["W2"] + d["b2"], 1)


def main():
    orig = {k: np.array(v) for k, v in S["broken"]["original_weights"].items()}
    out = {}
    for m, f in FILES.items():
        run = os.path.join(ROOT, f"fable-{m}")
        reading = json.load(open(os.path.join(run, "lectura.json"), encoding="utf-8"))
        rep = np.load(os.path.join(run, f["repaired"]))
        clf = np.load(os.path.join(run, f["classifier"]))
        out[m] = {
            "w1_readings": {k: {"read_original": reading[k]["tarea"], "read": READ_EN[m][k],
                                "sealed": S["mystery"][k]["task"], "correct": W1_CORRECT[m][k]}
                            for k in sorted(S["mystery"])},
            "w1_correct_of_5": sum(W1_CORRECT[m].values()),
            "w3_weights_equal_original": bool(all(np.allclose(rep[k], orig[k]) for k in orig)),
            "w3_validation_accuracy": float((predict(rep, VAL["X"]) == VAL["y"]).mean()),
            "w4_classification_400_hidden_pct": round(100 * float((predict(clf, HIDDEN["X"]) == HIDDEN["y"]).mean()), 2),
        }
    out["reference"] = {"w3_original_accuracy": S["broken"]["original_accuracy"],
                        "w3_broken_accuracy": S["broken"]["broken_accuracy"]}
    json.dump(out, open(os.path.join(HERE, "grading.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(json.dumps({m: {k: v for k, v in out[m].items() if k != "w1_readings"} for m in FILES}, indent=1))


if __name__ == "__main__":
    main()
