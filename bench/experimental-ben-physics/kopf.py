#!/usr/bin/env python3
"""H2a: kleiner Kreuzkopf ueber eingefrorenen bge-small-Token, gelernt als Zusatz auf Ben v2.

  python3 -I kopf.py vorbereiten <ordner> <maxsim.jsonl>      waehlt 12 Frage- und 16 Texttoken je Paar
  python3 -I kopf.py lernen <ordner> <aus.jsonl> [runden] [behalten] [abzug]     je Platz ein Modell, das ihn nie gesehen hat
  python3 -I kopf.py zeit <ordner>

<ordner>: pool.jsonl und emb/ aus `einbetten.py`. Vom ganzen Text bleiben die 16 Token, die irgendeinem
Fragetoken am naechsten sind. Der Kopf: Projektion auf 32, eine Kreuz-Aufmerksamkeit, Vergleich je Fragetoken, Summe.
"""
import json, sys, time
import numpy as np

was, W = sys.argv[1], sys.argv[2]
NQ, ND, DIM, H = 12, 16, 384, 32
PLAETZE = [0, 1, 3, 4, 5, 6]

if was == "vorbereiten":
    keys = json.load(open(W + "/emb/keys.json", encoding="utf-8"))
    n = 4
    teile = []
    for k in range(n):
        l = np.fromfile(f"{W}/emb/len-{k}.u32", "<u4").astype(np.int64)
        teile.append((np.concatenate([[0], np.cumsum(l)]), np.memmap(f"{W}/emb/tok-{k}.f16", "<f2", "r").reshape(-1, DIM),
                      np.fromfile(f"{W}/emb/ids-{k}.i32", "<i4")))
    wo = {k: i for i, k in enumerate(keys)}
    def hole(key):
        i = wo[key]
        e, t, ids = teile[i % n]
        a, b = e[i // n], e[i // n + 1]
        return np.asarray(t[a:b], np.float32), ids[a:b]
    df = np.zeros(30522)
    for i, k in enumerate(keys):
        if k[0] == "d":
            e, _, ids = teile[i % n]
            df[np.unique(ids[e[i // n] : e[i // n + 1]])] += 1
    idf = np.log(1 + len(keys) / (1 + df))
    v2 = {r["id"]: r["arms"]["v2"] for r in map(json.loads, open(sys.argv[3]))}
    zeilen = [r for r in map(json.loads, open(W + "/pool.jsonl", encoding="utf-8")) if r["ds"] in PLAETZE]
    m = len(zeilen)
    Q = np.lib.format.open_memmap(W + "/kopf-q.npy", "w+", np.float16, (m, NQ, DIM))
    D = np.lib.format.open_memmap(W + "/kopf-d.npy", "w+", np.float16, (m, 20, ND, DIM))
    wq, md = np.zeros((m, NQ), np.float32), np.zeros((m, 20, ND), bool)
    s0, gold, da = np.zeros((m, 20), np.float32), np.zeros((m, 20), np.float32), np.zeros((m, 20), bool)
    for i, r in enumerate(zeilen):
        q, ids = hole("q" + r["q"])
        o = np.sort(np.argsort(-idf[ids], kind="stable")[:NQ])
        q = q[o]
        Q[i, : len(o)], wq[i, : len(o)] = q, idf[ids[o]]
        for j, t in enumerate(r["texts"]):
            d, _ = hole("d" + t)
            if len(d) and len(q):
                p = np.sort(np.argsort(-(d @ q.T).max(1), kind="stable")[:ND])
                D[i, j, : len(p)], md[i, j, : len(p)] = d[p], True
        k = len(r["texts"])
        s0[i, :k], gold[i, :k], da[i, :k] = v2[r["id"]], r["gold"], True
    np.savez(W + "/kopf-rest.npz", wq=wq, md=md, s0=s0, gold=gold, da=da, ds=[r["ds"] for r in zeilen],
             eval=[r["eval"] for r in zeilen], id=[r["id"] for r in zeilen])
    print(m, "Fragen vorbereitet")
    sys.exit()



import jax, jax.numpy as jnp, optax


# Iteration 1: 0,8 und 0,05. Iteration 2, stark gebremst: 0,5 und 1,0.
BEHALTEN = float(sys.argv[5]) if len(sys.argv) > 5 else 0.8
ABZUG = float(sys.argv[6]) if len(sys.argv) > 6 else 0.05


def anfang(key):
    k = jax.random.split(key, 6)
    g = lambda k, a, b, s=1.0: jax.random.normal(k, (a, b)) * s / np.sqrt(a)
    return {"p": g(k[0], DIM, H), "a": jnp.eye(H) * 4.0, "v": g(k[1], H, H), "m1": g(k[2], 3 * H + 3, H), "b1": jnp.zeros(H),
            "m2": g(k[3], H, 1, 0.1), "aus": g(k[4], 5, 1, 0.1), "k": jnp.zeros(())}


def kopf(p, q, d, wq, md, tropfen=None):
    """q [B,NQ,DIM], d [B,20,ND,DIM] -> Zusatz [B,20]"""
    cos = jnp.einsum("bqe,bnde->bnqd", q, d) - 10.0 * (1 - md[:, :, None, :])
    a, b = q @ p["p"], d @ p["p"]
    a, b = (x / jnp.sqrt(jnp.square(x).sum(-1, keepdims=True) + 1e-6) for x in (a, b))  # auch bei leeren Plaetzen ableitbar
    w = jax.nn.softmax(jnp.einsum("bqe,ef,bndf->bnqd", a, p["a"], b) - 30.0 * (1 - md[:, :, None, :]), -1)
    c = jnp.einsum("bnqd,bnde->bnqe", w, b @ p["v"])
    a = jnp.broadcast_to(a[:, None], c.shape)
    best = cos.max(-1)
    rest = jnp.stack([best, (w * cos).sum(-1), jnp.broadcast_to(wq[:, None] / 10, best.shape)], -1)
    x = jnp.concatenate([a * c, jnp.abs(a - c), a, rest], -1)
    if tropfen is not None:
        x = x * jax.random.bernoulli(tropfen, BEHALTEN, x.shape) / BEHALTEN
    y = (jax.nn.gelu(x @ p["m1"] + p["b1"]) @ p["m2"])[..., 0]
    g = wq / (wq.sum(-1, keepdims=True) + 1e-6)
    g = g[:, None]
    mit = jnp.where(g > 0, best, 1.0)
    z = jnp.stack([(y * g).sum(-1), (best * g).sum(-1), mit.min(-1), (g * (best > 0.8)).sum(-1), (g * jnp.square(best)).sum(-1)], -1)
    return (z @ p["aus"])[..., 0]


if was == "zeit":
    # Texttoken kommen hier unprojiziert herein; ihre Projektion koennte schon beim Schreiben geschehen.
    p = anfang(jax.random.PRNGKey(0))
    r = np.load(W + "/kopf-rest.npz")
    Q, D = np.load(W + "/kopf-q.npy", mmap_mode="r"), np.load(W + "/kopf-d.npy", mmap_mode="r")
    f = jax.jit(kopf)
    ms = []
    for i in np.where(r["eval"])[0][::4]:
        x = [np.asarray(v[i : i + 1], np.float32) for v in (Q, D, r["wq"], r["md"])]
        t = time.perf_counter()
        f(p, *x).block_until_ready()
        ms.append((time.perf_counter() - t) * 1e3)
    ms = ms[5:]  # Uebersetzen und Anlauf
    mac = 20 * NQ * ND * DIM + NQ * DIM * H + 20 * ND * DIM * H + 20 * (2 * NQ * ND * H + ND * H * H + NQ * (3 * H + 3) * H)
    print(f"{sum(x.size for x in jax.tree.leaves(p))} Gewichte, {mac / 1e6:.1f} Mio. Multiplikationen je Frage; "
          f"p50 {np.median(ms):.2f} ms, p99 {np.percentile(ms, 99):.2f} ms ohne Token-Auswahl")
    sys.exit()

aus, runden = sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 6
r = np.load(W + "/kopf-rest.npz")
Q, D = np.load(W + "/kopf-q.npy", mmap_mode="r"), np.load(W + "/kopf-d.npy", mmap_mode="r")
wq, md, s0, gold, da, ds, ev, ids = (r[k] for k in ("wq", "md", "s0", "gold", "da", "ds", "eval", "id"))
holen = lambda i: (jnp.asarray(Q[i], jnp.float32), jnp.asarray(D[i], jnp.float32), wq[i], md[i].astype(np.float32))


def verlust(p, x, s, g, m, w, key):
    z = s + kopf(p, *x, tropfen=key)
    lp = jax.nn.log_softmax(jnp.where(m, z, -1e9), -1)
    return -(w * (g * lp).sum(-1) / jnp.maximum(g.sum(-1), 1)).sum() / w.sum()


vorhersage = jax.jit(lambda p, x: kopf(p, *x))
with open(aus, "w") as f:
    for platz in PLAETZE:
        lern = np.where((ds != platz) & (gold.sum(1) > 0))[0]
        je = {d: (ds[lern] == d).sum() for d in PLAETZE}
        w = np.array([400 / je[d] for d in ds[lern]], np.float32)
        rng = np.random.default_rng(1)
        p = anfang(jax.random.PRNGKey(1))
        n = len(lern) // 32 * runden
        opt = optax.adamw(optax.cosine_decay_schedule(2e-3, n), weight_decay=ABZUG)
        st = opt.init(p)

        @jax.jit
        def schritt(p, st, x, s, g, m, w, key):
            v, d = jax.value_and_grad(verlust)(p, x, s, g, m, w, key)
            u, st = opt.update(d, st, p)
            return optax.apply_updates(p, u), st, v

        t0, k = time.time(), jax.random.PRNGKey(2)
        for _ in range(runden):
            o = rng.permutation(len(lern))
            werte = []
            for a in range(0, len(o) - 31, 32):
                i = np.sort(o[a : a + 32])
                k, k1 = jax.random.split(k)
                j = lern[i]
                p, st, v = schritt(p, st, holen(j), s0[j], gold[j], da[j], w[i], k1)
                werte.append(float(v))
        mein = np.where(ds == platz)[0]
        for a in range(0, len(mein), 64):
            j = mein[a : a + 64]
            z = np.asarray(vorhersage(p, holen(j)))
            for q, i in enumerate(j):
                m = da[i]
                f.write(json.dumps({"id": str(ids[i]), "s": [round(float(v), 4) for v in z[q][m]]}) + "\n")
        print(platz, f"Verlust {np.mean(werte):.3f}, {time.time() - t0:.0f} s", flush=True)
