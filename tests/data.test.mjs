// The READMEs must say only what benchmarks.csv says: every table cell and every decimal number in the text
// comes from the CSV, and the charts exist. Run: node --test tests/*.test.mjs   (no dependencies)

import { test } from "node:test";
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const REPO = join(dirname(fileURLToPath(import.meta.url)), "..");
const HEADER = "measured_at,model,profile,profile_description,gen_tokens_per_sec,prompt_tokens_per_sec,load_sec,model_size_gb,vram_used_gb,ollama_version";

function parseCsv(text) {
  const lines = text.trim().split(/\r?\n/);
  const cols = lines[0].split(",");
  return lines.slice(1).map((line) => {
    const cells = [...line.matchAll(/("([^"]*)"|[^,]*)(,|$)/g)].slice(0, cols.length).map((m) => m[2] ?? m[1]);
    return Object.fromEntries(cols.map((c, i) => [c, cells[i]]));
  });
}

const csvText = readFileSync(join(REPO, "benchmarks.csv"), "utf8");
const rows = parseCsv(csvText);
const runs = (model, profile, col) => rows.filter((r) => r.model === model && r.profile === profile).map((r) => r[col]);

test("benchmarks.csv has the expected columns and clean values", () => {
  assert.equal(csvText.split(/\r?\n/)[0], HEADER);
  assert.equal(rows.length, 26);
  for (const r of rows) {
    for (const c of ["gen_tokens_per_sec", "prompt_tokens_per_sec", "load_sec", "model_size_gb", "vram_used_gb"]) {
      assert.match(r[c], /^\d+(\.\d+)?$/, `${r.model} ${r.profile} ${c}`);
    }
    assert.match(r.measured_at, /^2026-10-0[45] \d\d:\d\d:\d\d$/);
    assert.equal(r.ollama_version, "0.32.6");
  }
});

test("benchmarks.csv is an exact copy of the source (only inside the money_ai workspace)", (t) => {
  const src = join(REPO, "..", "..", "..", "materials", "bench", "benchmarks.csv");
  if (!existsSync(src)) return t.skip("source not here");
  assert.equal(csvText, readFileSync(src, "utf8"));
});

test("both charts exist and are PNG files", () => {
  for (const f of ["speed-by-model.png", "vram-gemma4-12b.png"]) {
    const buf = readFileSync(join(REPO, "charts", f));
    assert.equal(buf.subarray(1, 4).toString(), "PNG", f);
  }
});

for (const file of ["README.md", "README.ja.md"]) {
  const text = readFileSync(join(REPO, file), "utf8");
  const tableRows = text.split("\n").filter((l) => l.startsWith("| ")).map((l) => l.split("|").slice(1, -1).map((c) => c.trim()));
  const models = new Set(rows.map((r) => r.model));
  const cell = (vals) => vals.join(" / ");

  test(`${file}: generation and prompt tables match the CSV`, () => {
    let gen = 0, prompt = 0;
    for (const c of tableRows) {
      if (!models.has(c[0])) continue;
      if (c.length === 5) {
        assert.equal(c[1], runs(c[0], "cpu", "model_size_gb")[0], `${c[0]} size`);
        ["gpu", "cpu", "lowspec"].forEach((p, i) => assert.equal(c[i + 2], cell(runs(c[0], p, "gen_tokens_per_sec")), `${c[0]} ${p}`));
        gen++;
      } else if (c.length === 4) {
        ["gpu", "cpu", "lowspec"].forEach((p, i) => assert.equal(c[i + 1], cell(runs(c[0], p, "prompt_tokens_per_sec")), `${c[0]} ${p}`));
        prompt++;
      }
    }
    assert.equal(gen, 7);
    assert.equal(prompt, 6);
  });

  test(`${file}: the VRAM table matches the CSV`, () => {
    const m = "gemma4:12b-it-q8_0";
    const vramRows = tableRows.filter((c) => /^(gpu|vram12|vram8|cpu)\b/.test(c[0]) && c.length === 4);
    assert.equal(vramRows.length, 4);
    for (const c of vramRows) {
      const p = c[0].split(/[\s（(]/)[0];
      assert.equal(c[1], cell([...new Set(runs(m, p, "vram_used_gb"))]), `${p} vram`);
      assert.equal(c[2], cell(runs(m, p, "gen_tokens_per_sec")), `${p} gen`);
      assert.equal(c[3], cell(runs(m, p, "prompt_tokens_per_sec")), `${p} prompt`);
    }
  });

  test(`${file}: every decimal number in the text comes from the CSV`, () => {
    const known = new Set();
    for (const r of rows) for (const v of Object.values(r)) for (const n of String(v).match(/\d+\.\d+/g) ?? []) {
      known.add(n);
      known.add(String(Number(n)));
    }
    known.add("4.0"); // CC BY 4.0
    const prose = text.replace(/https?:\/\/\S+/g, "").replace(/0\.32\.6/g, "");
    for (const n of prose.match(/(?<![\d.])\d+\.\d+(?![\d.])/g) ?? []) assert.ok(known.has(n), `${n} is not in benchmarks.csv`);
  });

  test(`${file}: links are placeholders or the real pages`, () => {
    const real = {
      "agent-guard-lite": /https:\/\/github\.com\/shachilab\/agent-guard-lite/,
      "zenn-book": /https:\/\/zenn\.dev\/shacikku3\/books\/[A-Za-z0-9_-]+/,
    };
    for (const [name, re] of Object.entries(real)) assert.ok(text.includes(`<!-- link: ${name} -->`) || re.test(text), name);
  });
}
