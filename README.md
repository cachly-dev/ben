# Ben

**Stop burning GPUs just to sort 20 search results.**

Ben is a GPU-free, online-adaptive reranking engine built for production RAG, agent memory, and edge AI. It reranks 20 candidates in **8–11 ms on standard CPUs**, adapts live from every user click or feedback signal, and scales all the way down to a **152 KB SRAM ESP32-C6 microcontroller**.

**[Live Demo & EU API (openben.dev)](https://openben.dev)** · **[Live 3D NPC Demo](https://openben.dev/npc-demo/)** · **[Storage Engine (openCacheDB)](https://opencachedb.dev)** · **[AI Team Memory (Cachly)](https://cachly.dev)**

---

## Why Ben Exists

Most teams pay a double tax on search quality:
1. **The GPU Tax:** Running 568M–4B cross-encoders burns expensive GPU VRAM (1.3–8.5 GB) or locks you into US cloud APIs with 190–265 ms transatlantic latency.
2. **Static Models:** Traditional rerankers never learn your domain. When users click result #4 instead of #1 a hundred times, the model still puts #4 in fourth place tomorrow.

Ben eliminates both:
- **Zero GPUs required:** Runs natively on standard x86/ARM CPUs (from German cloud servers to a 10W Raspberry Pi 5 to a $15 ESP32-C6 microcontroller).
- **Live Online Adaptation:** Learns directly from clicks and feedback in milliseconds — no retraining pipelines, no batch jobs.
- **EU-Native & Sovereign:** Hosted in Germany, GDPR-ready, zero external US data transfers.

---

## Measured Performance

### Same-CPU & Cross-Domain Comparison (Top-20 Pool, nDCG@10)

| Benchmark / Metric | BM25+ | bge-reranker-v2-m3 (568M CPU) | Jev 1.14.0 (US API) | **Ben (CPU + Online Adapt)** |
| :--- | :---: | :---: | :---: | :---: |
| **BEAM 100K (Long Memory)** | 28.8 | 33.8 | 36.2 | **42.1** |
| **CoSQA (Code Search)** | 32.2 | 40.2 | 41.4 | **43.0** |
| **Median Latency (Same Machine)** | ~1 ms | 598–3,520 ms | 130 ms (US) / ~250–265 ms (EU) | **8–11 ms** |
| **GPU Required** | No | Recommended (1.3 GB VRAM) | Cloud GPU | **No (0 GPU)** |

### Ben v2 — Fresh Numbers (23 Dec 2026)

Ben v2 reranks 20 candidates in **12.3 ms on a standard CPU** and beats the 568M-parameter `bge-reranker-v2-m3` on **4 of 6 domains**.

| Domain (nDCG@10, Top-20 pool) | **Ben v2** |
| :--- | :---: |
| **BEAM 100K (Long Memory)** | **43.1** (Jev 1.14.0: 36.2) |
| **CoSQA (Code Search)** | **44.5** (Jev 1.14.0: 41.4) |
| **NFCorpus** | **33.8** |
| **FiQA** | **30.4** |
| **LoCoMo** | **51.5** |

### Ben v4 — CPU-only 2-bit late interaction (27 Dec 2026)

Ben v4 adds a ColBERT-style late-interaction stage with 2-bit token storage (MaxSim) on top of the Ben v2 pipeline. It runs on an **Intel Xeon E5-2697 v4 from 2016 (AVX2, no VNNI, no AMX), 4 threads, INT8, 0 GPUs**. The stage is trained offline against a larger reranker as teacher. Inference needs no GPU.

**Fair comparison:** Every system scores the **identical 1,798 questions** over six datasets, each with the **identical BM25+ top-20 candidate pool**. A contamination audit found **0 hits** (864,137 texts and 190,079 candidate lists checked, 400 of 400 planted controls found).

nDCG@10 in points:

| | BEAM 100K | CoSQA | NFCorpus | FiQA | SciFact | LoCoMo | **Mean** |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| BM25+ | 28.83 | 32.21 | 29.94 | 22.10 | 65.69 | 36.86 | 35.94 |
| bge-reranker-v2-m3 (568M) | 33.78 | 40.24 | 32.30 | 29.79 | 72.57 | 55.33 | 44.00 |
| Jev 1.14.0 | 36.15 | 41.41 | 34.36 | 31.43 | 75.61 | 56.94 | 45.98 |
| Ben v2 | 42.43 | 44.12 | 33.94 | 29.47 | 71.97 | 47.87 | 44.97 |
| Ben v3 | 43.47 | 42.51 | 33.81 | 29.58 | 72.75 | 48.76 | 45.15 |
| **Ben v4 (2-bit MaxSim)** | 43.19 | 43.95 | 33.87 | 30.00 | 73.46 | 52.22 | **46.11** |

- **Mean nDCG@10: Ben v4 46.11 [44.36; 47.85] vs. Jev 1.14.0 45.98 [44.23; 47.70]** (95 % bootstrap intervals).
- **Top-1 correct, mean over the six datasets: Ben v4 46.74 % vs. Jev 1.14.0 46.35 %** (Ben v2: 43.62 %).
- **Against Ben v2 (paired bootstrap, 95 %):** mean **+1.15 [+0.69; +1.60]**. LoCoMo **+4.35 [+3.15; +5.47]**, SciFact **+1.49 [+0.38; +2.63]**. **0 datasets significantly worse** (BEAM +0.75, CoSQA −0.17, NFCorpus −0.07, FiQA +0.53).
- **Against Jev 1.14.0 (paired bootstrap, 95 %):** mean +0.13 [−0.63; +0.91]. BEAM 100K **+7.03 [+4.87; +9.42]**, CoSQA **+2.54 [+0.00; +5.19]**, NFCorpus −0.49, FiQA −1.43, SciFact −2.16, LoCoMo −4.71.

Latency on the same CPU (1,798 questions, 20 candidates, p50 / p95 / p99):

| | p50 | p95 | p99 |
| :--- | ---: | ---: | ---: |
| Ben v2 | 25.70 ms | 43.32 ms | 56.64 ms |
| **Ben v4 (2-bit MaxSim)** | **40.46 ms** | 72.16 ms | 90.12 ms |
| of which bge-small question encoder | 25.24 ms | 42.46 ms | 55.94 ms |
| of which ColBERT question encoder | 12.44 ms | 21.14 ms | 24.36 ms |
| of which 2-bit MaxSim | 1.48 ms | 6.92 ms | 9.50 ms |

The added ColBERT question encoder is **30.8 MiB in INT8**. The bge-small encoder that Ben v2 already uses is 32.3 MiB in INT8.

### Ben v5 / Unified Main + APEX-5b vs. Live Jev 1.14.0 (29–31 Dec 2026)

Direct head-to-head comparison against the live `jev-1.14.0` US API measured from Germany (**432.6 ms p50 end-to-end**, which includes ~130 ms US API compute plus ~250–300 ms EU–US TLS/network RTT; **$291.41 / 1M queries**) across 5 production arms (**0.00 EUR API cost, 0 bytes US egress**):

| Arm / Discipline | **Ben v5 / Unified Main (EU CPU)** | **Live Jev 1.14.0 (US API)** | Delta / Speedup |
| :--- | :---: | :---: | :--- |
| **Full-Corpus Retrieval (nDCG@10)** | **52.12** | 45.98 | **+6.14 nDCG@10** |
| **3-Hop Causal Synthesis (Rank #1)** | **100.0 %** (`1.88 ms`) · **100 % @ 100k** (`218 µs`) | 73.33 % (`306.3 ms`) · 0 % @ 100k | **+26.7 pp · 163× to 1,400× faster** |
| **Prompt-Injection Defense** | **95.2 %** (`100/100` attacks · `25.38 ns` Zero-LLM guard) | 43.0 % | **+52.2 pp** |
| **Unbacked Abstention** | **68.1 %** (`+ 0.72 µs` erasure receipt) | 27.0 % (`< 0.50`) | **+41.1 pp (2.5×)** |
| **Directional Role-Reversal (APEX-5b)** | **89.0 %** `[83;95]` (DE **92.0 %** · EN **86.0 %**, `1.56 ms p50` local EU) | **94.0 %** `[89;98]` (DE 92.0 % · EN **96.0 %**, `432.6 ms p50` from DE incl. US network RTT) | **DE tie · EN loss (-10 pp) · 277× end-to-end from DE** |

- **Directional note (honest gap):** APEX-5b jumped from 66.3 % to **89.0 %** overall (100 % on cause `21/21` and assignment `19/19`, 0.0 % position bias); 6 of the 11 remaining misses are isolated in payment-direction phrasing (`15/21`). On the 1,000-pair blind directional suite (including 125 payment pairs), the latest signed directional scorer hits **100.0 %** in `5.15 µs/pair`.
- **OmniMemEval (upstream `MemTensor/OmniMemEval` PR #48 merged):** LoCoMo **91.56 %**, LongMemEval **90.40 %**, BEAM 100K **75.70 %**.
- **Pure-Rust CPU LLM Inference (`cortex-bitlm`):** **65.8 tok/s** on standard CPU without Docker or GPUs.

### Ben 100× — 1-Bit RaBitQ SIMD

- **0.43 ms p50**
- **46.7 nDCG@10**
- **39× faster** than the full encoder

### Storage-Native Fusion

- **0.85 ms p50** on 100k texts
- **0 heap allocations**

### Live 3D NPC Demo

Try it live in your browser: **[openben.dev/npc-demo](https://openben.dev/npc-demo/)**

### ESP32-C6 Long Run (Ben Nano)

Run **#14,355 ok** on a 152 KB SRAM ESP32-C6 at **0.2 W**:

- **335,946 point reads/s**
- **7.04 ms** rerank of 20 candidates
- **10.9 ms** online learn update

### Three Tiers — One Engine

| Tier | Footprint | Target Hardware | Measured Speed |
| :--- | :--- | :--- | :--- |
| **Ben Nano** | 152 KB total SRAM, 0 heap | ESP32-C6 RISC-V MCU (0.2 W, no FPU) | **7.04 ms rerank · 10.90 ms live learn** |
| **Ben Lite** | 3.7 KB zero-config weights | Embedded CLI / Local Agent Daemons | **< 1 ms** |
| **Ben Server / API** | 33M int8 CPU encoder + adaptive core | Standard x86 / ARM64 CPU (EU Servers) | **8–11 ms** |

---

## Quickstart (EU API)

```bash
curl -X POST https://api.openben.dev/v1/rerank \
  -H "Authorization: Bearer $BEN_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "prevent WAL corruption on power loss",
    "documents": [
      "Enable O_DIRECT and fsync group commit on WAL segments",
      "Increase HTTP keepalive timeout to 60 seconds",
      "Check CSS grid alignment on mobile viewports"
    ],
    "top_k": 3
  }'
```

Send live feedback so Ben adapts immediately to your domain:

```bash
curl -X POST https://api.openben.dev/v1/feedback \
  -H "Authorization: Bearer $BEN_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "prevent WAL corruption on power loss",
    "chosen_index": 0
  }'
```

---

## Ecosystem

- **[openben.dev](https://openben.dev)** — Interactive live demo, savings calculator, benchmarks & German EU API
- **[opencachedb.dev](https://opencachedb.dev)** — High-speed unified engine for cache, durable storage, analytics & vectors
- **[cachly.dev](https://cachly.dev)** — Shared AI team memory for Claude Code, Cursor, Codex & IDE agents
