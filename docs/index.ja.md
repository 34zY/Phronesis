<div class="ph-banner" markdown="1">

![Phronesis、Nmap 用 NSE スクリプトセレクター](assets/phronesis-banner.webp)


<img src="assets/explainer-en.svg" alt="Animated walkthrough: a scan state goes in, Phronesis ranks the NSE scripts for each port" width="760">
</div>

<div class="ph-hero" markdown="1">

# Phronesis

**スキャンがすでに把握している情報を踏まえて選ぶ、Nmap NSE スクリプトセレクター。**

Phronesis は、開いているポート、識別済みのサービス、収集済みの結果を含むスキャンの状態と、候補スクリプトのリストを受け取ります。そして、スクリプト ID を 1 つだけ返します。どれもコストに見合わない場合は `STOP` を返します。ラッパーは対応する Nmap コマンドを表示しますが、実行はしません。

[:fontawesome-brands-github: Phronesis の GitHub リポジトリ](https://github.com/34zY/Phronesis){ .md-button }
[:simple-huggingface: モデルカード](https://huggingface.co/34zY/Phronesis){ .md-button .md-button--primary }

</div>

![Apache 2.0 ライセンス](https://img.shields.io/badge/licence-Apache%202.0-E8C46A)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-00E08A)
![オフラインで判断](https://img.shields.io/badge/d%C3%A9cision-hors%20ligne-8E1C5B)
![対応プラットフォーム](https://img.shields.io/badge/CPU-Windows%20%7C%20Linux%20%7C%20macOS-4A0E5C)

<span class="ph-badge ph-badge--warn">学習データ内（in-sample）の結果</span>

![ポートごとに最大 4 つの NSE スクリプトを確率付きで順位付けし、STOP も示す Phronesis](assets/phronesis-suggest.gif)

## コマンド 1 つで始める

```powershell
phronesis --xml examples/quickstart-scan.xml --top 8
```

このコマンドはデモ用の XML を解析するだけで、ネットワークトラフィックは送りません。選ばれたスクリプトと対応する Nmap コマンドを表示しますが、実行はしません。まだインストールしていない場合は、まず[インストール](installation.md)を行い、続いて[クイックスタート](quickstart.md)に進んでください。

## このプロジェクトでできること

- 既存の Nmap XML を解析し、ポートごとにスクリプトを 1 つ、または `STOP` を選びます。
- XML を標準入力から読むので、`nmap ... -oX - cible | phronesis` がそのまま使えます。
- 許可されたターゲットに対して、スクリプトを提案する前に `-sV` による偵察を実行できます。
- スクリプトを実行するのは、`--run` を明示的に付けたときだけです。
- すぐに使える NSE ライブラリを同梱しています。自動プールはリスクのない公式スクリプトに限定されます。
- ローカルの CPU で動作し、判断のためにネットワークを呼び出すことはありません。

## 測定結果

171 件のラボコンテキストでの結果です。モデルを使う 2 つの手法は同じプロンプトと同じパラメーターを使っています。それ以外の行は比較用の目安です。

| 手法 | 最適アクションとの一致率 | STOP 以外での一致率 | 平均リグレット | STOP | 無効な出力 |
|---|---:|---:|---:|---:|---:|
| 常に STOP | 66.7 % | 0.0 % | 0.1141 | 100 % | 0 % |
| 単純なルール | 0.6 % | 1.8 % | 0.0458 | 0 % | 0 % |
| **Phronesis Safetensors、ランキング（top 1）** | **87.1 %** | 未測定 | **0.000081** | **66.7 %** | **0 %** |
| Phronesis GGUF Q8_0、厳密な JSON | 86.6 % | 59.7 % | 0.1096 | 66.7 % | 8.2 % |
| Phronesis GGUF Q8_0、JSON スキーマ | **94.2 %** | 82.5 % | 0.0000 | 66.7 % | 0 % |
| オラクル（上限） | 100 % | 100 % | 0 | 66.7 % | 0 % |

JSON スキーマ付きの GGUF は、171 件のうち 94.2 % で最適なアクションに一致します。スキーマなしでは、回答の 8.2 % が無効です。Safetensors の行はランキングパス（`suggest`）で、生成を通さずに測定しています。

!!! warning "学習データ内（in-sample）の結果であり、学習データ外では通用しません"
    この 171 件のコンテキストは teacher の学習に使われたものです。コーパス外の 124 件では、厳密な top-1 が 13.7 % まで下がり、`STOP` は何も実行する必要のない 44 件中 7 件でしか正しくありません。この 124 件はこのバージョンの選択にも使われています。つまりこの表は主に既知の状況を表したものです。詳細と制限は[ベンチマーク](benchmark.md)にあります。

## 知っておくべき制限

- 推奨結果は、ターゲットや作業範囲の正当性を保証するものではありません。
- ベンチマークは管理されたラボで行ったもので、実際の顧客案件ではありません。
- `--run` は提案されたスクリプトを実際に実行します。使う前にコマンド、スクリプト、ターゲットを確認してください。
- 個人の NSE スクリプトは、ユーザーが用意した実行可能コードです。

## 次に読むページ

<div class="ph-cards" markdown="1">

<div class="ph-card ph-card--primary" markdown="1">

### インストール

Python 3.10 以上と PyTorch を用意し、環境と依存パッケージを入れます。モデルはリポジトリに含まれており、pip パッケージには含まれません。

[インストール](installation.md){ .md-button }

</div>

<div class="ph-card ph-card--accent" markdown="1">

### 試す

デモ用 XML を使うので、ネットワークトラフィックは発生しません。コマンド 1 つで最初の判断が得られます。

[始める](quickstart.md){ .md-button }

</div>

<div class="ph-card ph-card--info" markdown="1">

### 理解する

候補の順位付け、条件付き確率、ベンチマーク、制限について。

[提案](guide/suggestions.md){ .md-button }

</div>

</div>

| ページ | 内容 |
|---|---|
| [使い方](guide/utilisation.md) | オプション、出力形式、パイプ、終了コード |
| [MCP と Claude スキル](mcp.md) | Claude コネクター、スキル、制限とトラブルシューティング |
| [NSE ライブラリ](guide/bibliotheque-nse.md) | 同梱スクリプト、個人スクリプト、更新 |
| [モデルについて](modele.md) | 入力形式、期待される出力、llama.cpp |
| [ベンチマーク](benchmark.md) | 数値、手順、制限 |
| [セキュリティ](guide/securite.md) | 作業範囲、実行、データ |
| [デプロイ](guide/deploiement.md) | 別のマシンやエアギャップ環境へのインストール |
| [デモ](guide/showcase.md) | 実際の例と GIF |
| [ライセンスとリンク](guide/references.md) | ライセンス、出典、連絡先 |

## プロジェクトを応援する

このプロジェクトはフリーで、アカウント登録も不要です。スター、いいね、使ってみた感想だけでも十分な応援になります。

[:fontawesome-brands-github: GitHub でスターを付ける](https://github.com/34zY/Phronesis){ .md-button }
[:simple-huggingface: モデルカードにいいねする](https://huggingface.co/34zY/Phronesis){ .md-button }
[:fontawesome-solid-heart: GitHub でスポンサーになる](https://github.com/sponsors/34zY){ .md-button }
[:fontawesome-solid-mug-hot: コーヒーをおごる](https://buymeacoffee.com/34zy){ .md-button }

GitHub でスターを付ける、Hugging Face のモデルカードにいいねする、コーヒーをおごる、スポンサーになる。どれも助けになりますが、使ってみた感想は何よりありがたいです。


## 作者

プロジェクトとモデルの作者は **34zY** です。開発の状況は [:fontawesome-brands-github: GitHub](https://github.com/34zY/Phronesis)、モデルカードは [:simple-huggingface: Hugging Face](https://huggingface.co/34zY/Phronesis) で確認できます。
