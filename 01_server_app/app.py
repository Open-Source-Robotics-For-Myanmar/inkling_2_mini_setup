#!/usr/bin/env python3
from __future__ import annotations

import argparse
from dataclasses import dataclass
import os
from pathlib import Path
import queue
import re
import shlex
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import webbrowser


def _isolate_venv_paths() -> None:
    """Keep .venv site-packages clean from global ROS2 PYTHONPATH entries."""
    if sys.prefix != sys.base_prefix:
        py_ver = f"python{sys.version_info.major}.{sys.version_info.minor}"
        venv_site = Path(sys.prefix) / "lib" / py_ver / "site-packages"
        sys.path[:] = [
            p for p in sys.path
            if not p.startswith("/opt/ros/") and "/ros2_ws/install/" not in p
        ]
        if venv_site.is_dir():
            venv_str = str(venv_site)
            if venv_str in sys.path:
                sys.path.remove(venv_str)
            sys.path.insert(1, venv_str)


_isolate_venv_paths()

import psutil  # noqa: E402
import requests  # noqa: E402

# ---------------------------------------------------------------------------
# Constants & Soothing Palette (Calm Dark Sage)
# ---------------------------------------------------------------------------
HOME = Path.home()
DEFAULT_WORK_DIR = HOME / "tools" / "inkling-llama"
DEFAULT_SLOT_SAVE_PATH = DEFAULT_WORK_DIR / "slots"
DEFAULT_CUDA_LIB_DIR = DEFAULT_WORK_DIR / "cuda13-libs" / "nvidia" / "cu13" / "lib"
DEFAULT_SERVER_BIN = "./llama.cpp/llama-server"
DEFAULT_MODELS_ROOT = HOME / "models"
DEFAULT_MODEL_PATH = DEFAULT_MODELS_ROOT / "Inkling-2-Mini-GGUF" / "Inkling-2-Mini-UD-Q4_K_XL.gguf"

DEFAULT_CTX_SIZE = 262144
DEFAULT_KV_TYPE = "q8_0"
DEFAULT_MAX_PREDICT = -1
DEFAULT_THINKING_ENABLED = False
DEFAULT_REASONING_EFFORT_ON = "low"
DEFAULT_REASONING_EFFORT_OFF = "none"
QWEN35_9B_MODEL_NAME = "qwen3.5-9b"
QWEN35_9B_NATIVE_CTX_SIZE = 262144
QWEN35_9B_DEFAULT_CTX_SIZE = 262144
QWEN35_9B_DEFAULT_KV_TYPE = "q8_0"
QWEN35_9B_MAX_PREDICT = -1

QWEN3_CODER_MODEL_NAME = "qwen3-coder-30b-a3b"
QWEN3_CODER_MARKER = "qwen3-coder"
QWEN3_CODER_NATIVE_CTX_SIZE = 262144
QWEN3_CODER_DEFAULT_CTX_SIZE = 262144
QWEN3_CODER_DEFAULT_KV_TYPE = "q4_0"
QWEN3_CODER_MAX_PREDICT = -1

QWEN36_MODEL_NAME = "qwen3.6-35b-a3b"
QWEN36_MODEL_MARKER = "qwen3.6"
QWEN36_NATIVE_CTX_SIZE = 262144
QWEN36_DEFAULT_CTX_SIZE = 262144
QWEN36_DEFAULT_KV_TYPE = "q8_0"
QWEN36_MAX_PREDICT = -1

CTX_PRESETS: tuple[tuple[int, str], ...] = (
    (2048, "2K (2048)"),
    (32768, "32K (32768)"),
    (65536, "64K (65536)"),
    (131072, "128K (131072)"),
    (262144, "256K (262144) — Default"),
    (294912, "288K (294912)"),
    (368640, "360K (368640)"),
    (409600, "400K (409600)"),
    (524288, "512K (524288)"),
    (1048576, "1M (1048576)"),
)

KV_OPTIONS: tuple[str, ...] = ("q8_0", "q4_0", "f16")
HOST_OPTIONS: tuple[str, ...] = ("0.0.0.0", "127.0.0.1")
PARALLEL_OPTIONS: tuple[str, ...] = ("1", "2", "3", "4")

PALETTE = {
    "bg_main": "#1D2625",
    "bg_card": "#253130",
    "bg_input": "#182120",
    "bg_console": "#151D1C",
    "border": "#364846",
    "fg_primary": "#DCE7E3",
    "fg_muted": "#95ABA6",
    "sage": "#569482",
    "sage_hover": "#67A895",
    "teal": "#4D7E93",
    "teal_hover": "#5E92A8",
    "rose": "#BA6B6B",
    "rose_hover": "#CA7B7B",
    "btn_fg": "#F4FAF8",
    "ok": "#72B896",
    "warn": "#D2B473",
    "err": "#E09292",
    "select_bg": "#3A6358",
}


# ---------------------------------------------------------------------------
# Helpers: Context Formatting, Model Discovery & Command Builder
# ---------------------------------------------------------------------------
def format_tokens_short(tokens: int) -> str:
    if tokens <= 0:
        return ""
    if tokens % 1048576 == 0:
        return f"{tokens // 1048576}M"
    if tokens % 1024 == 0:
        return f"{tokens // 1024}K"
    return f"{tokens:,}"


def format_ctx_option(ctx_size: int) -> str:
    for value, label in CTX_PRESETS:
        if value == ctx_size:
            return label
    return f"{format_tokens_short(ctx_size)} ({ctx_size})"


def parse_ctx_size(raw: str | int) -> int:
    if isinstance(raw, int):
        value = raw
    else:
        text = str(raw).strip()
        paren = re.search(r"\((\d+)\)", text)
        if paren:
            value = int(paren.group(1))
        else:
            km = re.match(r"^(\d+(?:\.\d+)?)\s*([kKmM])$", text)
            if km:
                num = float(km.group(1))
                unit = km.group(2).lower()
                value = int(round(num * (1048576 if unit == "m" else 1024)))
            else:
                digits = re.match(r"^(\d+)", text)
                if not digits:
                    raise ValueError(f"Invalid ctx-size: {raw!r} (e.g. 288K, 1M, or 294912)")
                value = int(digits.group(1))

    if not (512 <= value <= 1048576):
        raise ValueError("ctx-size must be between 512 and 1048576 (1M).")
    return value


def discover_gguf_models(models_root: Path = DEFAULT_MODELS_ROOT) -> list[Path]:
    found: list[Path] = []
    if models_root.is_dir():
        for path in sorted(models_root.rglob("*.gguf")):
            if path.is_file() and not path.name.lower().startswith("mmproj"):
                found.append(path.resolve())
    if DEFAULT_MODEL_PATH.is_file():
        resolved_default = DEFAULT_MODEL_PATH.resolve()
        found = [resolved_default] + [p for p in found if p != resolved_default]
    return found


def find_companion_mmproj(model_path: Path) -> Path | None:
    folder = model_path.parent
    if not folder.is_dir():
        return None
    candidates = sorted(folder.glob("mmproj*.gguf"))
    return candidates[0].resolve() if candidates else None


def is_qwen36_model(model_path: Path) -> bool:
    return QWEN36_MODEL_MARKER in str(model_path).lower()


def is_qwen3_coder_model(model_path: Path) -> bool:
    return QWEN3_CODER_MARKER in model_path.name.lower()


def infer_alias(model_path: Path) -> str:
    lower_full = str(model_path).lower()
    if "inkling-2-mini" in lower_full:
        return "inkling-2-mini"
    if QWEN35_9B_MODEL_NAME in lower_full:
        return QWEN35_9B_MODEL_NAME
    if is_qwen3_coder_model(model_path):
        return QWEN3_CODER_MODEL_NAME
    if is_qwen36_model(model_path):
        return QWEN36_MODEL_NAME
    stem = re.sub(r"[-_](ud[-_])?q\d.*$", "", model_path.stem, flags=re.IGNORECASE)
    return stem.lower() or model_path.stem.lower()


def default_context_size(model_path: Path) -> int:
    if QWEN35_9B_MODEL_NAME in model_path.name.lower():
        return QWEN35_9B_DEFAULT_CTX_SIZE
    if is_qwen3_coder_model(model_path):
        return QWEN3_CODER_DEFAULT_CTX_SIZE
    if is_qwen36_model(model_path):
        return QWEN36_DEFAULT_CTX_SIZE
    return DEFAULT_CTX_SIZE


def default_kv_type(model_path: Path) -> str:
    if QWEN35_9B_MODEL_NAME in model_path.name.lower():
        return QWEN35_9B_DEFAULT_KV_TYPE
    if is_qwen3_coder_model(model_path):
        return QWEN3_CODER_DEFAULT_KV_TYPE
    if is_qwen36_model(model_path):
        return QWEN36_DEFAULT_KV_TYPE
    return DEFAULT_KV_TYPE


def supports_thinking_toggle(model_path: Path) -> bool:
    name_lower = model_path.name.lower()
    full_lower = str(model_path).lower()
    if is_qwen3_coder_model(model_path):
        # Qwen3-Coder-Instruct is non-thinking only; no toggle for it.
        return False
    return "inkling-2-mini" in full_lower or QWEN35_9B_MODEL_NAME in name_lower or is_qwen36_model(model_path)


def format_model_label(path: Path) -> str:
    if path.is_file():
        gib = path.stat().st_size / (1024**3)
        return f"{path.name}  ({gib:.1f} GiB)"
    return str(path)


@dataclass
class ServerConfig:
    model_path: Path = DEFAULT_MODEL_PATH
    use_vision: bool = True
    enable_thinking: bool = DEFAULT_THINKING_ENABLED
    ctx_size: int = DEFAULT_CTX_SIZE
    kv_type: str = DEFAULT_KV_TYPE
    max_predict: int | None = None
    host: str = "0.0.0.0"
    port: int = 8081
    parallel: int = 1
    alias: str = ""
    work_dir: Path = DEFAULT_WORK_DIR
    slot_save_path: Path = DEFAULT_SLOT_SAVE_PATH
    cuda_lib_dir: Path = DEFAULT_CUDA_LIB_DIR
    server_bin: str = DEFAULT_SERVER_BIN

    def mmproj_path(self) -> Path | None:
        if not self.use_vision:
            return None
        return find_companion_mmproj(self.model_path)

    def resolved_server_bin(self) -> Path:
        p = Path(self.server_bin)
        return p if p.is_absolute() else (self.work_dir / p).resolve()

    def base_url(self) -> str:
        client_host = "127.0.0.1" if self.host in ("", "0.0.0.0", "::") else self.host
        return f"http://{client_host}:{self.port}"


def build_server_command(cfg: ServerConfig) -> list[str]:
    cmd = [
        cfg.server_bin,
        "--model",
        str(cfg.model_path),
    ]
    is_inkling_model = "inkling-2-mini" in str(cfg.model_path).lower()
    is_qwen35_9b_model = QWEN35_9B_MODEL_NAME in cfg.model_path.name.lower()
    is_qwen3_coder = is_qwen3_coder_model(cfg.model_path)
    is_qwen36 = is_qwen36_model(cfg.model_path)
    max_predict = cfg.max_predict
    if max_predict is None:
        if is_qwen35_9b_model:
            max_predict = QWEN35_9B_MAX_PREDICT
        elif is_qwen3_coder:
            max_predict = QWEN3_CODER_MAX_PREDICT
        else:
            max_predict = DEFAULT_MAX_PREDICT
    mmproj = cfg.mmproj_path()
    if mmproj is not None:
        cmd.extend(["--mmproj", str(mmproj)])

    ubatch_size = "256" if is_inkling_model else "512"
    cmd.extend(["--ctx-size", str(cfg.ctx_size), "--ubatch-size", ubatch_size, "-ctk", cfg.kv_type, "-ctv", cfg.kv_type])
    if is_inkling_model:
        reasoning_effort = DEFAULT_REASONING_EFFORT_ON if cfg.enable_thinking else DEFAULT_REASONING_EFFORT_OFF
        cmd.extend(
            [
                "--reasoning-effort",
                reasoning_effort,
                "--temp",
                "1.0",
                "--top-p",
                "1.0",
                "--top-k",
                "0",
                "--min-p",
                "0.0",
                "--presence-penalty",
                "0.5",
                "--repeat-penalty",
                "1.0",
                "--jinja",
                "-ngl",
                "99",
                "-cmoe",
                "--moe-cache-mib",
                "auto",
                "--no-mmproj-offload",
                "-fa",
                "on",
            ]
        )
    elif is_qwen35_9b_model:
        thinking_kwargs = '{"enable_thinking": true}' if cfg.enable_thinking else '{"enable_thinking": false}'
        qwen_temp = "0.6" if cfg.enable_thinking else "0.7"
        qwen_top_p = "0.95" if cfg.enable_thinking else "0.8"
        cmd.extend(
            [
                "--chat-template-kwargs",
                thinking_kwargs,
                "--temp",
                qwen_temp,
                "--top-p",
                qwen_top_p,
                "--top-k",
                "20",
                "--min-p",
                "0.0",
                "--presence-penalty",
                "1.5",
                "--repeat-penalty",
                "1.0",
                "--jinja",
                "-ngl",
                "99",
                "--no-mmproj-offload",
                "-fa",
                "on",
            ]
        )
    elif is_qwen3_coder:
        # Qwen3-Coder-30B-A3B MoE: 3.3B active + `-cmoe` RAM expert cache so 12 GB VRAM fits.
        cmd.extend(
            [
                "--temp",
                "0.7",
                "--top-p",
                "0.8",
                "--top-k",
                "20",
                "--min-p",
                "0.0",
                "--repeat-penalty",
                "1.05",
                "--jinja",
                "-ngl",
                "99",
                "-cmoe",
                "--moe-cache-mib",
                "auto",
                "--no-mmproj-offload",
                "-fa",
                "on",
            ]
        )
        if cfg.ctx_size > QWEN3_CODER_NATIVE_CTX_SIZE:
            rope_scale = cfg.ctx_size / QWEN3_CODER_NATIVE_CTX_SIZE
            cmd.extend(
                [
                    "--rope-scaling",
                    "yarn",
                    "--rope-scale",
                    f"{rope_scale:g}",
                    "--yarn-orig-ctx",
                    str(QWEN3_CODER_NATIVE_CTX_SIZE),
                ]
            )
    elif is_qwen36:
        # Qwen3.6-35B-A3B MoE: ~3B active + `-cmoe` RAM expert cache so 12 GB VRAM fits.
        thinking_kwargs = '{"enable_thinking": true}' if cfg.enable_thinking else '{"enable_thinking": false}'
        if cfg.enable_thinking:
            qwen36_temp, qwen36_top_p, qwen36_presence = "1.0", "0.95", "1.5"
        else:
            qwen36_temp, qwen36_top_p, qwen36_presence = "0.7", "0.8", "1.5"
        cmd.extend(
            [
                "--chat-template-kwargs",
                thinking_kwargs,
                "--temp",
                qwen36_temp,
                "--top-p",
                qwen36_top_p,
                "--top-k",
                "20",
                "--min-p",
                "0.0",
                "--presence-penalty",
                qwen36_presence,
                "--repeat-penalty",
                "1.0",
                "--jinja",
                "-ngl",
                "99",
                "-cmoe",
                "--moe-cache-mib",
                "auto",
                "--no-mmproj-offload",
                "-fa",
                "on",
            ]
        )
        if cfg.ctx_size > QWEN36_NATIVE_CTX_SIZE:
            rope_scale = cfg.ctx_size / QWEN36_NATIVE_CTX_SIZE
            cmd.extend(
                [
                    "--rope-scaling",
                    "yarn",
                    "--rope-scale",
                    f"{rope_scale:g}",
                    "--yarn-orig-ctx",
                    str(QWEN36_NATIVE_CTX_SIZE),
                ]
            )
    if is_qwen35_9b_model and cfg.ctx_size > QWEN35_9B_NATIVE_CTX_SIZE:
        rope_scale = cfg.ctx_size / QWEN35_9B_NATIVE_CTX_SIZE
        cmd.extend(
            [
                "--rope-scaling",
                "yarn",
                "--rope-scale",
                f"{rope_scale:g}",
                "--yarn-orig-ctx",
                str(QWEN35_9B_NATIVE_CTX_SIZE),
            ]
        )
    cmd.extend(["--parallel", str(cfg.parallel), "--n-predict", str(max_predict)])
    if (
        cfg.ctx_size >= 1048576
        and mmproj is not None
        and not is_inkling_model
        and not is_qwen35_9b_model
        and not is_qwen3_coder
        and not is_qwen36
    ):
        cmd.append("--no-mmproj-offload")

    alias = cfg.alias.strip() or infer_alias(cfg.model_path)
    if alias:
        cmd.extend(["--alias", alias])

    cmd.extend(["--host", cfg.host, "--port", str(cfg.port)])
    cmd.extend(["--slot-save-path", str(cfg.slot_save_path)])
    return cmd


def build_process_env(cfg: ServerConfig, base_env: dict[str, str] | None = None) -> dict[str, str]:
    env = dict(os.environ if base_env is None else base_env)
    cuda_str = str(cfg.cuda_lib_dir)
    existing = env.get("LD_LIBRARY_PATH", "").strip()
    parts = [p for p in existing.split(":") if p and p != cuda_str]
    env["LD_LIBRARY_PATH"] = ":".join([cuda_str, *parts]) if parts else cuda_str
    return env


def build_shell_preview(cfg: ServerConfig) -> str:
    cmd = build_server_command(cfg)
    lines = [
        f"cd {shlex.quote(str(cfg.work_dir))}",
        f"export LD_LIBRARY_PATH={shlex.quote(str(cfg.cuda_lib_dir))}",
        "",
        f"{shlex.quote(cmd[0])} \\",
    ]
    grouped: list[str] = []
    i = 1
    while i < len(cmd):
        if cmd[i] == "-ctk" and i + 3 < len(cmd) and cmd[i + 2] == "-ctv":
            grouped.append(f"  -ctk {shlex.quote(cmd[i + 1])} -ctv {shlex.quote(cmd[i + 3])}")
            i += 4
        elif cmd[i].startswith("-") and i + 1 < len(cmd) and not cmd[i + 1].startswith("-"):
            grouped.append(f"  {cmd[i]} {shlex.quote(cmd[i + 1])}")
            i += 2
        else:
            grouped.append(f"  {shlex.quote(cmd[i])}")
            i += 1
    for idx, row in enumerate(grouped):
        suffix = " \\" if idx < len(grouped) - 1 else ""
        lines.append(f"{row}{suffix}")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Process & System Helpers
# ---------------------------------------------------------------------------
def find_pid_on_port(port: int, exclude_pid: int | None = None) -> int | None:
    port_s = str(port)
    for proc in psutil.process_iter(["pid", "name", "cmdline"]):
        try:
            pid = proc.info["pid"]
            if exclude_pid is not None and pid == exclude_pid:
                continue
            try:
                process = psutil.Process(pid)
                connections = getattr(process, "net_connections", process.connections)
                for conn in connections(kind="inet"):
                    if conn.status == psutil.CONN_LISTEN and conn.laddr and conn.laddr.port == port:
                        return pid
            except (psutil.AccessDenied, psutil.NoSuchProcess):
                pass
            cmdline = proc.info.get("cmdline") or []
            if "llama-server" in " ".join(cmdline):
                for idx, arg in enumerate(cmdline):
                    if arg in ("--port", "-p") and idx + 1 < len(cmdline) and cmdline[idx + 1] == port_s:
                        return pid
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue
    return None


def stop_process_tree(pid: int, timeout: float = 6.0) -> bool:
    try:
        parent = psutil.Process(pid)
    except psutil.NoSuchProcess:
        return True
    procs = [parent]
    try:
        procs.extend(parent.children(recursive=True))
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        pass
    for p in reversed(procs):
        try:
            p.terminate()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    _, alive = psutil.wait_procs(procs, timeout=timeout)
    for p in alive:
        try:
            p.kill()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    _, remaining = psutil.wait_procs(alive, timeout=2.0)
    return len(remaining) == 0


def read_hw_summary() -> str:
    vm = psutil.virtual_memory()
    ram_used = (vm.total - vm.available) / (1024**3)
    ram_total = vm.total / (1024**3)
    gpu_txt = "GPU: n/a"
    try:
        res = subprocess.run(
            [
                "nvidia-smi",
                "--query-gpu=name,memory.used,memory.total",
                "--format=csv,noheader,nounits",
            ],
            capture_output=True,
            text=True,
            timeout=1.2,
            check=False,
        )
        if res.returncode == 0 and res.stdout.strip():
            name, used, total = [x.strip() for x in res.stdout.splitlines()[0].split(",")[:3]]
            short_name = name.replace("NVIDIA GeForce ", "")
            gpu_txt = f"{short_name}: {int(float(used)):,} / {int(float(total)):,} MiB VRAM"
    except Exception:
        pass
    return f"{gpu_txt}   ·   RAM: {ram_used:.1f} / {ram_total:.1f} GiB"


@dataclass
class ProbeStatus:
    healthy: bool = False
    label: str = "Stopped"
    active_ctx: int = 0
    pid: int | None = None
    is_managed: bool = False


class ServerRunner:
    def __init__(self) -> None:
        self._proc: subprocess.Popen[str] | None = None
        self._lock = threading.Lock()
        self.logs: queue.Queue[tuple[str, str]] = queue.Queue()

    def managed_pid(self) -> int | None:
        with self._lock:
            if self._proc is not None and self._proc.poll() is None:
                return self._proc.pid
            return None

    def log(self, message: str, tag: str = "info") -> None:
        ts = time.strftime("%H:%M:%S")
        for line in message.rstrip("\n").splitlines():
            line_tag = tag
            low = line.lower()
            if line_tag == "info":
                if "error" in low or "out of memory" in low or "failed" in low:
                    line_tag = "err"
                elif "listening" in low or "model loaded" in low or "all slots are idle" in low:
                    line_tag = "ready"
                elif "warn" in low:
                    line_tag = "warn"
            self.logs.put((f"[{ts}] {line}\n", line_tag))

    def start(self, cfg: ServerConfig) -> int:
        with self._lock:
            if self._proc is not None and self._proc.poll() is None:
                raise RuntimeError(f"Server is already running (PID {self._proc.pid}).")
            server_bin = cfg.resolved_server_bin()
            if not server_bin.is_file():
                raise FileNotFoundError(f"llama-server not found: {server_bin}")
            if not cfg.model_path.is_file():
                raise FileNotFoundError(f"Model file not found: {cfg.model_path}")

            cfg.slot_save_path.mkdir(parents=True, exist_ok=True)
            cmd = build_server_command(cfg)
            cmd[0] = str(server_bin)
            env = build_process_env(cfg)

            self.log(
                f"Starting {cfg.model_path.name} | ctx={format_tokens_short(cfg.ctx_size)} ({cfg.ctx_size}) | port={cfg.port}",
                "ready",
            )
            proc = subprocess.Popen(
                cmd,
                cwd=str(cfg.work_dir),
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                errors="replace",
                start_new_session=True,
            )
            self._proc = proc

        threading.Thread(target=self._read_stdout, args=(proc,), daemon=True).start()
        return proc.pid

    def _read_stdout(self, proc: subprocess.Popen[str]) -> None:
        assert proc.stdout is not None
        try:
            for line in proc.stdout:
                self.log(line, "info")
        finally:
            rc = proc.wait()
            self.log(f"Server exited (PID {proc.pid}, code {rc}).", "info" if rc in (0, -2, -15) else "err")

    def stop(self) -> bool:
        with self._lock:
            proc = self._proc
            self._proc = None
        if proc is None or proc.poll() is not None:
            return True
        self.log(f"Stopping server (PID {proc.pid})...", "warn")
        return stop_process_tree(proc.pid)

    def probe(self, cfg: ServerConfig) -> ProbeStatus:
        mpid = self.managed_pid()
        epid = find_pid_on_port(cfg.port, exclude_pid=mpid)
        pid = mpid or epid
        is_managed = mpid is not None
        base = cfg.base_url()

        try:
            r = requests.get(f"{base}/health", timeout=1.0)
            if r.status_code == 200 and (r.json() if r.content else {}).get("status") == "ok":
                active_ctx = 0
                try:
                    mr = requests.get(f"{base}/v1/models", timeout=1.0)
                    if mr.status_code == 200:
                        items = mr.json().get("data") or []
                        if items:
                            active_ctx = int((items[0].get("meta") or {}).get("n_ctx") or 0)
                except Exception:
                    pass
                return ProbeStatus(
                    healthy=True,
                    label="Ready",
                    active_ctx=active_ctx,
                    pid=pid,
                    is_managed=is_managed,
                )
            if r.status_code == 503:
                return ProbeStatus(healthy=False, label="Loading Model...", pid=pid, is_managed=is_managed)
            return ProbeStatus(healthy=False, label=f"HTTP {r.status_code}", pid=pid, is_managed=is_managed)
        except requests.RequestException:
            if pid is not None:
                return ProbeStatus(healthy=False, label="Starting...", pid=pid, is_managed=is_managed)
            return ProbeStatus(healthy=False, label="Stopped")


# ---------------------------------------------------------------------------
# Simple, Clean Eye-Soothing Tkinter GUI
# ---------------------------------------------------------------------------
class SimpleInklingServerApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.runner = ServerRunner()
        self._closing = False
        self._busy = False
        self._last_probe = ProbeStatus()
        self._status_queue: queue.Queue[tuple[ProbeStatus, str]] = queue.Queue(maxsize=2)

        self.title("Local GGUF Model Server")
        self.geometry("860x580")
        self.minsize(740, 480)
        self.configure(bg=PALETTE["bg_main"])

        # Model registry: label -> Path
        self.model_map: dict[str, Path] = {}
        self._refresh_models_list()

        default_model = next(iter(self.model_map.values()), DEFAULT_MODEL_PATH)
        default_label = next(iter(self.model_map.keys()), str(DEFAULT_MODEL_PATH))

        self.model_var = tk.StringVar(value=default_label)
        self.ctx_var = tk.StringVar(value=format_ctx_option(default_context_size(default_model)))
        self.kv_var = tk.StringVar(value=default_kv_type(default_model))
        self.host_var = tk.StringVar(value="0.0.0.0")
        self.port_var = tk.StringVar(value="8081")
        self.parallel_var = tk.StringVar(value="1")
        self.alias_var = tk.StringVar(value=infer_alias(default_model))
        self.vision_var = tk.BooleanVar(value=find_companion_mmproj(default_model) is not None)
        self.thinking_var = tk.BooleanVar(value=DEFAULT_THINKING_ENABLED)

        self.hw_var = tk.StringVar(value="Checking GPU / RAM...")
        self.cmd_line_var = tk.StringVar(value="")

        self._setup_styles()
        self._build_ui()
        self._sync_vision_checkbox()
        self._sync_thinking_checkbox()
        self._update_cmd_summary()

        # Print initial command preview into console
        cfg = self._read_config(strict=False)
        if cfg:
            self._append_console(
                "# Ready to run:\n" + build_shell_preview(cfg) + "\n\n",
                "info",
            )

        self.protocol("WM_DELETE_WINDOW", self._on_close)
        threading.Thread(target=self._monitor_loop, daemon=True).start()
        self.after(200, self._drain_queues)

    def _refresh_models_list(self) -> None:
        self.model_map.clear()
        for path in discover_gguf_models():
            self.model_map[format_model_label(path)] = path
        if not self.model_map:
            self.model_map[format_model_label(DEFAULT_MODEL_PATH)] = DEFAULT_MODEL_PATH

    def _setup_styles(self) -> None:
        self.option_add("*TCombobox*Listbox.background", PALETTE["bg_input"])
        self.option_add("*TCombobox*Listbox.foreground", PALETTE["fg_primary"])
        self.option_add("*TCombobox*Listbox.selectBackground", PALETTE["select_bg"])
        self.option_add("*TCombobox*Listbox.selectForeground", PALETTE["btn_fg"])
        self.option_add("*TCombobox*Listbox.font", ("DejaVu Sans", 10))

        style = ttk.Style(self)
        if "clam" in style.theme_names():
            style.theme_use("clam")

        style.configure(".", background=PALETTE["bg_main"], foreground=PALETTE["fg_primary"], font=("DejaVu Sans", 10))
        style.configure("Main.TFrame", background=PALETTE["bg_main"])
        style.configure(
            "Card.TFrame",
            background=PALETTE["bg_card"],
            bordercolor=PALETTE["border"],
            lightcolor=PALETTE["border"],
            darkcolor=PALETTE["border"],
            relief="solid",
            borderwidth=1,
        )
        style.configure("Row.TFrame", background=PALETTE["bg_card"])

        style.configure("Title.TLabel", background=PALETTE["bg_main"], foreground=PALETTE["fg_primary"], font=("DejaVu Sans", 13, "bold"))
        style.configure("Sub.TLabel", background=PALETTE["bg_main"], foreground=PALETTE["fg_muted"], font=("DejaVu Sans", 9))
        style.configure("Field.TLabel", background=PALETTE["bg_card"], foreground=PALETTE["fg_primary"], font=("DejaVu Sans", 10))
        style.configure("Cmd.TLabel", background=PALETTE["bg_card"], foreground=PALETTE["fg_muted"], font=("DejaVu Sans Mono", 8))

        for w in ("TEntry", "TCombobox"):
            style.configure(
                w,
                fieldbackground=PALETTE["bg_input"],
                background=PALETTE["bg_card"],
                foreground=PALETTE["fg_primary"],
                insertcolor=PALETTE["fg_primary"],
                bordercolor=PALETTE["border"],
                lightcolor=PALETTE["border"],
                darkcolor=PALETTE["border"],
                arrowcolor=PALETTE["fg_primary"],
                padding=5,
            )
        style.map(
            "TCombobox",
            fieldbackground=[("readonly", PALETTE["bg_input"]), ("!disabled", PALETTE["bg_input"])],
            foreground=[("readonly", PALETTE["fg_primary"]), ("!disabled", PALETTE["fg_primary"])],
            selectbackground=[("readonly", PALETTE["bg_input"])],
            selectforeground=[("readonly", PALETTE["fg_primary"])],
        )

        style.configure(
            "Vision.TCheckbutton",
            background=PALETTE["bg_card"],
            foreground=PALETTE["fg_primary"],
            indicatorbackground=PALETTE["bg_input"],
            indicatorforeground=PALETTE["btn_fg"],
        )
        style.map(
            "Vision.TCheckbutton",
            background=[("active", PALETTE["bg_card"])],
            foreground=[("disabled", PALETTE["fg_muted"])],
            indicatorbackground=[("selected", PALETTE["sage"]), ("!selected", PALETTE["bg_input"])],
        )

        style.configure("Start.TButton", background=PALETTE["sage"], foreground=PALETTE["btn_fg"], bordercolor=PALETTE["sage"], font=("DejaVu Sans", 10, "bold"), padding=(14, 7))
        style.map("Start.TButton", background=[("active", PALETTE["sage_hover"])])

        style.configure("Stop.TButton", background=PALETTE["rose"], foreground=PALETTE["btn_fg"], bordercolor=PALETTE["rose"], font=("DejaVu Sans", 10, "bold"), padding=(14, 7))
        style.map("Stop.TButton", background=[("active", PALETTE["rose_hover"])])

        style.configure("Restart.TButton", background=PALETTE["teal"], foreground=PALETTE["btn_fg"], bordercolor=PALETTE["teal"], font=("DejaVu Sans", 10), padding=(12, 7))
        style.map("Restart.TButton", background=[("active", PALETTE["teal_hover"])])

        style.configure("Soft.TButton", background=PALETTE["bg_input"], foreground=PALETTE["fg_primary"], bordercolor=PALETTE["border"], font=("DejaVu Sans", 9), padding=(10, 6))
        style.map("Soft.TButton", background=[("active", PALETTE["border"])])

    def _build_ui(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(3, weight=1)

        # 1. Header
        header = ttk.Frame(self, style="Main.TFrame", padding=(16, 12, 16, 8))
        header.grid(row=0, column=0, sticky="ew")
        header.columnconfigure(0, weight=1)

        left_h = ttk.Frame(header, style="Main.TFrame")
        left_h.grid(row=0, column=0, sticky="w")
        ttk.Label(left_h, text="Local GGUF Model Server", style="Title.TLabel").pack(anchor="w")
        ttk.Label(left_h, textvariable=self.hw_var, style="Sub.TLabel").pack(anchor="w", pady=(2, 0))

        self.status_badge = tk.Label(
            header,
            text="○ Stopped",
            bg=PALETTE["bg_input"],
            fg=PALETTE["fg_muted"],
             font=("DejaVu Sans", 10, "bold"),
            padx=12,
            pady=6,
        )
        self.status_badge.grid(row=0, column=1, sticky="e")

        # 2. Essential Settings Card
        card = ttk.Frame(self, style="Card.TFrame", padding=(14, 12))
        card.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 10))
        card.columnconfigure(1, weight=1)

        # Row 0: Model selector + Browse
        ttk.Label(card, text="Model (.gguf):", style="Field.TLabel").grid(row=0, column=0, sticky="w", padx=(0, 10), pady=4)
        model_row = ttk.Frame(card, style="Row.TFrame")
        model_row.grid(row=0, column=1, sticky="ew", pady=4)
        model_row.columnconfigure(0, weight=1)

        self.model_combo = ttk.Combobox(
            model_row,
            textvariable=self.model_var,
            values=list(self.model_map.keys()),
        )
        self.model_combo.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.model_combo.bind("<<ComboboxSelected>>", self._on_model_changed)
        ttk.Button(model_row, text="Browse…", style="Soft.TButton", command=self._browse_model).grid(row=0, column=1)

        # Row 1: Context Size (K / M dropdown) + KV Cache
        ttk.Label(card, text="Context Size:", style="Field.TLabel").grid(row=1, column=0, sticky="w", padx=(0, 10), pady=4)
        ctx_row = ttk.Frame(card, style="Row.TFrame")
        ctx_row.grid(row=1, column=1, sticky="ew", pady=4)
        ctx_row.columnconfigure(0, weight=1)

        self.ctx_combo = ttk.Combobox(
            ctx_row,
            textvariable=self.ctx_var,
            values=[label for _, label in CTX_PRESETS],
        )
        self.ctx_combo.grid(row=0, column=0, sticky="ew", padx=(0, 14))
        self.ctx_combo.bind("<<ComboboxSelected>>", self._on_ctx_selected)

        ttk.Label(ctx_row, text="KV Cache:", style="Field.TLabel").grid(row=0, column=1, padx=(0, 6))
        self.kv_combo = ttk.Combobox(ctx_row, textvariable=self.kv_var, values=KV_OPTIONS, state="readonly", width=7)
        self.kv_combo.grid(row=0, column=2, padx=(0, 12))

        self.thinking_chk = ttk.Checkbutton(
            ctx_row,
            text="Thinking",
            variable=self.thinking_var,
            style="Vision.TCheckbutton",
        )
        self.thinking_chk.grid(row=0, column=3)

        ttk.Label(ctx_row, text="Parallel:", style="Field.TLabel").grid(row=0, column=4, padx=(14, 6))
        self.parallel_combo = ttk.Combobox(
            ctx_row,
            textvariable=self.parallel_var,
            values=PARALLEL_OPTIONS,
            state="readonly",
            width=3,
        )
        self.parallel_combo.grid(row=0, column=5)

        # Row 2: Host, Port, Alias, Vision toggle
        ttk.Label(card, text="Network:", style="Field.TLabel").grid(row=2, column=0, sticky="w", padx=(0, 10), pady=4)
        net_row = ttk.Frame(card, style="Row.TFrame")
        net_row.grid(row=2, column=1, sticky="ew", pady=4)

        self.host_combo = ttk.Combobox(net_row, textvariable=self.host_var, values=HOST_OPTIONS, width=10)
        self.host_combo.pack(side="left", padx=(0, 10))

        ttk.Label(net_row, text="Port:", style="Field.TLabel").pack(side="left", padx=(0, 4))
        ttk.Entry(net_row, textvariable=self.port_var, width=7).pack(side="left", padx=(0, 12))

        ttk.Label(net_row, text="Alias:", style="Field.TLabel").pack(side="left", padx=(0, 4))
        ttk.Entry(net_row, textvariable=self.alias_var, width=16).pack(side="left", padx=(0, 14))

        self.vision_chk = ttk.Checkbutton(
            net_row,
            text="Vision (mmproj)",
            variable=self.vision_var,
            style="Vision.TCheckbutton",
        )
        self.vision_chk.pack(side="left")

        # Row 3: Compact 1-line command summary
        ttk.Label(card, textvariable=self.cmd_line_var, style="Cmd.TLabel").grid(
            row=3, column=0, columnspan=2, sticky="w", pady=(6, 0)
        )

        for v in (
            self.model_var,
            self.ctx_var,
            self.kv_var,
            self.host_var,
            self.port_var,
            self.parallel_var,
            self.alias_var,
            self.vision_var,
            self.thinking_var,
        ):
            v.trace_add("write", lambda *_: self._update_cmd_summary())

        # 3. Action Buttons Bar
        actions = ttk.Frame(self, style="Main.TFrame", padding=(16, 0, 16, 8))
        actions.grid(row=2, column=0, sticky="ew")

        ttk.Button(actions, text="▶ Start", style="Start.TButton", command=self._on_start).pack(side="left", padx=(0, 8))
        ttk.Button(actions, text="■ Stop", style="Stop.TButton", command=self._on_stop).pack(side="left", padx=(0, 8))
        ttk.Button(actions, text="↻ Restart", style="Restart.TButton", command=self._on_restart).pack(side="left", padx=(0, 14))

        ttk.Button(actions, text="Open Browser", style="Soft.TButton", command=self._open_browser).pack(side="left", padx=(0, 6))
        ttk.Button(actions, text="Copy Command", style="Soft.TButton", command=self._copy_command).pack(side="left", padx=(0, 6))
        ttk.Button(actions, text="Clear Log", style="Soft.TButton", command=self._clear_console).pack(side="right")

        # 4. Log Console
        console_wrap = ttk.Frame(self, style="Card.TFrame", padding=2)
        console_wrap.grid(row=3, column=0, sticky="nsew", padx=16, pady=(0, 14))
        console_wrap.columnconfigure(0, weight=1)
        console_wrap.rowconfigure(0, weight=1)

        self.console = tk.Text(
            console_wrap,
            bg=PALETTE["bg_console"],
            fg=PALETTE["fg_primary"],
            insertbackground=PALETTE["fg_primary"],
            selectbackground=PALETTE["select_bg"],
            selectforeground=PALETTE["btn_fg"],
            font=("DejaVu Sans Mono", 9),
            wrap="word",
            bd=0,
            padx=10,
            pady=8,
            state="disabled",
        )
        self.console.grid(row=0, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(console_wrap, orient="vertical", command=self.console.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        self.console.configure(yscrollcommand=scroll.set)

        self.console.tag_configure("info", foreground=PALETTE["fg_primary"])
        self.console.tag_configure("ready", foreground=PALETTE["ok"])
        self.console.tag_configure("warn", foreground=PALETTE["warn"])
        self.console.tag_configure("err", foreground=PALETTE["err"])

    # ------------------------------------------------------------------
    # UI Interactions
    # ------------------------------------------------------------------
    def _resolve_selected_model(self) -> Path:
        raw = self.model_var.get().strip()
        if raw in self.model_map:
            return self.model_map[raw]
        return Path(os.path.expandvars(os.path.expanduser(raw))).resolve()

    def _on_model_changed(self, _event: object = None) -> None:
        model_path = self._resolve_selected_model()
        self.alias_var.set(infer_alias(model_path))
        self.ctx_var.set(format_ctx_option(default_context_size(model_path)))
        self.kv_var.set(default_kv_type(model_path))
        self._sync_vision_checkbox()
        self._sync_thinking_checkbox()

    def _sync_vision_checkbox(self) -> None:
        mmproj = find_companion_mmproj(self._resolve_selected_model())
        if mmproj is not None:
            self.vision_chk.configure(text=f"Vision ({mmproj.name})", state="normal")
            self.vision_var.set(True)
        else:
            self.vision_chk.configure(text="Vision (no mmproj)", state="disabled")
            self.vision_var.set(False)

    def _sync_thinking_checkbox(self) -> None:
        if supports_thinking_toggle(self._resolve_selected_model()):
            self.thinking_chk.configure(state="normal")
        else:
            self.thinking_chk.configure(state="disabled")
            self.thinking_var.set(False)

    def _browse_model(self) -> None:
        start_dir = DEFAULT_MODELS_ROOT if DEFAULT_MODELS_ROOT.is_dir() else HOME
        chosen = filedialog.askopenfilename(
            parent=self,
            title="Select GGUF Model",
            initialdir=str(start_dir),
            filetypes=[("GGUF Model", "*.gguf"), ("All files", "*.*")],
        )
        if not chosen:
            return
        path = Path(chosen).resolve()
        label = format_model_label(path)
        self.model_map[label] = path
        self.model_combo.configure(values=list(self.model_map.keys()))
        self.model_var.set(label)
        self._on_model_changed()

    def _on_ctx_selected(self, _event: object = None) -> None:
        try:
            ctx = parse_ctx_size(self.ctx_var.get())
        except ValueError:
            return
        # Helpful automatic KV adjustment for 512K / 1M on 12 GB VRAM.
        # Qwen3-Coder keeps its q4_0 default (its 48 layers are all full attention).
        is_qwen3_coder = is_qwen3_coder_model(self._resolve_selected_model())
        if ctx >= 524288 and self.kv_var.get() == "q8_0":
            self.kv_var.set("q4_0")
        elif ctx < 524288 and self.kv_var.get() == "q4_0" and not is_qwen3_coder:
            self.kv_var.set("q8_0")

    def _read_config(self, strict: bool = True) -> ServerConfig | None:
        try:
            ctx_size = parse_ctx_size(self.ctx_var.get())
            port = int(self.port_var.get().strip())
            parallel = int(self.parallel_var.get().strip())
            if not (1 <= port <= 65535):
                raise ValueError("Port must be between 1 and 65535.")
            if not (1 <= parallel <= 4):
                raise ValueError("Parallel must be between 1 and 4.")
        except ValueError as exc:
            if strict:
                messagebox.showerror("Invalid Input", str(exc), parent=self)
            return None

        return ServerConfig(
            model_path=self._resolve_selected_model(),
            use_vision=bool(self.vision_var.get()),
            enable_thinking=bool(self.thinking_var.get()),
            ctx_size=ctx_size,
            kv_type=self.kv_var.get().strip() or DEFAULT_KV_TYPE,
            host=self.host_var.get().strip() or "0.0.0.0",
            port=port,
            parallel=parallel,
            alias=self.alias_var.get().strip() or infer_alias(self._resolve_selected_model()),
        )

    def _update_cmd_summary(self) -> None:
        cfg = self._read_config(strict=False)
        if cfg is None:
            self.cmd_line_var.set("Check ctx-size / port values")
            return
        short_ctx = format_tokens_short(cfg.ctx_size)
        mm_txt = " + mmproj" if cfg.mmproj_path() else ""
        think_txt = ""
        if supports_thinking_toggle(cfg.model_path):
            think_txt = " thinking=on" if cfg.enable_thinking else " thinking=off"
        self.cmd_line_var.set(
            f"llama-server --model {cfg.model_path.name}{mm_txt} --ctx-size {cfg.ctx_size} ({short_ctx}) "
            f"-ctk {cfg.kv_type} -ctv {cfg.kv_type}{think_txt} --parallel {cfg.parallel} --port {cfg.port}"
        )

    # ------------------------------------------------------------------
    # Server Actions
    # ------------------------------------------------------------------
    def _on_start(self) -> None:
        if self._busy:
            return
        cfg = self._read_config(strict=True)
        if cfg is None:
            return

        if self.runner.managed_pid() is not None:
            messagebox.showinfo("Running", "Server is already running. Use Restart to apply changes.", parent=self)
            return

        ext_pid = find_pid_on_port(cfg.port)
        if ext_pid is not None:
            ok = messagebox.askyesno(
                "Port Busy",
                f"llama-server (PID {ext_pid}) is already running on port {cfg.port}.\n\n"
                f"Stop it and start with ctx-size {format_tokens_short(cfg.ctx_size)} ({cfg.ctx_size})?",
                parent=self,
            )
            if not ok:
                return
            self._busy = True
            threading.Thread(target=self._stop_then_start, args=(ext_pid, cfg), daemon=True).start()
            return

        self._start_now(cfg)

    def _stop_then_start(self, pid_to_stop: int | None, cfg: ServerConfig) -> None:
        if self.runner.managed_pid() is not None:
            self.runner.stop()
        elif pid_to_stop is not None:
            stop_process_tree(pid_to_stop)
        self.after(0, lambda: self._finish_start_after_stop(cfg))

    def _finish_start_after_stop(self, cfg: ServerConfig) -> None:
        self._busy = False
        self._start_now(cfg)

    def _start_now(self, cfg: ServerConfig) -> None:
        try:
            self.runner.start(cfg)
        except Exception as exc:
            messagebox.showerror("Start Error", str(exc), parent=self)

    def _on_stop(self) -> None:
        if self._busy:
            return
        if self.runner.managed_pid() is not None:
            self._busy = True
            threading.Thread(target=self._stop_managed_worker, daemon=True).start()
            return

        cfg = self._read_config(strict=False)
        port = cfg.port if cfg else 8081
        ext_pid = find_pid_on_port(port)
        if ext_pid is not None:
            if messagebox.askyesno(
                "Stop External Server?",
                f"Stop external llama-server (PID {ext_pid}) on port {port}?",
                parent=self,
            ):
                self._busy = True
                threading.Thread(target=self._stop_external_worker, args=(ext_pid,), daemon=True).start()
        else:
            self.runner.log("No running llama-server found.", "info")

    def _stop_managed_worker(self) -> None:
        self.runner.stop()
        self.after(0, self._clear_busy)

    def _stop_external_worker(self, pid: int) -> None:
        ok = stop_process_tree(pid)
        self.runner.log(
            f"Stopped external server (PID {pid})." if ok else f"Could not stop PID {pid}.",
            "info" if ok else "err",
        )
        self.after(0, self._clear_busy)

    def _clear_busy(self) -> None:
        self._busy = False

    def _on_restart(self) -> None:
        if self._busy:
            return
        cfg = self._read_config(strict=True)
        if cfg is None:
            return
        ext_pid = None if self.runner.managed_pid() else find_pid_on_port(cfg.port)
        self._busy = True
        threading.Thread(target=self._stop_then_start, args=(ext_pid, cfg), daemon=True).start()

    def _open_browser(self) -> None:
        cfg = self._read_config(strict=False) or ServerConfig()
        webbrowser.open(cfg.base_url())

    def _copy_command(self) -> None:
        cfg = self._read_config(strict=True)
        if cfg is None:
            return
        script = build_shell_preview(cfg)
        self.clipboard_clear()
        self.clipboard_append(script)
        self.runner.log("Copied bash command to clipboard.", "ready")

    def _clear_console(self) -> None:
        self.console.configure(state="normal")
        self.console.delete("1.0", "end")
        self.console.configure(state="disabled")

    def _append_console(self, text: str, tag: str = "info") -> None:
        self.console.configure(state="normal")
        self.console.insert("end", text, tag)
        lines = int(self.console.index("end-1c").split(".")[0])
        if lines > 3000:
            self.console.delete("1.0", f"{lines - 2500}.0")
        self.console.see("end")
        self.console.configure(state="disabled")

    # ------------------------------------------------------------------
    # Background Monitor
    # ------------------------------------------------------------------
    def _monitor_loop(self) -> None:
        while not self._closing:
            try:
                cfg = ServerConfig(
                    host=self.host_var.get().strip() or "0.0.0.0",
                    port=int(self.port_var.get().strip() or "8081"),
                )
                probe = self.runner.probe(cfg)
                hw = read_hw_summary()
                if not self._status_queue.full():
                    self._status_queue.put((probe, hw))
            except Exception:
                pass
            for _ in range(8):
                if self._closing:
                    return
                time.sleep(0.25)

    def _drain_queues(self) -> None:
        if self._closing:
            return

        for _ in range(100):
            try:
                text, tag = self.runner.logs.get_nowait()
                self._append_console(text, tag)
            except queue.Empty:
                break

        latest: tuple[ProbeStatus, str] | None = None
        while True:
            try:
                latest = self._status_queue.get_nowait()
            except queue.Empty:
                break

        if latest is not None:
            probe, hw = latest
            self._last_probe = probe
            self.hw_var.set(hw)
            if probe.healthy:
                ctx_str = f" · {format_tokens_short(probe.active_ctx)}" if probe.active_ctx else ""
                pid_str = f" (PID {probe.pid})" if probe.pid else ""
                self.status_badge.configure(
                    text=f"● Ready{ctx_str}{pid_str}",
                    bg=PALETTE["ok"],
                    fg="#10201B",
                )
            elif probe.pid is not None or probe.label != "Stopped":
                pid_str = f" (PID {probe.pid})" if probe.pid else ""
                self.status_badge.configure(
                    text=f"◐ {probe.label}{pid_str}",
                    bg=PALETTE["warn"],
                    fg="#1F1A10",
                )
            else:
                self.status_badge.configure(
                    text="○ Stopped",
                    bg=PALETTE["bg_input"],
                    fg=PALETTE["fg_muted"],
                )

        self.after(200, self._drain_queues)

    def _on_close(self) -> None:
        if self.runner.managed_pid() is not None:
            ans = messagebox.askyesnocancel(
                "Server Running",
                "Stop the managed llama-server before closing?\n\n"
                "Yes = Stop server & close\n"
                "No = Keep server running & close",
                parent=self,
            )
            if ans is None:
                return
            if ans is True:
                self.runner.stop()
        self._closing = True
        self.destroy()


# ---------------------------------------------------------------------------
# CLI Check & Entry Point
# ---------------------------------------------------------------------------
def run_cli_check() -> int:
    cfg = ServerConfig()
    print(f"Default ctx-size: {format_ctx_option(cfg.ctx_size)}")
    print("\n--- Command ---")
    print(build_shell_preview(cfg))

    ok = (
        cfg.work_dir.is_dir()
        and cfg.resolved_server_bin().is_file()
        and (cfg.cuda_lib_dir / "libcudart.so.13").is_file()
        and cfg.model_path.is_file()
    )
    probe = ServerRunner().probe(cfg)
    ctx_short = format_tokens_short(probe.active_ctx) if probe.active_ctx else "n/a"
    print(f"\n--- Status ({cfg.base_url()}) ---")
    print(f"Files OK: {ok} | Server: {probe.label} | PID: {probe.pid} | Active ctx: {ctx_short}")
    return 0 if ok else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Simple local GGUF model server GUI")
    parser.add_argument("--check", action="store_true", help="Check paths and live server status, then exit.")
    args = parser.parse_args()

    if args.check:
        return run_cli_check()

    app = SimpleInklingServerApp()
    app.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

