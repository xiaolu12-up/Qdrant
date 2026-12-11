本目录用于放置 Qdrant 二进制文件。

打包前请执行（在 Linux / fnOS 设备 / WSL 上）：

    ./scripts/download-qdrant.sh <版本号> <x86_64|aarch64>

例如：

    ./scripts/download-qdrant.sh 1.15.4 x86_64

脚本会从 Qdrant 官方 GitHub Releases 下载对应架构的静态编译版本
（x86_64-unknown-linux-musl / aarch64-unknown-linux-musl），
并把 qdrant 二进制放到本目录（fpk/app/bin/qdrant）。

注意：不同架构的二进制不能同时放入同一个包，请按 manifest 的
platform 字段分别打 x86 和 arm 两个包。
