# 快速上手

只需三条命令，就能看到 Phronesis 在演示用 XML 上选择脚本，全程没有网络流量。

!!! info "开始之前"
    需要安装 Python 3.10 及以上（已测试 3.11）、PyTorch 和项目依赖。如果还没装，请参阅[安装](installation.md)。

## 1. 第一次离线试用

```powershell
phronesis --xml examples/quickstart-scan.xml --top 8
```

Phronesis 读取扫描中已知的事实，每个端口最多选一个脚本或回答 `STOP`，然后显示对应的 Nmap 命令。`--top 8` 限制发送给模型的候选列表长度。

!!! warning "不会执行任何东西"
    默认情况下，命令只显示推荐，不会运行任何 NSE 脚本。`--run` 才会真正执行选中的脚本。

## 2. 分析你自己的扫描

=== "现有 XML"

    ```powershell
    phronesis --xml chemin\vers\scan.xml --top 8
    ```

    结果给出选中的脚本，以及可以直接复制的 Nmap 命令。

=== "通过管道"

    ```powershell
    nmap -Pn -sV -oX - 10.10.10.5 | phronesis
    ```

    必须加上 `-oX -`，Nmap 才会把 XML 写到标准输出。`phronesis` 每个端口输出一行。

=== "直接扫描"

    ```powershell
    phronesis 10.10.10.5 -p 80,443
    ```

    这种形式会先运行 `-sV` 侦察，再为每个端口请求一个决策。在 Windows 上，Phronesis 使用 PATH 中的 Nmap，找不到时回退到 WSL。只能对已授权的目标使用。

## 3. 选择输出格式

```powershell
phronesis --xml scan.xml --format jsonl   # un objet JSON par décision
phronesis --xml scan.xml --table          # tableau lisible
phronesis --xml scan.xml --commands       # commandes Nmap seules
```

这些输出便于把 Phronesis 接入编排脚本。

## 4. 查看完整排序

默认模式只返回一个动作。`suggest` 会为每个候选打分并显示概率：

```powershell
phronesis suggest --xml examples/quickstart-scan.xml --top-k 5
```

文本输出中，每一行给出排名、脚本，以及以所给候选列表为条件的概率。当模板修改了分数时，`--explain` 会附上原因。`--format jsonl` 会加上原始分数和 `calibrated` 字段；在训练集外上下文上的校准完成之前，该字段始终为 `false`。

!!! tip "进一步了解"
    [推荐与模板](guide/suggestions.md)介绍配置文件、阈值和自定义规则。[NSE 脚本库](guide/bibliotheque-nse.md)说明如何添加自己的脚本和更新数据库。

## 所有用法

| 场景 | 命令 | 作用 |
|---|---|---|
| 现有 XML | `phronesis --xml scan.xml` | 每个端口一个决策 |
| 从保存的 XML | `cat scan.xml` 再接 `phronesis`（管道，见下文） | 从标准输入读取 XML |
| 从 Nmap | `nmap -Pn -sV -oX -` 再接 `phronesis`（管道） | 扫描和决策连在一起 |
| 先侦察再选择 | `phronesis 10.10.10.5 -p 80,443` | 运行 `-sV`，然后推荐脚本 |
| 真正执行 | `phronesis --xml scan.xml --run` | 执行选中的脚本 |
| 排序 | `phronesis suggest --xml scan.xml --top-k 5` | 为候选打分并显示概率 |
| 完整排序 | `phronesis suggest --xml scan.xml --all-candidates` | 为整个候选池打分，不设预筛选上限 |
| 机器可读输出 | `phronesis --xml scan.xml --format jsonl` | 每个决策一个 JSON 对象 |
| 易读表格 | `phronesis --xml scan.xml --table` | 分列输出 |
| 只要命令 | `phronesis --xml scan.xml --commands` | 不显示决策，只输出 Nmap 命令 |
| 脚本目录 | `phronesis --catalog` | 列出 NSE 库 |
| 完整性 | `phronesis update-db --check` | 检查本地库 |
| 模拟更新 | `phronesis update-db --dry-run --source-dir D:\nse-scripts` | 准备更新但不写入 |
| 个人脚本 | `phronesis --xml scan.xml --personal-dir .\mes-scripts` | 包含有文档且安全的脚本 |
| 个人索引 | `phronesis index --personal .\mes-scripts --output .\mes-scripts\catalog.jsonl` | 生成你的脚本目录 |
| 模板 | `phronesis suggest --xml scan.xml --templates templates` | 应用你的加权、排除、添加规则 |
| 不用模板 | `phronesis --xml scan.xml --no-templates` | 忽略所有模板 |
| 配置文件 | `phronesis --xml scan.xml --profile templates\example-profile.yaml` | 加载默认值 |
| 版本 | `phronesis --version` | 显示版本 |

两种管道写法，原样如下：

```bash
cat scan.xml | phronesis
nmap -Pn -sV -oX - 10.10.10.5 | phronesis
```

在 PowerShell 中，`Get-Content scan.xml | phronesis` 也可以。

一些实用组合：

```powershell
# Les 5 meilleurs candidats, avec les raisons issues des templates
phronesis suggest --xml scan.xml --templates templates --top-k 5 --explain

# Tout le pool, en JSON, pour un script d'orchestration
phronesis suggest --xml scan.xml --all-candidates --format jsonl > decisions.jsonl

# Scripts persos, classement restreint aux scripts sûrs
phronesis suggest --xml scan.xml --personal-dir .\mes-scripts --top-k 3

# Mode une action, exécution comprise, sur une cible autorisée uniquement
phronesis 10.10.10.5 -p 80,443 --run
```

!!! danger "真实流量"
    `phronesis 10.10.10.5` 和 `--run` 会发送流量并执行 NSE 脚本。`--xml`、`cat ... | phronesis` 和 `phronesis --catalog` 都离线工作，不产生流量。

## 小结

| 命令 | 效果 |
|---|---|
| `phronesis --xml scan.xml` | 每个端口一个决策，只显示 |
| `phronesis --xml scan.xml --run` | 执行选中的脚本 |
| `phronesis suggest --xml scan.xml --top-k 5` | 带概率的候选排序 |
| `phronesis --catalog` | 列出 NSE 库 |
| `phronesis update-db --check` | 检查本地库的完整性，不做修改 |

!!! danger "范围与授权"
    Phronesis 既不检查目标，也不检查你的授权。`--run` 和直接扫描会发送真实流量。任何执行之前，请确认目标、命令和范围。
