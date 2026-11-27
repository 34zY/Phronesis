# 基准测试

## 比较了什么

在同样的 171 个上下文上做了五组比较。前两组不经过模型，后两组使用相同的提示词和参数：

- **始终 STOP**：从不运行任何脚本。
- **简单规则**：在候选中按固定优先级选择，没有匹配时返回 `STOP`。
- **Phronesis Safetensors**：`nmap_select.py` 使用的模型。
- **Phronesis GGUF Q8_0**：面向 llama.cpp 的便携格式。
- **Oracle**：每个上下文中观测到的最佳动作。这是理论上限，不是可执行的方法。

数据集包含 171 个实验室上下文，分为 57 个族，每族 3 个状态。其中 114 个上下文的最佳决策是 `STOP`，57 个上下文中某个动作能带来收益。解码方式为贪心解码，32 个 token，固定随机种子。

**遗憾值（regret）**是最佳动作的回报与所选动作回报之差，越低越好。**非 STOP 一致率**一列只统计有动作值得执行的 57 个上下文。**无效输出**是指既不是所给标识符、也不是 `STOP` 的回答。

## 结果

| 方法 | 最优动作一致率 | 非 STOP 一致率 | 平均遗憾值 | STOP | 无效输出 |
|---|---:|---:|---:|---:|---:|
| 始终 STOP | 66.7 % | 0.0 % | 0.1141 | 100 % | 0 % |
| 简单规则 | 0.6 % | 1.8 % | 0.0458 | 0 % | 0 % |
| **Phronesis Safetensors** | **87.1 %** | **61.4 %** | **0.000056** | **66.7 %** | **0 %** |
| Phronesis GGUF Q8_0 | 25.7 % | 59.6 % | 0.0325 | 10.5 % | 1.2 % |
| Phronesis GGUF Q8_0，JSON schema | 24.6 % | 59.6 % | 0.0209 | 9.4 % | 0 % |
| Oracle（上限，不可执行） | 100 % | 100 % | 0 | 66.7 % | 0 % |

延迟按每个决策测量，不预热，在 16 线程 CPU、64 GB 内存上进行。Safetensors 中位数 7.4 s，p95 8.5 s。GGUF 中位数 1.8 s，p95 2.3 s。

## 解读

在 `STOP` 为最优的 114 个上下文中，Safetensors 模型全部停止；在 57 个可操作的上下文中，它从不停止。在这 57 个上下文中，它有 35 次选中严格最优的动作。其余选择也接近最优，因此平均遗憾值只有 0.000056。

始终 STOP 能达到 66.7 % 的一致率，仅仅是因为 171 个上下文中有 114 个的正确答案是 `STOP`。它一个有用动作都找不到。简单规则从不停止，也很少选中正确动作，但它的遗憾值仍然优于始终 STOP。

GGUF Q8_0 在决策上并不等同于 Safetensors。表中这一行使用了宽松解析器，会去掉 Markdown 代码围栏。按严格 JSON 解析，54.4 % 的输出无法解析。即使用宽松解析器，它也很少停止，遗憾值仍为 0.0325。

66.7 % 的 `STOP` 比例反映的是数据集的构成，并不意味着实际中可以省掉三分之一的扫描。

## 局限

- **这不是泛化测试。** 这 171 个上下文都用于训练模型，基准测试衡量的是见过的情形。
- 实验室是受控的：服务和版本已知，没有客户项目。
- 只运行一次，单一随机种子，贪心解码。
- 延迟取决于机器及其负载。
- 两种格式共享同一套权重，但 Q8_0 量化会改变决策。
- 基准测试在固定的候选集上衡量模型。实际使用时，自带的库可能提供其他候选。

## 快速验证

```powershell
python nmap_select.py --xml examples/quickstart-scan.xml --top 8
```

这条命令验证模型能够加载，并在演示用 XML 上选出一个脚本，不产生网络流量。它并不复现上表。

!!! note "复现数据"
    训练和评估上下文没有发布在仓库中。本页的测量命令记录了评测流程。原始结果在 `reports/` 中。

## 排序推荐

`phronesis suggest` 排序模式用同一个模型为列表中的每个候选打分，然后对分数归一化。离线测量它的命令（不产生网络流量）集中在下文“训练集外”一节。

实测结果，温度 1.0（发布值）。两个划分都来自蒸馏语料：这些数字是**训练集内**结果。

| 划分 | 上下文 | Top-1 | MRR | NDCG@5 | NLL | Brier | ECE | STOP | 遗憾值 | 中位数 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| test | 171 | 87.13 %（82.5 至 91.2） | 0.936 | 0.9999 | 0.587 | 0.233 | 0.120 | 66.7 % | 0.000056 | 12.7 s |
| validation | 147 | 86.39 %（81.6 至 91.2） | 0.932 | 0.9999 | 0.565 | 0.237 | 0.123 | 66.7 % | 0.000039 | 16.1 s |

这些中位数是在 bfloat16 下计算的。现在模型在 CPU 上以 float32 运行。在 test 的 171 个上下文上，top-1、MRR、STOP 和遗憾值都没有变化，NLL 从 0.587 变为 0.589，中位数降到每个上下文 0.37 s（`reports/suggestions-test-fp32-test.json`）。

在 test 上，序列排序与生成之间的 top-1 一致率在 171 个上下文上为 100 %，没有无效输出：排序完全复现了单动作模式的决策。NDCG 接近 1，是因为候选的回报非常接近，真正的差距要看 top-1、MRR 和遗憾值。最佳 NLL 出现在温度 3.0，而发布值是 1.0：应当由校准来决定，而不是这张表。

## 训练集外

基准测试的 171 个上下文都在蒸馏语料中。为了衡量别的东西，从 `rlvr-53`、`rlvr-real` 和 `rlvr-synth` 中取了 124 个上下文，它们不在 `data/distill.jsonl` 中。不重叠的证明是精确的：与蒸馏数据行没有任何相同条目。在屏蔽主机、端口和服务之后，有十九个上下文仍然相近。

| 数据集 | 上下文 | Top-1 | MRR | NDCG@5 | NLL | ECE | STOP | 遗憾值 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| test，训练集内 | 171 | 87.13 % | 0.936 | 0.9999 | 0.587 | 0.120 | 66.7 % | 0.000056 |
| 新数据，训练集外 | 124 | **0.81 %** | 0.135 | 0.153 | 6.522 | 0.657 | 0 % | 0.227 |

模型无法泛化到这些上下文。它从不回答 `STOP`，而 124 个上下文中有 44 个的最优动作是 `STOP`。新状态也更大：14 个候选，约 1220 个提示词 token；训练语料中是 3 到 5 个候选，340 到 590 个 token。

有两项检查排除了测量错误。排序不依赖候选数量：把每行限制为 3 个候选后，新数据上的 top-1 仍然只有 6.0 %。在这个新数据集上做温度拟合（86 个上下文用于拟合，38 个用于验证），得到的温度是 10.0，即网格上限，验证集上的 top-1 为 2.6 %。因此，模型在这些状态上既错误又过度自信。

发布的 `nseft/calibration.json` 文件有意保持不变：`calibration_scope: none`，温度 1.0，`calibrated: false`。完整报告在 `reports/calibration-fresh.json` 中。

实际影响：显示的概率只在接近训练语料实验室的状态上才有意义。在未知的目标或环境上，推荐并不可靠。

!!! warning "防护措施"
    `phronesis suggest` 会标记状态超出训练语料范围的每个端口，即超过 5 个候选或超过 677 个提示词 token。此时 JSONL 输出带有 `"in_training_range": false`，并有一条警告汇总受影响的端口数。

```powershell
python scripts\benchmark_suggestions.py --split test --generation
python scripts\measure_agreement.py

python scripts\build_fresh_contexts.py
python scripts\benchmark_suggestions.py --contexts data\fresh-contexts.jsonl --tag fresh
python scripts\calibrate_probabilities.py --rows reports\fresh-test.rows.jsonl --fresh --allow-calibrated --output reports\calibration-fresh.json
```

!!! warning "校准默认写入 `nseft/calibration.json`"
    如果没有指定 `--output`，`calibrate_probabilities.py` 会覆盖发布的文件。发布的文件写的是 `calibration_scope: none`，温度 1.0。训练集内拟合会改变显示的概率：在新数据集验证通过之前，请让 `--output` 指向单独的文件。

新数据集包含 124 个上下文，118 个不同条目。其中十九个是 `near`：屏蔽主机、端口和服务后，它们的状态与某个蒸馏状态完全相同。`calibrate_probabilities.py` 的 `--exclude-near` 可以把它们去掉，做更严格的拟合。

`benchmark_suggestions.py` 会写出 `reports/suggestions-<split>.json`、`.md`、`.csv` 以及每个上下文的分数。`measure_agreement.py` 在相同提示词上比较序列排序的 top-1 和生成的 top-1。`calibrate_probabilities.py` 在验证集上拟合温度并写入 `nseft/calibration.json`。

在 `data/rlvr-full/prepared` 各划分上的测量仍然是**训练集内**的：用于蒸馏的 `rlvr-full2` 包含这些相同的上下文。`rlvr-53`、`rlvr-real` 和 `rlvr-synth` 的上下文不在 `data/distill.jsonl` 中，用作新数据集。`calibrated: true` 要求在这个新数据集上单独验证，而不是在相同的数据行上做拟合。
