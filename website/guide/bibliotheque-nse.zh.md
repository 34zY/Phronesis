# 自带的 NSE 脚本库

Phronesis 在 `nse-library/` 中提供开箱即用的 NSE 库。日常使用时，用户不需要再去别处找脚本。

## 内容

- `scripts/` 中有 619 个 Nmap 7.992 官方脚本。
- `nselib/` 中是对应的 `nselib`，大多数脚本都需要它。
- `community/` 中有 30 个不重复的社区脚本，包括 hackertarget、vulners、psc4re 和个人脚本。
- `sources/` 中保存各集合的完整副本和重复脚本，用于追溯来源。它们不会被自动加载。
- `catalog.jsonl`、`manifest.json`、`LICENSES/` 和 `THIRD_PARTY_NOTICES.md`。

## 自动候选池

默认情况下，选择器只推荐类别属于 `safe`、`default`、`discovery`、`version`、`vuln`、`auth` 或 `info` 的官方脚本。`intrusive`、`brute`、`exploit`、`dos`、`malware`、`fuzzer`、`external` 类脚本，以及社区脚本和个人脚本，都被排除在外。

要使用它们：

- `--scripts identifiant` 强制指定一个或多个脚本。
- `--allow-risky` 允许 intrusive、brute、dos、exploit、malware 和 fuzzer 类官方脚本。
- `--all-scripts` 把安全的社区脚本加入自动候选池。
- `--allow-external` 允许 `external` 类脚本，它们会把数据发送给第三方。
- 只要 `--personal-dir` 指向其所在文件夹，有文档且安全的个人脚本就会自动加入。否则需要用 `--scripts` 显式指定。

模型只接收脚本的标识符和 `@output` 描述。候选池决定了它能选什么。

## 用社区脚本测试

下面的测试在一个 WordPress 状态上强制使用一个社区候选。由于只有一个可选动作，这个测试验证的是完整流程和输出渲染，而不是模型的偏好。`http-wordpress-info` 来自 hackertarget 集合。

```powershell
phronesis --xml examples/community-scan.xml --scripts http-wordpress-info --silent
```

![选择一个社区脚本](../assets/phronesis-community.gif)

`--all-scripts` 把安全的社区脚本加入自动候选池。不过模型仍可能更偏向官方脚本，或者回答 `STOP`。要测试某个特定的社区脚本，显式的做法是使用 `--scripts`。

## 许可证

Nmap 官方脚本采用 Nmap Public Source License 0.95。许可证文本在 `LICENSES/nmap-NPSL.txt` 中。

社区集合保留各自的许可证。没有 LICENSE 文件的集合在 `THIRD_PARTY_NOTICES.md` 中标记为 `unlicensed`，其再分发权未经核实。重新发布这个库之前，请查看这些声明。

## 检查库

```powershell
python tools/build_nse_library.py --check
```

该命令检查 SHA-256 指纹、脚本目录、标识符唯一性以及 `script.db` 的一致性。不会执行任何脚本。

## 构建库

构建基于本地集合进行，不需要网络：

```powershell
python tools/build_nse_library.py --source D:\nse-scripts --dest nse-library --update
```

该命令会重写 `catalog.jsonl`、`manifest.json` 和 `data/nse-catalog.jsonl`。遇到意外的官方 commit 时，除非加上 `--allow-commit-mismatch`，否则会拒绝。

## 与 Nmap 配合使用

包装器把 `NMAPDIR` 传给执行脚本的 Nmap。它不使用 `--datadir`，因为那样也会替换 Nmap 的数据文件。

在 Windows 上，Phronesis 使用 PATH 中的 Nmap；如果通过 WSL 运行，`NMAPDIR` 会被转换成 `/mnt/...` 路径。这时请确认该文件夹在 WSL 中可读。

## 更新库

```powershell
phronesis update-db --check
phronesis update-db --dry-run --source-dir D:\nse-scripts
phronesis update-db --source-dir D:\nse-scripts
phronesis update-db --rollback
```

该命令会构建一个暂存库，检查哈希和脚本目录，备份旧版本，然后替换它。它不会改动个人脚本、模板或模型。更新过程中不执行任何脚本。

来源清单 `nseft-sources.json` 提供了固定版本的来源：

```powershell
phronesis update-db --registry nseft-sources.json --source nmap-official --dry-run
phronesis update-db --registry nseft-sources.json --source nmap-official
phronesis update-db --registry nseft-sources.json --source nmap-official-tarball --online --dry-run
phronesis update-db --registry nseft-sources.json --source all
```

- `--source all` 根据来源清单重建整个库：脚本数量可能比当前安装略少。确切数字会在更新结束时显示。
- 只有当归档文件的 SHA-256 与来源清单中固定的值一致时才会被接受。
- 没有显式的 `--online` 就不会访问网络。`--archive` 可以使用已经下载好的文件。
- 没有许可证的来源会被包含，同时给出警告和常规声明；`--strict-license` 会阻止它们。`--force` 还会接受 SHA-256 未固定的归档。
- 如果安装了 `cryptography` 模块，会验证声明的 Ed25519 签名；否则更新会拒绝继续。发布的来源清单没有声明任何签名：完整性依赖于固定的 SHA-256，而不是来源的真实性。
- `--dry-run` 在临时文件夹中构建和检查，不写入库。
- `--rollback` 恢复最近一次备份。

## 个人脚本

可以用 `phronesis index --personal DIR --output FILE` 为专用的个人文件夹建立索引，然后通过 `phronesis suggest --personal-dir DIR` 使用。有文档且安全的脚本会被自动包含，其他脚本需要显式指定。参见[推荐与模板](suggestions.md)。

## 安全

NSE 脚本是可执行的 Lua 代码。默认候选池只包含无风险的官方脚本，但 `--scripts`、`--allow-risky` 和 `--run` 仍然是显式操作。执行之前，请务必检查命令和范围。
