<div align="center">

<img src="docs/assets/phronesis-banner.webp" alt="Phronesis" width="760">
<br>

<img src="docs/assets/explainer-en.svg" alt="Animated walkthrough: a scan state goes in, Phronesis ranks the NSE scripts for each port" width="760">

# Phronesis

**Pick the next Nmap NSE script that is worth running**

![License Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-E8C46A)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-00E08A)
![Offline decision](https://img.shields.io/badge/decision-offline-8E1C5B)
![Platforms](https://img.shields.io/badge/CPU-Windows%20%7C%20Linux%20%7C%20macOS-4A0E5C)

**English** · [Français](README.fr.md) · [Español](README.es.md) · [Deutsch](README.de.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

[Model card on Hugging Face](https://huggingface.co/34zY/Phronesis) · [User documentation](docs/index.en.md)

<img src="docs/assets/phronesis-suggest.gif" alt="Phronesis ranking NSE scripts for each port" width="720">

</div>

**Phronesis looks at what your scan has already found and tells you which NSE script to run next, or `STOP` when nothing is worth the noise.**

You give it the state of a scan (open ports, detected services, output already collected) and a list of candidate scripts. It answers with one script id, or `STOP`. The wrapper then prints the matching Nmap command, without running it.

## Support the project

A star, a like or a word about how you use it already goes a long way.

- ⭐ Star it on GitHub: [github.com/34zY/Phronesis](https://github.com/34zY/Phronesis)
- ❤️ Like the model card: [34zY/Phronesis](https://huggingface.co/34zY/Phronesis)
- 💖 GitHub Sponsors: [github.com/sponsors/34zY](https://github.com/sponsors/34zY)
- ☕ Buy me a coffee: [buymeacoffee.com/34zy](https://buymeacoffee.com/34zy)

## Requirements

| Resource | Minimum | Recommended |
|---|---|---|
| Python | 3.10 | 3.11 |
| CPU | 64-bit, 4 cores | 8 cores or more |
| RAM | 6 GB (2 GB with the GGUF) | 8 GB |
| Disk | 3 GB | 4 GB with the GGUF |
| GPU | none | optional |

Measured on an 8-core CPU: 2.3 GB of RAM once the model is loaded, 3.2 GB at peak, 1.7 to 2.6 s per port (median, 3 to 5 candidates). More in [Installation](docs/installation.en.md#minimum-configuration).

## Quickstart

```powershell
git clone https://github.com/34zY/Phronesis.git
cd Phronesis
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install torch
python -m pip install -r requirements.txt
python -m pip install -e .
hf download 34zY/Phronesis --local-dir ship/hf
phronesis --xml examples/quickstart-scan.xml --top 8
```

On Linux or macOS, activate the environment with `source .venv/bin/activate` instead.

The last command reads a demo XML file and sends no traffic. It prints the chosen script and the Nmap command you would run.

The weights are not stored in Git. `hf download` puts them in `ship/hf`, which is where Phronesis looks by default. Use `--model-dir` to point somewhere else.

## Pipe it straight from Nmap

```bash
nmap -Pn -sV -oX - 10.10.10.5 | phronesis
```

`-oX -` makes Nmap write its XML to stdout. You get one line per port. Add `--format jsonl` for one JSON object per decision, or `--commands` to print only the Nmap commands.

## Bundled NSE library

`nse-library/` ships 649 scripts and the `nselib` they need: the 619 official scripts from Nmap 7.992, plus documented community additions. Phronesis uses this library by default and never goes looking for scripts elsewhere.

The automatic pool includes official scripts in the `safe`, `default`, `discovery`, `version`, `vuln`, `auth` and `info` categories, except those that are also risky (`intrusive`, `brute`, `dos`, `exploit`, `malware`, `fuzzer`) or `external`. Risky official scripts require `--allow-risky`, community scripts `--all-scripts`, and `external` scripts `--allow-external`. Documented, safe personal scripts are included automatically once `--personal-dir` points to their folder; `--scripts` forces any listed id. See the [NSE library guide](docs/guide/bibliotheque-nse.en.md).

## What it does

- Reads an existing Nmap XML file and picks one script per port, or `STOP`.
- Reads XML on stdin, so `nmap ... -oX - target | phronesis` just works.
- Can run a `-sV` scan itself on a target you are allowed to test, then suggest a script.
- Runs a script only when you add `--run`.
- Lists the whole library with `phronesis --catalog`.
- Runs locally on CPU. The model weighs about 988 MB in Safetensors, or 506 MB as a Q8_0 GGUF.

## Results

171 lab contexts that the teacher saw in training (in-sample), same prompt and same settings for every row:

| Method | Matches the best action | Matches, excluding STOP | Mean regret | STOP | Invalid outputs |
|---|---:|---:|---:|---:|---:|
| Always STOP | 66.7 % | 0.0 % | 0.1141 | 100 % | 0 % |
| Simple rule | 0.6 % | 1.8 % | 0.0458 | 0 % | 0 % |
| **Phronesis Safetensors, ranking (top 1)** | **87.1 %** | not measured | **0.000081** | 66.7 % | 0 % |
| Phronesis GGUF Q8_0, strict JSON | 86.6 % | 59.7 % | 0.1096 | 66.7 % | 8.2 % |
| Phronesis GGUF Q8_0, JSON schema | **94.2 %** | 82.5 % | 0.0000 | 66.7 % | 0 % |
| Oracle (upper bound) | 100 % | 100 % | 0 | 66.7 % | 0 % |

The JSON schema setting is the one to use with the GGUF: it removes invalid outputs. On 124 contexts that the model never trained on, the ranking gets the strict top-1 right 13.7 % of the time, and a useful script (reward above 0.01 of the maximum) in the top 3 for 76 % of the 80 contexts that have one. `STOP` is correct on 7 of 44 contexts where nothing is worth running, so the stop decision is the weak point. Those 124 contexts were also used to choose this release, so treat them as a check, not a validation. Full details in the [benchmark](docs/benchmark.en.md).

## Usage

Analyze an XML file you already have:

```bash
phronesis --xml path/to/scan.xml --top 8
```

Scan a target you are authorized to test:

```bash
phronesis 10.10.10.5 -p 80,443
```

On Windows, Phronesis uses the Nmap found in your `PATH` and falls back to WSL. Add `--run` only if you want the suggested script to actually run. The [usage guide](docs/guide/utilisation.en.md) covers every option and output format.

## Ranked suggestions

`phronesis suggest` ranks several scripts per port and shows a probability for each one, personal scripts included.

```bash
phronesis suggest --xml scan.xml --all-scripts --top-k 5
phronesis suggest --xml scan.xml --templates templates --format jsonl
phronesis suggest --xml scan.xml --profile templates/example-profile.yaml
```

These probabilities only hold for states close to the training lab, and they are not calibrated. When a port has more candidates or a longer prompt than anything seen in training, `suggest` warns you. YAML templates let you boost, exclude or add scripts based on service, product, port or findings. See [Suggestions and templates](docs/guide/suggestions.en.md).

## Personal scripts and library updates

```bash
phronesis index --personal ./my-scripts --output ./my-scripts/catalog.jsonl
phronesis suggest --xml scan.xml --personal-dir ./my-scripts
phronesis update-db --check
phronesis update-db --source-dir ./nse-scripts
phronesis update-db --registry nseft-sources.json --source nmap-official-tarball --online --dry-run
```

Personal scripts that are documented and safe get picked up from their own folder. `update-db` rebuilds the library in a staging area, checks every hash, backs up the previous version and can roll back.

## Model formats

- Safetensors, about 988 MB, used by `phronesis` and `nmap_select.py`.
- Q8_0 GGUF, about 506 MB, for `llama.cpp` with `--jinja`.

Without a grammar, the GGUF sometimes writes an invalid answer (8.2 % of the test contexts). A `json_schema` that limits `action` to the candidate ids and `STOP` brings invalid outputs down to 0 % and agreement with the best action to 94.2 % on the test set. Use it.

## MCP and Claude skill

Use Phronesis from Claude to rank NSE scripts from Nmap XML without executing a scan. The connector and skill setup are in the [MCP guide](docs/mcp.en.md).

## Documentation

- [Home](docs/index.en.md)
- [Installation](docs/installation.en.md)
- [Quickstart](docs/quickstart.en.md)
- [The model](docs/modele.en.md)
- [Benchmark](docs/benchmark.en.md)
- [NSE library](docs/guide/bibliotheque-nse.en.md)
- [Suggestions and templates](docs/guide/suggestions.en.md)
- [Usage](docs/guide/utilisation.en.md)
- [How it works](docs/guide/architecture.en.md)
- [Security](docs/guide/securite.en.md)
- [Deployment](docs/guide/deploiement.en.md)
- [License and links](docs/guide/references.en.md)

## Limitations

- A suggestion does not mean the target or the scope is authorized.
- The benchmark comes from a controlled lab, not from real engagements.
- `STOP` is weak on new environments: it is right on 7 of 44 fresh contexts that need no script.
- `--run` really runs the suggested scripts. Check the command, the script and the target first.
- Personal NSE scripts are executable code that you provide.

## License

The project and the model are released under the Apache 2.0 license. See `LICENSE`.
