# 推荐、概率与模板

`phronesis suggest` 为每个端口排序多个脚本，而不是只选一个。每个候选都会得到一个序列分数，以及一个以所给候选列表为条件的概率。

## 用法

```powershell
phronesis suggest --xml examples\demo-scan.xml --all-scripts --top-k 5
phronesis suggest --xml scan.xml --templates templates --format jsonl
phronesis suggest --xml scan.xml --personal-dir .\mes-scripts --top-k 8
```

主要选项：

- `--max-candidates N`：每个端口打分的脚本数量，默认 24。
- `--all-candidates`：为整个过滤后的候选池打分，不设上限。
- `--top-k N`：显示的推荐数量。
- `--min-prob P`：隐藏低于该阈值的推荐。
- `--stop-threshold P`：当 STOP 的概率超过该阈值时，决策为 STOP。
- `--all-scripts`：把安全的社区脚本加入候选池。
- `--allow-risky`：允许 intrusive、brute、dos、exploit、malware 和 fuzzer 类官方脚本。
- `--allow-external`：允许会联系第三方服务的脚本。
- `--templates DOSSIER`：加载 YAML 模板。
- `--profile FICHIER`：加载一个默认值配置文件。
- `--explain`：附上来自模板的原因。没有模板时不会添加任何内容。

## 概率的可信度

模型是在 `rlvr-full2` 上蒸馏的，而它包含基准测试的 validation 和 test 划分。因此，这些上下文上显示的概率是**训练集内**的，并且以候选列表为条件。发布的文件写的是 `calibration_scope: none`；只有经过拟合后才会出现 `in_sample` 适用范围，而 `fresh_contexts` 需要新数据集。不要把它们当作经过验证的发现频率来看待。

softmax 的温度通过 `scripts/calibrate_probabilities.py` 拟合，方法是最小化 NLL。这种拟合并不会把分数变成经过验证的概率；要写入 `calibrated: true`，仍然需要一个有标注、且被证明不在 `data/distill.jsonl` 中的新数据集。

`nseft/calibration.json` 文件记录了选定的温度、适用范围和局限。发布的版本没有经过拟合：`temperature` 为 1.0，`calibration_scope` 为 `none`，`calibrated` 为 `false`。validation 划分上的最佳 NLL 出现在 3.0 左右，但在新数据集测量完成之前，不会发布任何拟合结果。

个人脚本以 zero-shot 方式打分。它们的分数反映的是标识符和描述的合理程度，而不是经过验证的概率。

## 模板

模板是 YAML 或 JSON 文件，不含代码。它匹配 Nmap 状态并调整候选：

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

- `when`：条件之间是 AND；列表内是 OR；glob 不区分大小写。
- `scripts`：要加权的已有候选脚本。
- `add`：从脚本目录中添加一个脚本，前提是安全过滤器允许。
- `exclude`：移除候选；优先于加权。
- `logit_boost`：在 logit 空间中的加性调整。
- `stop`：对匹配的端口强制 STOP。

提供的示例：`templates/http-any-port.yaml`、`templates/wordpress.yaml`。

## 配置文件

YAML 或 JSON 配置文件可以设定一次会话的默认值，不需要写代码：

```powershell
phronesis suggest --xml scan.xml --profile templates/example-profile.yaml
```

它可以设置模板、候选池、`top_k`、`max_candidates`、`min_prob`、`stop_threshold`、格式、路径和设备。命令行上显式传入的选项优先。相对路径以配置文件所在文件夹为基准。超过 64 KiB 或包含未知键的配置文件会被拒绝。

## 个人脚本

```powershell
phronesis index --personal .\mes-scripts --output .\mes-scripts\catalog.jsonl
phronesis suggest --xml scan.xml --personal-dir .\mes-scripts
```

个人脚本如果有文档、被归类为安全、并放在专用文件夹中，就会被自动包含。没有描述或没有类别的脚本需要显式指定。标识符与官方脚本重复时，默认官方脚本优先；`--personal-overrides` 会反转优先级。

## 更新数据库

```powershell
phronesis update-db --check
phronesis update-db --dry-run --source-dir D:\nse-scripts
phronesis update-db --registry nseft-sources.json --source nmap-official --dry-run
phronesis update-db --registry nseft-sources.json --source nmap-official-tarball --online
phronesis update-db --rollback
```

`update-db` 会构建一个暂存库，检查哈希和脚本目录，备份旧库，然后替换它。它不会改动模型、模板或个人脚本。更新过程中不执行任何脚本。来源清单固定了归档的 SHA-256，只有在 `--online` 时才访问网络。没有许可证的来源会被包含并给出警告；`--strict-license` 会阻止它们。参见 [NSE 脚本库](bibliotheque-nse.md)。

## 局限

- 概率取决于所给列表；添加一个候选就会改变数值。
- 分数是对数概率之和，没有按长度归一化：较长的标识符可能会略微吃亏。
- 在 CPU 上，模型以 float32 运行。在 test 划分上，每个端口 3 到 5 个候选时，打分中位数为 1.7 到 2.6 s，包含提示词处理，14 个候选时约 6.8 s。耗时随候选数量和提示词长度增加。
- 超过 14 个候选或超过 1,572 个提示词 token 的端口超出了训练范围。`suggest` 会给出警告，并在 JSONL 中标记 `"in_training_range": false`。在训练集外的检查集上，严格 top-1 为 13.7 %。
- 模板无法绕过安全过滤器。
- `update-db` 通过哈希和 commit 验证完整性，但无法验证被攻破来源的真实性。
