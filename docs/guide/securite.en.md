# Security and scope

## Network execution

The default behavior shows suggestions. A target given without XML still triggers a basic `-sV` scan. `--run` additionally launches the recommended scripts. These scripts may communicate with the target and have effects specific to their implementation.

Only use the project on systems and ranges you are explicitly authorized to test. Inspect the NSE script, its arguments and the final command before any active execution.

## Input and trust

- Forced NSE ids and targets are validated before they are used in a command.
- XML imports are size-limited and reject entity declarations.
- `.nse` files are read as text. The catalog doesn't certify that they are harmless.
- Script descriptions are untrusted data. Don't put secrets in them.
- Model outputs may be wrong. They are not an authorization to execute.

## Templates and personal scripts

Templates are data files, with no code. They can't add a script that the security filters reject.

Personal scripts are unreviewed Lua code. They are tagged `personal` and `unreviewed`, hashed before execution, and only included automatically if they are documented and safe.

`phronesis update-db` doesn't run any script. It checks hashes, backs up the old library and can roll back. A compromised source is still possible: the pinned registry protects integrity, not authenticity.

## Privacy

XML analysis, candidate preparation and inference all happen locally. No personal script is sent to a remote service.

Logs and artifacts may contain sensitive scan results. Check their contents before sharing them.
