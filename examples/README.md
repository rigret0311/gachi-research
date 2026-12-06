# 逐語ゲートのサンプル

`scripts/verify_quotes.py` の最小の自己完結サンプル。リポジトリのルートから実行する。

- `sources/sample.txt` — 原文（3行）
- `quotes-pass.json` — 原文どおりの引用2件 → **終了コード 0**
- `quotes-fail.json` — 金額を書き換えた引用1件 → **終了コード 1**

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
