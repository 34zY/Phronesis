# クイックスタート

3 つのコマンドで、Phronesis がデモ用 XML からスクリプトを選ぶ様子を確認できます。ネットワークトラフィックは発生しません。

!!! info "始める前に"
    Python 3.10 以上（3.11 で動作確認済み）、PyTorch、依存パッケージがインストールされている必要があります。まだの場合は[インストール](installation.md)を参照してください。

## 1. オフラインで試す

```powershell
phronesis --xml examples/quickstart-scan.xml --top 8
```

Phronesis はスキャンで判明している事実を読み取り、ポートごとに最大 1 つのスクリプトを選ぶか `STOP` を返し、対応する Nmap コマンドを表示します。`--top 8` はモデルに送る候補リストの数を制限します。

!!! warning "何も実行されません"
    デフォルトでは、コマンドは提案を表示するだけです。NSE スクリプトは起動しません。`--run` を付けると、選ばれたスクリプトが実際に実行されます。

## 2. 自分のスキャンを解析する

=== "既存の XML"

    ```powershell
    phronesis --xml chemin\vers\scan.xml --top 8
    ```

    選ばれたスクリプトと、そのままコピーできる Nmap コマンドが表示されます。

=== "パイプから"

    ```powershell
    nmap -Pn -sV -oX - 10.10.10.5 | phronesis
    ```

    Nmap に XML を標準出力へ書き出させるため、`-oX -` が必須です。`phronesis` はポートごとに 1 行を表示します。

=== "直接スキャン"

    ```powershell
    phronesis 10.10.10.5 -p 80,443
    ```

    この形式では `-sV` による偵察を実行し、ポートごとに判断を求めます。Windows では PATH 上の Nmap を使い、見つからなければ WSL を使います。許可されたターゲットにだけ使ってください。

## 3. 出力形式を選ぶ

```powershell
phronesis --xml scan.xml --format jsonl   # un objet JSON par décision
phronesis --xml scan.xml --table          # tableau lisible
phronesis --xml scan.xml --commands       # commandes Nmap seules
```

これらの出力は、Phronesis をオーケストレーションスクリプトに組み込むときに使います。

## 4. 順位付けの全体を見る

デフォルトモードはアクションを 1 つ返します。`suggest` は各候補を採点し、確率を表示します。

```powershell
phronesis suggest --xml examples/quickstart-scan.xml --top-k 5
```

テキスト出力では、各行に順位、スクリプト、与えられたリストに対する条件付き確率が表示されます。`--explain` を付けると、テンプレートがスコアを変更した場合にその理由が追加されます。`--format jsonl` では生のスコアと `calibrated` フィールドが追加されます。このフィールドは、学習データ外のコンテキストでのキャリブレーションが済むまで `false` のままです。

!!! tip "さらに詳しく"
    [提案とテンプレート](guide/suggestions.md)では、プロファイル、しきい値、独自ルールを説明しています。[NSE ライブラリ](guide/bibliotheque-nse.md)では、自分のスクリプトを追加する方法とデータベースの更新方法を説明しています。

## すべてのユースケース

| ケース | コマンド | 動作 |
|---|---|---|
| 既存の XML | `phronesis --xml scan.xml` | ポートごとに 1 つの判断 |
| 保存済みの XML から | `cat scan.xml` から `phronesis` へ（パイプ、下記参照） | 標準入力から XML を読む |
| Nmap から | `nmap -Pn -sV -oX -` から `phronesis` へ（パイプ） | スキャンと判断を続けて行う |
| 偵察してから選択 | `phronesis 10.10.10.5 -p 80,443` | `-sV` を実行し、スクリプトを提案する |
| 実際に実行 | `phronesis --xml scan.xml --run` | 選ばれたスクリプトを実行する |
| 順位付け | `phronesis suggest --xml scan.xml --top-k 5` | 候補を採点し、確率を表示する |
| 全候補の順位付け | `phronesis suggest --xml scan.xml --all-candidates` | 事前フィルターの上限なしでプール全体を採点する |
| 機械向け出力 | `phronesis --xml scan.xml --format jsonl` | 判断ごとに JSON オブジェクト 1 つ |
| 読みやすい表 | `phronesis --xml scan.xml --table` | 列形式で出力 |
| コマンドのみ | `phronesis --xml scan.xml --commands` | 判断なしで Nmap コマンドだけ |
| カタログ | `phronesis --catalog` | NSE ライブラリを一覧表示する |
| 整合性 | `phronesis update-db --check` | ローカルライブラリを検証する |
| 更新のシミュレーション | `phronesis update-db --dry-run --source-dir D:\nse-scripts` | 書き込まずに更新を準備する |
| 個人スクリプト | `phronesis --xml scan.xml --personal-dir .\mes-scripts` | ドキュメント化された安全なスクリプトを含める |
| 個人インデックス | `phronesis index --personal .\mes-scripts --output .\mes-scripts\catalog.jsonl` | 自分のスクリプトのカタログを書き出す |
| テンプレート | `phronesis suggest --xml scan.xml --templates templates` | ブースト、除外、追加のルールを適用する |
| テンプレートなし | `phronesis --xml scan.xml --no-templates` | すべてのテンプレートを無視する |
| プロファイル | `phronesis --xml scan.xml --profile templates\example-profile.yaml` | デフォルト値を読み込む |
| バージョン | `phronesis --version` | バージョンを表示する |

パイプを使う 2 つの形式は、正確には次のとおりです。

```bash
cat scan.xml | phronesis
nmap -Pn -sV -oX - 10.10.10.5 | phronesis
```

PowerShell では `Get-Content scan.xml | phronesis` も使えます。

便利な組み合わせの例です。

```powershell
# Les 5 meilleurs candidats, avec les raisons issues des templates
phronesis suggest --xml scan.xml --templates templates --top-k 5 --explain

# Tout le pool, en JSON, pour un script d'orchestration
phronesis suggest --xml scan.xml --all-candidates --format jsonl > decisions.jsonl

# Scripts persos, classement restreint aux scripts sûrs
phronesis suggest --xml scan.xml --personal-dir .\mes-scripts --top-k 3

# Mode une action, exécution comprise, sur une cible autorisée uniquement
phronesis 10.10.10.5 -p 80,443 --run
```

!!! danger "実際のトラフィック"
    `phronesis 10.10.10.5` と `--run` はトラフィックを送り、NSE スクリプトを実行します。`--xml`、`cat ... | phronesis`、`phronesis --catalog` はオフラインで動作し、トラフィックを発生させません。

## まとめ

| コマンド | 効果 |
|---|---|
| `phronesis --xml scan.xml` | ポートごとに 1 つの判断、表示のみ |
| `phronesis --xml scan.xml --run` | 選ばれたスクリプトを実行する |
| `phronesis suggest --xml scan.xml --top-k 5` | 確率付きで候補を順位付けする |
| `phronesis --catalog` | NSE ライブラリを一覧表示する |
| `phronesis update-db --check` | ローカルライブラリの整合性を確認する（変更なし） |

!!! danger "作業範囲と許可"
    Phronesis はターゲットもあなたの許可も確認しません。`--run` と直接スキャンは実際のトラフィックを送ります。実行する前に、ターゲット、コマンド、作業範囲を必ず確認してください。
