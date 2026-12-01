---
name: phronesis
description: Ranks the Nmap NSE scripts worth running for a scan, through the Phronesis MCP tool suggest_scripts. Use when Nmap XML output is available (or can be produced with nmap -oX -) and the user wants to know which NSE scripts to run next on the open ports.
---

# Phronesis: choosing NSE scripts

## When to use

- The user has an Nmap scan as XML, or asks you to scan a target they are authorized to test and then pick NSE scripts.
- The question is "which NSE scripts should I run on these ports?".

Do not use it to run scripts, to discover hosts, or on targets the user has not said they are allowed to scan.

## Procedure

1. Get the XML. If the user already has it, use it as is. Otherwise, with their agreement, run a version scan that writes XML to stdout, for example `nmap -sV -oX - <target>`.
2. Call the MCP tool `suggest_scripts` with:
   - `xml`: the full XML text (2 MB max),
   - `top_k`: how many scripts to rank per port (1 to 14, default 5),
   - `personal_dir`: only if the user has personal NSE scripts, as a path under the server's `PHRONESIS_PERSONAL_ROOT`.
3. Show the user, for each port: the ranking (script, probability, `personal` or `official`) and the `command` field exactly as returned.
4. Say that the probabilities rank candidates against each other and are not calibrated confidence.
5. If the tool returns an error, show the message as is and stop; do not retry with a different `personal_dir` to get around a refusal.

## Never

- Never run the suggested Nmap command, or any NSE script, without the user's explicit agreement for that specific command.
- Never change the target, ports or scripts of the suggested command and present it as the tool's output.
- Never pass a `personal_dir` the user did not give you.
