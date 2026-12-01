# 演示

## 离线重放扫描

提供一个已知的 XML，观察给出的推荐。这个演示可以复现，不产生任何网络流量。

```powershell
phronesis --xml examples/quickstart-scan.xml --top 8
```

`examples/quickstart-scan.xml` 文件使用的是保留给文档的地址。

## 测试个人脚本

把一个有文档的 NSE 脚本放进 `NSE_PERSONAL`，然后强制把它作为候选：

```powershell
phronesis --xml scan.xml --scripts mon-script,http-title
```

模型会收到该脚本的描述。检查它是否选中了合适的候选；如果该脚本在当前状态下没有帮助，则应返回 `STOP`。

## 扫描实验室

```powershell
phronesis 192.0.2.10 -p 80,443
```

把地址换成已授权的实验室目标。只有想执行推荐的脚本时才加上 `--run`。

## 请记住

- 模型负责推荐，Nmap 负责执行。
- 推荐可能是错的，或者用处不大。回答 `STOP` 也是正常结果。
- 目标和每个执行的脚本都必须在授权范围内。
- 基准测试在受控实验室中完成，不保证在真实目标上得到相同结果。
