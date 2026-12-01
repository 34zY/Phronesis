# Phronesis MCP server

A stdio MCP server with a single tool, `suggest_scripts`, that asks Phronesis which Nmap NSE scripts to run for a given scan. It reads Nmap XML, calls `phronesis suggest` and returns the ranking. It never runs Nmap.

## Installation

In the Python environment that already runs Phronesis (the one where `python nmap_select.py --version` works):

```bash
pip install mcp
```

The server works with `mcp` 1.x (FastMCP) and 2.x (MCPServer). It needs nothing else beyond what Phronesis itself already uses.

If `mcp` lives in a different environment from Phronesis, set `PHRONESIS_PYTHON` to the Phronesis interpreter (see below).

Quick check from the repository root:

```bash
python -m py_compile integrations/mcp/phronesis_mcp.py
python -m pytest tests/test_mcp_suggest.py
```

## Configuration

| Variable | Role | Default |
| --- | --- | --- |
| `PHRONESIS_PERSONAL_ROOT` | Only folder under which `personal_dir` is accepted. Relative `personal_dir` values are resolved against it. | Unset: every `personal_dir` is refused. |
| `PHRONESIS_CLI` | Path to the CLI: a `phronesis` executable or a `nmap_select.py` file. | `nmap_select.py` at the root of this repository. |
| `PHRONESIS_PYTHON` | Interpreter used when the CLI is a `.py` file. | `.venv-grpo\Scripts\python.exe` of the repo if it exists, else the interpreter running the server. |
| `PHRONESIS_DEVICE` | Passed to `--device`, for example `cpu`. | CLI default (GPU if available). |

Fixed limits: XML up to 2 MB, 120 s timeout per call, `top_k` from 1 to 14, at most 14 candidates per port.

GPU and CPU give slightly different probabilities (about 0.02 apart on the quickstart example). Set `PHRONESIS_DEVICE=cpu` if you need results that match the reference figures.

### `.mcp.json` example (Claude Code, project scope)

Placed at the repository root, so relative paths resolve from there:

```json
{
  "mcpServers": {
    "phronesis": {
      "command": "python",
      "args": ["integrations/mcp/phronesis_mcp.py"],
      "env": {
        "PHRONESIS_PERSONAL_ROOT": "${PHRONESIS_PERSONAL_ROOT}",
        "PHRONESIS_DEVICE": "cpu"
      }
    }
  }
}
```

`${PHRONESIS_PERSONAL_ROOT}` is expanded by Claude Code from your shell environment. Other clients may need an absolute path in its place. For Claude Desktop, use the same block in its configuration file, with an absolute path to `phronesis_mcp.py`.

The Claude skill that goes with this server is in `integrations/claude/phronesis/SKILL.md`.

## Tool

`suggest_scripts(xml: str, top_k: int = 5, personal_dir: str | None = None)`

Returns, for each open port in the XML:

```json
{
  "results": [
    {
      "host": "192.0.2.10", "port": 443, "protocol": "tcp", "service": "https",
      "ranking": [
        {"script": "http-title", "probability": 0.331365, "source": "official"}
      ],
      "command": "nmap -Pn -sV -p 443 --script http-title 192.0.2.10"
    }
  ]
}
```

`source` is `personal` for scripts from `personal_dir`, `official` for scripts shipped with Nmap. `command` is the command for the top-ranked script, or `null` when Phronesis recommends stopping. Errors come back as a tool error with a short message, never a traceback.

## What the tool does not do

- It does not run Nmap, NSE scripts or the suggested command. It never passes `--run` to the CLI.
- It does not scan or contact any host. It only reads the XML it is given.
- It does not accept a file path for the XML, only its content.
- It does not read personal scripts outside `PHRONESIS_PERSONAL_ROOT`, and reads none at all when that variable is unset.
- It does not allow risky, community or external NSE scripts: it uses the CLI's default safe pool.
- Its probabilities are not calibrated confidence: they rank candidates for one port against each other.
