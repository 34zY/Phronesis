# 使用方法

## 离线分析

基于现有的 Nmap XML：

```powershell
phronesis --xml .\scan.xml --top 8
```

有了 XML，分析时就不需要运行 Nmap。但仍然需要模型和 NSE 库。

## Nmap 管道

```powershell
nmap -Pn -sV -oX - 10.10.10.5 | phronesis
```

必须加上 `-oX -`：Nmap 需要把 XML 写到 stdout。`phronesis` 读取这个 XML，每个端口输出一行。管道也可以配合 `--xml -` 使用。

在 PowerShell 5.1 中，管道可能会对 XML 重新编码。如果出现错误，请使用 `cmd /c`，或者在 WSL 中运行管道。

## 实验室扫描

```powershell
phronesis 192.0.2.10 -p 80,443
```

示例使用的是保留给文档的地址。在你的实验室中，请换成你能控制范围的目标。

包装器先运行 `-sV` 侦察，然后为每个端口推荐一个脚本。`--run` 会执行推荐的脚本。使用之前，请检查命令、脚本和目标。

## 输出格式

- 默认每个端口一行：`host:port/tcp [service] script`。
- `--format jsonl` 或 `-json`：每个决策一个 JSON 对象。
- `--commands`：只输出 Nmap 命令。
- `--table`：适合终端阅读的表格。
- `--silent`：隐藏 `[INF]` 消息，保留结果和错误。

示例：

```powershell
phronesis --xml scan.xml --format jsonl
phronesis --xml scan.xml --table
nmap -Pn -sV -oX - 10.10.10.5 | phronesis --commands
```

`[INF]`、`[WRN]` 和 `[ERR]` 消息输出到 stderr。结果输出到 stdout，便于重定向或解析。

默认输出示例：

```text
192.0.2.10:80/tcp [http] http-title
192.0.2.10:443/tcp [https] STOP
```

`STOP` 表示对这个端口来说，候选池中没有哪个脚本值得付出代价。

## 退出码

| 退出码 | 含义 |
|---:|---|
| 0 | 成功 |
| 1 | 错误，例如找不到模型或执行失败 |
| 2 | 参数无效、XML 无法读取或标准输入为空 |

## 常用选项

| 选项 | 效果 |
|---|---|
| `--xml FICHIER` | 分析现有 XML，`-` 表示 stdin |
| `-p PORTS` | 限制基本侦察的端口 |
| `--top N` | 限制发送给模型的候选数量 |
| `--scripts LISTE` | 强制指定候选列表 |
| `--allow-risky` | 允许 intrusive、brute、dos、exploit、malware 和 fuzzer 类官方脚本 |
| `--all-scripts` | 把安全的社区脚本加入自动候选池 |
| `--allow-external` | 允许会联系第三方的脚本 |
| `--method` | 单动作模式的引擎：`sequence` 或 `generative`。`suggest` 始终使用 `sequence` |
| `--no-templates` | 忽略所有推荐模板 |
| `--datadir DOSSIER` | 使用另一个 NSE 库根目录 |
| `--model-dir DOSSIER` | 指定另一个模型文件夹 |
| `--device cpu|cuda:0` | 选择推理硬件 |
| `--timeout SECONDES` | Nmap 命令的超时时间 |
| `--run` | 执行推荐的脚本 |
| `-o FICHIER` | 把结果写入文件 |
| `-nc` | 关闭颜色 |
| `-v` | 显示命令和详细信息 |

## 候选的选择

`--top` 限制发送给模型的候选数量。`--scripts` 强制指定一个精确列表。不加选项时，包装器会根据服务和端口构建列表。

自动候选池只包含类别属于 `safe`、`default`、`discovery`、`version`、`vuln`、`auth` 或 `info` 的官方脚本。有风险的脚本需要 `--allow-risky`，社区脚本需要 `--all-scripts`，外部脚本需要 `--allow-external`。只要 `--personal-dir` 指向其所在文件夹，有文档且安全的个人脚本就会自动加入。`--scripts` 会强制指定精确列表，不应用这些过滤器。参见 [NSE 脚本库](bibliotheque-nse.md)。

## 个人脚本

个人文件夹通过 `--personal-dir` 启用，或者在配置文件中设置 `personal_dir`；正是它触发对有文档且安全的脚本的自动包含。`NSE_PERSONAL` 变量只用于查找通过 `--scripts` 传入的脚本。Phronesis 使用 PATH 中的 Nmap；在 Windows 上，如果没有原生安装 Nmap，它会通过 WSL 运行，因此请使用 WSL 能访问的路径。

个人脚本根据其描述参与选择。执行之前请检查其内容：它们是可执行程序，不是普通数据。
