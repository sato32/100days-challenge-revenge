# day002 脆弱性ニュース

## 概要
JVN iPedia（日本の脆弱性対策情報データベース）から、直近7日間に更新された情報を毎日2回集め、危険度別に表示します。

- 自動で集める時刻：日本時間の朝6:17と夜6:17（GitHubの混雑で遅れたり、まれに飛んだりします）
- 集めるのに失敗したときは、前回の情報が残ります

仕組みの説明は [GUIDE.md](GUIDE.md) にあります。

## 使った技術
- 自動実行と公開：GitHub Actions / GitHub Pages
- 情報を集める：Python（追加のインストールは不要）
- 情報源：[MyJVN API](https://jvndb.jvn.jp/apis/)（APIキーは不要）
- 画面：HTML / CSS / JavaScript

| ファイル | 役割 |
| --- | --- |
| `collect.py` | 情報を集めて `data.json` に保存する |
| `data.json` | 集めた結果（自動で書きかわる） |
| `index.html` | 危険度別に表示する画面 |
| `../.github/workflows/day002-collect.yml` | 決まった時刻に動かす設定 |

## 起動方法
### 公開ページで見る
最初に1回だけ、次の設定をします。

1. GitHubの Settings → Pages → Source で「GitHub Actions」を選ぶ
2. Actions →「day002 脆弱性ニュースの更新」→ Run workflow を押す
3. https://sato32.github.io/100days-challenge-revenge/day002/ を開く

### PCで動かす
`index.html` を直接開いても、情報は読み込めません。リポジトリの一番上のフォルダで、次を実行します。

```
python3 day002/collect.py
python3 -m http.server 8000
```

ブラウザで http://localhost:8000/day002/ を開きます。
