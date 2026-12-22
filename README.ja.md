# local-llm-bench（日本語）

ふつうの PC で、小さめのローカルLLMは実際どれくらいの速さで動くのか。GPU があるとき・ないとき、そしてモデルが VRAM に入りきらないときにどうなるのかを、1台の PC で測った記録です。

下の数字はすべて [`benchmarks.csv`](benchmarks.csv) のものです。グラフは [`make_charts.py`](make_charts.py) がこのファイルから描いています。推測や補った数字はありません。

![モデルごとの生成の速さ（GPU／CPU 8コア／CPU 4スレッド、tokens/秒）：gemma3:1b 216.9／61.7／62.2、llama3.2:3b 189.7／27.3／27.3、qwen3.5:2b 170.4／27.7／28.1、gemma3:4b 142／21.5／21.7、qwen3.5:4b 132.1／19.3／19.8、qwen3.5:9b 96.4／11.2／11、gemma4:12b-it-q8_0 40.5〜43.5／4.6／4.6](charts/speed-by-model.png)

**追加（2026年12月）：** [Qwen4-35B-A3B を16GBのGPUで比べた結果：Ollama と Strata（英語）](qwen4-16gb.md)

## 測った PC

| | |
|---|---|
| CPU | AMD Ryzen 7 9800X3D（8コア） |
| メモリ | 32GB |
| GPU | NVIDIA RTX 4080（VRAM 16GB） |
| 実行環境 | Ollama 0.32.6 |
| 測った日 | 2026-10-04・2026-10-05 |

## profile の意味

| profile | 内容 |
|---|---|
| `gpu` | モデルをすべて RTX 4080 で動かす |
| `cpu` | CPU だけ（8コア） |
| `lowspec` | CPU だけ・4スレッドに制限。性能の低い PC の**想定**で、本物の低スペック機ではありません |
| `vram12` / `vram8` | 同じ RTX 4080 で、使える VRAM を 12GB・8GB 相当に制限。入りきらない分は CPU で動きます |

## 結果

生成の速さ＝答えを書く速さ、読み込みの速さ＝入力を読む速さです。どちらも tokens/秒で、大きいほど速いです。

### 生成の速さ（tokens/秒）

| モデル | 大きさ（GB） | gpu | cpu | lowspec |
|---|---|---|---|---|
| gemma3:1b | 0.87 | 216.9 | 61.7 | 62.2 |
| llama3.2:3b | 2.34 | 189.7 | 27.3 | 27.3 |
| qwen3.5:2b | 2.34 | 170.4 | 27.7 | 28.1 |
| gemma3:4b | 2.8 | 142.0 | 21.5 | 21.7 |
| qwen3.5:4b | 3.07 | 132.1 | 19.3 | 19.8 |
| qwen3.5:9b | 6.01 | 96.4 | 11.2 | 11.0 |
| gemma4:12b-it-q8_0 | 14.2 | 40.5 / 43.5 | 4.6 / 4.6 | 4.6 / 4.6 |

大きさは CPU で測ったときの `model_size_gb` です。gemma4:12b はどの profile も2回測ったので、両方を書いています。

### VRAM に入りきらないとき：gemma4:12b-it-q8_0

![gemma4:12b の生成の速さ（VRAM 別、tokens/秒）：16GB 40.5〜43.5、12GB 相当 17.2、8GB 相当 8.2、CPU だけ 4.6](charts/vram-gemma4-12b.png)

| profile | 使った VRAM（GB） | 生成（tokens/秒） | 読み込み（tokens/秒） |
|---|---|---|---|
| gpu（16GB） | 13.12 | 40.5 / 43.5 | 106.3 / 140.0 |
| vram12 | 10.89 | 17.2 | 192.0 |
| vram8 | 7.18 | 8.2 | 82.3 |
| cpu | 0.0 | 4.6 / 4.6 | 71.6 / 72.0 |

12GB では、すべて GPU のときの半分より遅くなり（17.2 と 40.5〜43.5）、8GB ではさらに約半分（8.2）になりました。

### 読み込みの速さ（tokens/秒）

| モデル | gpu | cpu | lowspec |
|---|---|---|---|
| gemma3:1b | 594.0 | 804.4 | 803.6 |
| llama3.2:3b | 827.8 | 1549.2 | 1544.5 |
| qwen3.5:2b | 366.5 | 611.9 | 657.8 |
| gemma3:4b | 539.2 | 334.0 | 335.9 |
| qwen3.5:4b | 193.9 | 483.0 | 482.6 |
| qwen3.5:9b | 159.7 | 288.5 | 276.1 |

gemma4:12b は上の表にあります。今回の測定では、gemma3:4b と gemma4:12b 以外は、CPU だけのほうが GPU より読み込みが速く出ました。理由は調べていないので、「この測定ではそうだった」という記録として見てください。

## あなたの GPU で動く？

この数字からの目安です（測った GPU は1つだけで、小さい GPU は VRAM の制限でまねています）。

- **モデルが VRAM に余裕をもって入る**：速く動くと考えてよいです。ここでは 6GB までのモデルが、どれも約 96〜217 tokens/秒でした
- **モデルが VRAM より大きい**：入りきらない分が CPU で動き、大きく遅くなります。約14GB のモデルが、40.5〜43.5 から 12GB で 17.2、8GB で 8.2 tokens/秒になりました
- **GPU がない**：小さいモデル（1〜4B）なら、最近の 8コアの CPU でも約 19〜62 tokens/秒で使えます。12B のモデルは 4.6 tokens/秒で、やり取りしながら使うには遅いです

GPU・CPU・メモリ・Ollama の版・量子化・入力・コンテキスト長が違えば、数字も変わります。

## 測り方

上の PC で1回ずつ動かし、速さは Ollama が出した値です。CSV の列の意味は英語版の README の「How it was measured」にあります。測ったスクリプトは、このリポジトリには入れていません（結果だけを公開しています）。

## グラフを描き直す

```sh
pip install pillow
python make_charts.py
```

`benchmarks.csv` から `charts/*.png` を描き直します。軸は0から始め、グラフ1つに1つの値（生成の速さ）だけを載せています。

## テスト

```sh
node --test tests/*.test.mjs
```

外部のパッケージは要りません。2つの README の表と数字が `benchmarks.csv` と合っているかを確かめます。

## ほかに

- 同じ数字をブログでも公開しています：https://shachiku-tech-lab.dev/bench
- **agent-guard-lite**：AI コーディングエージェント（Cline・Claude Code）の危ないコマンドを止める無料のフック https://github.com/shachilab/agent-guard-lite
- ローカルAIでコーディングする環境の作り方の本（Zenn） https://zenn.dev/shacikku3/books/local-ai-coding
- **ローカルAIコーディングのテンプレ集**：Cline のルール・CLAUDE.md のひな形・安全な設定の早見表 https://shachilab.gumroad.com/l/templates-ja

## ライセンス

データ（`benchmarks.csv`）とグラフは [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.ja)（「shachilab / local-llm-bench」と書けば自由に使えます）。スクリプトは MIT です。[LICENSE](LICENSE) を見てください。
