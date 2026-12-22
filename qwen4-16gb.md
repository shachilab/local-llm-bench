# Qwen4-35B-A3B on a 16GB GPU: Ollama vs Strata

One PC, one evening, the same tasks on both runtimes. The short version: with the default Ollama build most of the model ran on the CPU, while a much smaller quant in Strata was about 5.3 times faster at writing.

**This is not a runtime-only comparison.** The two builds use different quantization (roughly 4-bit vs 2-bit), so the speed gap comes from the quant and the runtime together. I did not separate the two.

| | |
|---|---|
| GPU | NVIDIA RTX 4080, 16GB VRAM |
| CPU / RAM | AMD Ryzen 7 9800X3D / 32GB (about 18GB free before the runs) |
| OS | Windows 11 |
| Context | 65,536 tokens on both |
| Measured | 2026-12-13 |

## Results

| | Ollama 0.40.21, `qwen4:35b-a3b` (Q4_K_M, 36GB) | Strata Terminal 0.1.77, GSQ-RCO IQ2_S (13.4GB) |
|---|---|---|
| Prompt speed (tokens/s) | 1,910 | 5,969 |
| Generation speed (tokens/s) | 67 | 354 |
| Peak GPU memory (MiB, sampled every 5 s) | 15,759 | 14,782 |
| Tool calls (6 tries) | 6/6 | 5/6 |
| Loop tests (3 tries) | 3 finished, 17-54 s | 3 finished, 5-20 s |
| Small coding tasks (3 tasks x 2) | 6/6 | 6/6 |
| Stray Chinese characters in 3 Japanese answers | 2 places | 5 places |

`ollama ps` showed `65%/35% CPU/GPU` for the Ollama build. That split is about where the model sits, not a measure of time spent.

## Read this before you choose

- **The coding sample is tiny.** An earlier run of the same Strata build on 2026-12-08 scored 4/6 on the same tasks, so treat 6/6 as "it can", not "it always does".
- The missed tool call: asked to start a server, the Strata build listed the folder first.
- Asked how to undo a Git commit, the Strata build suggested `git reset --hard` first, which throws away your changes. The Ollama build suggested `--soft` first. Keep a human check on destructive commands.
- If you write in Japanese, the smaller quant leaked more Chinese characters.
- Not tested: a smaller Qwen4 quant in Ollama, other GPUs, or long real-world coding sessions.

Tried it on another 16GB card? Open an issue with your GPU, build and tokens/s, and say whether I may add it here.

---

The full write-up, with the Cline settings and how to switch back, is a book in Japanese: https://zenn.dev/shacikku3/books/qwen4-vram16gb-strata-ollama

License: CC BY 4.0, credit "shachilab / local-llm-bench".
