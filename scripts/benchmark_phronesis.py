"""Benchmark hors ligne du sélecteur Phronesis sur les contextes RLVR vérifiés.

Compare, sur le même état et les mêmes candidats :
  stop        : politique STOP systématique ;
  heuristique : priorité fixe documentée, STOP si aucun script de la liste ;
  phronesis_safetensors : ship/hf/model.safetensors, décodage glouton ;
  phronesis_gguf        : phronesis-q8_0.gguf via llama-server, décodage glouton ;
  oracle      : plafond théorique (meilleure action observée), non exécutable.

Exemple :
  .venv-grpo\\Scripts\\python.exe scripts\\benchmark_phronesis.py ^
      --split test --model-dir ship\\hf --gguf ship\\hf\\phronesis-q8_0.gguf
"""
import argparse
import csv
import ctypes
import gc
import hashlib
import json
import math
import os
import platform
import random
import statistics
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from nseft.data import payload  # noqa: E402
from nseft.grpo import parse_action, prompt_for  # noqa: E402
from nseft.rlvr import contexts_from, reward  # noqa: E402

HEURISTIC_PRIORITY = (
    "http-title", "http-server-header", "http-robots.txt", "http-methods", "http-git",
    "http-favicon", "http-headers", "http-auth", "http-ntlm-info", "http-date",
    "ssl-cert", "ssl-enum-ciphers", "banner", "ssh-hostkey", "ssh2-enum-algos",
    "ftp-anon", "smtp-commands", "redis-info",
)


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def candidates_for(context):
    """Exactly the candidate list used by nseft.grpo.dataset()."""
    return [
        {"id": action["action_id"],
         **payload({"state": context["state"], "candidate": action["candidate"]})["candidate"]}
        for action in context["actions"]
    ]


def oracle_choice(context, cost_weight):
    """Best observed action, STOP when every action has non-positive reward."""
    scored = [(action["action_id"], reward(context, action, cost_weight))
              for action in context["actions"]]
    best = max([value for _, value in scored] + [0.0])
    if best <= 0.0:
        return "STOP", 0.0
    return next((name, value) for name, value in scored if value == best)


def heuristic_choice(context):
    rank = {name: index for index, name in enumerate(HEURISTIC_PRIORITY)}
    matches = [(rank[action["action_id"]], index, action["action_id"])
               for index, action in enumerate(context["actions"])
               if action["action_id"] in rank]
    return min(matches)[2] if matches else "STOP"


def parse_decision(raw, allowed):
    """Return (action, status) with status ok, parse_error or out_of_catalog."""
    try:
        action = parse_action(raw)
    except (ValueError, TypeError):
        return None, "parse_error"
    if action not in allowed:
        return action, "out_of_catalog"
    return action, "ok"


def action_reward(context, action, status, cost_weight):
    """STOP = 0, a valid candidate = its verified reward, anything else = -1."""
    if status != "ok":
        return -1.0
    if action == "STOP":
        return 0.0
    chosen = next(a for a in context["actions"] if a["action_id"] == action)
    return reward(context, chosen, cost_weight)


def percentile(values, fraction):
    ordered = sorted(values)
    if not ordered:
        return 0.0
    return ordered[max(0, math.ceil(fraction * len(ordered)) - 1)]


def cluster_bootstrap(rows, metric, seed=42, samples=2000):
    """95% CI resampling whole deployment families, since their states are correlated."""
    by_family = {}
    for row in rows:
        by_family.setdefault(row["family"], []).append(row)
    keys = sorted(by_family)
    if len(keys) < 2:
        return None
    rng = random.Random(seed)
    draws = []
    for _ in range(samples):
        picked = [by_family[keys[rng.randrange(len(keys))]] for _ in keys]
        values = [metric(row) for group in picked for row in group]
        draws.append(sum(values))
        draws[-1] /= sum(len(group) for group in picked)
    draws.sort()
    return [round(draws[int(0.025 * (samples - 1))], 4),
            round(draws[int(0.975 * (samples - 1))], 4)]


def process_memory(pid=None):
    if os.name != "nt":
        return {}
    class Counters(ctypes.Structure):
        _fields_ = [
            ("cb", ctypes.c_ulong), ("PageFaultCount", ctypes.c_ulong),
            ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
            ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
            ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t),
        ]
    handle = ctypes.windll.kernel32.OpenProcess(0x0400 | 0x0010, False, pid or os.getpid())
    counters = Counters()
    counters.cb = ctypes.sizeof(counters)
    if not ctypes.windll.psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb):
        ctypes.windll.kernel32.CloseHandle(handle)
        return {}
    ctypes.windll.kernel32.CloseHandle(handle)
    return {"working_set_bytes": counters.WorkingSetSize,
            "peak_working_set_bytes": counters.PeakWorkingSetSize}


def hardware():
    class Memory(ctypes.Structure):
        _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
    memory = Memory()
    memory.dwLength = ctypes.sizeof(memory)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory))
    return {"platform": platform.platform(), "processor": platform.processor() or platform.machine(),
            "cpu_count": os.cpu_count(), "total_ram_bytes": memory.ullTotalPhys}


def versions():
    import torch
    import transformers
    return {"python": platform.python_version(), "torch": torch.__version__,
            "transformers": transformers.__version__,
            "cuda_available": torch.cuda.is_available(),
            "torch_threads": torch.get_num_threads()}


def llama_version(binary):
    result = subprocess.run([str(binary), "--version"], capture_output=True, text=True)
    return (result.stderr or result.stdout).strip().splitlines()[0]


class SafetensorsPolicy:
    name = "phronesis_safetensors"

    def __init__(self, model_dir, device, max_new_tokens, seed):
        import torch
        from nseft.phronesis import load_model
        self.max_new_tokens = max_new_tokens
        self.seed = seed
        torch.manual_seed(seed)
        started = time.perf_counter()
        self.model, self.tokenizer = load_model(model_dir, device)
        self.load_seconds = time.perf_counter() - started
        self.memory = process_memory()

    def decide(self, messages):
        import torch
        started = time.perf_counter()
        text = self.tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True)
        encoded = self.tokenizer(text, return_tensors="pt", add_special_tokens=False)
        encoded = {key: value.to(self.model.device) for key, value in encoded.items()}
        prompt_tokens = encoded["input_ids"].shape[-1]
        with torch.inference_mode():
            output = self.model.generate(
                **encoded, max_new_tokens=self.max_new_tokens, do_sample=False,
                repetition_penalty=1.1, pad_token_id=self.tokenizer.eos_token_id)
        raw = self.tokenizer.decode(output[0, prompt_tokens:], skip_special_tokens=True).strip()
        seconds = time.perf_counter() - started
        return raw, seconds, int(output.shape[-1] - prompt_tokens), prompt_tokens

    def close(self):
        self.model = None
        gc.collect()


class GgufPolicy:
    name = "phronesis_gguf"

    def __init__(self, binary, model_path, port, max_new_tokens, seed, timeout=180,
                 json_schema=False):
        self.max_new_tokens = max_new_tokens
        self.json_schema = json_schema
        self.seed = seed
        self.base = f"http://127.0.0.1:{port}"
        self.log = open(ROOT / "reports" / "phronesis-gguf-server.log", "w", encoding="utf-8")
        command = [str(binary), "-m", str(model_path), "--host", "127.0.0.1", "--port", str(port),
                   "-c", "4096", "-np", "1", "-s", str(seed), "--temp", "0", "--top-k", "1",
                   "--top-p", "1", "--jinja"]
        started = time.perf_counter()
        self.process = subprocess.Popen(command, stdout=self.log, stderr=subprocess.STDOUT,
                                        stdin=subprocess.DEVNULL)
        while time.perf_counter() - started < timeout:
            try:
                with urllib.request.urlopen(self.base + "/health", timeout=2) as response:
                    if response.status == 200:
                        break
            except OSError:
                time.sleep(0.5)
        else:
            self.close()
            raise RuntimeError("llama-server ne répond pas sur /health")
        self.load_seconds = time.perf_counter() - started
        self.memory = process_memory(self.process.pid)

    def decide(self, messages):
        started = time.perf_counter()
        text = _TOKENIZER.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True)
        prompt_tokens = len(_TOKENIZER(text, add_special_tokens=False)["input_ids"])
        payload = {
            "prompt": text, "n_predict": self.max_new_tokens, "temperature": 0.0,
            "top_k": 1, "top_p": 1.0, "min_p": 0.0, "seed": self.seed,
            "repeat_penalty": 1.1, "repeat_last_n": 4096,
            "stream": False, "cache_prompt": False,
            "stop": ["<|im_end|>", "<|endoftext|>"],
        }
        if self.json_schema:
            payload["json_schema"] = action_schema(messages)
        body = json.dumps(payload).encode()
        request = urllib.request.Request(self.base + "/completion", body,
                                         {"Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=300) as response:
            result = json.loads(response.read())
        seconds = time.perf_counter() - started
        return (result.get("content", "").strip(), seconds,
                int(result.get("tokens_predicted", 0)), prompt_tokens)

    def close(self):
        if getattr(self, "process", None) and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=15)
            except subprocess.TimeoutExpired:
                self.process.kill()
        if getattr(self, "log", None):
            self.log.close()


_TOKENIZER = None


def action_schema(messages):
    """JSON schema restricting the answer to the supplied candidate ids or STOP."""
    user = json.loads(messages[-1]["content"])
    ids = [candidate["id"] for candidate in user["candidates"]] + ["STOP"]
    return {"type": "object", "properties": {"action": {"enum": ids}},
            "required": ["action"], "additionalProperties": False}


def score_rows(method, contexts, decide, cost_weight):
    rows = []
    for index, context in enumerate(contexts, 1):
        allowed = {action["action_id"] for action in context["actions"]} | {"STOP"}
        oracle_action, oracle_value = oracle_choice(context, cost_weight)
        messages = prompt_for(context["state"], candidates_for(context))
        raw, seconds, generated, prompt_tokens = decide(messages)
        action, status = parse_decision(raw, allowed)
        value = action_reward(context, action, status, cost_weight)
        rows.append({
            "method": method, "context_id": context["context_id"],
            "scenario_id": context["scenario_id"], "family": context["deployment_family"],
            "state_id": context["state_id"], "action": action, "status": status,
            "raw_output": raw, "oracle_action": oracle_action,
            "reward": value, "oracle_reward": oracle_value,
            "regret": oracle_value - value, "stop": action == "STOP",
            "valid": status == "ok", "decision_ms": round(seconds * 1000, 3),
            "generated_tokens": generated, "prompt_tokens": prompt_tokens,
        })
        if index % 20 == 0:
            print(f"[{method}] {index}/{len(contexts)}", flush=True)
    return rows


def baseline_rows(method, contexts, choose, cost_weight):
    rows = []
    for context in contexts:
        oracle_action, oracle_value = oracle_choice(context, cost_weight)
        action = choose(context)
        value = 0.0 if action == "STOP" else reward(
            context, next(a for a in context["actions"] if a["action_id"] == action), cost_weight)
        rows.append({
            "method": method, "context_id": context["context_id"],
            "scenario_id": context["scenario_id"], "family": context["deployment_family"],
            "state_id": context["state_id"], "action": action, "status": "ok",
            "raw_output": "", "oracle_action": oracle_action, "reward": value,
            "oracle_reward": oracle_value, "regret": oracle_value - value,
            "stop": action == "STOP", "valid": True, "decision_ms": 0.0,
            "generated_tokens": 0, "prompt_tokens": 0,
        })
    return rows


def summarize(rows, contexts, cost_weight):
    oracle_values = [oracle_choice(c, cost_weight)[1] for c in contexts]

    def metrics(group):
        regrets = [row["regret"] for row in group]
        valid = [row for row in group if row["valid"]]
        actionable = [row for row in group if row["oracle_action"] != "STOP"]
        return {
            "contexts": len(group),
            "agreement": round(sum(row["action"] == row["oracle_action"] for row in group) / len(group), 4),
            "actionable_contexts": len(actionable),
            "agreement_actionable": round(
                sum(row["action"] == row["oracle_action"] for row in actionable) / len(actionable), 4)
            if actionable else None,
            "mean_regret": sum(regrets) / len(group),
            "mean_regret_valid_only": sum(row["regret"] for row in valid) / len(valid) if valid else None,
            "stop_rate": round(sum(row["stop"] for row in group) / len(group), 4),
            "stop_count": sum(row["stop"] for row in group),
            "invalid_rate": round(sum(not row["valid"] for row in group) / len(group), 4),
            "invalid_count": sum(not row["valid"] for row in group),
            "parse_error_rate": round(sum(row["status"] == "parse_error" for row in group) / len(group), 4),
            "out_of_catalog_rate": round(
                sum(row["status"] == "out_of_catalog" for row in group) / len(group), 4),
            "median_ms": round(statistics.median([row["decision_ms"] for row in group]), 3),
            "p95_ms": round(percentile([row["decision_ms"] for row in group], 0.95), 3),
            "max_prompt_tokens": max(row["prompt_tokens"] for row in group),
            "agreement_ci95": cluster_bootstrap(
                group, lambda row: float(row["action"] == row["oracle_action"])),
            "regret_ci95": cluster_bootstrap(group, lambda row: row["regret"]),
        }

    methods = {}
    for method in dict.fromkeys(row["method"] for row in rows):
        methods[method] = metrics([row for row in rows if row["method"] == method])
    oracle = {"contexts": len(contexts), "mean_reward": sum(oracle_values) / len(oracle_values),
              "stop_rate": round(sum(value <= 0 for value in oracle_values) / len(oracle_values), 4),
              "note": "plafond théorique : la meilleure action observée de chaque contexte, non exécutable"}
    return {"methods": methods, "oracle": oracle}


def markdown_table(summary):
    lines = [
        "| Méthode | Accord oracle | Accord hors STOP | Regret moyen | STOP | Invalides | Médiane | p95 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    labels = {"stop": "STOP systématique", "heuristic": "Heuristique priorité fixe",
              "phronesis_safetensors": "Phronesis Safetensors", "phronesis_gguf": "Phronesis GGUF Q8_0"}
    for method, values in summary["methods"].items():
        actionable = values.get("agreement_actionable")
        actionable_text = "n/a" if actionable is None else f"{actionable:.1%} ({values['actionable_contexts']})"
        lines.append(
            f"| {labels.get(method, method)} | {values['agreement']:.1%} "
            f"| {actionable_text} | {values['mean_regret']:.4f} | {values['stop_rate']:.1%} "
            f"| {values['invalid_rate']:.1%} | {values['median_ms']:.0f} ms "
            f"| {values['p95_ms']:.0f} ms |")
    oracle = summary["oracle"]
    lines.append(f"| *Oracle (plafond)* | *100 %* | *100 %* | *0,0000* | *{oracle['stop_rate']:.1%}* "
                 f"| *0 %* | *n/a* | *n/a* |")
    return "\n".join(lines)


def write_outputs(out_dir, payload_value, rows):
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "phronesis-benchmark.json"
    csv_path = out_dir / "phronesis-benchmark.csv"
    json_path.write_text(json.dumps(payload_value, indent=2, ensure_ascii=False) + "\n",
                         encoding="utf-8")
    columns = ["context_id", "scenario_id", "family", "state_id", "method", "action",
               "status", "oracle_action", "reward", "oracle_reward", "regret", "stop",
               "valid", "decision_ms", "generated_tokens", "prompt_tokens", "raw_output"]
    with csv_path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    return json_path, csv_path


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--split", required=True, choices=("validation", "test"))
    parser.add_argument("--model-dir", required=True, help="dossier Safetensors Phronesis")
    parser.add_argument("--gguf", required=True, help="fichier phronesis-q8_0.gguf")
    parser.add_argument("--data", default="data/rlvr-full/prepared")
    parser.add_argument("--llama-server", default="tools/llama/llama-server.exe")
    parser.add_argument("--out", default="reports")
    parser.add_argument("--limit", type=int, default=0, help="contextes à évaluer (0 = tous)")
    parser.add_argument("--cost-weight", type=float, default=0.05)
    parser.add_argument("--max-new-tokens", type=int, default=32)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--port", type=int, default=8099)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--skip-safetensors", action="store_true")
    parser.add_argument("--skip-gguf", action="store_true")
    parser.add_argument("--json-schema", action="store_true",
                        help="contraint la sortie GGUF aux identifiants candidats et STOP")
    args = parser.parse_args()

    contexts = contexts_from(args.data, args.split)
    if args.limit:
        contexts = contexts[:args.limit]
    model_dir, gguf = Path(args.model_dir), Path(args.gguf)
    llama = Path(args.llama_server)
    for path, label in ((model_dir, "model-dir"), (gguf, "gguf"), (llama, "llama-server")):
        if not path.exists():
            parser.error(f"{label} introuvable: {path}")

    rows = baseline_rows("stop", contexts, lambda context: "STOP", args.cost_weight)
    rows += baseline_rows("heuristic", contexts, heuristic_choice, args.cost_weight)
    load_seconds = {}

    global _TOKENIZER
    from transformers import AutoTokenizer
    _TOKENIZER = AutoTokenizer.from_pretrained(model_dir, local_files_only=True)

    if not args.skip_safetensors:
        policy = SafetensorsPolicy(model_dir, args.device, args.max_new_tokens, args.seed)
        load_seconds["safetensors"] = round(policy.load_seconds, 3)
        print(f"[safetensors] chargé en {policy.load_seconds:.1f} s, "
              f"{policy.memory.get('peak_working_set_bytes', 0) / 1e6:.0f} Mo", flush=True)
        rows += score_rows(policy.name, contexts, policy.decide, args.cost_weight)
        policy_memory = policy.memory
        policy.close()
    else:
        policy_memory = {}

    if not args.skip_gguf:
        policy = GgufPolicy(llama, gguf, args.port, args.max_new_tokens, args.seed,
                            json_schema=args.json_schema)
        load_seconds["gguf"] = round(policy.load_seconds, 3)
        print(f"[gguf] chargé en {policy.load_seconds:.1f} s, "
              f"{policy.memory.get('peak_working_set_bytes', 0) / 1e6:.0f} Mo", flush=True)
        rows += score_rows(policy.name, contexts, policy.decide, args.cost_weight)
        policy_memory = {"safetensors_process": policy_memory, "gguf_server": policy.memory}
        policy.close()
    elif policy_memory:
        policy_memory = {"safetensors_process": policy_memory}

    summary = summarize(rows, contexts, args.cost_weight)
    result = {
        "schema": "phronesis-benchmark-v1",
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "split": args.split, "data": str(Path(args.data) / (args.split + ".jsonl")),
        "protocol": {
            "system_prompt": prompt_for({}, [])[0]["content"],
            "user_fields": ["state", "candidates[id, description]", "stop"],
            "candidate_order": "ordre du fichier de contextes",
            "cost_weight": args.cost_weight,
            "gguf_json_schema": args.json_schema,
            "invalid_reward": -1.0,
            "invalid_reward_note": "convention de nseft.grpo.verified_reward : sortie non parsable ou hors catalogue",
            "oracle": "meilleure action observée ; STOP si toutes les récompenses <= 0 ; "
                      "égalité tranchée par l'ordre des candidats",
            "heuristic_priority": list(HEURISTIC_PRIORITY),
            "generation": {"do_sample": False, "max_new_tokens": args.max_new_tokens,
                           "temperature": 0.0, "top_k": 1, "top_p": 1.0,
                           "repetition_penalty": 1.1, "repeat_last_n": 4096,
                           "seed": args.seed,
                           "eos_token_ids": [151645, 151643],
                           "stop_sequences": ["<|im_end|>", "<|endoftext|>"]},
            "latency": "par décision, tokenisation incluse ; le GGUF inclut l'aller-retour HTTP local",
            "p95": "nearest-rank : valeur à l'indice ceil(0,95*n)-1",
            "memory_note": "Safetensors = processus Python complet ; GGUF = serveur seul. Non comparables.",
        },
        "environment": {
            "hardware": hardware(), "versions": versions(),
            "llama_cpp": llama_version(llama),
            "load_seconds": load_seconds,
            "memory": policy_memory,
            "vram": "non applicable : PyTorch et llama.cpp CPU dans cet environnement",
        },
        "hashes": {
            "model_safetensors": sha256_file(model_dir / "model.safetensors"),
            "gguf_q8_0": sha256_file(gguf),
            "data": sha256_file(Path(args.data) / (args.split + ".jsonl")),
            "manifest": sha256_file(Path(args.data) / "manifest.json"),
            "model_files": {name: sha256_file(model_dir / name) for name in (
                "config.json", "generation_config.json", "tokenizer.json",
                "tokenizer_config.json", "chat_template.jinja")},
            "llama_server": sha256_file(llama),
            "benchmark_script": sha256_file(Path(__file__).resolve()),
        },
        "summary": summary,
        "table_markdown": markdown_table(summary),
        "rows": rows,
    }
    json_path, csv_path = write_outputs(Path(args.out), result, rows)
    print(result["table_markdown"])
    print(f"\nJSON : {json_path}\nCSV  : {csv_path}")


if __name__ == "__main__":
    main()