# 安装

Phronesis 在本地 CPU 上运行。它自身不发送任何网络流量，可以分析已经收集好的 Nmap XML。

## 前置条件

| 用途 | 需要什么 |
|---|---|
| 分析现有 XML | Python 3.10 及以上（已测试 3.11）、PyTorch、项目依赖、模型权重 |
| 实时扫描 | 以上全部，加上已安装的 Nmap，以及对目标的明确授权 |
| 在 Windows 上实时扫描 | PATH 中有原生 Nmap，或者 WSL 发行版中装有 Nmap |

Safetensors 模型约 988 MB，GGUF Q8_0 约 506 MB。分析 XML 不需要 GPU。内存需要容纳模型和发送的上下文。

## 最低配置

| 资源 | 最低 | 推荐 |
|---|---|---|
| 系统 | 64 位 Windows 10、Linux 或 macOS | |
| Python | 3.10 | 3.11 |
| 处理器 | PyTorch 支持的 x86-64 或 ARM64，4 核 | 8 核或以上 |
| 内存，Safetensors（`phronesis`、`suggest`） | 6 GB | 8 GB |
| 内存，通过 `llama.cpp` 运行 GGUF | 2 GB | 4 GB |
| 磁盘 | 3 GB：Safetensors 权重、CPU 版 PyTorch、依赖和 NSE 库 | 加上 GGUF 为 4 GB |
| GPU | 不需要 | 可选，CUDA |
| Nmap | 仅实时扫描需要 | |

这些数字来自实际测量。在 CPU 上，Phronesis 以 float32 加载权重：加载后进程占用 2.6 GB 内存，为一个有 14 个候选的端口打分时峰值为 3.6 GB。GGUF 的 `llama.cpp` 服务器峰值为 650 MB。测试机器是 8 核 16 线程的 Intel Core，运行 Windows 11、Python 3.11 和 PyTorch 2.6。在这台机器上，每个端口 3 到 5 个候选时打分中位数为 1.7 到 2.6 s，14 个候选时约 6.8 s。处理器较慢只会延长耗时，不会改变结果。

!!! note "PyTorch 需要单独安装"
    `requirements.txt` 没有固定 PyTorch，以免破坏已有的 CUDA 安装。请先从 [PyTorch 官方选择器](https://pytorch.org/get-started/locally/)安装适合你机器的版本，再安装其余依赖。

!!! tip "没有 GPU 时的 PyTorch"
    在 Linux 上，`pip install torch` 默认会下载体积很大的 CUDA 版本。仅使用 CPU 时请执行：`pip install torch --index-url https://download.pytorch.org/whl/cpu`。在 Windows 上，默认的 wheel 就适用于 CPU。

## 获取代码

```bash
git clone https://github.com/34zY/Phronesis.git
cd Phronesis
```

权重不在 Git 仓库中。请从 Hugging Face 下载到 `ship/hf`，Phronesis 默认在这里查找：

```bash
python -m pip install huggingface_hub
hf download 34zY/Phronesis --local-dir ship/hf
```

## 安装软件包

=== "Windows"

    ```powershell
    python -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install --upgrade pip
    python -m pip install torch
    python -m pip install -r requirements.txt
    python -m pip install -e .
    ```

=== "Linux 和 macOS"

    ```bash
    python -m venv .venv
    source .venv/bin/activate
    python -m pip install --upgrade pip
    python -m pip install torch
    python -m pip install -r requirements.txt
    python -m pip install -e .
    ```

安装后会生成 `phronesis` 命令。也可以直接用 `python nmap_select.py` 运行脚本。

## 文件位置

| 内容 | 位置 |
|---|---|
| Safetensors 权重、tokenizer 和聊天模板 | `ship/hf/` |
| 备用权重 | `model/`，在 `ship/hf/` 不存在时使用 |
| 自带的 NSE 库 | `nse-library/` |
| 离线扫描示例 | `examples/quickstart-scan.xml` |

!!! tip "模型放在磁盘其他位置"
    `--model-dir chemin/vers/le/dossier` 可以指向任何包含 `model.safetensors`、`tokenizer.json` 和 `chat_template.jinja` 的文件夹。模型卡片 [:simple-huggingface: 34zY/Phronesis](https://huggingface.co/34zY/Phronesis) 目前仍是私有的，请通过 [:fontawesome-brands-github: Phronesis GitHub 仓库](https://github.com/34zY/Phronesis)申请访问。

## 验证安装

```powershell
phronesis --xml examples/quickstart-scan.xml --top 8
```

模型加载后会选择一个脚本或 `STOP`，然后显示对应的 Nmap 命令，但不执行。这条命令不发送任何流量。模型加载完成后，在 CPU 上每个端口 3 到 5 个候选时打分中位数为 1.7 到 2.6 s，14 个候选时约 6.8 s。

检查 NSE 库及其状态：

```powershell
phronesis --catalog
phronesis update-db --check
```

`--catalog` 列出可用脚本。`update-db --check` 检查本地库的完整性（哈希和 manifest），不读取来源清单，也不做任何修改。

## 常见问题

| 现象 | 可能原因 | 解决方法 |
|---|---|---|
| `modèle Phronesis introuvable` | `ship/hf/` 文件夹不存在或不完整 | 用 `--model-dir` 指向包含权重的文件夹 |
| 安装后提示找不到 `phronesis` | 虚拟环境未激活 | 重新激活 `.venv`，或运行 `python nmap_select.py` |
| Windows 上找不到 Nmap | Nmap 既不在 PATH 中，也不在 WSL 中 | 安装 Nmap，或者传入已经收集的 XML |
| 分析非常慢 | 在 CPU 上运行，端口较多 | 减小 `--top`，或通过 `--device cuda` 使用 GPU |
| 加载时出现 CUDA 错误 | 安装的 PyTorch 不带 CUDA | 重新安装对应 CUDA 版本的 PyTorch |

## 下一步

- [快速上手](quickstart.md)：得到第一个决策。
- [使用方法](guide/utilisation.md)：选项和输出格式。
- [NSE 脚本库](guide/bibliotheque-nse.md)：添加脚本和更新数据库。

代码和问题跟踪在 [:fontawesome-brands-github: Phronesis GitHub 仓库](https://github.com/34zY/Phronesis)。模型卡片在 [:simple-huggingface: Hugging Face](https://huggingface.co/34zY/Phronesis)。
