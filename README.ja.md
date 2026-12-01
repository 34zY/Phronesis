<div align="center">

<img src="website/assets/phronesis-banner.webp" alt="Phronesis" width="760">
<br>

<img src="website/assets/explainer-en.svg" alt="Animated walkthrough: a scan state goes in, Phronesis ranks the NSE scripts for each port" width="760">

<p align="center">
  <a href="https://phronesis.34zy.red/"><img src="https://img.shields.io/badge/Documentation-phronesis.34zy.red-00E08A?style=for-the-badge&logo=mkdocs&logoColor=black" alt="Documentation"></a>
</p>

# Phronesis

**次に実行すべき Nmap NSE スクリプトを選ぶ**

![ライセンス Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-E8C46A)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-00E08A)
![オフラインで判断](https://img.shields.io/badge/decision-offline-8E1C5B)
![対応プラットフォーム](https://img.shields.io/badge/CPU-Windows%20%7C%20Linux%20%7C%20macOS-4A0E5C)

[English](README.md) · [Français](README.fr.md) · [Español](README.es.md) · [Deutsch](README.de.md) · [简体中文](README.zh-CN.md) · **日本語**

[Hugging Face のモデルカード](https://huggingface.co/34zY/Phronesis) · [ユーザードキュメント](https://phronesis.34zy.red/ja/)

<img src="website/assets/phronesis-suggest.gif" alt="ポートごとに NSE スクリプトを順位付けする Phronesis" width="720">

</div>

**Phronesis は、スキャンですでに分かっている情報をもとに、次に実行すべき NSE スクリプトを提案します。どのスクリプトも、発生するノイズに見合わなくなったら `STOP` を返します。**

スキャンの状態（開いているポート、検出されたサービス、これまでに得られた結果）と、候補となるスクリプトの一覧を渡すと、スクリプト ID を 1 つ、または `STOP` を返します。そのあとラッパーが対応する Nmap コマンドを表示します。コマンドが勝手に実行されることはありません。

## プロジェクトを応援する

スターやいいね、使ってみた感想をいただけるだけでも大きな励みになります。

- ⭐ GitHub でスター：[github.com/34zY/Phronesis](https://github.com/34zY/Phronesis)
- ❤️ モデルカードにいいね：[34zY/Phronesis](https://huggingface.co/34zY/Phronesis)
- 💖 GitHub Sponsors：[github.com/sponsors/34zY](https://github.com/sponsors/34zY)
- ☕ コーヒーを一杯おごる：[buymeacoffee.com/34zy](https://buymeacoffee.com/34zy)

## 動作環境

| リソース | 最小 | 推奨 |
|---|---|---|
| Python | 3.10 | 3.11 |
| CPU | 64 ビット、4 コア | 8 コア以上 |
| メモリ | 6 GB（GGUF なら 2 GB） | 8 GB |
| ディスク | 3 GB | GGUF も使うなら 4 GB |
| GPU | 不要 | 任意 |

8 コア CPU での実測値は、モデル読み込み後のメモリ使用量が 2.3 GB、ピーク時 3.2 GB、1 ポートあたりの処理時間は中央値で 1.7〜2.6 秒でした（候補 3〜5 個）。詳しくは[インストール](https://phronesis.34zy.red/ja/installation/#最小構成)を参照してください。

## Quickstart

On Linux, install the CPU build of PyTorch first. The default Linux wheel pulls several GB of CUDA libraries:

```bash
python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
python -m pip install phronesis-nse
```

On Windows and macOS, `python -m pip install phronesis-nse` is enough.

```bash
phronesis doctor                      # checks Python, PyTorch, weights, Nmap and the NSE library
phronesis --xml scan.xml --top 8      # any Nmap XML, e.g. from: nmap -oX scan.xml -sV <target>
```

The first run downloads the model weights (about 1 GB) from Hugging Face, checks their SHA-256 and keeps them in your user cache: `%LOCALAPPDATA%\phronesis\model` on Windows, `~/.cache/phronesis/model` elsewhere. Set `PHRONESIS_MODEL_DIR` to use a folder you already have. `phronesis doctor` never downloads anything.

Once the weights are cached, Phronesis sends no traffic and runs nothing by itself. It prints the Nmap command for the script it picks. Nmap is only needed for live scans:

| OS | Nmap |
|---|---|
| Windows | `winget install --id Insecure.Nmap --exact`, or Nmap inside WSL |
| macOS | `brew install nmap` |
| Debian, Ubuntu | `sudo apt install nmap` |
| Fedora | `sudo dnf install nmap` |
| Arch | `sudo pacman -S nmap` |
| openSUSE | `sudo zypper install nmap` |

## Nmap からそのままパイプする

```bash
nmap -Pn -sV -oX - 10.10.10.5 | phronesis
```

`-oX -` を付けると、Nmap は XML を標準出力に書き出します。結果はポートごとに 1 行ずつ表示されます。`--format jsonl` を付けると判断ごとに JSON オブジェクトを 1 つ、`--commands` を付けると Nmap コマンドだけを出力します。

## 同梱の NSE ライブラリ

`nse-library/` には 649 本のスクリプトと、それらが使う `nselib` が入っています。内訳は Nmap 7.992 の公式スクリプト 619 本と、ドキュメントの付いたコミュニティ製スクリプトです。Phronesis は標準でこのライブラリだけを使い、ほかの場所からスクリプトを探しにいくことはありません。

自動プールに含まれるのは、カテゴリーが `safe`、`default`、`discovery`、`version`、`vuln`、`auth`、`info` の公式スクリプトです。ただし、リスクのあるカテゴリー（`intrusive`、`brute`、`dos`、`exploit`、`malware`、`fuzzer`）や `external` にも属するものは除きます。リスクのある公式スクリプトには `--allow-risky`、コミュニティ製スクリプトには `--all-scripts`、`external` のスクリプトには `--allow-external` が必要です。ドキュメント化された安全な個人スクリプトは、`--personal-dir` でそのフォルダーを指定すると自動で含まれます。`--scripts` を使えば、指定した任意の ID を強制できます。詳しくは [NSE ライブラリ](https://phronesis.34zy.red/ja/guide/bibliotheque-nse/)を参照してください。

## できること

- 既存の Nmap XML を読み込み、ポートごとにスクリプトを 1 つ、または `STOP` を選びます。
- 標準入力から XML を受け取れるので、`nmap ... -oX - ターゲット | phronesis` がそのまま使えます。
- 許可を得たターゲットに対して自分で `-sV` スキャンを実行し、そのうえでスクリプトを提案できます。
- `--run` を付けたときだけスクリプトを実行します。
- `phronesis --catalog` でライブラリ全体を一覧表示できます。
- ローカルの CPU だけで動きます。モデルのサイズは Safetensors で約 988 MB、Q8_0 GGUF で約 506 MB です。

## 評価結果

171 件のラボ環境のコンテキストで評価しました。teacher はこれらを学習に使っているため、in-sample の数字です。各行で同じプロンプト、同じ設定を使っています。

| 手法 | 最適アクションとの一致率 | STOP 以外での一致率 | 平均リグレット | STOP | 無効な出力 |
|---|---:|---:|---:|---:|---:|
| 常に STOP | 66.7 % | 0.0 % | 0.1141 | 100 % | 0 % |
| 単純なルール | 0.6 % | 1.8 % | 0.0458 | 0 % | 0 % |
| **Phronesis Safetensors、ランキング（top 1）** | **87.1 %** | 未測定 | **0.000081** | 66.7 % | 0 % |
| Phronesis GGUF Q8_0、厳密な JSON | 86.6 % | 59.7 % | 0.1096 | 66.7 % | 8.2 % |
| Phronesis GGUF Q8_0、JSON スキーマあり | **94.2 %** | 82.5 % | 0.0000 | 66.7 % | 0 % |
| オラクル（上限） | 100 % | 100 % | 0 | 66.7 % | 0 % |

GGUF には JSON スキーマ付きの設定を使ってください。無効な出力がなくなります。学習に使っていない 124 件では、ランキングが厳密に最適なスクリプトを top 1 に置いたのは 13.7 % です。有用なスクリプト（報酬が最大値の 0.01 を超える）が top 3 に入ったのは、そうしたスクリプトがある 80 件の 76 % でした。何も実行する価値がない 44 件のうち、`STOP` が正しいのは 7 件です。ここが弱点です。この 124 件はこのバージョンの選択にも使ったので、検証ではなく確認用として読んでください。詳しい数値は[ベンチマーク](https://phronesis.34zy.red/ja/benchmark/)にまとめています。

## 使い方

手元にある XML を解析する：

```bash
phronesis --xml path/to/scan.xml --top 8
```

許可を得ているターゲットをスキャンする：

```bash
phronesis 10.10.10.5 -p 80,443
```

Windows では、`PATH` 上の Nmap を優先して使い、見つからなければ WSL を使います。提案されたスクリプトを本当に実行したいときだけ `--run` を付けてください。すべてのオプションと出力形式は[使い方ガイド](https://phronesis.34zy.red/ja/guide/utilisation/)にあります。

## 順位付きの提案

`phronesis suggest` は、ポートごとに複数のスクリプトを順位付けし、それぞれに確率を表示します。個人スクリプトも対象です。

```bash
phronesis suggest --xml scan.xml --all-scripts --top-k 5
phronesis suggest --xml scan.xml --templates templates --format jsonl
phronesis suggest --xml scan.xml --profile templates/example-profile.yaml
```

この確率が意味を持つのは、学習に使ったラボ環境に近い状態のときだけで、キャリブレーションもされていません。候補の数やプロンプトの長さが学習時の範囲を超えるポートでは、`suggest` が警告を出します。YAML テンプレートを使えば、サービス、製品、ポート、検出結果に応じてスクリプトを優先したり、除外したり、追加したりできます。詳しくは[提案とテンプレート](https://phronesis.34zy.red/ja/guide/suggestions/)を参照してください。

## 個人スクリプトとライブラリの更新

```bash
phronesis index --personal ./my-scripts --output ./my-scripts/catalog.jsonl
phronesis suggest --xml scan.xml --personal-dir ./my-scripts
phronesis update-db --check
phronesis update-db --source-dir ./nse-scripts
phronesis update-db --registry nseft-sources.json --source nmap-official-tarball --online --dry-run
```

ドキュメントがあり安全と判断された個人スクリプトは、専用フォルダから自動で読み込まれます。`update-db` は別の作業領域でライブラリを作り直し、すべてのハッシュを検証してから旧バージョンをバックアップし、必要ならロールバックもできます。

## モデルの形式

- Safetensors：約 988 MB。`phronesis` と `nmap_select.py` が使います。
- Q8_0 GGUF：約 506 MB。`llama.cpp` で `--jinja` を付けて使います。

文法の制約がないと、GGUF は無効な回答を書くことがあります（テストの 8.2 %）。`action` を候補 ID と `STOP` に限定する `json_schema` を使うと、無効な出力は 0 %、テストでの一致率は 94.2 % になります。こちらを使ってください。

## MCP と Claude スキル

Claude から Phronesis を使い、スキャンを実行せずに Nmap XML の NSE スクリプトを順位付けできます。コネクターとスキルの設定は [MCP ガイド](https://phronesis.34zy.red/ja/mcp/)を参照してください。

## ドキュメント

- [ホーム](https://phronesis.34zy.red/ja/)
- [インストール](https://phronesis.34zy.red/ja/installation/)
- [クイックスタート](https://phronesis.34zy.red/ja/quickstart/)
- [モデルについて](https://phronesis.34zy.red/ja/modele/)
- [ベンチマーク](https://phronesis.34zy.red/ja/benchmark/)
- [NSE ライブラリ](https://phronesis.34zy.red/ja/guide/bibliotheque-nse/)
- [提案とテンプレート](https://phronesis.34zy.red/ja/guide/suggestions/)
- [使い方](https://phronesis.34zy.red/ja/guide/utilisation/)
- [仕組み](https://phronesis.34zy.red/ja/guide/architecture/)
- [セキュリティ](https://phronesis.34zy.red/ja/guide/securite/)
- [デプロイ](https://phronesis.34zy.red/ja/guide/deploiement/)
- [ライセンスとリンク](https://phronesis.34zy.red/ja/guide/references/)

## 制限事項

- 提案が出たからといって、ターゲットや作業範囲が許可されているわけではありません。
- ベンチマークは管理されたラボ環境での結果で、実際の診断案件で得たものではありません。
- 新しい環境では `STOP` が弱く、スクリプトを必要としない新規 44 件中 7 件でしか正しく止まりません。
- `--run` を付けると、提案されたスクリプトが実際に実行されます。事前にコマンド、スクリプト、ターゲットを確認してください。
- 個人の NSE スクリプトは、あなた自身が用意した実行可能なコードです。

## ライセンス

本プロジェクトとモデルは Apache 2.0 ライセンスで公開しています。詳しくは `LICENSE` を参照してください。
