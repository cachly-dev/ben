#!/usr/bin/env python3
"""Tabellen fuer REPORT.md aus den Ausgaben von `ben-fusion --physics`, `kopf.py` und `kreuz.py`.

  python3 -I auswerten.py guete <maxsim.jsonl[.gz]> [weitere.jsonl ...] [--jev rangfolgen.jsonl.gz] [--gegen v2] [--strom]
  python3 -I auswerten.py klicks <klicks.jsonl[.gz]> [--jev rangfolgen.jsonl.gz]

`--strom` wertet die Strom-Fragen aus (Wahl), sonst nur die Auswertungsfragen. Intervall: gepaartes Bootstrap,
10 000 Ziehungen, Keim 20261223, 95 %, gezogen werden Gespraeche bzw. Fragen.
"""
import argparse, collections, gzip, json
import numpy as np

NAMEN = {3: "SciFact", 0: "LoCoMo", 6: "NFCorpus", 4: "FiQA", 5: "CoSQA", 1: "BEAM 100K"}
DISC = 1 / np.log2(np.arange(2, 12))


def ndcg(folge, gold, n_gold):
    g = set(gold)
    return 100 * sum(DISC[r] for r, i in enumerate(folge[:10]) if i in g) / DISC[: min(10, n_gold)].sum()


def zeilen_aus(pfad):
    with (gzip.open if pfad.endswith(".gz") else open)(pfad, "rt", encoding="utf-8") as f:
        yield from map(json.loads, f)


def folge(s):
    return sorted(range(len(s)), key=lambda i: (-s[i], i))


def intervall(diff, gruppe, rng):
    """diff je Frage, gruppe je Frage -> Mittel, 2,5 %, 97,5 %."""
    _, g = np.unique(gruppe, return_inverse=True)
    summe, zahl = np.bincount(g, diff), np.bincount(g)
    z = np.concatenate([rng.multinomial(len(summe), np.full(len(summe), 1 / len(summe)), 1000) for _ in range(10)])
    m = z @ summe / (z @ zahl)
    return diff.mean(), *np.percentile(m, [2.5, 97.5])


def zelle(t):
    s = "{:+.1f} [{:+.1f}; {:+.1f}]".format(*t).replace(".", ",").replace("-", "−")
    return f"**{s}**" if t[1] > 0 or t[2] < 0 else s


def tabelle(titel, kopf, zeilen):
    print(f"\n### {titel}\n\n| | " + " | ".join(kopf) + " |\n|---|" + "---:|" * len(kopf))
    for n, z in zeilen:
        print(f"| {n} | " + " | ".join(z) + " |")


def guete(a):
    fragen, arme = {}, collections.defaultdict(dict)
    for pfad in a.dateien:
        for r in zeilen_aus(pfad):
            if r.get("eval", not a.strom) == a.strom:
                continue
            f = fragen.setdefault(r["id"], r)
            gold = [i for i, g in enumerate(f["gold"]) if g]
            for n, s in r["arms"].items():
                arme[n][r["id"]] = ndcg(folge(s), gold, f["n_gold"])
    if a.jev and not a.strom:
        for r in zeilen_aus(a.jev):
            f = fragen[r["id"]]
            assert r["gold"] == [i for i, g in enumerate(f["gold"]) if g], "anderer Pool"
            for n in ("jev_api", "jev_choice", "bge_m3", "jev2_kalt"):
                if n in r["arms"]:
                    arme[n][r["id"]] = ndcg([ord(c) - 97 for c in r["arms"][n]], r["gold"], r["n_gold"])
    je = {d: [i for i, f in fragen.items() if f["ds"] == d] for d in NAMEN}
    rng = np.random.default_rng(20261223)
    voll = lambda n, d: all(i in arme[n] for i in je[d])
    komma = lambda x: f"{x:.1f}".replace(".", ",")
    zeilen = []
    for n in arme:
        w = [np.mean([arme[n][i] for i in je[d]]) if voll(n, d) else None for d in NAMEN]
        zeilen.append((n, [komma(x) if x is not None else "–" for x in w] + ["–" if None in w else komma(np.mean(w))]))
    tabelle("nDCG@10" + (", Strom-Fragen" if a.strom else ""), [*NAMEN.values(), "Mittel"], zeilen)
    for basis in a.gegen.split(","):
        zeilen = []
        for n in arme:
            if n == basis:
                continue
            z, mitte = [], []
            for d in NAMEN:
                if not (voll(n, d) and voll(basis, d)):
                    z.append("–")
                    continue
                diff = np.array([arme[n][i] - arme[basis][i] for i in je[d]])
                t = intervall(diff, [fragen[i]["cluster"] for i in je[d]], rng)
                z.append(zelle(t))
                mitte.append(t[0])
            zeilen.append((n, z + [f"{np.mean(mitte):+.2f}".replace(".", ",").replace("-", "−") if len(mitte) == 6 else "–"]))
        tabelle(f"Differenz zu {basis}, 95-%-Intervall; fett: ohne Null", [*NAMEN.values(), "Mittel"], zeilen)


def klicks(a):
    rows = list(zeilen_aus(a.dateien[0]))
    jev = {}
    if a.jev:
        for r in zeilen_aus(a.jev):
            jev[r["id"]] = ndcg([ord(c) - 97 for c in r["arms"]["jev_api"]], r["gold"], r["n_gold"])
    rng = np.random.default_rng(20261223)
    faelle = [
        ("Fremde Fragen nach 200 Klicks", lambda r: r["last"] == "fremd"),
        ("Andere Fragen derselben Gespräche nach 200 Klicks", lambda r: r["last"] == "gleiches_gespraech"),
        ("Wiederkehrend, alle Anfragen", lambda r: r["last"] == "wieder"),
        ("Wiederkehrend, Anliegen schon gesehen", lambda r: r["last"] == "wieder" and r["again"]),
        ("Wiederkehrend, Anliegen gesehen, Wortlaut neu", lambda r: r["last"] == "wieder" and r["again"] and not r["same_words"]),
        ("Wiederkehrend, Anliegen neu", lambda r: r["last"] == "wieder" and not r["again"]),
        ("Wiederkehrend mit 20 % falschen Klicks, alle Anfragen", lambda r: r["last"] == "wieder_gift"),
    ]
    for titel, passt in faelle:
        on = [r for r in rows if passt(r)]
        ds = [d for d in NAMEN if any(r["ds"] == d for r in on)]
        zeilen, zahl = [], []
        for n in on[0]["arms"]:
            z, m, dm = [], [], []
            for d in ds:
                S = [r for r in on if r["ds"] == d]
                v = np.array([r["arms"][n] for r in S])
                m.append(v.mean())
                t = f"{v.mean():.1f}".replace(".", ",")
                if n != "v2":
                    diff = v - np.array([r["arms"]["v2"] for r in S])
                    i = intervall(diff, [r["cluster"] for r in S], rng)
                    dm.append(i[0])
                    t += "<br>" + zelle(i)
                z.append(t)
            t = f"{np.mean(m):.1f}" + (f"<br>{np.mean(dm):+.2f}" if dm else "")
            zeilen.append((n, z + [t.replace(".", ",").replace("-", "−")]))
        zahl = [str(sum(r["ds"] == d for r in on)) for d in ds]
        zeilen.append(("Anfragen (3 Ströme)", zahl + [str(len(on))]))
        if jev and "wieder" not in on[0]["last"]:
            z = [np.mean([jev[r["id"]] for r in on if r["ds"] == d]) for d in ds]
            zeilen.append(("Jev 1.14.0, ohne Klicks", [f"{x:.1f}".replace(".", ",") for x in [*z, np.mean(z)]]))
        tabelle(titel, [*(NAMEN[d] for d in ds), "Mittel"], zeilen)


ap = argparse.ArgumentParser()
ap.add_argument("was", choices=["guete", "klicks"])
ap.add_argument("dateien", nargs="+")
ap.add_argument("--jev")
ap.add_argument("--gegen", default="v2")
ap.add_argument("--strom", action="store_true")
a = ap.parse_args()
{"guete": guete, "klicks": klicks}[a.was](a)
