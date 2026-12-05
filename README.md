<p align="center">
  <a href="https://www.linkedin.com/in/hamza-t-355765314/"><img src="https://img.shields.io/badge/LinkedIn-0077B5?style=for-the-badge&logo=linkedin&logoColor=white" alt="LinkedIn"></a>&nbsp;
  <a href="https://github.com/34zY"><img src="https://img.shields.io/badge/GitHub-181717?style=for-the-badge&logo=github&logoColor=white" alt="GitHub"></a>&nbsp;
  <a href="https://huggingface.co/34zY"><img src="https://img.shields.io/badge/Hugging%20Face-FFD21E?style=for-the-badge&logo=huggingface&logoColor=black" alt="Hugging Face"></a>&nbsp;
  <a href="https://34zy.red"><img src="https://img.shields.io/badge/Portfolio-FF4055?style=for-the-badge&logo=firefoxbrowser&logoColor=white" alt="Portfolio"></a>&nbsp;
  <a href="mailto:ht@34zy.red"><img src="https://img.shields.io/badge/Email-30363D?style=for-the-badge&logo=maildotru&logoColor=white" alt="Email"></a>
</p>

<p align="center">
  <a href="https://github.com/sponsors/34zY"><img src="https://img.shields.io/badge/GitHub%20Sponsors-EA4AAA?style=for-the-badge&logo=githubsponsors&logoColor=white" alt="GitHub Sponsors"></a>&nbsp;
  <a href="https://buymeacoffee.com/34zy"><img src="https://img.shields.io/badge/Buy%20Me%20a%20Coffee-FFDD00?style=for-the-badge&logo=buymeacoffee&logoColor=black" alt="Buy Me a Coffee"></a>
</p>

<div align="center">

<img src="website/assets/phronesis-banner.webp" alt="Phronesis" width="760">
<br>

**Phronesis · 0.5B** · Nmap on steroids, AI-driven NSE script selection<br>
Self-trained · SFT · RL distillation<br>
94.2 % in-sample (171 lab contexts) · 92.5 % useful script in the top 5 (80 contexts, not a clean holdout)<br>
GGUF · Safetensors
<br>

<img src="website/assets/explainer-en.svg" alt="Animated walkthrough: a scan state goes in, Phronesis ranks the NSE scripts for each port" width="760">

<p align="center">
  <a href="https://phronesis.34zy.red/"><img src="https://img.shields.io/badge/Documentation-phronesis.34zy.red-00E08A?style=for-the-badge&logo=mkdocs&logoColor=black" alt="Documentation"></a>
</p>

# Phronesis

**Pick the next Nmap NSE script that is worth running**

![License Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-E8C46A)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-00E08A)
![Offline decision](https://img.shields.io/badge/decision-offline-8E1C5B)
![Platforms](https://img.shields.io/badge/CPU-Windows%20%7C%20Linux%20%7C%20macOS-4A0E5C)

**English** · [Français](README.fr.md) · [Español](README.es.md) · [Deutsch](README.de.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

[Model card on Hugging Face](https://huggingface.co/34zY/Phronesis) · [User documentation](https://phronesis.34zy.red/en/)

<img src="website/assets/phronesis-suggest.gif" alt="Phronesis ranking NSE scripts for each port" width="720">

</div>

**Phronesis looks at what your scan has already found and tells you which NSE script to run next, or `STOP` when nothing is worth the noise.**

You give it the state of a scan (open ports, detected services, output already collected) and a list of candidate scripts. It answers with one script id, or `STOP`. The wrapper then prints the matching Nmap command, without running it.

## Requirements

| Resource | Minimum | Recommended |
|---|---|---|
| Python | 3.10 | 3.11 |
| CPU | 64-bit, 4 cores | 8 cores or more |
| RAM | 6 GB (2 GB with the GGUF) | 8 GB |
| Disk | 3 GB | 4 GB with the GGUF |
| GPU | none | optional |

Measured on an 8-core CPU: 2.3 GB of RAM once the model is loaded, 3.2 GB at peak, 1.7 to 2.6 s per port (median, 3 to 5 candidates). More in [Installation](https://phronesis.34zy.red/en/installation/#minimum-configuration).

## Quickstart

On Linux, install the CPU build of PyTorch first. The default Linux wheel pulls several GB of CUDA libraries:

```bash
python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
python -m pip install phronesis-nse
```

On Windows and macOS, `python -m pip install phronesis-nse` is enough.

```bash
phronesis doctor                      # checks Python, PyTorch, weights, Nmap and the NSE library
phronesis --xml scan.xml --top 8      # any Nmap XML, e.g. from: nmap -oX scan.xml -sV <target>
```

The first run downloads the model weights (about 1 GB) from Hugging Face, checks their SHA-256 and keeps them in your user cache: `%LOCALAPPDATA%\phronesis\model` on Windows, `~/.cache/phronesis/model` elsewhere. Set `PHRONESIS_MODEL_DIR` to use a folder you already have. `phronesis doctor` never downloads anything.

Once the weights are cached, Phronesis sends no traffic and runs nothing by itself. It prints the Nmap command for the script it picks. Nmap is only needed for live scans:

| OS | Nmap |
|---|---|
| Windows | `winget install --id Insecure.Nmap --exact`, or Nmap inside WSL |
| macOS | `brew install nmap` |
| Debian, Ubuntu | `sudo apt install nmap` |
| Fedora | `sudo dnf install nmap` |
| Arch | `sudo pacman -S nmap` |
| openSUSE | `sudo zypper install nmap` |

## Pipe it straight from Nmap

```bash
nmap -Pn -sV -oX - 10.10.10.5 | phronesis
```

`-oX -` makes Nmap write its XML to stdout. You get one line per port. Add `--format jsonl` for one JSON object per decision, or `--commands` to print only the Nmap commands.

## Bundled NSE library

`nse-library/` ships 649 scripts and the `nselib` they need: the 619 official scripts from Nmap 7.992, plus documented community additions. Phronesis uses this library by default and never goes looking for scripts elsewhere.

The automatic pool includes official scripts in the `safe`, `default`, `discovery`, `version`, `vuln`, `auth` and `info` categories, except those that are also risky (`intrusive`, `brute`, `dos`, `exploit`, `malware`, `fuzzer`) or `external`. Risky official scripts require `--allow-risky`, community scripts `--all-scripts`, and `external` scripts `--allow-external`. Documented, safe personal scripts are included automatically once `--personal-dir` points to their folder; `--scripts` forces any listed id. See the [NSE library guide](https://phronesis.34zy.red/en/guide/bibliotheque-nse/).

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

The JSON schema setting is the one to use with the GGUF: it removes invalid outputs. On 124 contexts that the model never trained on, the ranking gets the strict top-1 right 13.7 % of the time, and a useful script (reward above 0.01 of the maximum) in the top 3 for 76 % of the 80 contexts that have one. `STOP` is correct on 7 of 44 contexts where nothing is worth running, so the stop decision is the weak point. Those 124 contexts were also used to choose this release, so treat them as a check, not a validation. Full details in the [benchmark](https://phronesis.34zy.red/en/benchmark/).

**0.4.0: retrained on real non-HTTP observations.** Every candidate script was run against a Docker lab of 14 non-HTTP ports (Redis, MariaDB, PostgreSQL, MongoDB, memcached, RabbitMQ, Samba, SNMP, OpenLDAP, FTP, Postfix, BIND, Mosquitto). A script counts as useful when the first line it prints is a result, not an error. The 0.3 weights were fine-tuned with LoRA on those labels, plus the original training contexts anchored to the 0.3 scores so HTTP behaviour moves as little as possible. The `STOP` margin is now 0.5. Measured with the installed CLI (CPU, torch 2.9.1; a fresh `pip install` with torch 2.15 gives the same 0.4.0 numbers), 0.3.2 then 0.4.0:

| Set | First choice useful or acceptable | Wrong `STOP` |
|---|---|---|
| Separate Docker test lab, never used for training or tuning (other products and versions, same service types) | 6/11 → 11/11 | 2/11 → 0/11 |
| 28-host holdout written before any tuning, expert labels | 9/28 → 18/28 | 2/28 → 0/28 |
| 32 common services, expert labels | 14/32 → 22/32 | 3/30 → 0/30 |

On the 124 fresh contexts: useful top 1 55/80 → 62/80, top 3 63/80 → 67/80, correct `STOP` 4/44 → 7/44, no false `STOP`. HTTP contexts hold (top 3 24/32 both, top 1 21 → 20); the gain is on non-HTTP (top 1 34/48 → 42/48).

Limits: the 0.5 margin was chosen while looking at the 124 fresh contexts, so 7/44 is a ceiling. The test lab shares service types with the training lab (n = 11). "Useful" favours talkative scripts and ignores brute force. On the holdout, AJP moves from `http-title` to `http-robots.txt`. `STOP` is still weak. The GGUF was regenerated from the 0.4.0 weights. The tables above this note describe the 0.3 weights and were not re-measured. 0.4.0 downloads into a new cache folder per weights revision; the old `phronesis/model` folder can be deleted. `pip install phronesis-nse==0.3.2` keeps the 0.3 weights.

## Usage

Analyze an XML file you already have:

```bash
phronesis --xml path/to/scan.xml --top 8
```

Scan a target you are authorized to test:

```bash
phronesis 10.10.10.5 -p 80,443
```

On Windows, Phronesis uses the Nmap found in your `PATH` and falls back to WSL. Add `--run` only if you want the suggested script to actually run. The [usage guide](https://phronesis.34zy.red/en/guide/utilisation/) covers every option and output format.

## Ranked suggestions

`phronesis suggest` ranks several scripts per port and shows a probability for each one, personal scripts included.

```bash
phronesis suggest --xml scan.xml --all-scripts --top-k 5
phronesis suggest --xml scan.xml --templates templates --format jsonl
phronesis suggest --xml scan.xml --profile templates/example-profile.yaml
```

These probabilities only hold for states close to the training lab, and they are not calibrated. When a port has more candidates or a longer prompt than anything seen in training, `suggest` warns you. YAML templates let you boost, exclude or add scripts based on service, product, port or findings. See [Suggestions and templates](https://phronesis.34zy.red/en/guide/suggestions/).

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

Use Phronesis from Claude to rank NSE scripts from Nmap XML without executing a scan. The connector and skill setup are in the [MCP guide](https://phronesis.34zy.red/en/mcp/).

## Documentation

- [Home](https://phronesis.34zy.red/en/)
- [Installation](https://phronesis.34zy.red/en/installation/)
- [Quickstart](https://phronesis.34zy.red/en/quickstart/)
- [The model](https://phronesis.34zy.red/en/modele/)
- [Benchmark](https://phronesis.34zy.red/en/benchmark/)
- [NSE library](https://phronesis.34zy.red/en/guide/bibliotheque-nse/)
- [Suggestions and templates](https://phronesis.34zy.red/en/guide/suggestions/)
- [Usage](https://phronesis.34zy.red/en/guide/utilisation/)
- [How it works](https://phronesis.34zy.red/en/guide/architecture/)
- [Security](https://phronesis.34zy.red/en/guide/securite/)
- [Deployment](https://phronesis.34zy.red/en/guide/deploiement/)
- [License and links](https://phronesis.34zy.red/en/guide/references/)

## Limitations

- A suggestion does not mean the target or the scope is authorized.
- The benchmark comes from a controlled lab, not from real engagements.
- `STOP` is weak on new environments: it is right on 7 of 44 fresh contexts that need no script.
- `--run` really runs the suggested scripts. Check the command, the script and the target first.
- Personal NSE scripts are executable code that you provide.

## Support the project

A star, a like or a word about how you use it already goes a long way.

- ⭐ Star it on GitHub: [github.com/34zY/Phronesis](https://github.com/34zY/Phronesis)
- ❤️ Like the model card: [34zY/Phronesis](https://huggingface.co/34zY/Phronesis)
- 💖 GitHub Sponsors: [github.com/sponsors/34zY](https://github.com/sponsors/34zY)
- ☕ Buy me a coffee: [buymeacoffee.com/34zy](https://buymeacoffee.com/34zy)

## License

The project and the model are released under the Apache 2.0 license. See `LICENSE`.
