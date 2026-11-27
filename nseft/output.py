"""Terminal output for the Phronesis selector, modelled on ProjectDiscovery CLIs."""
import json
import os
import shlex
import sys

RESET = "\033[0m"
LEVEL_COLORS = {"INF": "\033[34m", "WRN": "\033[93m", "ERR": "\033[1;31m", "DBG": "\033[90m"}
RESULT_COLORS = {"script": "\033[32m", "stop": "\033[31m", "host": "\033[36m"}


def _enabled(stream, no_color):
    if no_color or os.environ.get("NO_COLOR"):
        return False
    return bool(os.environ.get("FORCE_COLOR")) or stream.isatty()


def paint(text, code, enabled):
    return f"{code}{text}{RESET}" if enabled else text


class Logger:
    def __init__(self, silent=False, no_color=False, verbose=False):
        self.silent = silent
        self.no_color = no_color
        self.verbose = verbose
        self.color = _enabled(sys.stderr, no_color)

    def _log(self, level, message):
        color = LEVEL_COLORS.get(level, "")
        prefix = paint(level, color, self.color)
        print(f"[{prefix}] {message}", file=sys.stderr, flush=True)

    def info(self, message):
        if not self.silent:
            self._log("INF", message)

    def warn(self, message):
        self._log("WRN", message)

    def error(self, message):
        self._log("ERR", message)

    def debug(self, message):
        if self.verbose and not self.silent:
            self._log("DBG", message)

    def result(self, line):
        print(line, file=sys.stdout, flush=True)


def shell_command(argv):
    return shlex.join(str(part) for part in argv)


def result_line(host, port, service, decision, no_color=False, protocol="tcp"):
    color = _enabled(sys.stdout, no_color)
    host_text = paint(f"{host}:{port}/{protocol}", RESULT_COLORS["host"], color)
    service_text = f"[{service or 'unknown'}]"
    decision_color = RESULT_COLORS["stop"] if decision == "STOP" else RESULT_COLORS["script"]
    return f"{host_text} {service_text} {paint(decision, decision_color, color)}"


def suggest_line(host, port, service, rank, script_id, probability, no_color=False, protocol="tcp"):
    color = _enabled(sys.stdout, no_color)
    host_text = paint(f"{host}:{port}/{protocol}", RESULT_COLORS["host"], color)
    rank_color = RESULT_COLORS["script"] if rank == 1 else "\033[33m" if rank == 2 else "\033[90m"
    return (f"{host_text} [{service or 'unknown'}] "
            f"{paint(f'#{rank}', rank_color, color)} "
            f"{paint(script_id, rank_color, color)} p={probability:.3f}")


def result_json(record):
    return json.dumps(record, ensure_ascii=False, sort_keys=True)


def table(rows, no_color=False):
    headers = ("HOST", "PORT", "SERVICE", "DECISION", "SUMMARY")
    values = [[str(row["host"]), f"{row['port']}/{row.get('protocol', 'tcp')}", row.get("service") or "unknown",
               row["decision"], (row.get("summary") or "")[:60]] for row in rows]
    widths = [len(header) for header in headers]
    for value in values:
        for index, cell in enumerate(value):
            widths[index] = max(widths[index], len(cell))
    color = _enabled(sys.stdout, no_color)
    print("  ".join(header.ljust(widths[index]) for index, header in enumerate(headers)))
    print("  ".join("-" * width for width in widths))
    for value in values:
        cells = [cell.ljust(widths[index]) for index, cell in enumerate(value)]
        if color and value[3] == "STOP":
            cells[3] = paint(value[3], RESULT_COLORS["stop"], color)
        elif color:
            cells[3] = paint(value[3], RESULT_COLORS["script"], color)
        print("  ".join(cells))


def write_file(path, lines):
    with open(path, "w", encoding="utf-8") as stream:
        for line in lines:
            stream.write(line + "\n")