#!/usr/bin/env python3
"""Addiert einen Kreuzscorer auf Ben v2: `v2 + w · Punkte`, nur fuer die besten zehn von Ben v2.

  python3 -I mischen.py <maxsim.jsonl> <aus.jsonl> [--art] <name>=<punkte.jsonl>[,<punkte2.jsonl>...] ...

`w` je Platz aus den Strom-Fragen der ANDEREN fuenf Plaetze (jeder Platz zaehlt gleich viel). Mit `--art` nur aus Plaetzen
derselben Art, Chat oder Dokumente: das weiss ein Bestand auch ohne Urteile.
"""
import collections, json, sys
import numpy as np

rows = [json.loads(l) for l in open(sys.argv[1], encoding="utf-8")]
DISC = 1 / np.log2(np.arange(2, 12))
W = [0, 0.02, 0.05, 0.1, 0.15, 0.2, 0.3, 0.5, 0.75, 1, 1.5]


def neu(v2, s, w):
    v2, s = np.array(v2), np.array(s)
    o = np.argsort(-v2, kind="stable")
    oben = o[:10]
    p = v2[oben] + w * s[oben]
    folge = np.concatenate([oben[np.argsort(-p, kind="stable")], o[10:]])
    aus = np.empty(len(v2))
    aus[folge] = -np.arange(len(v2))
    return aus, folge[:10]


arme = collections.defaultdict(dict)
art = "--art" in sys.argv
chat = lambda d: d in (0, 1)
for arg in (x for x in sys.argv[3:] if x != "--art"):
    name, dateien = arg.split("=")
    punkte = {}
    for d in dateien.split(","):
        for l in open(d):
            r = json.loads(l)
            punkte[r["id"]] = r["s"]
    guete = collections.defaultdict(lambda: np.zeros(len(W)))
    zahl = collections.Counter()
    for r in rows:
        if r["eval"]:
            continue
        g = np.array(r["gold"], float)
        ideal = DISC[: min(10, r["n_gold"])].sum()
        for i, w in enumerate(W):
            f = neu(r["arms"]["v2"], punkte[r["id"]], w)[1]
            guete[r["ds"]][i] += 100 * (g[f] * DISC[: len(f)]).sum() / ideal
        zahl[r["ds"]] += 1
    for d in guete:
        guete[d] /= zahl[d]
        guete[d] -= guete[d][0].copy()
    print(f"{name}: Gewinn auf Strom-Fragen je Gewicht {W}")
    wahl = {}
    for d in guete:
        rest = np.mean([guete[e] for e in guete if e != d and not (art and chat(e) != chat(d))], 0)
        wahl[d] = W[int(rest.argmax())]
        print(f"  Platz {d}: gewaehlt {wahl[d]}, bestes im Nachhinein {W[int(guete[d].argmax())]};", " ".join(f"{x:+.2f}" for x in guete[d]))
    for r in rows:
        arme[r["id"]]["v2_" + name] = neu(r["arms"]["v2"], punkte[r["id"]], wahl[r["ds"]])[0].tolist()
with open(sys.argv[2], "w") as f:
    for r in rows:
        f.write(json.dumps({**{k: r[k] for k in ("id", "ds", "eval", "cluster", "gold", "n_gold")}, "arms": arme[r["id"]]}) + "\n")
