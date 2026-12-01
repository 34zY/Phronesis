<div class="ph-banner" markdown="1">

![Phronesis, an NSE script selector for Nmap](assets/phronesis-banner.webp)


<img src="assets/explainer-en.svg" alt="Animated walkthrough: a scan state goes in, Phronesis ranks the NSE scripts for each port" width="760">
</div>

<div class="ph-hero" markdown="1">

# Phronesis

**The Nmap NSE script selector that takes into account what the scan already knows.**

Phronesis takes the state of a scan (open ports, identified services and results collected so far) plus a list of candidate scripts. It returns a single script id, or `STOP` if none is worth the cost. The wrapper prints the matching Nmap command without running it.

[:fontawesome-brands-github: Phronesis GitHub repository](https://github.com/34zY/Phronesis){ .md-button }
[:simple-huggingface: Model card](https://huggingface.co/34zY/Phronesis){ .md-button .md-button--primary }

</div>

![Apache 2.0 license](https://img.shields.io/badge/licence-Apache%202.0-E8C46A)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-00E08A)
![Offline decision](https://img.shields.io/badge/d%C3%A9cision-hors%20ligne-8E1C5B)
![Platforms](https://img.shields.io/badge/CPU-Windows%20%7C%20Linux%20%7C%20macOS-4A0E5C)

<span class="ph-badge ph-badge--warn">In-sample results</span>

![Phronesis ranking up to 4 NSE scripts per port, with probabilities and STOP](assets/phronesis-suggest.gif)

## One-command start

```powershell
phronesis --xml examples/quickstart-scan.xml --top 8
```

This command analyzes a demo XML file without sending any network traffic. It shows the chosen script and the matching Nmap command, without running it. If you haven't installed Phronesis yet, start with [installation](installation.md), then follow the [quickstart](quickstart.md).

## What it does

- Analyzes an existing Nmap XML file and picks one script per port, or `STOP`.
- Reads XML from standard input, so `nmap ... -oX - cible | phronesis` works.
- Can run `-sV` reconnaissance on an authorized target before suggesting a script.
- Only runs a script if you explicitly add `--run`.
- Ships a ready-to-use NSE library, with an automatic pool limited to official, non-risky scripts.
- Runs locally, on CPU, with no network calls for the decision.

## Measured results

On 171 lab contexts. Both model-based methods use the same prompt and parameters; the other rows are baselines:

| Method | Agreement with optimal action | Agreement excluding STOP | Mean regret | STOP | Invalid outputs |
|---|---:|---:|---:|---:|---:|
| Always STOP | 66.7 % | 0.0 % | 0.1141 | 100 % | 0 % |
| Simple rule | 0.6 % | 1.8 % | 0.0458 | 0 % | 0 % |
| **Phronesis Safetensors, ranking (top 1)** | **87.1 %** | not measured | **0.000081** | **66.7 %** | **0 %** |
| Phronesis GGUF Q8_0, strict JSON | 86.6 % | 59.7 % | 0.1096 | 66.7 % | 8.2 % |
| Phronesis GGUF Q8_0, JSON schema | **94.2 %** | 82.5 % | 0.0000 | 66.7 % | 0 % |
| Oracle (ceiling) | 100 % | 100 % | 0 | 66.7 % | 0 % |

The GGUF with a JSON schema agrees with the optimal action on 94.2 % of the 171 contexts; without a schema, 8.2 % of its answers are invalid. The Safetensors row is the ranking path (`suggest`), measured without generation.

!!! warning "In-sample result, and failure outside the training data"
    These 171 contexts were used to train the teacher. On 124 out-of-corpus contexts, the strict top-1 drops to 13.7 %, `STOP` is right on 7 of the 44 contexts that need no script, and those 124 contexts also helped choose this release. The table therefore mostly describes situations the model has already seen. Details and limits are in the [benchmark](benchmark.md).

## Known limits

- A recommendation does not validate the target or the scope of the engagement.
- The benchmark was run in a controlled lab, not on client engagements.
- `--run` really runs the suggested scripts. Check the command, the script and the target before using it.
- Custom NSE scripts are executable code supplied by the user.

## Where to go next

<div class="ph-cards" markdown="1">

<div class="ph-card ph-card--primary" markdown="1">

### Install

Python 3.10 or later, PyTorch, then the environment and dependencies. The model ships with the repository, not with the pip package.

[Installation](installation.md){ .md-button }

</div>

<div class="ph-card ph-card--accent" markdown="1">

### Try it

A demo XML file, no network traffic. Your first decision in one command.

[Get started](quickstart.md){ .md-button }

</div>

<div class="ph-card ph-card--info" markdown="1">

### Understand

Candidate ranking, conditional probabilities, benchmarks and limits.

[Suggestions](guide/suggestions.md){ .md-button }

</div>

</div>

| Page | What it covers |
|---|---|
| [Usage](guide/utilisation.md) | Options, output formats, pipes, exit codes |
| [MCP and Claude skill](mcp.md) | Claude connector, skill, limits and troubleshooting |
| [NSE library](guide/bibliotheque-nse.md) | Bundled scripts, custom scripts, updates |
| [The model](modele.md) | Input format, expected output, llama.cpp |
| [Benchmark](benchmark.md) | Numbers, protocol, limits |
| [Security](guide/securite.md) | Scope, execution, data |
| [Deployment](guide/deploiement.md) | Installing on another machine, air-gapped |
| [Demos](guide/showcase.md) | Real examples and GIFs |
| [License and links](guide/references.md) | License, sources, contact |

## Support the project

The project is free and needs no account. A star, a like or feedback on how you use it already goes a long way.

[:fontawesome-brands-github: Star on GitHub](https://github.com/34zY/Phronesis){ .md-button }
[:simple-huggingface: Like the model card](https://huggingface.co/34zY/Phronesis){ .md-button }
[:fontawesome-solid-heart: Sponsor on GitHub](https://github.com/sponsors/34zY){ .md-button }
[:fontawesome-solid-mug-hot: Buy me a coffee](https://buymeacoffee.com/34zy){ .md-button }

Star the repo on GitHub, like the Hugging Face model card, buy a coffee or become a sponsor: it all helps, and feedback on how you use it helps even more.


## Author

Project and model by **34zY**. Follow progress on [:fontawesome-brands-github: GitHub](https://github.com/34zY/Phronesis) and find the model card on [:simple-huggingface: Hugging Face](https://huggingface.co/34zY/Phronesis).
