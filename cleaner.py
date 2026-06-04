"""
Windows 磁盘清理工具 v2
- 系统垃圾清理
- 应用缓存 & 残余清理
- 大文件扫描
"""
import os
import shutil
import threading
import subprocess
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

LAPPDATA = os.environ.get("LOCALAPPDATA", "")
APPDATA   = os.environ.get("APPDATA", "")
TEMP      = os.environ.get("TEMP", "")
HOME      = os.path.expanduser("~")

# ── 系统清理目标 ──────────────────────────────────────────────
SYS_TARGETS = [
    {"key": "temp_user",    "label": "用户临时文件",       "desc": "%TEMP%",                        "paths": [TEMP],                                                          "safe": True},
    {"key": "temp_win",     "label": "Windows 临时文件",   "desc": r"C:\Windows\Temp",              "paths": [r"C:\Windows\Temp"],                                            "safe": True},
    {"key": "prefetch",     "label": "预读取缓存",         "desc": r"C:\Windows\Prefetch",          "paths": [r"C:\Windows\Prefetch"],                                        "safe": True},
    {"key": "thumbnails",   "label": "缩略图缓存",         "desc": "Explorer thumbcache",           "paths": [os.path.join(LAPPDATA, r"Microsoft\Windows\Explorer")],         "pattern": "thumbcache_*.db", "safe": True},
    {"key": "win_update",   "label": "Windows Update 缓存","desc": "SoftwareDistribution",          "paths": [r"C:\Windows\SoftwareDistribution\Download"],                   "safe": True},
    {"key": "delivery_opt", "label": "投递优化缓存",       "desc": "P2P 更新缓存",                  "paths": [r"C:\Windows\SoftwareDistribution\DeliveryOptimization"],          "safe": True},
    {"key": "crash_dumps",  "label": "崩溃转储文件",       "desc": "Minidump / WER",                "paths": [r"C:\Windows\Minidump", r"C:\Windows\MEMORY.DMP",
                                                                                                              os.path.join(LAPPDATA, r"CrashDumps"),
                                                                                                              os.path.join(LAPPDATA, r"Microsoft\Windows\WER\ReportQueue"),
                                                                                                              os.path.join(LAPPDATA, r"Microsoft\Windows\WER\ReportArchive")], "safe": True},
    {"key": "event_logs",   "label": "系统日志",           "desc": r"C:\Windows\Logs",              "paths": [r"C:\Windows\Logs"],                                            "safe": True},
    {"key": "recycle_bin",  "label": "回收站",             "desc": "所有驱动器",                    "paths": [],                    "special": "recycle_bin",                 "safe": True},
    {"key": "windows_old",  "label": "Windows.old",        "desc": "旧系统残留（不可恢复）",        "paths": [r"C:\Windows.old"],                                             "safe": False},
    {"key": "win_upgrade",  "label": "Windows 升级残留",   "desc": r"$WINDOWS.~BT / ~WS",           "paths": [r"C:\$WINDOWS.~BT", r"C:\$Windows.~WS"],                        "safe": False},
    {"key": "winre_agent",  "label": "$WinREAgent（需管理员）", "desc": "更新恢复残留 / 需提权",     "paths": [r"C:\$WinREAgent"],                                             "safe": False},
]

# ── 应用缓存目标 ──────────────────────────────────────────────
APP_TARGETS = [
    {"key": "chrome",    "label": "Chrome 缓存",       "paths": [
        os.path.join(LAPPDATA, r"Google\Chrome\User Data\Default\Cache"),
        os.path.join(LAPPDATA, r"Google\Chrome\User Data\Default\Code Cache"),
        os.path.join(LAPPDATA, r"Google\Chrome\User Data\Default\GPUCache"),
    ], "safe": True},
    {"key": "edge",      "label": "Edge 缓存",         "paths": [
        os.path.join(LAPPDATA, r"Microsoft\Edge\User Data\Default\Cache"),
        os.path.join(LAPPDATA, r"Microsoft\Edge\User Data\Default\Code Cache"),
        os.path.join(LAPPDATA, r"Microsoft\Edge\User Data\Default\GPUCache"),
    ], "safe": True},
    {"key": "firefox",   "label": "Firefox 缓存",      "paths": [os.path.join(APPDATA, r"Mozilla\Firefox\Profiles")], "pattern_dir": "cache2", "safe": True},
    {"key": "discord",   "label": "Discord 缓存",      "paths": [
        os.path.join(APPDATA, r"discord\Cache"),
        os.path.join(APPDATA, r"discord\GPUCache"),
        os.path.join(APPDATA, r"discord\Code Cache"),
    ], "safe": True},
    {"key": "teams",     "label": "Teams 缓存",        "paths": [
        os.path.join(APPDATA, r"Microsoft\Teams\Cache"),
        os.path.join(APPDATA, r"Microsoft\Teams\GPUcache"),
        os.path.join(APPDATA, r"Microsoft\Teams\blob_storage"),
        os.path.join(APPDATA, r"Microsoft\Teams\databases"),
        os.path.join(LAPPDATA, r"Packages\MSTeams_8wekyb3d8bbwe\LocalCache"),
    ], "safe": True},
    {"key": "spotify",   "label": "Spotify 缓存",      "paths": [
        os.path.join(LAPPDATA, r"Spotify\Data"),
        os.path.join(APPDATA,  r"Spotify\Users"),
    ], "safe": True},
    {"key": "vscode",    "label": "VS Code 缓存",      "paths": [
        os.path.join(APPDATA, r"Code\Cache"),
        os.path.join(APPDATA, r"Code\CachedData"),
        os.path.join(APPDATA, r"Code\GPUCache"),
        os.path.join(APPDATA, r"Code\Code Cache"),
    ], "safe": True},
    {"key": "npm",       "label": "npm 缓存",          "paths": [
        os.path.join(LAPPDATA, r"npm-cache"),
        os.path.join(APPDATA,  r"npm-cache"),
    ], "safe": True},
    {"key": "pip",       "label": "pip 缓存",          "paths": [os.path.join(LAPPDATA, r"pip\Cache")], "safe": True},
    {"key": "steam",     "label": "Steam 下载缓存",    "paths": [
        r"C:\Program Files (x86)\Steam\appcache",
        r"C:\Program Files (x86)\Steam\logs",
        r"C:\Program Files\Steam\appcache",
        r"C:\Program Files\Steam\logs",
    ], "safe": True},
    {"key": "zoom",      "label": "Zoom 缓存",         "paths": [os.path.join(APPDATA, r"Zoom\data")], "safe": True},
    {"key": "wechat",    "label": "微信缓存",          "paths": [
        os.path.join(APPDATA, r"Tencent\WeChat\XInfo"),
    ], "safe": True},
    {"key": "claude_cache", "label": "Claude 缓存",      "paths": [
        os.path.join(APPDATA, r"Claude\Cache"),
        os.path.join(APPDATA, r"Claude\Code Cache"),
        os.path.join(APPDATA, r"Claude\GPUCache"),
        os.path.join(APPDATA, r"Claude\DawnGraphiteCache"),
        os.path.join(APPDATA, r"Claude\DawnWebGPUCache"),
        os.path.join(APPDATA, r"Claude\logs"),
        os.path.join(APPDATA, r"Claude\Crashpad"),
        os.path.join(LAPPDATA, r"Claude\Logs"),
        os.path.join(LAPPDATA, r"claude-cli-nodejs\Cache"),
    ], "safe": True},
    {"key": "claude_vm",   "label": "Claude VM 镜像（可重新下载）", "paths": [
        os.path.join(APPDATA, r"Claude\vm_bundles"),
        os.path.join(APPDATA, r"Claude\claude-code-vm"),
        os.path.join(APPDATA, r"Claude\claude-code-sessions"),
        os.path.join(APPDATA, r"Claude\local-agent-mode-sessions"),
    ], "safe": False},
    {"key": "rust_target", "label": "Rust 编译产物 target/", "paths": [], "special": "rust_target", "safe": True},
    {"key": "cargo_registry", "label": "Cargo 注册表缓存", "paths": [
        os.path.join(HOME, r".cargo\registry\cache"),
        os.path.join(HOME, r".cargo\registry\src"),
    ], "safe": True},
    {"key": "rustup_tmp",  "label": "rustup 临时/下载",  "paths": [
        os.path.join(HOME, r".rustup\tmp"),
        os.path.join(HOME, r".rustup\downloads"),
    ], "safe": True},
    {"key": "residual",  "label": "软件残余目录",       "paths": [], "special": "residual", "safe": False},
]

# 常见已卸载软件残余目录
RESIDUAL_DIRS = [
    os.path.join(APPDATA,  d) for d in [
        "Adobe", "Macromedia", "Skype", "Slack", "Zoom",
    ]
] + [
    os.path.join(LAPPDATA, d) for d in [
        "Adobe", "Temp", "Downloaded Installations",
    ]
] + [
    os.path.join(r"C:\Program Files", d) for d in [
        "Common Files\\Adobe", "Common Files\\microsoft shared",
    ]
]


# ── 开发构建产物 ──────────────────────────────────────────────
# Rust 的 target/ 目录（与 Cargo.toml 同级，纯编译缓存，删除后 cargo build 重建）。
# 项目可能散落在各处，因此用有界遍历从常见开发根目录里发现它们。
DEV_SCAN_ROOTS = [HOME] + [f"{d}:\\" for d in "DEFG" if os.path.exists(f"{d}:\\")]

# 遍历时跳过的目录（小写匹配）：系统目录、缓存巨坑、以及 target 自身。
_DEV_SKIP = {
    "appdata", "windows", "windows.old", "$recycle.bin",
    "system volume information", "$winreagent", "$windows.~bt",
    "$windows.~ws", "recovery", "msocache", "programdata",
    "program files", "program files (x86)", "node_modules",
    ".git", ".rustup", ".cargo",
}


def find_rust_targets(roots=None, max_depth=6) -> list:
    """发现所有 Rust target/ 目录（其父目录含 Cargo.toml）。

    有界遍历：限制深度 + 跳过系统/缓存巨坑，避免全盘扫描卡死。
    """
    roots = roots or DEV_SCAN_ROOTS
    found, seen = [], set()
    for root in roots:
        if not root or not os.path.isdir(root):
            continue
        base_depth = root.rstrip("\\").count("\\")
        for dirpath, dirs, files in os.walk(root):
            depth = dirpath.rstrip("\\").count("\\") - base_depth
            if depth >= max_depth:
                dirs[:] = []
                continue
            dirs[:] = [d for d in dirs if d.lower() not in _DEV_SKIP]
            if "Cargo.toml" in files and "target" in dirs:
                tgt = os.path.join(dirpath, "target")
                if tgt not in seen:
                    seen.add(tgt)
                    found.append(tgt)
                dirs.remove("target")  # 不再深入 target 自身
    return found


# ── 工具函数 ──────────────────────────────────────────────────
def get_dir_size(path: str) -> int:
    total = 0
    try:
        p = Path(path)
        if p.is_file():
            return p.stat().st_size
        for f in p.rglob("*"):
            try:
                if f.is_file():
                    total += f.stat().st_size
            except Exception:
                pass
    except Exception:
        pass
    return total


def fmt_size(n: float) -> str:
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024:
            return f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} PB"


def scan_target(t: dict) -> int:
    if t.get("special") == "recycle_bin":
        total = 0
        for drive in "CDEFGH":
            rb = Path(f"{drive}:\\$Recycle.Bin")
            if rb.exists():
                total += get_dir_size(str(rb))
        return total

    if t.get("special") == "residual":
        total = 0
        for d in RESIDUAL_DIRS:
            if Path(d).exists():
                total += get_dir_size(d)
        return total

    if t.get("special") == "rust_target":
        targets = find_rust_targets()
        t["_found"] = targets  # 缓存给清理阶段复用，避免二次遍历
        return sum(get_dir_size(p) for p in targets)

    pattern_dir = t.get("pattern_dir")
    pattern     = t.get("pattern")
    total = 0
    for path in t["paths"]:
        if not path or not Path(path).exists():
            continue
        if pattern_dir:
            # Firefox: scan cache2 subdirs inside profiles
            for child in Path(path).iterdir():
                cache = child / pattern_dir
                if cache.exists():
                    total += get_dir_size(str(cache))
        elif pattern:
            for f in Path(path).glob(pattern):
                try:
                    total += f.stat().st_size
                except Exception:
                    pass
        else:
            total += get_dir_size(path)
    return total


def delete_contents(path: str, log_fn=None) -> int:
    p = Path(path)
    if not p.exists():
        return 0
    freed = 0
    if p.is_file():
        try:
            freed = p.stat().st_size
            p.unlink()
        except Exception as e:
            if log_fn:
                log_fn(f"  跳过: {e}")
        return freed
    for item in list(p.iterdir()):
        try:
            size = get_dir_size(str(item)) if item.is_dir() else item.stat().st_size
            if item.is_dir():
                shutil.rmtree(item, ignore_errors=True)
            else:
                item.unlink()
            freed += size
        except Exception as e:
            if log_fn:
                log_fn(f"  跳过 {item.name}: {e}")
    return freed


def clean_target(t: dict, log_fn=None) -> int:
    if t.get("special") == "recycle_bin":
        try:
            subprocess.run(["powershell", "-Command",
                "Clear-RecycleBin -Force -ErrorAction SilentlyContinue"],
                capture_output=True, timeout=30)
            if log_fn:
                log_fn("  回收站已清空")
        except Exception as e:
            if log_fn:
                log_fn(f"  失败: {e}")
        return 0

    if t.get("special") == "residual":
        freed = 0
        for d in RESIDUAL_DIRS:
            if Path(d).exists():
                if log_fn:
                    log_fn(f"  清理: {d}")
                freed += delete_contents(d, log_fn)
        return freed

    if t.get("special") == "rust_target":
        freed = 0
        targets = t.get("_found") or find_rust_targets()
        for p in targets:
            if Path(p).exists():
                if log_fn:
                    log_fn(f"  清理: {p}")
                freed += delete_contents(p, log_fn)
        return freed

    pattern_dir = t.get("pattern_dir")
    pattern     = t.get("pattern")
    freed = 0
    for path in t["paths"]:
        if not path or not Path(path).exists():
            continue
        if log_fn:
            log_fn(f"  清理: {path}")
        if pattern_dir:
            for child in Path(path).iterdir():
                cache = child / pattern_dir
                if cache.exists():
                    freed += delete_contents(str(cache), log_fn)
        elif pattern:
            for f in Path(path).glob(pattern):
                try:
                    size = f.stat().st_size
                    f.unlink()
                    freed += size
                except Exception:
                    pass
        else:
            freed += delete_contents(path, log_fn)
    return freed


# ── 大文件扫描 ──────────────────────────────────────────────
def scan_large_files(root: str, min_mb: int, callback, stop_event) -> list:
    results = []
    min_bytes = min_mb * 1024 * 1024
    try:
        for dirpath, dirs, files in os.walk(root):
            if stop_event.is_set():
                break
            # 跳过系统目录
            dirs[:] = [d for d in dirs if d not in {
                "$Recycle.Bin", "System Volume Information",
                "Windows", "AppData"
            } or root == "C:\\"]
            for fname in files:
                if stop_event.is_set():
                    break
                fpath = os.path.join(dirpath, fname)
                try:
                    size = os.path.getsize(fpath)
                    if size >= min_bytes:
                        results.append((size, fpath))
                        callback(len(results), fpath)
                except Exception:
                    pass
    except Exception:
        pass
    results.sort(reverse=True)
    return results


# ── 通用列表组件 ──────────────────────────────────────────────
BG     = "#1e1e2e"
BG2    = "#181825"
BG3    = "#313244"
FG     = "#cdd6f4"
FG2    = "#6c7086"
GREEN  = "#a6e3a1"
RED    = "#f38ba8"
BLUE   = "#89b4fa"
YELLOW = "#f9e2af"


def make_checklist(parent, targets, vars_dict, size_labels_dict):
    canvas = tk.Canvas(parent, bg=BG2, highlightthickness=0)
    sb = tk.Scrollbar(parent, orient="vertical", command=canvas.yview)
    inner = tk.Frame(canvas, bg=BG2)
    inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.create_window((0, 0), window=inner, anchor="nw")
    canvas.configure(yscrollcommand=sb.set)
    canvas.pack(side="left", fill="both", expand=True)
    sb.pack(side="right", fill="y")

    # 鼠标滚轮
    def _scroll(event):
        canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
    canvas.bind_all("<MouseWheel>", _scroll)

    for i, t in enumerate(targets):
        bg = BG if i % 2 == 0 else BG2
        row = tk.Frame(inner, bg=bg)
        row.pack(fill="x")

        var = tk.BooleanVar(value=t.get("safe", True))
        vars_dict[t["key"]] = var

        tk.Checkbutton(row, variable=var, bg=bg, activebackground=bg,
                       selectcolor=BG3, fg=FG).pack(side="left", padx=(8, 0))

        color = FG if t.get("safe", True) else RED
        tk.Label(row, text=t["label"], font=("Segoe UI", 9), bg=bg,
                 fg=color, anchor="w", width=20).pack(side="left")

        lbl = tk.Label(row, text="待扫描", font=("Segoe UI", 9),
                       bg=bg, fg=FG2, anchor="e", width=12)
        lbl.pack(side="right", padx=8)
        size_labels_dict[t["key"]] = lbl

    return canvas


# ── 主应用 ──────────────────────────────────────────────────
class CleanerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Windows 磁盘清理 v2")
        self.geometry("720x680")
        self.minsize(640, 560)
        self.configure(bg=BG)

        self.sys_vars:  dict[str, tk.BooleanVar] = {}
        self.app_vars:  dict[str, tk.BooleanVar] = {}
        self.sys_sizes: dict[str, int] = {}
        self.app_sizes: dict[str, int] = {}
        self.sys_labels: dict[str, tk.Label] = {}
        self.app_labels: dict[str, tk.Label] = {}

        self.large_files: list = []
        self.large_stop  = threading.Event()
        self.large_vars: dict[str, tk.BooleanVar] = {}

        self._build_ui()
        self.after(300, self._scan_all)

    # ── UI ──────────────────────────────────────────────────
    def _build_ui(self):
        self.rowconfigure(1, weight=1)
        self.columnconfigure(0, weight=1)

        tk.Label(self, text="Windows 磁盘清理", font=("Segoe UI", 15, "bold"),
                 bg=BG, fg=FG).grid(row=0, column=0, pady=(12, 0))

        nb = ttk.Notebook(self)
        nb.grid(row=1, column=0, sticky="nsew", padx=12, pady=8)
        style = ttk.Style()
        style.theme_use("default")
        style.configure("TNotebook",       background=BG, borderwidth=0)
        style.configure("TNotebook.Tab",   background=BG3, foreground=FG,
                        padding=[12, 4], font=("Segoe UI", 9))
        style.map("TNotebook.Tab",         background=[("selected", BLUE)],
                  foreground=[("selected", BG)])
        style.configure("TProgressbar",    troughcolor=BG3, background=BLUE)

        self.tab_sys   = tk.Frame(nb, bg=BG)
        self.tab_app   = tk.Frame(nb, bg=BG)
        self.tab_large = tk.Frame(nb, bg=BG)
        nb.add(self.tab_sys,   text="  系统清理  ")
        nb.add(self.tab_app,   text="  应用缓存  ")
        nb.add(self.tab_large, text="  大文件扫描  ")

        self._build_clean_tab(self.tab_sys,  SYS_TARGETS, self.sys_vars,
                              self.sys_labels, self._start_sys_clean)
        self._build_clean_tab(self.tab_app,  APP_TARGETS, self.app_vars,
                              self.app_labels, self._start_app_clean)
        self._build_large_tab()

    def _build_clean_tab(self, parent, targets, vars_dict, size_labels_dict, clean_cmd):
        parent.rowconfigure(0, weight=1)
        parent.columnconfigure(0, weight=1)

        # 表头
        header = tk.Frame(parent, bg=BG3)
        header.grid(row=0, column=0, sticky="ew", padx=0, pady=0)
        tk.Label(header, text="  ✓", width=4, font=("Segoe UI", 9, "bold"),
                 bg=BG3, fg=FG).pack(side="left")
        tk.Label(header, text="项目", width=20, font=("Segoe UI", 9, "bold"),
                 bg=BG3, fg=FG, anchor="w").pack(side="left")
        tk.Label(header, text="大小", width=12, font=("Segoe UI", 9, "bold"),
                 bg=BG3, fg=FG, anchor="e").pack(side="right", padx=8)

        # 列表
        list_frame = tk.Frame(parent, bg=BG2)
        list_frame.grid(row=1, column=0, sticky="nsew", padx=0)
        parent.rowconfigure(1, weight=1)
        make_checklist(list_frame, targets, vars_dict, size_labels_dict)

        # 底部
        bottom = tk.Frame(parent, bg=BG)
        bottom.grid(row=2, column=0, sticky="ew", padx=10, pady=(4, 6))

        btn_row = tk.Frame(bottom, bg=BG)
        btn_row.pack(fill="x")
        tk.Button(btn_row, text="全选", command=lambda: self._toggle_all(vars_dict, True),
                  bg=BG3, fg=FG, relief="flat", padx=10,
                  font=("Segoe UI", 9), cursor="hand2").pack(side="left", padx=(0, 4))
        tk.Button(btn_row, text="取消全选", command=lambda: self._toggle_all(vars_dict, False),
                  bg=BG3, fg=FG, relief="flat", padx=10,
                  font=("Segoe UI", 9), cursor="hand2").pack(side="left")

        # 合计 & 进度
        info_row = tk.Frame(bottom, bg=BG)
        info_row.pack(fill="x", pady=(6, 0))
        tk.Label(info_row, text="可释放：", font=("Segoe UI", 9),
                 bg=BG, fg=FG2).pack(side="left")
        total_lbl = tk.Label(info_row, text="扫描中…", font=("Segoe UI", 10, "bold"),
                              bg=BG, fg=GREEN)
        total_lbl.pack(side="left")

        progress = ttk.Progressbar(bottom, mode="indeterminate")
        progress.pack(fill="x", pady=(4, 0))
        progress.start(10)

        log = tk.Text(bottom, height=3, bg=BG2, fg=FG2,
                      font=("Consolas", 8), relief="flat",
                      state="disabled", wrap="word")
        log.pack(fill="x", pady=(4, 0))

        btn = tk.Button(bottom, text="开始清理", command=clean_cmd,
                        bg=BLUE, fg=BG, font=("Segoe UI", 10, "bold"),
                        relief="flat", padx=24, pady=6,
                        cursor="hand2", state="disabled")
        btn.pack(pady=(6, 0))

        # 存引用
        if targets is SYS_TARGETS:
            self.sys_total_lbl = total_lbl
            self.sys_progress  = progress
            self.sys_log       = log
            self.sys_btn       = btn
        else:
            self.app_total_lbl = total_lbl
            self.app_progress  = progress
            self.app_log       = log
            self.app_btn       = btn

    def _build_large_tab(self):
        parent = self.tab_large
        parent.rowconfigure(3, weight=1)
        parent.columnconfigure(0, weight=1)

        # 扫描控制行
        ctrl = tk.Frame(parent, bg=BG)
        ctrl.grid(row=0, column=0, sticky="ew", padx=10, pady=(8, 2))

        tk.Label(ctrl, text="目录：", bg=BG, fg=FG,
                 font=("Segoe UI", 9)).pack(side="left")
        self.large_path_var = tk.StringVar(value="C:\\Users\\" + os.environ.get("USERNAME", ""))
        tk.Entry(ctrl, textvariable=self.large_path_var,
                 bg=BG3, fg=FG, insertbackground=FG,
                 relief="flat", font=("Segoe UI", 9), width=26).pack(side="left", padx=(4, 4))
        tk.Button(ctrl, text="浏览", command=self._browse_large,
                  bg=BG3, fg=FG, relief="flat", padx=6,
                  font=("Segoe UI", 9), cursor="hand2").pack(side="left")
        tk.Label(ctrl, text="  ≥", bg=BG, fg=FG,
                 font=("Segoe UI", 9)).pack(side="left")
        self.large_min_var = tk.StringVar(value="50")
        tk.Entry(ctrl, textvariable=self.large_min_var, bg=BG3, fg=FG,
                 insertbackground=FG, relief="flat",
                 font=("Segoe UI", 9), width=5).pack(side="left", padx=(2, 2))
        tk.Label(ctrl, text="MB", bg=BG, fg=FG2,
                 font=("Segoe UI", 9)).pack(side="left")
        self.large_scan_btn = tk.Button(ctrl, text="开始扫描",
                  command=self._start_large_scan,
                  bg=BLUE, fg=BG, relief="flat", padx=10,
                  font=("Segoe UI", 9, "bold"), cursor="hand2")
        self.large_scan_btn.pack(side="left", padx=(8, 0))

        # 扩展名过滤行
        filter_frame = tk.Frame(parent, bg=BG)
        filter_frame.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 2))
        tk.Label(filter_frame, text="显示类型：", bg=BG, fg=FG2,
                 font=("Segoe UI", 8)).pack(side="left")

        # 文件类型定义：(标签, 扩展名列表, 颜色)
        self.FILE_TYPES = [
            ("全部",    [],                                            FG),
            ("视频",    [".mp4",".mkv",".avi",".mov",".wmv",".flv",
                         ".m4v",".ts",".rmvb",".webm"],               "#cba6f7"),
            ("镜像/VM", [".vhdx",".vhd",".vmdk",".iso",".img",
                         ".ova",".qcow2"],                             YELLOW),
            ("安装包",  [".exe",".msi",".msix",".appx",".pkg"],       "#fab387"),
            ("压缩包",  [".zip",".rar",".7z",".tar",".gz",".bz2"],    "#94e2d5"),
            ("库文件",  [".dll",".lib",".pdb"],                        RED),
            ("无后缀",  [""],                                           FG2),
        ]
        self.filter_var = tk.StringVar(value="全部")
        for label, _, color in self.FILE_TYPES:
            rb = tk.Radiobutton(filter_frame, text=label, variable=self.filter_var,
                                value=label, command=self._apply_filter,
                                bg=BG, fg=color, activebackground=BG,
                                selectcolor=BG3, font=("Segoe UI", 8),
                                cursor="hand2")
            rb.pack(side="left", padx=(0, 6))

        # 状态行
        self.large_status = tk.Label(parent, text="设置目录后点击「开始扫描」",
                                     bg=BG, fg=FG2, font=("Segoe UI", 8))
        self.large_status.grid(row=2, column=0, sticky="w", padx=12)

        # 结果表格
        tbl_frame = tk.Frame(parent, bg=BG2)
        tbl_frame.grid(row=3, column=0, sticky="nsew", padx=10, pady=(2, 0))
        tbl_frame.rowconfigure(0, weight=1)
        tbl_frame.columnconfigure(0, weight=1)

        cols = ("size", "ext", "path")
        self.large_tree = ttk.Treeview(tbl_frame, columns=cols,
                                        show="headings", selectmode="extended")
        style = ttk.Style()
        style.configure("Treeview", background=BG2, foreground=FG,
                         fieldbackground=BG2, font=("Segoe UI", 9), rowheight=22)
        style.configure("Treeview.Heading", background=BG3,
                         foreground=FG, font=("Segoe UI", 9, "bold"))
        style.map("Treeview", background=[("selected", BG3)])

        self.large_tree.heading("size", text="大小",   anchor="e")
        self.large_tree.heading("ext",  text="类型",   anchor="center")
        self.large_tree.heading("path", text="文件路径", anchor="w")
        self.large_tree.column("size", width=80,  anchor="e",      stretch=False)
        self.large_tree.column("ext",  width=60,  anchor="center", stretch=False)
        self.large_tree.column("path", width=520, anchor="w")

        # 颜色 tag
        for label, _, color in self.FILE_TYPES[1:]:
            self.large_tree.tag_configure(label, foreground=color)
        self.large_tree.tag_configure("nodll", foreground=FG)

        vsb = ttk.Scrollbar(tbl_frame, orient="vertical",
                             command=self.large_tree.yview)
        self.large_tree.configure(yscrollcommand=vsb.set)
        self.large_tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")

        # 底部
        large_bottom = tk.Frame(parent, bg=BG)
        large_bottom.grid(row=4, column=0, sticky="ew", padx=10, pady=(4, 6))

        tk.Button(large_bottom, text="全选可见", command=self._large_select_all,
                  bg=BG3, fg=FG, relief="flat", padx=10,
                  font=("Segoe UI", 9), cursor="hand2").pack(side="left", padx=(0, 4))
        tk.Button(large_bottom, text="取消选择", command=self._large_deselect_all,
                  bg=BG3, fg=FG, relief="flat", padx=10,
                  font=("Segoe UI", 9), cursor="hand2").pack(side="left")

        self.large_sel_lbl = tk.Label(large_bottom, text="",
                                      bg=BG, fg=YELLOW, font=("Segoe UI", 9))
        self.large_sel_lbl.pack(side="left", padx=12)

        self.large_del_btn = tk.Button(
            large_bottom, text="删除所选文件", command=self._delete_large,
            bg=RED, fg=BG, font=("Segoe UI", 10, "bold"),
            relief="flat", padx=16, pady=4,
            cursor="hand2", state="disabled")
        self.large_del_btn.pack(side="right")

        self.large_tree.bind("<<TreeviewSelect>>", self._on_large_select)

    # ── 扫描 ────────────────────────────────────────────────
    def _scan_all(self):
        threading.Thread(target=self._scan_worker,
                         args=(SYS_TARGETS, self.sys_sizes, self.sys_labels,
                               self.sys_total_lbl, self.sys_progress,
                               self.sys_log, self.sys_btn),
                         daemon=True).start()
        threading.Thread(target=self._scan_worker,
                         args=(APP_TARGETS, self.app_sizes, self.app_labels,
                               self.app_total_lbl, self.app_progress,
                               self.app_log, self.app_btn),
                         daemon=True).start()

    def _scan_worker(self, targets, sizes, labels, total_lbl, progress, log, btn):
        self._tlog(log, "扫描中…")
        for t in targets:
            size = scan_target(t)
            sizes[t["key"]] = size
            lbl = labels[t["key"]]
            color = RED if size > 100 * 1024 * 1024 else GREEN
            self.after(0, lambda l=lbl, s=size, c=color: l.config(
                text=fmt_size(s), fg=c))

        def _done():
            progress.stop()
            progress.config(mode="determinate", value=0)
            total = sum(sizes.get(k, 0) for k, v in
                        (self.sys_vars if targets is SYS_TARGETS
                         else self.app_vars).items() if v.get())
            total_lbl.config(text=fmt_size(total))
            btn.config(state="normal")
            self._tlog(log, "扫描完成。")
        self.after(0, _done)

    # ── 清理 ────────────────────────────────────────────────
    def _start_sys_clean(self):
        self._start_clean(SYS_TARGETS, self.sys_vars,
                          self.sys_log, self.sys_btn,
                          self.sys_progress, self.sys_total_lbl)

    def _start_app_clean(self):
        self._start_clean(APP_TARGETS, self.app_vars,
                          self.app_log, self.app_btn,
                          self.app_progress, self.app_total_lbl)

    def _start_clean(self, targets, vars_dict, log, btn, progress, total_lbl):
        selected = [t for t in targets if vars_dict[t["key"]].get()]
        if not selected:
            messagebox.showwarning("提示", "请至少选择一项")
            return
        unsafe = [t["label"] for t in selected if not t.get("safe", True)]
        if unsafe and not messagebox.askyesno("警告",
                f"以下项目清理后无法恢复：\n{'、'.join(unsafe)}\n\n确定继续？"):
            return
        btn.config(state="disabled", text="清理中…")
        progress.config(mode="determinate", maximum=len(selected), value=0)
        threading.Thread(target=self._clean_worker,
                         args=(selected, log, btn, progress, total_lbl),
                         daemon=True).start()

    def _clean_worker(self, targets, log, btn, progress, total_lbl):
        total_freed = 0
        for i, t in enumerate(targets):
            self._tlog(log, f"▶ {t['label']}")
            freed = clean_target(t, lambda m: self._tlog(log, m))
            total_freed += freed
            self._tlog(log, f"  释放: {fmt_size(freed)}")
            self.after(0, lambda v=i+1: progress.config(value=v))

        def _done():
            btn.config(state="normal", text="再次清理")
            total_lbl.config(text=f"已释放 {fmt_size(total_freed)}", fg=GREEN)
            self._tlog(log, f"✅ 完成！共释放 {fmt_size(total_freed)}")
            messagebox.showinfo("完成", f"清理完成！共释放 {fmt_size(total_freed)}")
            self._scan_all()
        self.after(0, _done)

    # ── 大文件 ──────────────────────────────────────────────
    def _browse_large(self):
        d = filedialog.askdirectory()
        if d:
            self.large_path_var.set(d)

    def _start_large_scan(self):
        root = self.large_path_var.get().strip()
        if not Path(root).exists():
            messagebox.showerror("错误", f"目录不存在：{root}")
            return
        try:
            min_mb = int(self.large_min_var.get())
        except ValueError:
            min_mb = 100

        # 清空列表
        for item in self.large_tree.get_children():
            self.large_tree.delete(item)
        self.large_files.clear()
        self.large_stop.clear()
        self.large_del_btn.config(state="disabled")
        self.large_scan_btn.config(state="disabled", text="扫描中…")
        self.large_status.config(text="正在扫描…")

        def _cb(count, fpath):
            self.after(0, lambda: self.large_status.config(
                text=f"已找到 {count} 个文件 — {fpath[:60]}"))

        def _worker():
            results = scan_large_files(root, min_mb, _cb, self.large_stop)
            self.large_files = results
            self.after(0, self._populate_large_tree)

        threading.Thread(target=_worker, daemon=True).start()

    def _get_file_tag(self, fpath: str) -> tuple[str, str]:
        """返回 (tag名, 扩展名显示文字)"""
        ext = Path(fpath).suffix.lower()
        for label, exts, _ in self.FILE_TYPES[1:]:
            if ext in exts:
                return label, (ext[1:].upper() if ext else "无后缀")
        return "nodll", (ext[1:].upper() if ext else "无后缀")

    def _populate_large_tree(self):
        for item in self.large_tree.get_children():
            self.large_tree.delete(item)
        filter_label = self.filter_var.get()
        filter_exts  = next((e for l, e, _ in self.FILE_TYPES if l == filter_label), [])
        shown = 0
        for size, fpath in self.large_files:
            ext = Path(fpath).suffix.lower()
            if filter_label != "全部":
                if filter_label == "无后缀":
                    if ext:
                        continue
                elif ext not in filter_exts:
                    continue
            tag, ext_label = self._get_file_tag(fpath)
            self.large_tree.insert("", "end", iid=fpath,
                                   values=(fmt_size(size), ext_label, fpath),
                                   tags=(tag,))
            shown += 1
        self.large_status.config(
            text=f"共 {len(self.large_files)} 个，显示 {shown} 个 — 多选后点击「删除所选文件」")
        self.large_scan_btn.config(state="normal", text="重新扫描")

    def _apply_filter(self):
        if self.large_files:
            self._populate_large_tree()

    def _on_large_select(self, _=None):
        sel = self.large_tree.selection()
        if sel:
            total = sum(s for s, p in self.large_files if p in sel)
            self.large_sel_lbl.config(
                text=f"已选 {len(sel)} 个，共 {fmt_size(total)}")
            self.large_del_btn.config(state="normal")
        else:
            self.large_sel_lbl.config(text="")
            self.large_del_btn.config(state="disabled")

    def _large_select_all(self):
        self.large_tree.selection_set(self.large_tree.get_children())
        self._on_large_select()

    def _large_deselect_all(self):
        self.large_tree.selection_remove(self.large_tree.get_children())
        self._on_large_select()

    def _delete_large(self):
        sel = self.large_tree.selection()
        if not sel:
            return
        total = sum(s for s, p in self.large_files if p in sel)
        if not messagebox.askyesno("确认删除",
                f"将永久删除 {len(sel)} 个文件（{fmt_size(total)}）\n\n确定？"):
            return
        failed = []
        freed  = 0
        for fpath in sel:
            try:
                size = os.path.getsize(fpath)
                os.unlink(fpath)
                freed += size
                self.large_tree.delete(fpath)
            except Exception as e:
                failed.append(f"{Path(fpath).name}: {e}")
        self.large_files = [(s, p) for s, p in self.large_files if p not in sel]
        msg = f"已删除，释放 {fmt_size(freed)}"
        if failed:
            msg += f"\n\n失败 {len(failed)} 个：\n" + "\n".join(failed[:5])
        messagebox.showinfo("完成", msg)
        self._on_large_select()

    # ── 工具 ────────────────────────────────────────────────
    def _tlog(self, widget: tk.Text, msg: str):
        def _do():
            widget.configure(state="normal")
            widget.insert("end", msg + "\n")
            widget.see("end")
            widget.configure(state="disabled")
        self.after(0, _do)

    def _toggle_all(self, vars_dict, val: bool):
        for v in vars_dict.values():
            v.set(val)


if __name__ == "__main__":
    app = CleanerApp()
    app.mainloop()
