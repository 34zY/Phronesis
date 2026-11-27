# 使い方

## オフライン解析

既存の Nmap XML から解析します。

```powershell
phronesis --xml .\scan.xml --top 8
```

XML を使えば、解析のために Nmap を実行する必要はありません。モデルと NSE ライブラリは引き続き必要です。

## Nmap からのパイプ

```powershell
nmap -Pn -sV -oX - 10.10.10.5 | phronesis
```

`-oX -` は必須です。Nmap に XML を stdout へ書き出させる必要があります。`phronesis` はその XML を読み、ポートごとに 1 行を表示します。パイプは `--xml -` でも使えます。

PowerShell 5.1 では、パイプによって XML の文字コードが変わることがあります。エラーが出る場合は、`cmd /c` を使うか、WSL でパイプを実行してください。

## ラボでのスキャン

```powershell
phronesis 192.0.2.10 -p 80,443
```

この例ではドキュメント用に予約されたアドレスを使っています。自分のラボでは、作業範囲を管理できているターゲットに置き換えてください。

ラッパーは `-sV` による偵察を実行し、ポートごとにスクリプトを 1 つ提案します。`--run` を付けると、提案されたスクリプトを実行します。使う前に、コマンド、スクリプト、ターゲットを確認してください。

## 出力形式

- デフォルトでは、ポートごとに 1 行：`host:port/tcp [service] script`。
- `--format jsonl` または `-json`：判断ごとに JSON オブジェクト 1 つ。
- `--commands`：Nmap コマンドだけ。
- `--table`：ターミナルで読みやすい表。
- `--silent`：`[INF]` メッセージを隠し、結果とエラーは残します。

例：

```powershell
phronesis --xml scan.xml --format jsonl
phronesis --xml scan.xml --table
nmap -Pn -sV -oX - 10.10.10.5 | phronesis --commands
```

`[INF]`、`[WRN]`、`[ERR]` のメッセージは stderr に出力されます。結果は stdout に出力されるので、リダイレクトしたりパースしたりできます。

デフォルトの出力例：

```text
192.0.2.10:80/tcp [http] http-title
192.0.2.10:443/tcp [https] STOP
```

`STOP` は、そのポートではプールのどのスクリプトもコストに見合わないことを意味します。

## 終了コード

| コード | 意味 |
|---:|---|
| 0 | 成功 |
| 1 | エラー（モデルが見つからない、実行に失敗したなど） |
| 2 | 無効な引数、読めない XML、または空の標準入力 |

## 便利なオプション

| オプション | 効果 |
|---|---|
| `--xml FICHIER` | 既存の XML を解析する。`-` で stdin から読む |
| `-p PORTS` | 基本的な偵察の対象ポートを絞る |
| `--top N` | モデルに送る候補の数を制限する |
| `--scripts LISTE` | 候補のリストを強制する |
| `--allow-risky` | intrusive、brute、dos、exploit、malware、fuzzer の公式スクリプトを許可する |
| `--all-scripts` | 安全なコミュニティ製スクリプトを自動プールに追加する |
| `--allow-external` | 第三者に接続するスクリプトを許可する |
| `--method` | 単一アクションモードのエンジン：`sequence` または `generative`。`suggest` は常に `sequence` を使う |
| `--no-templates` | 提案用のテンプレートをすべて無視する |
| `--datadir DOSSIER` | 別の NSE ライブラリルートを使う |
| `--model-dir DOSSIER` | 別のモデルフォルダーを指定する |
| `--device cpu|cuda:0` | 推論に使うハードウェアを選ぶ |
| `--timeout SECONDES` | Nmap コマンドのタイムアウト |
| `--run` | 提案されたスクリプトを実行する |
| `-o FICHIER` | 結果をファイルに書き出す |
| `-nc` | 色付けを無効にする |
| `-v` | コマンドと詳細を表示する |

## 候補の選び方

`--top` はモデルに送る候補の数を制限します。`--scripts` は特定のリストを強制します。オプションがなければ、ラッパーがサービスとポートからリストを組み立てます。

自動プールに含まれるのは、カテゴリーが `safe`、`default`、`discovery`、`version`、`vuln`、`auth`、`info` のいずれかに該当する公式スクリプトだけです。リスクのあるスクリプトには `--allow-risky`、コミュニティ製スクリプトには `--all-scripts`、外部スクリプトには `--allow-external` が必要です。ドキュメント化された安全な個人スクリプトは、`--personal-dir` でそのフォルダーを指定すると自動的に追加されます。`--scripts` はこれらのフィルターを適用せずに特定のリストを強制します。[NSE ライブラリ](bibliotheque-nse.md)を参照してください。

## 個人スクリプト

個人フォルダーは `--personal-dir`、またはプロファイルの `personal_dir` で有効になります。ドキュメント化された安全なスクリプトが自動で含まれるのは、この設定があるときです。環境変数 `NSE_PERSONAL` は、`--scripts` で指定したスクリプトを探すためだけに使われます。Phronesis は PATH 上の Nmap を使います。Windows で Nmap がネイティブにインストールされていない場合は WSL を経由するので、WSL から見えるパスを使ってください。

個人スクリプトは、その説明をもとに扱われます。実行する前に中身を確認してください。これは単なるデータではなく、実行可能なプログラムです。
