# デプロイ

## 用途別の要件

| 用途 | OS とソフトウェア | ハードウェア |
|---|---|---|
| Phronesis で XML を解析する | Windows、Linux、macOS(x64)、Python 3.10 以上（3.11 で動作確認済み）、PyTorch、`requirements.txt` の依存パッケージ、モデルの重み | 十分な CPU、GPU は任意 |
| Linux でアクティブスキャンする | 上記に加えてネイティブの Nmap | 許可されたターゲットへのネットワーク |
| Windows でアクティブスキャンする | PATH 上のネイティブ Nmap、または WSL とそのディストリビューション内の Nmap | ホストまたは WSL からのネットワーク |
| GGUF をサーバーで動かす | `--jinja` 付きの llama.cpp | llama.cpp のビルドに応じて CPU または GPU |

## モデルとディスク容量

- Safetensors：約 988 MB。ラッパーが使用します。
- GGUF Q8_0：約 506 MB。llama.cpp 用です。
- NSE ライブラリ：約 25 MB。`nse-library/` にあります。
- モデル、NSE カタログ、スキャン結果を置く容量を確保してください。

XML の解析に GPU は必要ありません。前のバージョンの CPU ベンチマークでは、Safetensors で 1 判断あたり中央値 7.4 秒でした。現在のバージョンはまだ CPU で測定していません。空きメモリはモデルと送信するコンテキストを収められる容量が必要です。

## インストール

PyTorch を別途インストールしてから、プロジェクトの依存パッケージを入れます。

```powershell
python -m pip install torch
python -m pip install -r requirements.txt
python -m pip install -e .
```

モデルは `ship/hf/` にあり、予備として `model/` も使われます。別の場所を使う場合は `--model-dir` を指定してください。NSE ライブラリは `nse-library/` にあります。別のライブラリルートを使う場合は、Phronesis の `--datadir` オプションを指定してください。

## ライブラリと NMAPDIR

ラッパーは、スクリプトを実行する Nmap に `NMAPDIR=nse-library/` を渡します。これにより Nmap は、インストール済みのデータファイルをそのまま使いながら、同梱のスクリプトと `nselib` を見つけられます。代わりに Nmap の `--datadir` オプションを渡さないでください。スクリプトだけでなく Nmap のデータファイルまで置き換わってしまいます。

Windows では、Phronesis は PATH 上の Nmap を使います。WSL を経由する場合、パスは `/mnt/...` 形式に変換されます。

## オフラインで使う

モデルが手元にあれば、XML の解析にネットワークアクセスは不要です。Nmap を起動することも、リモートのサービスに何かを送ることもありません。

```powershell
phronesis --xml scan.xml --top 8
```

## Windows と WSL

Windows では、ラッパーは PATH 上の Nmap を使い、WSL は予備としてのみ使います。WSL を使う場合は、使用するディストリビューションに Nmap をインストールし、パスが変換できることを確認してください。ラッパーはモデルとスクリプトのパスを `/mnt/...` 形式に変換します。

## 確認

```powershell
phronesis --xml examples/quickstart-scan.xml --top 8
```

コマンドをインストールしていない場合は、次のようにします。

```powershell
python nmap_select.py --xml examples/quickstart-scan.xml --top 8
```

このコマンドはモデルを読み込み、提案を表示します。スクリプトは一切実行しません。
