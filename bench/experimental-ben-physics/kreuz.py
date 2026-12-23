#!/usr/bin/env python3
"""H2b: fertiger 2-Schicht-Cross-Encoder in int8, addiert auf Ben v2 fuer dessen beste zehn.

  python3 -I kreuz.py punkte <modellordner> <pool.jsonl> <aus.jsonl> <laenge> <teil>/<teile>
  python3 -I kreuz.py zeit   <modellordner> <pool.jsonl> <maxsim.jsonl> <laenge>
"""
import json, sys, time
import numpy as np, onnxruntime as ort
from tokenizers import Tokenizer

was, modell, pool = sys.argv[1:4]
laenge = int(sys.argv[5])
opt = ort.SessionOptions()
opt.intra_op_num_threads = 1
netz = ort.InferenceSession(modell + "/model_qint8_avx512_vnni.onnx", opt, providers=["CPUExecutionProvider"])
felder = [i.name for i in netz.get_inputs()]
tok = Tokenizer.from_file(modell + "/tokenizer.json")
tok.enable_truncation(laenge, strategy="only_second")
tok.no_padding()


def punkte(q, texte):
    enc = tok.encode_batch([(q[:600], t[:4000] or "-") for t in texte])
    n = max(len(e.ids) for e in enc)
    ein = {k: np.zeros((len(enc), n), np.int64) for k in ("input_ids", "attention_mask", "token_type_ids")}
    for z, e in enumerate(enc):
        for k, v in (("input_ids", e.ids), ("attention_mask", e.attention_mask), ("token_type_ids", e.type_ids)):
            ein[k][z, : len(v)] = v
    return netz.run(None, {f: ein[f] for f in felder})[0][:, 0]


zeilen = (json.loads(l) for l in open(pool, encoding="utf-8"))
if was == "punkte":
    k, n = map(int, sys.argv[6].split("/"))
    with open(sys.argv[4], "w") as f:
        for i, r in enumerate(r for r in zeilen if r["ds"] != 2):
            if i % n == k:
                f.write(json.dumps({"id": r["id"], "s": [round(float(x), 4) for x in punkte(r["q"], r["texts"])]}) + "\n")
else:
    v2 = {r["id"]: r["arms"]["v2"] for r in map(json.loads, open(sys.argv[4])) if r["eval"]}
    ms = []
    for r in [r for r in zeilen if r["eval"]][::4]:
        s = v2[r["id"]]
        oben = [r["texts"][i] for i in sorted(range(len(s)), key=lambda i: -s[i])[:10]]
        t = time.perf_counter()
        punkte(r["q"], oben)
        ms.append((time.perf_counter() - t) * 1e3)
    print(f"{modell.split('/')[-1]}, {laenge} Token, 10 Texte, ein Thread: p50 {np.median(ms):.2f} ms, p99 {np.percentile(ms, 99):.2f} ms, n = {len(ms)}")
