# Demos

## Replay a scan offline

Supply a known XML file and look at the suggestion. This demo is reproducible and sends no network traffic.

```powershell
phronesis --xml examples/quickstart-scan.xml --top 8
```

The file `examples/quickstart-scan.xml` uses an address reserved for documentation.

## Test a personal script

Add a documented NSE script to `NSE_PERSONAL`, then force it as a candidate:

```powershell
phronesis --xml scan.xml --scripts mon-script,http-title
```

The model receives the script's description. Check that it picks a relevant candidate, or `STOP` if the script adds nothing in this state.

## Scan a lab

```powershell
phronesis 192.0.2.10 -p 80,443
```

Replace the address with an authorized lab target. Only add `--run` if you want to execute the suggested script.

## Keep in mind

- The model suggests, Nmap executes.
- A suggestion can be wrong or of little use. A `STOP` answer is a normal result too.
- The target and every script you run must be within the authorized scope.
- The benchmark was run in a controlled lab. It doesn't guarantee the same result on a real target.
