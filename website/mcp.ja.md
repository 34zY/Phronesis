# MCP と Claude スキル

MCP（Model Context Protocol）は、AI クライアントから別のプログラムのツールを呼び出すためのプロトコルです。このローカル stdio サーバーを使うと、Claude は既存の Nmap XML を Phronesis に渡して NSE スクリプトを順位付けできます。サーバーは提案とコマンド文字列を返すだけで、Nmap の実行やスキャントラフィックの送信は行いません。

ツールは `suggest_scripts(xml, top_k=5, personal_dir=None)` の 1 つだけです。`xml` は XML の本文であり、ファイルパスではありません。

## インストールと簡単なテスト

リポジトリのルートで、Phronesis が既に動作する Python 環境を使います。[インストール](installation.md)も参照してください。同じ環境に `mcp` をインストールし、サーバーを確認します。

```bash
python -m pip install mcp
python -m py_compile integrations/mcp/phronesis_mcp.py
python -m pytest tests/test_mcp_suggest.py
```

stdio サーバーを手動で起動します。

```bash
python integrations/mcp/phronesis_mcp.py
```

stdin でクライアントを待つのは正常です。Claude に接続する前に、この手動テストを Ctrl+C で終了してください。クライアントが別のサーバープロセスを起動します。

## Claude への接続

### Claude Code: プロジェクトの `.mcp.json`

リポジトリのルートにこのファイルを置き、そのディレクトリから Claude Code を起動します。`python` は `mcp` を含む環境を指す必要があります。環境変数は Claude Code が展開します。空の代替値により個人スクリプトなしでも利用できますが、その場合に指定した `personal_dir` は拒否されます。

```json
{
  "mcpServers": {
    "phronesis": {
      "command": "python",
      "args": [
        "integrations/mcp/phronesis_mcp.py"
      ],
      "env": {
        "PHRONESIS_PERSONAL_ROOT": "${PHRONESIS_PERSONAL_ROOT:-}",
        "PHRONESIS_DEVICE": "cpu"
      }
    }
  }
}
```

### Claude Code: コマンドライン

`.mcp.json` を編集する代わりの方法です。Claude Code 2.1.333 の `claude mcp add --help` で構文を確認しました。プロジェクト設定を書き込むため、コネクターを登録するときだけ実行してください。Claude の起動前に `PHRONESIS_PERSONAL_ROOT` を設定すると、サーバーに継承されます。

```bash
claude mcp add --transport stdio --scope project phronesis --env PHRONESIS_DEVICE=cpu -- python integrations/mcp/phronesis_mcp.py
```

### Claude Desktop

Settings > Developer > Edit Config を開きます。設定ファイルは Windows では `%APPDATA%\Claude\claude_desktop_config.json`、macOS では `~/Library/Application Support/Claude/claude_desktop_config.json` です。このエントリーを `mcpServers` に追加し、すべての仮のパスを置き換えてから Desktop を完全に再起動します。インタープリターには `mcp` が必要です。`PHRONESIS_PERSONAL_ROOT` は個人スクリプトのフォルダーを含む、実在する親ディレクトリにします。

```json
{
  "mcpServers": {
    "phronesis": {
      "command": "C:\\CHEMIN\\VERS\\python.exe",
      "args": [
        "C:\\CHEMIN\\VERS\\phronesis-nmap-selector\\dev\\integrations\\mcp\\phronesis_mcp.py"
      ],
      "env": {
        "PHRONESIS_PERSONAL_ROOT": "C:\\CHEMIN\\VERS\\nse-personnels",
        "PHRONESIS_DEVICE": "cpu"
      }
    }
  }
}
```

## スキルのインストール

`integrations/claude/phronesis/` フォルダー全体を、すべての Claude Code プロジェクトで使うなら `~/.claude/skills/phronesis/` に、特定のプロジェクトだけで使うならそのルートの `.claude/skills/phronesis/` にコピーします。そのフォルダー内に `SKILL.md` がある状態にしてください。これらは Claude Code の保存先です。このバージョンで Desktop がスキルを読み込むかは未検証です。

スキルでは、提案された Nmap コマンドごとに実行前の明示的な同意を必須にしています。コネクターの登録だけではスキルはインストールされません。

## 使用例

`tests/test_mcp_suggest.py` にある 2 つのデモスクリプトを、設定したルート配下の `my-nse` に配置した状態で、次のように依頼します。

```text
examples/quickstart-scan.xml を読み、XML 本文を top_k=6、personal_dir="my-nse" で suggest_scripts に渡してください。順位、出典、返されたコマンドそのものを表示してください。Nmap は実行しないでください。
```

443/tcp HTTPS の CPU 参照結果です。確率は小数第 3 位に丸めています。

| スクリプト | 確率 | 出典 |
|---|---|---|
| `http-title` | 0.291 | `official` |
| `http-server-header` | 0.198 | `official` |
| `http-methods` | 0.182 | `official` |
| `http-internal-admin-panel` | 0.157 | `personal` |
| `http-robots.txt` | 0.066 | `official` |
| `http-aspnet-debug` | 0.051 | `official` |

表示される提案です。実行の指示ではありません。

```text
nmap -Pn -sV -p 443 --script http-title 192.0.2.10
```

Claude は何も実行していないことを明記する必要があります。確率は候補間の比較であり、校正済みの信頼度ではありません。GPU の値は少し異なる場合があります。`my-nse` はデモ用の構成で、リポジトリのルートに同梱されたフォルダーではありません。個人スクリプトがない場合は `personal_dir` を省略します。

## 範囲と設定

- XML の上限は 2 MiB（UTF-8 で 2,097,152 バイト）、子プロセスのタイムアウトは 120 秒です。
- `top_k` は 1〜14 の整数で、既定値は 5 です。候補の上限はポートごとに 14 件です。
- 戻り値の `results` にはホスト、ポート、プロトコル、サービス、順位とコマンドが含まれます。CLI がコマンドを提案しない場合、`command` は `null` になります。
- スキャンや NSE の実行、XML ファイルパスの受け付け、設定したルート外の個人スクリプトの読み取りは行いません。

| 変数 | 用途 / 既定値 |
|---|---|
| `PHRONESIS_PERSONAL_ROOT` | `personal_dir` を許可するルートです。未設定なら拒否します。個人スクリプトの相対パスはこの配下で解決し、解決後にルート外になるパスは拒否します。 |
| `PHRONESIS_CLI` | CLI の実行ファイルまたは `.py` のパスです。既定値はリポジトリの `nmap_select.py` です。 |
| `PHRONESIS_PYTHON` | CLI が `.py` の場合のみ使用します。リポジトリの Windows パス `.venv-grpo/Scripts/python.exe` が存在すればそれを使い、なければサーバーのインタープリターを使います。 |
| `PHRONESIS_DEVICE` | `--device` に渡します。未設定なら CLI が選択します。参照値との比較には `cpu` を指定します。 |

コード上の注意: サーバー冒頭のコメントでは現在のインタープリターが既定とされていますが、実際の `_cli_command()` は上記のとおりリポジトリの venv を優先します。

## トラブルシューティング

- `ModuleNotFoundError: mcp`: コネクターが使用するインタープリターに `mcp` をインストールしてください。Phronesis 用の別のインタープリターは `PHRONESIS_PYTHON` で指定できます。
- `personal_dir` が拒否される: サーバーのルート変数、フォルダーの存在、解決後の位置を確認します。拒否を回避するため別の外部パスを試してはいけません。
- CPU/GPU の差: `PHRONESIS_DEVICE=cpu` を設定し、スコアを比較する前に `PHRONESIS_PYTHON` を確認します。
- 起動しない: Python、スクリプトのパス、JSON、クライアントのログを確認し、同じインタープリターで手動起動します。stdin で静かに待機しているだけなら起動失敗ではありません。

## 検証と出典

ローカルで確認済み: Python 3.11.9、`mcp` 2.3.0、stdio の初期化と唯一のツールの検出、コンパイル、および 7 件のテスト成功。Claude Code の登録構文は `--help` で確認しましたが、コネクターの登録は行っていません。`mcp` は既にインストールされていたため、インストールコマンドは `--help` で確認しました。

Claude Desktop への接続とスキルの読み込み、MCP 1.x、新しい環境への依存関係のインストール、GPU の出力は、このバージョンでは未検証です。

出典: `integrations/mcp/phronesis_mcp.py`、`integrations/claude/phronesis/SKILL.md`、`tests/test_mcp_suggest.py`。クライアントの公式手順:

- [Claude Code MCP](https://code.claude.com/docs/en/mcp)
- [Claude Code skills](https://code.claude.com/docs/en/skills)
- [Claude Desktop MCP](https://modelcontextprotocol.io/docs/develop/connect-local-servers)
