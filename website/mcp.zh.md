# MCP 与 Claude 技能

MCP（Model Context Protocol）是一种让 AI 客户端调用其他程序所提供工具的协议。这个本地 stdio 服务器让 Claude 将现有 Nmap XML 交给 Phronesis，为 NSE 脚本排序。它只返回推荐和命令文本，不会运行 Nmap，也不会发送扫描流量。

唯一工具：`suggest_scripts(xml, top_k=5, personal_dir=None)`；`xml` 必须是 XML 正文，而不是文件路径。

## 安装与快速测试

在仓库根目录中，使用已经能运行 Phronesis 的 Python 环境；参阅[安装](installation.md)。将 `mcp` 安装到同一个环境，然后检查服务器：

```bash
python -m pip install mcp
python -m py_compile integrations/mcp/phronesis_mcp.py
python -m pytest tests/test_mcp_suggest.py
```

手动启动 stdio 服务器：

```bash
python integrations/mcp/phronesis_mcp.py
```

等待客户端通过 stdin 连接是正常现象。连接 Claude 之前，用 Ctrl+C 结束这次手动测试；客户端会启动自己的服务器进程。

## 连接 Claude

### Claude Code：项目级 `.mcp.json`

将此文件放在仓库根目录，并从该目录启动 Claude Code。`python` 必须指向安装了 `mcp` 的环境。Claude Code 会展开环境变量；空的回退值允许不使用个人脚本，但此时任何传入的 `personal_dir` 都会被拒绝。

```json
{
  "mcpServers": {
    "phronesis": {
      "command": "python",
      "args": [
        "integrations/mcp/phronesis_mcp.py"
      ],
      "env": {
        "PHRONESIS_PERSONAL_ROOT": "${PHRONESIS_PERSONAL_ROOT:-}",
        "PHRONESIS_DEVICE": "cpu"
      }
    }
  }
}
```

### Claude Code：命令行

这是编辑 `.mcp.json` 的替代方法，语法已通过 Claude Code 2.1.333 的 `claude mcp add --help` 核对。命令会写入项目配置，仅在需要注册连接器时运行。如果在启动 Claude 前设置了 `PHRONESIS_PERSONAL_ROOT`，服务器会继承该变量。

```bash
claude mcp add --transport stdio --scope project phronesis --env PHRONESIS_DEVICE=cpu -- python integrations/mcp/phronesis_mcp.py
```

### Claude Desktop

打开 Settings > Developer > Edit Config。Windows 配置文件为 `%APPDATA%\Claude\claude_desktop_config.json`，macOS 为 `~/Library/Application Support/Claude/claude_desktop_config.json`。将此条目合并到 `mcpServers`，替换所有示例路径，然后完全重启 Desktop。解释器中必须安装 `mcp`；`PHRONESIS_PERSONAL_ROOT` 必须是个人脚本文件夹的一个现有父目录。

```json
{
  "mcpServers": {
    "phronesis": {
      "command": "C:\\CHEMIN\\VERS\\python.exe",
      "args": [
        "C:\\CHEMIN\\VERS\\phronesis-nmap-selector\\dev\\integrations\\mcp\\phronesis_mcp.py"
      ],
      "env": {
        "PHRONESIS_PERSONAL_ROOT": "C:\\CHEMIN\\VERS\\nse-personnels",
        "PHRONESIS_DEVICE": "cpu"
      }
    }
  }
}
```

## 安装技能

将整个 `integrations/claude/phronesis/` 文件夹复制到 `~/.claude/skills/phronesis/`，供所有 Claude Code 项目使用；或复制到项目根目录的 `.claude/skills/phronesis/`，仅供该项目使用。该文件夹内必须包含 `SKILL.md`。这些是 Claude Code 的位置；此版本尚未测试 Desktop 的技能加载。

技能要求在执行每一条推荐的 Nmap 命令前，取得用户针对该命令的明确同意。注册连接器不会自动安装技能。

## 使用示例

先将 `tests/test_mcp_suggest.py` 中的两个演示脚本放入配置根目录下的 `my-nse`，然后提出请求：

```text
读取 examples/quickstart-scan.xml，将 XML 正文传给 suggest_scripts，参数为 top_k=6、personal_dir="my-nse"。显示排序、来源和原样返回的命令。不要执行 Nmap。
```

443/tcp HTTPS 的 CPU 参考结果，概率保留三位小数：

| 脚本 | 概率 | 来源 |
|---|---|---|
| `http-title` | 0.291 | `official` |
| `http-server-header` | 0.198 | `official` |
| `http-methods` | 0.182 | `official` |
| `http-internal-admin-panel` | 0.157 | `personal` |
| `http-robots.txt` | 0.066 | `official` |
| `http-aspnet-debug` | 0.051 | `official` |

打印出的建议，不是执行指令：

```text
nmap -Pn -sV -p 443 --script http-title 192.0.2.10
```

Claude 必须说明没有执行任何命令。概率用于比较候选项，不是经过校准的置信度。GPU 数值可能略有差异。`my-nse` 是演示配置，不是仓库根目录自带的文件夹；没有个人脚本时应省略 `personal_dir`。

## 范围与配置

- XML 上限为 2 MiB（2,097,152 个 UTF-8 字节）；子进程超时为 120 秒。
- `top_k` 必须是 1 到 14 的整数，默认值为 5；每个端口最多有 14 个候选项。
- 工具返回 `results`，包含主机、端口、协议、服务、排序和命令；当 CLI 不推荐命令时，`command` 可以是 `null`。
- 工具不会扫描、执行 NSE、接受 XML 文件路径，也不会读取配置根目录之外的个人脚本。

| 变量 | 作用 / 默认值 |
|---|---|
| `PHRONESIS_PERSONAL_ROOT` | 允许 `personal_dir` 使用的根目录；未设置则拒绝。个人脚本的相对路径从该根目录解析，解析后位于根目录之外的路径会被拒绝。 |
| `PHRONESIS_CLI` | CLI 可执行文件或 `.py` 路径；默认为仓库中的 `nmap_select.py`。 |
| `PHRONESIS_PYTHON` | 仅用于 `.py` CLI：如果仓库中的 Windows 路径 `.venv-grpo/Scripts/python.exe` 存在，就使用它；否则使用运行服务器的解释器。 |
| `PHRONESIS_DEVICE` | 传给 `--device`；未设置则由 CLI 选择。与参考结果比较时设为 `cpu`。 |

代码说明：服务器开头的注释称默认使用当前解释器，但 `_cli_command()` 实际会优先使用上文所述的仓库 venv。

## 故障排查

- `ModuleNotFoundError: mcp`：用连接器实际使用的解释器安装 `mcp`；可通过 `PHRONESIS_PYTHON` 指定另一个 Phronesis 解释器。
- `personal_dir` 被拒绝：检查服务器的根目录变量、文件夹是否存在，以及解析后的实际位置；不要尝试其他外部路径来绕过拒绝。
- CPU/GPU 差异：设置 `PHRONESIS_DEVICE=cpu`，比较分数前检查 `PHRONESIS_PYTHON`。
- 服务器无法启动：检查 Python、脚本路径、JSON 和客户端日志，并使用相同解释器手动启动。安静地等待 stdin 不代表启动失败。

## 验证与来源

本地验证：Python 3.11.9、`mcp` 2.3.0、stdio 初始化和唯一工具的发现、编译，以及 7 项测试通过。Claude Code 注册语法已用 `--help` 核对，但没有注册连接器。由于 `mcp` 已安装，安装命令仅通过 `--help` 核对。

Claude Desktop 连接与技能加载、MCP 1.x、在全新环境中安装依赖，以及 GPU 输出：此版本尚未测试。

来源：`integrations/mcp/phronesis_mcp.py`、`integrations/claude/phronesis/SKILL.md`、`tests/test_mcp_suggest.py`；客户端官方说明：

- [Claude Code MCP](https://code.claude.com/docs/en/mcp)
- [Claude Code skills](https://code.claude.com/docs/en/skills)
- [Claude Desktop MCP](https://modelcontextprotocol.io/docs/develop/connect-local-servers)
