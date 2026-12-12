# Qdrant for fnOS（原生应用）

飞牛 fnOS **原生应用**形态的 Qdrant 向量数据库安装包（`.fpk`）项目。目标系统：fnOS `1.2.1200`。

## 应用形态

- **服务类原生应用**：Qdrant 进程由 `cmd/main` 直接管理（非 Docker），以专用包用户 `qdrant` 运行（`run-as=package`，不用 root）。
- **端口服务**访问模型：局域网客户端直接访问 HTTP/gRPC 端口（不适合统一网关——网关要求 NAS 登录态且加 `/app/{appname}` 前缀，会破坏数据库客户端访问与 Dashboard 资源路径）。
- **桌面入口**指向 Qdrant 内置 Dashboard（`/dashboard`），仅管理员可见（`allUsers=false` + `control.accessPerm=readonly`）。
- **存储位置说明文件**：每次启动都会在应用数据目录写入 `Qdrant-数据存储位置.txt`，文件管理器中即可直接确认数据实际位置。
- 无运行时依赖：应用不声明 `install_dep_apps`，Qdrant 为静态编译二进制。

## 目录结构

```text
Qdrant/
├── fpk/                     # fnpack 打包目录（应用包根）
│   ├── manifest             # 服务端口=${wizard_http_port},${wizard_grpc_port}
│   ├── ICON.PNG / ICON_256.PNG        # 由根目录 logo_with_text.png 生成（图形在上、文字在下）
│   ├── app/
│   │   ├── bin/qdrant       # ← 放置 Qdrant 二进制（见下文）
│   │   └── ui/config        # Dashboard 桌面入口
│   ├── cmd/                 # 生命周期脚本（main / install / upgrade / uninstall / config）
│   ├── config/privilege     # run-as=package, 用户 qdrant
│   ├── config/resource      # {}（无共享目录、无 Docker 项目）
│   └── wizard/              # install / config / uninstall 向导
├── scripts/
│   ├── download-qdrant.sh   # 下载官方 musl 静态二进制
│   └── gen_icons.py         # 从根目录 logo_with_text.png 生成应用图标
└── .docs-tmp/               # 官方文档全文快照（参考用）
```

## 运行期布局（安装到 fnOS 后）

| 内容 | 路径 |
| --- | --- |
| 二进制 | `${TRIM_APPDEST}/bin/qdrant` |
| Qdrant 配置 | `${TRIM_PKGETC}/config.yaml`（每次 start 由向导变量重新生成，chmod 600） |
| 向量数据 | `${TRIM_PKGVAR}/storage` |
| 快照 | `${TRIM_PKGVAR}/snapshots` |
| 日志 | `${TRIM_PKGVAR}/qdrant.log` |

## 构建步骤

1. **放入二进制**（在 Linux / WSL / fnOS 设备上执行）：

   ```bash
   ./scripts/download-qdrant.sh 1.15.4 x86_64
   ```

   版本号以 [Qdrant Releases](https://github.com/qdrant/qdrant/releases) 实际页面为准。

2. **确认架构**：Qdrant 是架构相关二进制。按官方建议分别打两个包，不用 `platform=all`：
   - x86 包：`manifest` 中 `platform=x86` + `x86_64-unknown-linux-musl` 二进制
   - ARM 包：`manifest` 中 `platform=arm` + `aarch64-unknown-linux-musl` 二进制

3. **打包**（开发机安装 fnpack ≥1.3.4）：

   ```bash
   cd fpk && fnpack build --nosign
   ```

4. **安装测试**：应用中心手动安装，或设备上 `appcenter-cli install-fpk qdrant.fpk`。

## 安装向导

| 字段 | 说明 | 默认 |
| --- | --- | --- |
| `wizard_http_port` | REST API + Dashboard 端口（参与启动前端口检查） | 6333 |
| `wizard_grpc_port` | gRPC 端口（同样参与端口检查） | 6334 |
| `wizard_api_key` | 可选，留空不启用鉴权 | 空 |
| `wizard_bind_host` | 监听范围：`loopback` 仅本机 / `auto` 双栈（IPv6 优先，未启用回退 IPv4）/ `ipv4` 仅 IPv4 | loopback |

数据固定存储在应用数据目录（`TRIM_PKGVAR/storage`），位置跟随安装时选择的存储空间；如需把数据放到其他卷，重装应用时选择目标存储空间即可。

`service_port=${wizard_http_port},${wizard_grpc_port}` 多端口声明需要 `os_min_version=1.2.1200`（已设置，与目标系统一致）。

卸载向导默认**保留数据**；选择"删除全部向量数据"时由 `uninstall_init` 清理 `storage` 与 `snapshots`。

配置变更（应用设置）提交后由 `config_callback` 重启服务生效。

## 验证清单（需在测试机完成）

- [ ] 安装成功，向导端口填写生效（改用非 6333 端口测试）
- [ ] 启动后 `curl http://127.0.0.1:6333/readyz` 返回 200
- [ ] 应用中心可停止/启动，`status` 正确返回
- [ ] 桌面入口打开 Dashboard（`http://NAS:端口/dashboard`），设置 API Key 后 Dashboard 可输入 Key 登录
- [ ] 建集合 → 插入向量 → 重启应用 → 数据仍在（`TRIM_PKGVAR` 持久化）
- [ ] 卸载选择"保留数据"后重装，数据仍在；选择"删除"后 storage 目录被清理
- [ ] 修改配置向导端口后服务重启且监听新端口

## 需确认项（文档未公开/本机无法验证）

1. **Qdrant 二进制**：需自行从官方 Releases 下载并实测在 fnOS 1.2.1200（x86_64 / aarch64）上可执行——musl 静态版本不依赖系统 glibc，理论上兼容，但须实测。
2. **卸载时系统是否自动清理 `@appdata`**（即 `TRIM_PKGVAR`）：文档未说明。当前实现默认保留数据并在向导中让用户选择，需实测确认系统行为。
3. **配置变更后系统是否自动重启应用**：文档未说明。`config_callback` 已显式重启，`cmd/main start` 有幂等保护（运行中不会重复启动），双重启动风险已规避，但需实测。
4. **`/readyz`** 是 Qdrant 自身健康检查接口（非 fnOS 接口），随 Qdrant 版本提供；如替换 Qdrant 版本后行为变化，调整 `cmd/main` 中 `wait_ready`。
5. **图标**：已用根目录 `logo_with_text.png` 自动生成（脚本切分 logo 的图形与文字部分，重排为图形在上、文字在下，铺于白色圆角底板，输出 64/256 两档尺寸）。改动 logo 后重跑 `py scripts/gen_icons.py` 即可重新生成。
6. **入口 `port` 字段引用 `${wizard_http_port}`**：文档确认 `port` 支持向导变量（示例为 `${wizard_port}`），但未明确任意向导字段名是否可用，需实测；如无效，回退方案是入口改用固定默认端口或在 README 指引直接访问。
