# WinCleaner — Windows 垃圾清理工具

一键清理 Windows 系统垃圾，释放磁盘空间，无需安装，双击即用。

## 功能

- **系统清理** — 临时文件、预读缓存、Windows Update 缓存、崩溃转储、回收站、Windows 升级残留（`$WINDOWS.~BT`/`~WS`）、`$WinREAgent`（需管理员）等
- **应用缓存** — Chrome / Edge / Firefox / Discord / Teams / Spotify / VS Code / Steam / npm / pip / 微信 / Claude 等
- **开发构建产物** — Rust `target/` 编译缓存（自动发现含 `Cargo.toml` 的项目）、Cargo 注册表缓存、rustup 临时/下载目录，删后重新构建即恢复
- **大文件扫描** — 按目录扫描大文件，支持按文件类型过滤（视频、镜像/VM、安装包、压缩包、库文件、无后缀），多选后一键删除

## 使用

直接下载 [WinCleaner.exe](https://github.com/ailin546/wincleaner/releases/latest) 运行，无需安装 Python。

或从源码运行：

```bash
python cleaner.py
```

## 要求

- Windows 10 / 11
- 源码运行需要 Python 3.10+
