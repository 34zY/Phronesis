# インストール

Phronesis はローカルの CPU で動作します。自分からネットワークトラフィックを送ることはなく、収集済みの Nmap XML を解析できます。

## 前提条件

| 用途 | 必要なもの |
|---|---|
| 既存の XML を解析する | Python 3.10 以上（3.11 で動作確認済み）、PyTorch、プロジェクトの依存パッケージ、モデルの重み |
| ライブスキャンを実行する | 上記すべて、インストール済みの Nmap、ターゲットに対する明示的な許可 |
| Windows でライブスキャンする | PATH 上のネイティブ Nmap、または使用するディストリビューションに Nmap を入れた WSL |

Safetensors モデルは約 988 MB、GGUF Q8_0 は約 506 MB です。XML の解析に GPU は必要ありません。RAM はモデルと送信するコンテキストを収められる容量が必要です。

## 最小構成

| リソース | 最小 | 推奨 |
|---|---|---|
| OS | Windows 10、Linux、macOS（64 ビット） | |
| Python | 3.10 | 3.11 |
| プロセッサー | PyTorch が対応する x86-64 または ARM64、4 コア | 8 コア以上 |
| RAM、Safetensors（`phronesis`、`suggest`） | 6 GB | 8 GB |
| RAM、`llama.cpp` 経由の GGUF | 2 GB | 4 GB |
| ディスク | 3 GB：Safetensors の重み、CPU 版 PyTorch、依存パッケージ、NSE ライブラリ | GGUF を含めて 4 GB |
| GPU | 不要 | 任意、CUDA |
| Nmap | ライブスキャンする場合のみ | |

これらの数値は実測に基づいています。CPU では Phronesis は重みを float32 で読み込みます。読み込み後のプロセスは 2.6 GB の RAM を使い、候補 14 個のポートを採点するときに 3.6 GB でピークになります。GGUF の `llama.cpp` サーバーのピークは 650 MB です。テストマシンは 8 コア 16 スレッドの Intel Core、Windows 11、Python 3.11、PyTorch 2.6 です。候補 3〜5 個のポートでは採点の中央値が 1 ポートあたり 1.7〜2.6 秒、候補 14 個では約 6.8 秒でした。プロセッサーが遅いと時間は延びますが、結果は変わりません。

!!! note "PyTorch は別途インストールします"
    既存の CUDA 環境を壊さないよう、`requirements.txt` では PyTorch のバージョンを固定していません。[PyTorch 公式のセレクター](https://pytorch.org/get-started/locally/)から自分のマシンに合ったバージョンを入れてから、残りをインストールしてください。

!!! tip "GPU なしの PyTorch"
    Linux では、`pip install torch` はデフォルトで容量の大きい CUDA 版をダウンロードします。CPU のみで使うなら `pip install torch --index-url https://download.pytorch.org/whl/cpu` を使ってください。Windows ではデフォルトの wheel が CPU でもそのまま使えます。

## コードを取得する

```bash
git clone https://github.com/34zY/Phronesis.git
cd Phronesis
```

重みは Git リポジトリに含まれていません。Phronesis がデフォルトで探す `ship/hf` に、Hugging Face からダウンロードしてください。

```bash
python -m pip install huggingface_hub
hf download 34zY/Phronesis --local-dir ship/hf
```

## パッケージをインストールする

=== "Windows"

    ```powershell
    python -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install --upgrade pip
    python -m pip install torch
    python -m pip install -r requirements.txt
    python -m pip install -e .
    ```

=== "Linux と macOS"

    ```bash
    python -m venv .venv
    source .venv/bin/activate
    python -m pip install --upgrade pip
    python -m pip install torch
    python -m pip install -r requirements.txt
    python -m pip install -e .
    ```

インストールすると `phronesis` コマンドが使えるようになります。`python nmap_select.py` でスクリプトを直接実行することもできます。

## ファイルの場所

| 項目 | 場所 |
|---|---|
| Safetensors の重み、トークナイザー、チャットテンプレート | `ship/hf/` |
| 代替の重み | `model/`（`ship/hf/` がない場合に使用） |
| 同梱の NSE ライブラリ | `nse-library/` |
| オフラインスキャンの例 | `examples/quickstart-scan.xml` |

!!! tip "モデルを別の場所に置く場合"
    `--model-dir chemin/vers/le/dossier` で、`model.safetensors`、`tokenizer.json`、`chat_template.jinja` を含む任意のフォルダーを指定できます。モデルカード [:simple-huggingface: 34zY/Phronesis](https://huggingface.co/34zY/Phronesis) はまだ非公開です。アクセスは [:fontawesome-brands-github: Phronesis の GitHub リポジトリ](https://github.com/34zY/Phronesis)から申請してください。

## インストールを確認する

```powershell
phronesis --xml examples/quickstart-scan.xml --top 8
```

モデルが読み込まれ、スクリプトまたは `STOP` を選び、対応する Nmap コマンドを表示します。実行はしません。このコマンドはトラフィックを一切送りません。モデルの読み込み後、CPU での採点は候補 3〜5 個のポートで 1 ポートあたり中央値 1.7〜2.6 秒、候補 14 個では約 6.8 秒です。

NSE ライブラリとその状態を確認するには、次を実行します。

```powershell
phronesis --catalog
phronesis update-db --check
```

`--catalog` は利用できるスクリプトを一覧表示します。`update-db --check` はローカルライブラリの整合性（ハッシュとマニフェスト）を確認します。ソースレジストリは読まず、何も変更しません。

## よくある問題

| 症状 | 考えられる原因 | 対処 |
|---|---|---|
| `modèle Phronesis introuvable` | `ship/hf/` フォルダーがない、または不完全 | 重みを含むフォルダーを `--model-dir` で指定する |
| インストール後に `phronesis` が見つからない | 仮想環境が有効になっていない | `.venv` を有効にし直すか、`python nmap_select.py` を使う |
| Windows で Nmap が見つからない | Nmap が PATH にも WSL にもない | Nmap をインストールするか、収集済みの XML を渡す |
| 解析がとても遅い | CPU で実行している、ポートが多い | `--top` を減らすか、`--device cuda` で GPU を使う |
| 読み込み時に CUDA エラーが出る | CUDA なしの PyTorch がインストールされている | 対応する CUDA 版の PyTorch を入れ直す |

## 次のステップ

- [クイックスタート](quickstart.md)：最初の判断を得る。
- [使い方](guide/utilisation.md)：オプションと出力形式。
- [NSE ライブラリ](guide/bibliotheque-nse.md)：スクリプトの追加とデータベースの更新。

コードと開発状況は [:fontawesome-brands-github: Phronesis の GitHub リポジトリ](https://github.com/34zY/Phronesis)にあります。モデルカードは [:simple-huggingface: Hugging Face](https://huggingface.co/34zY/Phronesis) にあります。
