"""Draw the charts in charts/ from benchmarks.csv.

Usage: python make_charts.py            (needs Pillow: pip install pillow)
Every number on a chart comes straight from benchmarks.csv. Axes start at 0,
and only generation speed (tokens/s) is plotted - one measure per axis.
"""
import csv
import os
import sys
from collections import defaultdict
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_CANDIDATES = [
    "/usr/share/fonts/opentype/inter/Inter-{w}.otf",
    "C:/Windows/Fonts/segoeui{ws}.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans{wd}.ttf",
]
S = 2  # draw at 2x, then shrink

SURFACE = (252, 252, 251)  # #fcfcfb
TEXT_1 = (11, 11, 11)
TEXT_2 = (82, 81, 78)
GRID = (226, 225, 220)
# categorical slots 1-3 in fixed order (validated palette); every bar is labeled
SERIES = {"gpu": (42, 120, 214), "cpu": (235, 104, 52), "lowspec": (27, 175, 122)}
SERIES_NAME = {"gpu": "GPU (RTX 4080 16GB)", "cpu": "CPU only (8 cores)", "lowspec": "CPU, 4 threads"}
MODEL_ORDER = ["gemma3:1b", "llama3.2:3b", "qwen3.5:2b", "gemma3:4b", "qwen3.5:4b", "qwen3.5:9b", "gemma4:12b-it-q8_0"]
VRAM_ORDER = [("gpu", "16GB (all on GPU)"), ("vram12", "12GB equivalent"), ("vram8", "8GB equivalent"), ("cpu", "CPU only")]


def font(size, bold=False):
    for pat in FONT_CANDIDATES:
        path = pat.format(w="Bold" if bold else "Regular", ws="b" if bold else "", wd="-Bold" if bold else "")
        if os.path.exists(path):
            return ImageFont.truetype(path, size * S)
    sys.exit("no usable font found - edit FONT_CANDIDATES")


def load():
    runs = defaultdict(list)
    with open(os.path.join(HERE, "benchmarks.csv"), newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            runs[(row["model"], row["profile"])].append(float(row["gen_tokens_per_sec"]))
    return runs


def fmt(vals):
    lo, hi = min(vals), max(vals)
    return f"{lo:g}" if lo == hi else f"{lo:g}-{hi:g}"


def bar(d, x0, x1, y0, y1, color):
    # square at the baseline, 4px rounded data-end
    r = 4 * S
    if x1 - x0 <= 2 * r:
        d.rectangle([x0, y0, max(x1, x0 + S), y1], fill=color)
        return
    d.rectangle([x0, y0, x1 - r, y1], fill=color)
    d.rounded_rectangle([x1 - 2 * r, y0, x1, y1], radius=r, fill=color)


def axis(d, sx, top, bottom, ticks):
    for t in ticks:
        d.line([(sx(t), top * S), (sx(t), bottom * S)], fill=GRID, width=S)
        label = f"{t:g}"
        tw = d.textlength(label, font=font(13))
        d.text((sx(t) - tw / 2, (bottom + 8) * S), label, font=font(13), fill=TEXT_2)
    d.line([(sx(0), top * S), (sx(0), bottom * S)], fill=TEXT_2, width=S)


def by_model(runs, out):
    profiles = ["gpu", "cpu", "lowspec"]
    W, row_h, bar_h, gap = 1200, 96, 22, 2
    top = 150
    H = top + row_h * len(MODEL_ORDER) + 110
    img = Image.new("RGB", (W * S, H * S), SURFACE)
    d = ImageDraw.Draw(img)
    d.text((40 * S, 28 * S), "Generation speed by model: GPU vs CPU", font=font(26, True), fill=TEXT_1)
    d.text((40 * S, 70 * S), "tokens/s, higher is faster. Ryzen 7 9800X3D / 32GB RAM / RTX 4080 16GB, Ollama 0.32.6", font=font(16), fill=TEXT_2)
    lx = 40
    for p in profiles:  # legend
        d.rectangle([lx * S, 110 * S, (lx + 16) * S, 126 * S], fill=SERIES[p])
        d.text(((lx + 24) * S, 106 * S), SERIES_NAME[p], font=font(15), fill=TEXT_1)
        lx += 24 + d.textlength(SERIES_NAME[p], font=font(15)) / S + 36
    plot_x0, plot_w, vmax = 260, 840, 250
    sx = lambda v: (plot_x0 + plot_w * v / vmax) * S
    rows_top = top + 10
    bottom = rows_top + row_h * len(MODEL_ORDER)
    axis(d, sx, rows_top, bottom, [0, 50, 100, 150, 200, 250])
    for i, m in enumerate(MODEL_ORDER):
        y = rows_top + row_h * i + (row_h - 3 * bar_h - 2 * gap) / 2
        d.text((40 * S, (y + bar_h - 4) * S), m, font=font(16, True), fill=TEXT_1)
        for j, p in enumerate(profiles):
            vals = runs[(m, p)]
            yy = y + j * (bar_h + gap)
            bar(d, sx(0), sx(min(vals)), yy * S, (yy + bar_h) * S, SERIES[p])
            d.text((sx(min(vals)) + 8 * S, (yy + 1) * S), fmt(vals), font=font(14), fill=TEXT_1)
    d.text((40 * S, (H - 60) * S), "Where a model was measured twice, the bar shows the lower run and the label shows both.",
           font=font(14), fill=TEXT_2)
    img.resize((W, H), Image.LANCZOS).save(out)


def vram(runs, out):
    m = "gemma4:12b-it-q8_0"
    W, row_h, bar_h = 1200, 64, 26
    top = 130
    H = top + row_h * len(VRAM_ORDER) + 120
    img = Image.new("RGB", (W * S, H * S), SURFACE)
    d = ImageDraw.Draw(img)
    d.text((40 * S, 28 * S), "Less VRAM, slower model: gemma4:12b (q8_0, ~14GB)", font=font(26, True), fill=TEXT_1)
    d.text((40 * S, 70 * S), "Generation speed, tokens/s. Same RTX 4080, VRAM capped to 12GB / 8GB; the rest spills to the CPU", font=font(16), fill=TEXT_2)
    plot_x0, plot_w, vmax = 260, 840, 50
    sx = lambda v: (plot_x0 + plot_w * v / vmax) * S
    bottom = top + row_h * len(VRAM_ORDER)
    axis(d, sx, top, bottom, [0, 10, 20, 30, 40, 50])
    for i, (p, label) in enumerate(VRAM_ORDER):
        vals = runs[(m, p)]
        y = top + row_h * i + (row_h - bar_h) / 2
        d.text((40 * S, (y + 1) * S), label, font=font(16, True), fill=TEXT_1)
        bar(d, sx(0), sx(min(vals)), y * S, (y + bar_h) * S, SERIES["gpu"])
        d.text((sx(min(vals)) + 8 * S, (y + 2) * S), fmt(vals), font=font(16, True), fill=TEXT_1)
    d.text((40 * S, (H - 66) * S), "16GB was measured twice (40.5 and 43.5); the bar shows the lower run.",
           font=font(14), fill=TEXT_2)
    img.resize((W, H), Image.LANCZOS).save(out)


if __name__ == "__main__":
    runs = load()
    os.makedirs(os.path.join(HERE, "charts"), exist_ok=True)
    by_model(runs, os.path.join(HERE, "charts", "speed-by-model.png"))
    vram(runs, os.path.join(HERE, "charts", "vram-gemma4-12b.png"))
    print("saved charts/speed-by-model.png, charts/vram-gemma4-12b.png")
