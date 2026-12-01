# 提案、確率、テンプレート

`phronesis suggest` は、スクリプトを 1 つだけ選ぶのではなく、ポートごとに複数のスクリプトを順位付けします。各候補には、シーケンススコアと、与えられたリストに対する条件付き確率が付きます。

## 使い方

```powershell
phronesis suggest --xml examples\demo-scan.xml --all-scripts --top-k 5
phronesis suggest --xml scan.xml --templates templates --format jsonl
phronesis suggest --xml scan.xml --personal-dir .\mes-scripts --top-k 8
```

主なオプション：

- `--max-candidates N`：ポートごとに採点するスクリプトの数。デフォルトは 24。
- `--all-candidates`：上限を設けず、フィルター後のプール全体を採点します。
- `--top-k N`：表示する提案の数。
- `--min-prob P`：このしきい値未満の提案を隠します。
- `--stop-threshold P`：STOP の確率がこのしきい値を超えたら STOP と判断します。
- `--all-scripts`：安全なコミュニティ製スクリプトをプールに追加します。
- `--allow-risky`：intrusive、brute、dos、exploit、malware、fuzzer の公式スクリプトを許可します。
- `--allow-external`：第三者のサービスに接続するスクリプトを許可します。
- `--templates DOSSIER`：YAML テンプレートを読み込みます。
- `--profile FICHIER`：デフォルト値のプロファイルを読み込みます。
- `--explain`：テンプレートによる理由を追加します。テンプレートがなければ何も追加されません。

## 確率についての正直な説明

モデルは `rlvr-full2` で蒸留されており、これにはベンチマークの validation と test の split が含まれています。そのため、これらのコンテキストで表示される確率は **in-sample** であり、候補リストに対する条件付きのものです。同梱ファイルは `calibration_scope: none` です。`in_sample` のスコープはフィッティング後にのみ現れ、`fresh_contexts` には新規データセットが必要です。これらの確率を、検証済みの発見頻度として読まないでください。

softmax の温度は `scripts/calibrate_probabilities.py` で、NLL を最小化してフィッティングします。フィッティングしてもスコアが検証済みの確率になるわけではありません。`calibrated: true` と書くには、`data/distill.jsonl` に含まれないことが証明された、ラベル付きの新規データセットが引き続き必要です。

`nseft/calibration.json` には、採用した温度、スコープ、制限が記録されています。同梱版はフィッティングされていません。`temperature` は 1.0、`calibration_scope` は `none`、`calibrated` は `false` です。validation split での最良の NLL は 3.0 付近ですが、新規データセットで測定するまではフィッティング結果を公開しません。

個人スクリプトはゼロショットで採点されます。そのスコアは ID と説明のもっともらしさを表すもので、検証済みの確率ではありません。

## テンプレート

テンプレートは YAML または JSON のファイルで、コードは含みません。Nmap の状態にマッチし、候補を調整します。

```yaml
schema: 1
id: http-any-port
when:
  service: [http, https, domain]
  product: ["*nginx*", "*apache*", "*httpd*"]
apply:
  scripts: ["http-*", "ssl-*"]
  add: ["http-title"]
  exclude: ["http-brute", "*-dos"]
  logit_boost: 0.7
  stop: false
```

- `when`：条件は AND、リストは OR です。glob は大文字と小文字を区別しません。
- `scripts`：すでに候補になっているスクリプトのうち、ブーストするもの。
- `add`：カタログからスクリプトを追加します。セキュリティフィルターで許可されている場合だけです。
- `exclude`：候補から除外します。ブーストより優先されます。
- `logit_boost`：logit 空間での加算的な調整。
- `stop`：マッチしたポートで STOP を強制します。

付属の例：`templates/http-any-port.yaml`、`templates/wordpress.yaml`。

## プロファイル

YAML または JSON のプロファイルで、コードを書かずにセッションのデフォルトを決められます。

```powershell
phronesis suggest --xml scan.xml --profile templates/example-profile.yaml
```

テンプレート、プール、`top_k`、`max_candidates`、`min_prob`、`stop_threshold`、出力形式、パス、デバイスを設定できます。コマンドラインで明示的に渡したオプションが優先されます。相対パスはプロファイルのフォルダーを基準にします。64 KiB を超えるプロファイルや、未知のキーを含むプロファイルは拒否されます。

## 個人スクリプト

```powershell
phronesis index --personal .\mes-scripts --output .\mes-scripts\catalog.jsonl
phronesis suggest --xml scan.xml --personal-dir .\mes-scripts
```

個人スクリプトは、ドキュメント化されていて、安全に分類され、専用フォルダーに置かれていれば自動で含まれます。説明やカテゴリーのないスクリプトは、明示的な指定が必要です。公式スクリプトと ID が重複した場合は、デフォルトで公式が優先されます。`--personal-overrides` で優先順位を逆にできます。

## データベースの更新

```powershell
phronesis update-db --check
phronesis update-db --dry-run --source-dir D:\nse-scripts
phronesis update-db --registry nseft-sources.json --source nmap-official --dry-run
phronesis update-db --registry nseft-sources.json --source nmap-official-tarball --online
phronesis update-db --rollback
```

`update-db` はステージング用のライブラリを構築し、ハッシュとカタログを検証し、旧ライブラリをバックアップしてから置き換えます。モデル、テンプレート、個人スクリプトには手を触れません。更新中にスクリプトが実行されることはありません。レジストリはアーカイブの SHA-256 を固定しており、ネットワークにアクセスするのは `--online` を付けたときだけです。ライセンスのないソースは警告付きで含まれます。`--strict-license` を付けるとブロックされます。[NSE ライブラリ](bibliotheque-nse.md)を参照してください。

## 制限

- 確率は与えられたリストに依存します。候補を 1 つ追加すると値が変わります。
- スコアは対数確率の和で、長さによる正規化はしていません。そのため、長い ID はわずかに不利になることがあります。
- CPU では、モデルは float32 で動作します。採点にかかる時間は、test split の候補 3〜5 個でプロンプト処理を含めて 1 ポートあたり中央値 1.7〜2.6 秒、候補 14 個では約 6.8 秒です。候補の数とプロンプトの長さが増えると、コストも増えます。
- 候補が 14 個を超えるか、プロンプトが 1,572 トークンを超えるポートは、学習データの範囲外です。`suggest` は警告と JSONL の `"in_training_range": false` でそれを知らせます。学習データ外の確認用データでは、厳密な top-1 は 13.7 % です。
- テンプレートでセキュリティフィルターを回避することはできません。
- `update-db` はハッシュとコミットで整合性を検証しますが、侵害されたソースの真正性までは検証しません。
