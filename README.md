# local-llm-bench

How fast do small local models really run on a consumer PC, with a GPU and without one, and what happens when the model doesn't fit in VRAM?

This repo is a small, honest set of measurements from one machine. Every number below comes from [`benchmarks.csv`](benchmarks.csv), and the charts are drawn from that file by [`make_charts.py`](make_charts.py). Nothing is estimated or extrapolated.

![Generation speed by model, GPU vs CPU: gemma3:1b 216.9 / 61.7 / 62.2 tokens/s, llama3.2:3b 189.7 / 27.3 / 27.3, qwen3.5:2b 170.4 / 27.7 / 28.1, gemma3:4b 142 / 21.5 / 21.7, qwen3.5:4b 132.1 / 19.3 / 19.8, qwen3.5:9b 96.4 / 11.2 / 11, gemma4:12b-it-q8_0 40.5-43.5 / 4.6 / 4.6 (GPU / CPU 8 cores / CPU 4 threads)](charts/speed-by-model.png)

**New (December 2026):** [Qwen4-35B-A3B on a 16GB GPU, Ollama vs Strata](qwen4-16gb.md)

## The machine

| | |
|---|---|
| CPU | AMD Ryzen 7 9800X3D (8 cores) |
| RAM | 32GB |
| GPU | NVIDIA RTX 4080, 16GB VRAM |
| Runtime | Ollama 0.32.6 |
| Measured | 2026-10-04 and 2026-10-05 |

## What the profiles mean

| profile | What ran |
|---|---|
| `gpu` | The whole model on the RTX 4080 (full offload) |
| `cpu` | CPU only, 8 cores |
| `lowspec` | CPU only, limited to 4 threads. A rough stand-in for a weaker PC, **not** a real low-end machine |
| `vram12` / `vram8` | The same RTX 4080 with usable VRAM capped to 12GB / 8GB. The part of the model that doesn't fit runs on the CPU (partial offload) |

## Results

Generation speed is how fast the model writes its answer. Prompt speed is how fast it reads your input. Both are in tokens per second; higher is faster.

### Generation speed (tokens/s)

| model | size (GB) | gpu | cpu | lowspec |
|---|---|---|---|---|
| gemma3:1b | 0.87 | 216.9 | 61.7 | 62.2 |
| llama3.2:3b | 2.34 | 189.7 | 27.3 | 27.3 |
| qwen3.5:2b | 2.34 | 170.4 | 27.7 | 28.1 |
| gemma3:4b | 2.8 | 142.0 | 21.5 | 21.7 |
| qwen3.5:4b | 3.07 | 132.1 | 19.3 | 19.8 |
| qwen3.5:9b | 6.01 | 96.4 | 11.2 | 11.0 |
| gemma4:12b-it-q8_0 | 14.2 | 40.5 / 43.5 | 4.6 / 4.6 | 4.6 / 4.6 |

Size is `model_size_gb` from the CPU run. gemma4:12b was measured twice on each profile; both runs are shown.

### When the model doesn't fit: gemma4:12b-it-q8_0

![gemma4:12b generation speed by usable VRAM: 16GB 40.5-43.5 tokens/s, 12GB equivalent 17.2, 8GB equivalent 8.2, CPU only 4.6](charts/vram-gemma4-12b.png)

| profile | VRAM used (GB) | generation (tokens/s) | prompt (tokens/s) |
|---|---|---|---|
| gpu (16GB) | 13.12 | 40.5 / 43.5 | 106.3 / 140.0 |
| vram12 | 10.89 | 17.2 | 192.0 |
| vram8 | 7.18 | 8.2 | 82.3 |
| cpu | 0.0 | 4.6 / 4.6 | 71.6 / 72.0 |

With 12GB the model writes at well under half the full-GPU speed (17.2 vs 40.5-43.5), and 8GB halves it again (8.2).

### Prompt speed (tokens/s)

| model | gpu | cpu | lowspec |
|---|---|---|---|
| gemma3:1b | 594.0 | 804.4 | 803.6 |
| llama3.2:3b | 827.8 | 1549.2 | 1544.5 |
| qwen3.5:2b | 366.5 | 611.9 | 657.8 |
| gemma3:4b | 539.2 | 334.0 | 335.9 |
| qwen3.5:4b | 193.9 | 483.0 | 482.6 |
| qwen3.5:9b | 159.7 | 288.5 | 276.1 |

gemma4:12b is in the table above. In these runs the CPU-only prompt speed came out higher than the GPU one for every model except gemma3:4b and gemma4:12b. We haven't dug into why, so treat it as a measurement, not a rule.

## Will it run on your GPU?

A rule of thumb from these numbers, not a promise (we measured one GPU, and capped its VRAM to imitate smaller cards):

- **The model fits in VRAM with room to spare** (size well under your VRAM): expect it to be fast. Every model up to 6GB ran at roughly 96-217 tokens/s here.
- **The model is bigger than your VRAM**: the overflow runs on the CPU and speed drops hard. A ~14GB model went from 40.5-43.5 to 17.2 tokens/s with 12GB, and 8.2 with 8GB.
- **No GPU**: small models (1-4B) are still usable on a modern 8-core CPU, around 19-62 tokens/s here. A 12B model at 4.6 tokens/s is slow for interactive work.

Your numbers will differ with a different GPU, CPU, memory, Ollama version, quantization, prompt and context length.

## How it was measured

Each row is one run on the machine above, with Ollama reporting the speeds. The CSV columns:

| column | meaning |
|---|---|
| `measured_at` | local time of the run |
| `model` | Ollama model tag |
| `profile` / `profile_description` | see "What the profiles mean" |
| `gen_tokens_per_sec` | generation speed |
| `prompt_tokens_per_sec` | prompt (input) speed |
| `load_sec` | seconds to load the model |
| `model_size_gb` | model size as loaded |
| `vram_used_gb` | VRAM used (0.0 = CPU only) |
| `ollama_version` | Ollama version |

The benchmark script is not included in this repo; only the results are.

## Charts

```sh
pip install pillow
python make_charts.py
```

This redraws `charts/*.png` from `benchmarks.csv`. Axes start at zero, and only generation speed is plotted, one measure per chart.

## Tests

```sh
node --test tests/*.test.mjs
```

No dependencies. They check that every table and number in both READMEs matches `benchmarks.csv`.

## More

- The same numbers on our blog: https://shachiku-tech-lab.dev/en/bench
- **agent-guard-lite**: a free hook that stops risky commands from AI coding agents (Cline, Claude Code). https://github.com/shachilab/agent-guard-lite
- A book on setting up a local AI coding environment (in Japanese), on Zenn. https://zenn.dev/shacikku3/books/local-ai-coding
- **Cline Rules & CLAUDE.md Templates** ($4): copy-paste rule files for Cline, CLAUDE.md templates, and a safe settings cheat sheet. https://shachilab.gumroad.com/l/templates-en

## License

The data (`benchmarks.csv`) and the charts are [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): use them anywhere, credit "shachilab / local-llm-bench". The script is MIT. See [LICENSE](LICENSE).
