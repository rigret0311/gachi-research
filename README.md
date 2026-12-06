# Gachi Research

「Gachi（ガチ）」は日本語の俗語で「本気・本格」を指す。

多レーン並列の収集 → 一次情報での裏取り → 反証パス → 主張ごとの4値判定 → 引用の逐語一致ゲート、までを1つの手順にしたリサーチ用エージェントスキル（Claude Code / Codex などのスキル対応エージェント向け）。

A research skill for agent runtimes (Claude Code, Codex, …): parallel multi-lane gathering, primary-source verification, an adversarial pass, per-claim verdicts (confirmed / partial / UNKNOWN / contradicted), and a mechanical verbatim-quote gate before anything ships.

## 何をするか

普通の「ディープリサーチ」は、検索して要約して終わりがちで、引用が原文とずれている・出典が実在しない・反対の証拠を見ていない、といった事故が混ざる。このスキルは、その事故を手順とスクリプトで潰すためにある：

- **主張に分解してから調べる**：質問を検証可能な主張のリストにし、主張ごとに必要な一次情報を先に決める
- **レーンを並列に回す**：広域調査のサブエージェント、外部の検索・AIサービス、自前の実読を同時に走らせる。各レーンには回数予算があり、詰まったレーンは待たずに打ち切る
- **採用は一次情報だけ**：レーンの出力は素材。公式ページ・当事者の原物・原論文を直接読んで初めて証拠になる。原文は逐語で保存する
- **引用チェーン**：学術系では OpenAlex API（キー不要）で参考文献・被引用・著者をたどる
- **反証パス**：主要主張ごとに反対の証拠を能動的に探す。深い調査では役割を分けた多ペルソナ反証も使う。転載の一致は1票として数え、論文の撤回も確認する
- **停止条件は証拠で決める**：全主張に根拠が付いた／新規発見の7割が既知（飽和）／ラウンド上限、のどれかで止める
- **逐語ゲート**：レポートの引用は `scripts/verify_quotes.py` で原文の指定行と機械照合し、不一致があれば出稿しない

## インストール

スキルフォルダごと、使っているエージェントのスキル置き場にコピーする：

```bash
# Claude Code の場合
cp -r gachi-research ~/.claude/skills/

# Codex の場合（プロジェクト内）
cp -r gachi-research .agents/skills/

# Codex の場合（ユーザーレベル）
cp -r gachi-research ~/.agents/skills/
```

構成：

```text
gachi-research/
├── SKILL.md                  # 手順本体
├── scripts/
│   └── verify_quotes.py      # 引用の逐語一致ゲート（Python 3.10+、標準ライブラリのみ）
├── examples/                 # 逐語ゲートの最小サンプル（pass / fail の2ケース）
├── README.md
└── LICENSE
```

## 実行イメージ

依頼：

> 「〇〇という新サービスの料金体系が、告知どおり月額制に変わったのかガチで調べて。反証も探して」

エージェントの動き（要約）：

1. 主張に分解：「告知が出た」「月額制に変わった」「旧プランは廃止された」…
2. レーン並列：公式発表の検索、外部AIでの第二意見、SNS上の実体験の収集
3. 裏取り：公式の料金ページと告知原文を直接読み、原文を `sources/` に保存
4. 反証：旧プラン継続を示す更新情報がないか検索
5. 判定つきで報告

出力（抜粋イメージ）：

```text
結論：月額制への移行は確認済み。ただし旧プランの完全廃止は未確認。

- 「2026-11-01 から月額制に移行」… confirmed（公式告知＋料金ページで照合）
- 「旧プランは新規受付を終了」… confirmed（料金ページに明記）
- 「既存ユーザーは自動で旧プランを失う」… contradicted（公式FAQでは契約更新まで継続と明記）
- 「移行に伴う値上げ幅は一律10%」… UNKNOWN（一次情報に数値なし。二次記事3件は同一プレスリリースの転載のため根拠に数えない）
```

### 逐語ゲートの使い方

引用をレポートに載せる前に、`quotes.json` を用意して実行する：

```json
{"quotes": [
  {"file": "pricing-page.md", "line": 42, "text": "旧プランは契約更新まで継続します"},
  {"file": "announcement.txt", "line": 10, "end": 11, "text": "2026年11月1日より、月額制へ移行します"}
]}
```

```bash
$ python3 scripts/verify_quotes.py ./sources quotes.json
OK   [1] pricing-page.md:42 (found in lines 40-44)
OK   [2] announcement.txt:10 (found in lines 8-13)
-- 2/2 quotes verified
```

言い換えた引用・行番号のずれた引用が混ざっていれば `FAIL` になり、終了コード 1 で止まる。

照合の注意：既定の照合は Unicode NFC のみで、全角数字・半角カナは同一視しない（必要なら `--nfkc` オプションで NFKC 正規化を適用できる。既定は OFF）。引用の省略は「…」（U+2026）のみ有効で、「...」は効かない。`quotes.json` は BOM 付き UTF-8 でも読み込める。

最小の自己完結サンプルが `examples/` に同梱されている（原文 `examples/sources/sample.txt` と、pass する `quotes-pass.json`／fail する `quotes-fail.json`）。実際の実行結果：

```bash
$ python3 scripts/verify_quotes.py examples/sources examples/quotes-pass.json
OK   [1] sample.txt:1 (found in lines 1-3)
OK   [2] sample.txt:2 (found in lines 1-4)
-- 2/2 quotes verified
# exit code: 0

$ python3 scripts/verify_quotes.py examples/sources examples/quotes-fail.json
FAIL [1] sample.txt:1 (fragment not found in lines 1-3: サンプルサービスの料金は月額2,000円です。)
-- 0/1 quotes verified
# exit code: 1
```

## ライセンスと由来

MIT License（本文は同梱の `LICENSE` ファイル）。

このスキルは、公開リサーチツール群の設計を原物で読んで組み合わせたもの。特に、引用チェーンと逐語一致ゲートの発想は [imozuru](https://github.com/MaryCache/imozuru)（MaryCache、MIT License）に負う。同梱の `verify_quotes.py` は概念のみを借りた自作実装で、imozuru のコードは含まない。その他の出典は SKILL.md 末尾の「由来とクレジット」に列挙した。

近い先行例もある。mole（lajosdeme/mole）は逐語照合つきの引用と予算の執行をうたう Go 製エージェントで、deeper-research（nraford7/deeper-research）は OpenAlex の引用たどり＋証拠ゲート＋反証という近い構成を持つ。本スキルがそれらと違うのは、単体のプログラムではなくエージェントの「スキル」形式で手順として配ること、主張ごとに4値判定（confirmed / partial / UNKNOWN / contradicted）を必ず付けさせること、反証パスと飽和による停止条件を手順に組み込んでいること、そして日英どちらの依頼でも使えるようにしていることにある。
