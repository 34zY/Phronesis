# 部署

## 使用场景

| 场景 | 系统和软件 | 硬件 |
|---|---|---|
| 使用 Phronesis 分析 XML | Windows、Linux 或 macOS x64；至少 Python 3.10（已测试 3.11）；PyTorch；`requirements.txt` 中的依赖；模型权重 | 性能足够的 CPU，GPU 可选 |
| Linux 主动扫描 | 以上条件以及原生 Nmap | 能连接到授权目标的网络 |
| Windows 主动扫描 | PATH 中的原生 Nmap，或 WSL 及其发行版中的 Nmap | 从主机或 WSL 连接网络 |
| 提供 GGUF 服务 | 带 `--jinja` 的 llama.cpp | CPU 或 GPU，取决于 llama.cpp 构建 |

## 模型和磁盘空间

- Safetensors：约 988 MB，供包装器使用。
- GGUF Q8_0：约 506 MB，供 llama.cpp 使用。
- NSE 库：约 25 MB，位于 `nse-library/`。
- 请为模型、NSE 目录和扫描结果预留空间。

分析 XML 不需要 GPU。上一版本的 CPU 基准测试中，Safetensors 每次决策的中位耗时为 7.4 s；当前版本尚未在 CPU 上测量。可用内存必须能容纳模型和发送的上下文。

## 安装

单独安装 PyTorch，然后安装项目依赖：

```powershell
python -m pip install torch
python -m pip install -r requirements.txt
python -m pip install -e .
```

模型位于 `ship/hf/`，备用位置为 `model/`。其他位置请使用 `--model-dir`。NSE 库位于 `nse-library/`；如需其他库根目录，请使用 Phronesis 的 `--datadir` 选项。

## 库和 NMAPDIR

包装器向执行脚本的 Nmap 传递 `NMAPDIR=nse-library/`。这样 Nmap 可以找到附带的脚本和 `nselib`，同时保留已安装的数据文件。不要用 Nmap 的 `--datadir` 选项代替：它也会替换 Nmap 数据文件，而不只是脚本。

在 Windows 上，Phronesis 使用 PATH 中的 Nmap；若回退到 WSL，路径会转换为 `/mnt/...`。

## 离线使用

模型就绪后，分析 XML 不需要网络访问，不会启动 Nmap，也不会向远程服务发送数据。

```powershell
phronesis --xml scan.xml --top 8
```

## Windows 和 WSL

Windows 下，包装器使用 PATH 中的 Nmap，仅在必要时回退到 WSL。此时请在所用 WSL 发行版中安装 Nmap，并确认路径可转换：包装器会将模型和脚本路径转换为 `/mnt/...`。

## 验证

```powershell
phronesis --xml examples/quickstart-scan.xml --top 8
```

或者不安装命令，直接运行：

```powershell
python nmap_select.py --xml examples/quickstart-scan.xml --top 8
```

此命令加载模型并显示推荐，不执行任何脚本。
