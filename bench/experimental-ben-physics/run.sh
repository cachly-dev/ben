#!/usr/bin/env bash
# Versuch `experimental-ben-physics` von Grund auf: Daten, Pool, Vektoren, H1 bis H3, Tabellen.
#
#   bench/experimental-ben-physics/run.sh <arbeitsordner ausserhalb des Repos> <rangfolgen.jsonl.gz>
#
# Das zweite Argument sind die Rangfolgen von Jev 1.14.0 und bge-reranker-v2-m3 aus PR #1925
# (bench/jev-fair/ergebnisse/rangfolgen.jsonl.gz). Kein Aufruf der Jev-API.
# Braucht cargo, curl, python3 mit onnxruntime numpy pyarrow tokenizers==0.22.1 jax optax (PY=...), 16 GB RAM, 8 GB Platz.
# Auf 4 vCPU rund eine Stunde, davon die Haelfte fuer das Einbetten. Die Schritte liefen fuer den Bericht einzeln.
set -euo pipefail
W=$(realpath "${1:?Arbeitsordner angeben}")
JEV=$(realpath "${2:?rangfolgen.jsonl.gz aus PR 1925 angeben}")
B=$(cd "$(dirname "$0")" && pwd)
CR=$B/../../cortex-rs
PY=${PY:-python3}
HF=https://huggingface.co
mkdir -p "$W"/{scifact,fiqa,cosqa,nfcorpus,bge,tiny,mini2}
# Quellen und Pruefsummen der Datensaetze stehen nur einmal, in ben_v1.sh; hier laufen genau deren `get`-Zeilen.
eval "$(sed -n '/^get() /,/^echo "79fa87e9/p' "$CR/realbench/scripts/ben_v1.sh" | sed "s#^HF=.*##; s#\$HF/\$1#$HF/datasets/\$1#")"
hol() { # sha256 ziel pfad
  [ -f "$W/$2" ] || curl -sfL --retry 3 -o "$W/$2" "$HF/$3"
  echo "$1  $W/$2" | sha256sum -c --quiet
}
hol c0519be25907005ba873c927c50877471d550873039d96c041554d0075a78ace beam100k.parquet datasets/Mohammadta/BEAM/resolve/main/data/100K-00000-of-00001.parquet
hol d6f21ea9d60a0d56f34a05b609c79c88a451d2ae03597821ea3d5a9678c3a442 lme.json datasets/xiaowu0162/longmemeval-cleaned/resolve/main/longmemeval_s_cleaned.json
hol 828e1496d7fabb79cfa4dcd84fa38625c0d3d21da474a00f08db0f559940cf35 bge/model.onnx BAAI/bge-small-en-v1.5/resolve/main/onnx/model.onnx
hol d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66 bge/tokenizer.json BAAI/bge-small-en-v1.5/resolve/main/tokenizer.json
hol 7497b40504d425ef6482693039690106dca4f1f8d88fb5c4aedd63e73ed6ef68 tiny/model_qint8_avx512_vnni.onnx cross-encoder/ms-marco-TinyBERT-L2-v2/resolve/main/onnx/model_qint8_avx512_vnni.onnx
hol 09fb2faaa61c554136314e6e4476f330638a5b157f1f7715cfe7aa319164b212 mini2/model_qint8_avx512_vnni.onnx cross-encoder/ms-marco-MiniLM-L2-v2/resolve/main/onnx/model_qint8_avx512_vnni.onnx
for m in tiny mini2; do cp "$W/bge/tokenizer.json" "$W/$m/"; done # gleicher Wortschatz, gleiche Datei

"$PY" -I "$CR/realbench/scripts/prepare_beir.py" "$W" "$W/beir.json" "$B/groessen.json"
"$PY" -I "$CR/realbench/scripts/prepare_hf.py" beam-retrieval "$W/beam100k.parquet" "$W/beam.json"
(cd "$CR" && cargo build --release -q -p cortex-realbench --features experimental-ben-physics)
BIN=("${CARGO_TARGET_DIR:-$CR/target}/release/cortex-realbench" ben-fusion --locomo "$W/locomo10.json" --lme "$W/lme.json"
  --beam "$W/beam.json" --beir "$W/beir.json" --physics)
"${BIN[@]}" pool --aus "$W"
vier() { # je Teil ein Prozess; scheitert einer, bricht alles ab
  local p=() i
  for i in 0 1 2 3; do "$@" "$i" & p+=($!); done
  for i in "${p[@]}"; do wait "$i"; done
}
satz() { "$PY" -I "$B/einbetten.py" "$W/bge" "$W/emb" "$1" 4; }
neu() { "$PY" -I "$B/einbetten.py" "$W/bge" "$W/emb-neu" "$1" 4 --nur-satz; }
[ -f "$W/emb/cls-3.f32" ] || vier satz
[ -f "$W/emb-neu/cls-3.f32" ] || vier neu

# H1
"${BIN[@]}" maxsim --emb "$W/emb" --aus "$W/maxsim.jsonl"
# H2
for M in tiny mini2; do
  kreuz() { "$PY" -I "$B/kreuz.py" punkte "$W/$M" "$W/pool.jsonl" "$W/kreuz-$M-$1.jsonl" 256 "$1/4"; }
  vier kreuz
done
"$PY" -I "$B/kopf.py" vorbereiten "$W" "$W/maxsim.jsonl"
"$PY" -I "$B/kopf.py" lernen "$W" "$W/kopf.jsonl" 4 0.5 1.0
liste() { printf '%s,' "$W/kreuz-$1"-?.jsonl | sed 's/,$//'; }
"$PY" -I "$B/mischen.py" "$W/maxsim.jsonl" "$W/misch.jsonl" --art "tiny=$(liste tiny)" "mini2=$(liste mini2)" "kopf=$W/kopf.jsonl"
for M in tiny mini2; do for L in 64 128 256; do "$PY" -I "$B/kreuz.py" zeit "$W/$M" "$W/pool.jsonl" "$W/maxsim.jsonl" "$L"; done; done
# H3
"${BIN[@]}" klicks --emb "$W/emb" --wahl > "$W/wahl.md"
"${BIN[@]}" klicks --emb "$W/emb" --aus "$W/klicks.jsonl"

"$PY" -I "$B/auswerten.py" guete "$W/maxsim.jsonl" "$W/misch.jsonl" --jev "$JEV" --gegen v2,f32,jev_api > "$W/guete.md"
"$PY" -I "$B/auswerten.py" klicks "$W/klicks.jsonl" --jev "$JEV" > "$W/klicks.md"
echo "Tabellen: $W/guete.md, $W/klicks.md, $W/wahl.md"
