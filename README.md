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
