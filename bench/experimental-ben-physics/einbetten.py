#!/usr/bin/env python3
"""bge-small in voller Breite fuer `cortex-realbench ben-fusion --physics`.

  python3 -I einbetten.py <modellordner> <ordner mit keys.json> <teil> <teile> [--nur-satz]

Schluessel `q...` sind Fragen, `d...` Texte. Teil k bekommt jeden `teile`-ten Schluessel ab k und schreibt
cls-k.f32 (384 je Text), len-k.u32 (Token je Text), ids-k.i32 (Tokennummern) und tok-k.f16 (384 je Token).
"""
import json, sys
import numpy as np, onnxruntime as ort
from tokenizers import Tokenizer

modell, aus, k, n = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
voll = "--nur-satz" not in sys.argv
VOR = "Represent this sentence for searching relevant passages: "  # Vorspann der Modellkarte
opt = ort.SessionOptions()
opt.intra_op_num_threads = 1
netz = ort.InferenceSession(modell + "/model.onnx", opt, providers=["CPUExecutionProvider"])
tok = Tokenizer.from_file(modell + "/tokenizer.json")
tok.enable_truncation(256)
tok.no_padding()
VOR_N = len(tok.encode(VOR).ids) - 2
einheit = lambda x: x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-9)
keys = json.load(open(aus + "/keys.json", encoding="utf-8"))[k::n]
cls, laenge, nummern = [], [], []
with open(f"{aus}/tok-{k}.f16", "wb") as f:
    for i in range(0, len(keys), 16):
        teil = keys[i : i + 16]
        enc = [tok.encode(VOR + t[1:] if t[0] == "q" else t[1:6001] or "-") for t in teil]
        form = (len(enc), max(len(e.ids) for e in enc))
        ids, maske = np.zeros(form, np.int64), np.zeros(form, np.int64)
        for z, e in enumerate(enc):
            ids[z, : len(e.ids)], maske[z, : len(e.ids)] = e.ids, 1
        y = netz.run(None, {"input_ids": ids, "attention_mask": maske, "token_type_ids": np.zeros_like(ids)})[0]
        for z, (t, e) in enumerate(zip(teil, enc)):
            ab = 1 + (VOR_N if t[0] == "q" else 0)
            cls.append(einheit(y[z, 0]))
            mitte = e.ids[ab:-1]
            nummern.extend(mitte)
            laenge.append(len(mitte))
            if voll:
                f.write(einheit(y[z, ab : len(e.ids) - 1]).astype("<f2").tobytes())
np.array(nummern, "<i4").tofile(f"{aus}/ids-{k}.i32")
np.array(laenge, "<u4").tofile(f"{aus}/len-{k}.u32")
np.array(cls, "<f4").tofile(f"{aus}/cls-{k}.f32")
