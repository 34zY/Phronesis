<div class="ph-banner" markdown="1">

![Phronesis，Nmap 的 NSE 脚本选择器](assets/phronesis-banner.webp)


<img src="assets/explainer-en.svg" alt="Animated walkthrough: a scan state goes in, Phronesis ranks the NSE scripts for each port" width="760">
</div>

<div class="ph-hero" markdown="1">

# Phronesis

**会考虑扫描已知信息的 Nmap NSE 脚本选择器。**

Phronesis 接收扫描状态（开放端口、识别出的服务、已收集的结果）以及一份候选脚本列表，然后返回一个脚本标识符；如果没有哪个脚本值得付出代价，就返回 `STOP`。包装器会显示对应的 Nmap 命令，但不会执行它。

[:fontawesome-brands-github: Phronesis GitHub 仓库](https://github.com/34zY/Phronesis){ .md-button }
[:simple-huggingface: 模型卡片](https://huggingface.co/34zY/Phronesis){ .md-button .md-button--primary }

</div>

![Apache 2.0 许可证](https://img.shields.io/badge/licence-Apache%202.0-E8C46A)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-00E08A)
![离线决策](https://img.shields.io/badge/d%C3%A9cision-hors%20ligne-8E1C5B)
![平台](https://img.shields.io/badge/CPU-Windows%20%7C%20Linux%20%7C%20macOS-4A0E5C)

<span class="ph-badge ph-badge--warn">训练集内结果</span>

![Phronesis 为每个端口最多排序 4 个 NSE 脚本，附带概率和 STOP](assets/phronesis-suggest.gif)

## 一条命令上手

```powershell
phronesis --xml examples/quickstart-scan.xml --top 8
```

这条命令分析一个演示用 XML，不产生任何网络流量。它会显示选中的脚本和对应的 Nmap 命令，但不执行。如果还没有安装，请先阅读[安装](installation.md)，再按照[快速上手](quickstart.md)操作。

## 项目能做什么

- 分析现有的 Nmap XML，为每个端口选择一个脚本，或返回 `STOP`。
- 从标准输入读取 XML，因此 `nmap ... -oX - cible | phronesis` 可以直接使用。
- 可以先对已授权目标运行 `-sV` 侦察，再推荐脚本。
- 只有显式加上 `--run` 才会执行脚本。
- 自带一个开箱即用的 NSE 库，自动候选池只包含无风险的官方脚本。
- 在本地 CPU 上运行，决策过程不发起任何网络请求。

## 实测结果

基于 171 个实验室上下文。两种基于模型的方法使用相同的提示词和参数，其余各行作为参照：

| 方法 | 最优动作一致率 | 非 STOP 一致率 | 平均遗憾值 | STOP | 无效输出 |
|---|---:|---:|---:|---:|---:|
| 始终 STOP | 66.7 % | 0.0 % | 0.1141 | 100 % | 0 % |
| 简单规则 | 0.6 % | 1.8 % | 0.0458 | 0 % | 0 % |
| **Phronesis Safetensors，排序（top-1）** | **87.1 %** | 未测量 | **0.000081** | **66.7 %** | **0 %** |
| Phronesis GGUF Q8_0，严格 JSON | 86.6 % | 59.7 % | 0.1096 | 66.7 % | 8.2 % |
| Phronesis GGUF Q8_0，JSON schema | **94.2 %** | 82.5 % | 0.0000 | 66.7 % | 0 % |
| Oracle（上限） | 100 % | 100 % | 0 | 66.7 % | 0 % |

带 JSON schema 的 GGUF 在 171 个上下文中有 94.2 % 与最优动作一致；不带 schema 时，8.2 % 的回答无效。Safetensors 那一行是排序模式（`suggest`），测量时没有经过生成。

!!! warning "训练集内结果，训练集外失效"
    这 171 个上下文都用于训练 teacher。在 124 个语料之外的上下文上，严格 top-1 跌到 13.7 %；在 44 个不需要任何脚本的上下文中，`STOP` 只答对 7 个；这 124 个上下文也参与了本版本的选择。因此该表主要描述的是见过的情形。细节和局限见[基准测试](benchmark.md)。

## 需要了解的局限

- 推荐结果既不验证目标，也不验证授权范围。
- 基准测试在受控实验室中完成，而不是真实的客户项目。
- `--run` 会真正执行推荐的脚本。使用前请检查命令、脚本和目标。
- 个人 NSE 脚本是用户提供的可执行代码。

## 下一步

<div class="ph-cards" markdown="1">

<div class="ph-card ph-card--primary" markdown="1">

### 安装

至少需要 Python 3.10 和 PyTorch，然后是虚拟环境和依赖。模型随仓库提供，不在 pip 包里。

[安装](installation.md){ .md-button }

</div>

<div class="ph-card ph-card--accent" markdown="1">

### 试用

一个演示用 XML，没有网络流量。一条命令得到第一个决策。

[开始](quickstart.md){ .md-button }

</div>

<div class="ph-card ph-card--info" markdown="1">

### 深入理解

候选排序、条件概率、基准测试与局限。

[推荐](guide/suggestions.md){ .md-button }

</div>

</div>

| 页面 | 用途 |
|---|---|
| [使用方法](guide/utilisation.md) | 选项、输出格式、管道、退出码 |
| [MCP 与 Claude 技能](mcp.md) | Claude 连接器、技能、限制与故障排查 |
| [NSE 脚本库](guide/bibliotheque-nse.md) | 自带脚本、个人脚本、更新 |
| [模型说明](modele.md) | 输入格式、预期输出、llama.cpp |
| [基准测试](benchmark.md) | 数据、方法、局限 |
| [安全](guide/securite.md) | 范围、执行、数据 |
| [部署](guide/deploiement.md) | 在其他机器上安装、物理隔离（air-gapped）环境 |
| [演示](guide/showcase.md) | 真实示例和 GIF |
| [许可证与链接](guide/references.md) | 许可证、来源、联系方式 |

## 支持项目

项目免费，无需注册账号。点个 star、点个赞或者反馈使用体验，就已经很有帮助。

[:fontawesome-brands-github: 在 GitHub 上点 Star](https://github.com/34zY/Phronesis){ .md-button }
[:simple-huggingface: 给模型卡片点赞](https://huggingface.co/34zY/Phronesis){ .md-button }
[:fontawesome-solid-heart: 在 GitHub 上赞助](https://github.com/sponsors/34zY){ .md-button }
[:fontawesome-solid-mug-hot: 请我喝杯咖啡](https://buymeacoffee.com/34zy){ .md-button }

在 GitHub 上点 star、在 Hugging Face 模型卡片上点赞、请杯咖啡或者赞助：每一种都有帮助，使用反馈更是如此。


## 作者

项目和模型由 **34zY** 开发。项目动态见 [:fontawesome-brands-github: GitHub](https://github.com/34zY/Phronesis)，模型卡片见 [:simple-huggingface: Hugging Face](https://huggingface.co/34zY/Phronesis)。
