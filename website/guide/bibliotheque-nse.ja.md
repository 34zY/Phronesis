# 同梱の NSE ライブラリ

Phronesis には、すぐに使える NSE ライブラリが `nse-library/` に同梱されています。一般的な用途であれば、ほかの場所でスクリプトを探す必要はありません。

## 内容

- `scripts/` に Nmap 7.992 の公式スクリプト 619 個。
- `nselib/` に対応する `nselib`。ほとんどのスクリプトで必要です。
- `community/` に重複を除いたコミュニティ製スクリプト 30 個。hackertarget、vulners、psc4re、個人のスクリプトなどです。
- `sources/` に各コレクションの完全なコピーと重複分。出所を残すためのもので、自動では読み込まれません。
- `catalog.jsonl`、`manifest.json`、`LICENSES/`、`THIRD_PARTY_NOTICES.md`。

## 自動プール

デフォルトでは、セレクターはカテゴリーが `safe`、`default`、`discovery`、`version`、`vuln`、`auth`、`info` のいずれかに該当する公式スクリプトだけを提案します。`intrusive`、`brute`、`exploit`、`dos`、`malware`、`fuzzer`、`external` のスクリプト、コミュニティ製スクリプト、個人スクリプトは除外されます。

これらを使うには、次の方法があります。

- `--scripts identifiant` で、特定のスクリプトを 1 つ以上強制的に指定します。
- `--allow-risky` で、intrusive、brute、dos、exploit、malware、fuzzer の公式スクリプトを許可します。
- `--all-scripts` で、安全なコミュニティ製スクリプトを自動プールに追加します。
- `--allow-external` で、第三者にデータを送る `external` スクリプトを許可します。
- ドキュメント化された安全な個人スクリプトは、`--personal-dir` でそのフォルダーを指定すると自動的に追加されます。それ以外の場合は `--scripts` で明示的に指定します。

モデルが受け取るのは、スクリプトの ID と `@output` の説明だけです。モデルが選べる範囲は候補プールで決まります。

## コミュニティ製スクリプトでのテスト

次のテストでは、WordPress の状態に対してコミュニティ製の候補を 1 つ強制します。選べるアクションが 1 つしかないので、このテストで確認できるのはパス全体と表示であり、モデルの好みではありません。`http-wordpress-info` は hackertarget コレクションのスクリプトです。

```powershell
phronesis --xml examples/community-scan.xml --scripts http-wordpress-info --silent
```

![コミュニティ製スクリプトの選択](../assets/phronesis-community.gif)

`--all-scripts` は安全なコミュニティ製スクリプトを自動プールに追加します。それでもモデルは公式スクリプトを選んだり、`STOP` を返したりすることがあります。特定のコミュニティ製スクリプトをテストするなら、`--scripts` で明示的に指定してください。

## ライセンス

Nmap の公式スクリプトは Nmap Public Source License 0.95 で提供されています。条文は `LICENSES/nmap-NPSL.txt` にあります。

コミュニティ製のコレクションは、それぞれのライセンスを維持しています。LICENSE ファイルのないコレクションは、`THIRD_PARTY_NOTICES.md` で `unlicensed` と記載されています。これらの再配布が可能かどうかは確認していません。ライブラリを再公開する前に、ライセンス表記を確認してください。

## ライブラリを検証する

```powershell
python tools/build_nse_library.py --check
```

このコマンドは、SHA-256 ハッシュ、カタログ、ID の一意性、`script.db` の整合性を確認します。スクリプトは一切実行しません。

## ライブラリを構築し直す

構築はローカルのコレクションから行い、ネットワークは使いません。

```powershell
python tools/build_nse_library.py --source D:\nse-scripts --dest nse-library --update
```

このコマンドは `catalog.jsonl`、`manifest.json`、`data/nse-catalog.jsonl` を書き換えます。想定外の公式コミットは、`--allow-commit-mismatch` がなければ拒否します。

## Nmap で使う

ラッパーは、スクリプトを実行する Nmap に `NMAPDIR` を渡します。`--datadir` は使いません。これを使うと Nmap のデータファイルまで置き換わってしまうからです。

Windows では、Phronesis は PATH 上の Nmap を使います。WSL を経由する場合、`NMAPDIR` は `/mnt/...` 形式のパスに変換されます。その際は、フォルダーが WSL から読めることを確認してください。

## ライブラリの更新

```powershell
phronesis update-db --check
phronesis update-db --dry-run --source-dir D:\nse-scripts
phronesis update-db --source-dir D:\nse-scripts
phronesis update-db --rollback
```

このコマンドはステージング用のライブラリを構築し、ハッシュとカタログを検証し、旧バージョンをバックアップしてから置き換えます。個人スクリプト、テンプレート、モデルには手を触れません。更新中にスクリプトが実行されることはありません。

レジストリ `nseft-sources.json` で、バージョンを固定したソースを追加できます。

```powershell
phronesis update-db --registry nseft-sources.json --source nmap-official --dry-run
phronesis update-db --registry nseft-sources.json --source nmap-official
phronesis update-db --registry nseft-sources.json --source nmap-official-tarball --online --dry-run
phronesis update-db --registry nseft-sources.json --source all
```

- `--source all` はレジストリからライブラリを構築し直します。現在のインストールよりスクリプトが少し減ることがあります。正確な数は更新の最後に表示されます。
- アーカイブは、SHA-256 がレジストリに固定された値と一致する場合だけ受け付けます。
- `--online` を明示しない限り、ネットワークにはアクセスしません。`--archive` を使うと、ダウンロード済みのファイルを使えます。
- ライセンスのないソースは、警告と通常のライセンス表記付きで含まれます。`--strict-license` を付けるとブロックされます。`--force` を付けると、SHA-256 が固定されていないアーカイブも受け付けます。
- 宣言された Ed25519 署名は、`cryptography` モジュールがインストールされていれば検証されます。インストールされていなければ、更新は先に進みません。同梱のレジストリは署名を宣言していません。整合性は固定された SHA-256 に頼っており、ソースの真正性までは保証しません。
- `--dry-run` は一時フォルダーで構築と検証を行い、ライブラリには書き込みません。
- `--rollback` は最新のバックアップを復元します。

## 個人スクリプト

専用の個人フォルダーは `phronesis index --personal DIR --output FILE` でインデックスを作り、`phronesis suggest --personal-dir DIR` で使えます。ドキュメント化された安全なスクリプトは自動で含まれ、それ以外は明示的な指定が必要です。[提案とテンプレート](suggestions.md)を参照してください。

## セキュリティ

NSE スクリプトは実行可能な Lua コードです。デフォルトのプールはリスクのない公式スクリプトに限られますが、`--scripts`、`--allow-risky`、`--run` は明示的な操作です。実行する前に、コマンドと作業範囲を必ず確認してください。
