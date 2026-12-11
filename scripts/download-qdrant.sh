#!/usr/bin/env bash
# ============================================================================
# 下载 Qdrant 官方静态编译二进制并放入 fpk/app/bin/
#
# 用法: ./scripts/download-qdrant.sh <版本号> <x86_64|aarch64>
# 示例: ./scripts/download-qdrant.sh 1.15.4 x86_64
#
# 说明:
# - 从 https://github.com/qdrant/qdrant/releases 下载 musl 静态编译版本，
#   不依赖目标系统的 glibc 版本
# - 版本号请在 https://github.com/qdrant/qdrant/releases 页面确认
# - 下载后请核对二进制架构: file fpk/app/bin/qdrant
# ============================================================================
set -euo pipefail

readonly USAGE="用法: $0 <版本号> <x86_64|aarch64>"
VERSION="${1:?${USAGE}}"
ARCH="${2:?${USAGE}}"

case "$ARCH" in
    x86_64)
        TARGET="x86_64-unknown-linux-musl"
        PLATFORM="x86"
        ;;
    aarch64)
        TARGET="aarch64-unknown-linux-musl"
        PLATFORM="arm"
        ;;
    *)
        echo "错误: 不支持的架构 '$ARCH'（仅支持 x86_64 / aarch64）" >&2
        exit 2
        ;;
esac

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
readonly BIN_DIR="${SCRIPT_DIR}/../fpk/app/bin"
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

URL="https://github.com/qdrant/qdrant/releases/download/v${VERSION}/qdrant-${TARGET}.tar.gz"
echo "下载 ${URL}"
curl -fL --retry 3 --progress-bar "$URL" -o "${TMP_DIR}/qdrant.tar.gz"

tar -xzf "${TMP_DIR}/qdrant.tar.gz" -C "$TMP_DIR"
QDRANT_BIN="$(find "$TMP_DIR" -type f -name qdrant | head -n 1)"
if [[ -z "$QDRANT_BIN" ]]; then
    echo "错误: 解压后未找到 qdrant 二进制文件" >&2
    exit 1
fi

mkdir -p "$BIN_DIR"
install -m 755 "$QDRANT_BIN" "${BIN_DIR}/qdrant"

# --- Dashboard 前端资源（官方二进制包不含 Web UI，需单独从 qdrant-web-ui 下载）---
readonly UI_URL="https://github.com/qdrant/qdrant-web-ui/releases/latest/download/dist-qdrant.zip"
readonly STATIC_DIR="${SCRIPT_DIR}/../fpk/app/static"
echo "下载 Dashboard 前端资源 ${UI_URL}"
UI_ZIP="$(mktemp -u XXXX.zip)"
trap 'rm -rf "$TMP_DIR" "$UI_ZIP"' EXIT
curl -fL --retry 3 --progress-bar "$UI_URL" -o "$UI_ZIP"

py -I - "$UI_ZIP" "$STATIC_DIR" <<'PYEOF'
import os, shutil, sys, zipfile
zip_path, out_dir = sys.argv[1], sys.argv[2]
shutil.rmtree(out_dir, ignore_errors=True)
os.makedirs(out_dir)
with zipfile.ZipFile(zip_path) as z:
    for info in z.infolist():
        if info.filename.endswith('/'):
            continue
        name = info.filename
        if name.startswith('dist/'):
            name = name[len('dist/'):]
        else:
            continue
        target = os.path.join(out_dir, name)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, 'wb') as f:
            f.write(z.read(info))
print(f'已解压 Dashboard 资源到 {out_dir}')
PYEOF

echo "已放置: ${BIN_DIR}/qdrant ($(du -h "${BIN_DIR}/qdrant" | cut -f1))"
echo "请确认 manifest 中 platform=${PLATFORM} 与当前二进制架构一致。"
