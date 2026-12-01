<div align="center">

<img src="website/assets/phronesis-banner.webp" alt="Phronesis" width="760">
<br>

<img src="website/assets/explainer-en.svg" alt="Animated walkthrough: a scan state goes in, Phronesis ranks the NSE scripts for each port" width="760">

<p align="center">
  <a href="https://phronesis.34zy.red/"><img src="https://img.shields.io/badge/Documentation-phronesis.34zy.red-00E08A?style=for-the-badge&logo=mkdocs&logoColor=black" alt="Documentation"></a>
</p>

# Phronesis

**告诉你下一个值得跑的 Nmap NSE 脚本**

![许可证 Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-E8C46A)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-00E08A)
![离线决策](https://img.shields.io/badge/decision-offline-8E1C5B)
![平台](https://img.shields.io/badge/CPU-Windows%20%7C%20Linux%20%7C%20macOS-4A0E5C)

[English](README.md) · [Français](README.fr.md) · [Español](README.es.md) · [Deutsch](README.de.md) · **简体中文** · [日本語](README.ja.md)

[Hugging Face 模型卡片](https://huggingface.co/34zY/Phronesis) · [用户文档](https://phronesis.34zy.red/zh/)

<img src="website/assets/phronesis-suggest.gif" alt="Phronesis 为每个端口给 NSE 脚本排序" width="720">

</div>

**Phronesis 根据扫描已经发现的信息，告诉你接下来该跑哪个 NSE 脚本；如果再跑任何脚本都不值得它带来的流量噪声，就直接回答 `STOP`。**

你把扫描状态（开放端口、识别出的服务、已收集到的结果）和一份候选脚本列表交给它，它会返回一个脚本 ID，或者 `STOP`。随后包装器会打印出对应的 Nmap 命令，但不会替你执行。

## 支持这个项目

点个 Star、点个赞，或者说说你是怎么用的，都是很大的支持。

- ⭐ 在 GitHub 上点 Star：[github.com/34zY/Phronesis](https://github.com/34zY/Phronesis)
- ❤️ 给模型卡片点赞：[34zY/Phronesis](https://huggingface.co/34zY/Phronesis)
- 💖 GitHub Sponsors：[github.com/sponsors/34zY](https://github.com/sponsors/34zY)
- ☕ 请我喝杯咖啡：[buymeacoffee.com/34zy](https://buymeacoffee.com/34zy)

## 配置要求

| 资源 | 最低 | 推荐 |
|---|---|---|
| Python | 3.10 | 3.11 |
| CPU | 64 位，4 核 | 8 核及以上 |
| 内存 | 6 GB（使用 GGUF 时 2 GB） | 8 GB |
| 磁盘 | 3 GB | 使用 GGUF 时 4 GB |
| GPU | 不需要 | 可选 |

在一台 8 核 CPU 上实测：模型加载后占用 2.3 GB 内存，峰值 3.2 GB，每个端口耗时中位数为 1.7 到 2.6 秒（3 到 5 个候选）。详见[安装说明](https://phronesis.34zy.red/zh/installation/#最低配置)。

## Quickstart

On Linux, install the CPU build of PyTorch first. The default Linux wheel pulls several GB of CUDA libraries:

```bash
python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
python -m pip install phronesis-nse
```

On Windows and macOS, `python -m pip install phronesis-nse` is enough.

```bash
phronesis doctor                      # checks Python, PyTorch, weights, Nmap and the NSE library
phronesis --xml scan.xml --top 8      # any Nmap XML, e.g. from: nmap -oX scan.xml -sV <target>
```

The first run downloads the model weights (about 1 GB) from Hugging Face, checks their SHA-256 and keeps them in your user cache: `%LOCALAPPDATA%\phronesis\model` on Windows, `~/.cache/phronesis/model` elsewhere. Set `PHRONESIS_MODEL_DIR` to use a folder you already have. `phronesis doctor` never downloads anything.

Once the weights are cached, Phronesis sends no traffic and runs nothing by itself. It prints the Nmap command for the script it picks. Nmap is only needed for live scans:

| OS | Nmap |
|---|---|
| Windows | `winget install --id Insecure.Nmap --exact`, or Nmap inside WSL |
| macOS | `brew install nmap` |
| Debian, Ubuntu | `sudo apt install nmap` |
| Fedora | `sudo dnf install nmap` |
| Arch | `sudo pacman -S nmap` |
| openSUSE | `sudo zypper install nmap` |

## 直接接在 Nmap 后面

```bash
nmap -Pn -sV -oX - 10.10.10.5 | phronesis
```

`-oX -` 让 Nmap 把 XML 写到标准输出。每个端口输出一行。加上 `--format jsonl` 会为每个决策输出一个 JSON 对象，`--commands` 则只输出 Nmap 命令。

## 内置 NSE 脚本库

`nse-library/` 自带 649 个脚本以及它们依赖的 `nselib`：其中 619 个是 Nmap 7.992 的官方脚本，其余是有文档说明的社区脚本。Phronesis 默认只用这个脚本库，不会去别处找脚本。

自动候选池包含 `safe`、`default`、`discovery`、`version`、`vuln`、`auth` 和 `info` 类的官方脚本，但同时属于高风险类别（`intrusive`、`brute`、`dos`、`exploit`、`malware`、`fuzzer`）或 `external` 类的脚本除外。高风险官方脚本需要 `--allow-risky`，社区脚本需要 `--all-scripts`，`external` 类脚本需要 `--allow-external`。只要 `--personal-dir` 指向其所在文件夹，有文档且安全的个人脚本就会被自动加入；`--scripts` 可以强制指定列表中的任意脚本 ID。详见 [NSE 脚本库](https://phronesis.34zy.red/zh/guide/bibliotheque-nse/)。

## 它能做什么

- 读取已有的 Nmap XML 文件，为每个端口选一个脚本，或者给出 `STOP`。
- 支持从标准输入读取 XML，`nmap ... -oX - 目标 | phronesis` 可以直接用。
- 可以自己对已授权的目标跑一次 `-sV` 扫描，然后推荐脚本。
- 只有加上 `--run` 才会真正执行脚本。
- 用 `phronesis --catalog` 列出整个脚本库。
- 在本地 CPU 上运行。模型的 Safetensors 版本约 988 MB，Q8_0 GGUF 版本约 506 MB。

## 测试结果

在 171 个实验室场景上测试。teacher 在训练中见过这些场景，因此数字属于训练集内（in-sample）。每一行使用相同的提示词和相同的参数：

| 方法 | 最优动作一致率 | 非 STOP 一致率 | 平均遗憾值 | STOP | 无效输出 |
|---|---:|---:|---:|---:|---:|
| 始终 STOP | 66.7 % | 0.0 % | 0.1141 | 100 % | 0 % |
| 简单规则 | 0.6 % | 1.8 % | 0.0458 | 0 % | 0 % |
| **Phronesis Safetensors，排序（top-1）** | **87.1 %** | 未测量 | **0.000081** | 66.7 % | 0 % |
| Phronesis GGUF Q8_0，严格 JSON | 86.6 % | 59.7 % | 0.1096 | 66.7 % | 8.2 % |
| Phronesis GGUF Q8_0，JSON schema | **94.2 %** | 82.5 % | 0.0000 | 66.7 % | 0 % |
| Oracle（上限） | 100 % | 100 % | 0 | 66.7 % | 0 % |

使用 GGUF 时请采用 JSON schema 设置，它能消除无效输出。在 124 个模型训练时从未见过的场景中，排序把严格最优的脚本放在第一位的比例为 13.7 %；在 80 个存在有用脚本的场景中，有 76 % 的有用脚本进入了前三。在 44 个没有任何值得运行脚本的场景里，`STOP` 只答对了 7 个，这正是它的弱点。这 124 个场景也参与了本版本的选择，因此应当把它们视为检查，而不是验证。完整数据见[基准测试](https://phronesis.34zy.red/zh/benchmark/)。

## 使用方法

分析一个已有的 XML 文件：

```bash
phronesis --xml path/to/scan.xml --top 8
```

扫描一个你已获得授权的目标：

```bash
phronesis 10.10.10.5 -p 80,443
```

在 Windows 上，Phronesis 会优先使用 `PATH` 里的 Nmap，找不到时再退回 WSL。只有在你确实想执行推荐的脚本时，才加上 `--run`。所有选项和输出格式见[使用指南](https://phronesis.34zy.red/zh/guide/utilisation/)。

## 排序推荐

`phronesis suggest` 会为每个端口排出多个脚本，并给每个脚本标上一个概率，个人脚本也包括在内。

```bash
phronesis suggest --xml scan.xml --all-scripts --top-k 5
phronesis suggest --xml scan.xml --templates templates --format jsonl
phronesis suggest --xml scan.xml --profile templates/example-profile.yaml
```

这些概率只在接近训练实验室的状态下才有参考价值，而且没有经过校准。如果某个端口的候选脚本数量或提示词长度超出了训练时的范围，`suggest` 会给出警告。YAML 模板可以根据服务、产品、端口或已有发现来提升、排除或追加脚本。详见[推荐与模板](https://phronesis.34zy.red/zh/guide/suggestions/)。

## 个人脚本与脚本库更新

```bash
phronesis index --personal ./my-scripts --output ./my-scripts/catalog.jsonl
phronesis suggest --xml scan.xml --personal-dir ./my-scripts
phronesis update-db --check
phronesis update-db --source-dir ./nse-scripts
phronesis update-db --registry nseft-sources.json --source nmap-official-tarball --online --dry-run
```

有文档且安全的个人脚本会从专用目录中自动加载。`update-db` 会先在单独的暂存区重建脚本库，逐一校验哈希，备份旧版本，并且支持回滚。

## 模型格式

- Safetensors，约 988 MB，供 `phronesis` 和 `nmap_select.py` 使用。
- Q8_0 GGUF，约 506 MB，配合 `llama.cpp` 并加上 `--jinja` 使用。

没有语法约束时，GGUF 有时会写出无效的回答（测试场景的 8.2 %）。用 `json_schema` 把 `action` 限定为候选 ID 和 `STOP` 后，无效输出降到 0 %，测试集上的一致率提高到 94.2 %。请使用它。

## MCP 与 Claude 技能

在 Claude 中使用 Phronesis，根据 Nmap XML 为 NSE 脚本排序，无需执行扫描。连接器和技能的设置见 [MCP 指南](https://phronesis.34zy.red/zh/mcp/)。

## 文档

- [首页](https://phronesis.34zy.red/zh/)
- [安装](https://phronesis.34zy.red/zh/installation/)
- [快速上手](https://phronesis.34zy.red/zh/quickstart/)
- [模型说明](https://phronesis.34zy.red/zh/modele/)
- [基准测试](https://phronesis.34zy.red/zh/benchmark/)
- [NSE 脚本库](https://phronesis.34zy.red/zh/guide/bibliotheque-nse/)
- [推荐与模板](https://phronesis.34zy.red/zh/guide/suggestions/)
- [使用指南](https://phronesis.34zy.red/zh/guide/utilisation/)
- [工作原理](https://phronesis.34zy.red/zh/guide/architecture/)
- [安全](https://phronesis.34zy.red/zh/guide/securite/)
- [部署](https://phronesis.34zy.red/zh/guide/deploiement/)
- [许可证与链接](https://phronesis.34zy.red/zh/guide/references/)

## 局限性

- 推荐结果不代表目标或测试范围已获授权。
- 基准测试来自受控的实验室环境，而不是真实的渗透测试项目。
- 在新环境中 `STOP` 较弱：在 44 个不需要脚本的新场景中，只答对 7 个。
- `--run` 会真的执行推荐的脚本。执行前请先确认命令、脚本和目标。
- 个人 NSE 脚本是你自己提供的可执行代码。

## 许可证

本项目及模型均以 Apache 2.0 许可证发布。详见 `LICENSE`。
