#!/usr/bin/env python3
"""OpenCode OpenAI-compatible provider configurator for local llama.cpp models."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


# ---------------------------------------------------------------------------
# Constants & Soothing Palette (Calm Dark Sage, matching server_app)
# ---------------------------------------------------------------------------
DEFAULT_ENDPOINT = "http://192.168.1.34:8081/v1"
DEFAULT_PROVIDER_NAME = "llama.cpp"
DEFAULT_PROVIDER_KEY = "llama-cpp"
DEFAULT_PROVIDER_PACKAGE = "@opencode/ai/providers/openai-compatible"
DEFAULT_API_KEY = "local"
BOOL_OPTIONS: tuple[str, ...] = ("true", "false")
INPUT_MODES: tuple[str, ...] = ("text", "text,image")
MAX_OUTPUT_PRESETS: tuple[str, ...] = ("2048", "4096", "8192", "16384", "32768", "65536", "131072", "262144", "524288")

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


@dataclass(frozen=True)
class ModelPreset:
    model_id: str
    display_name: str
    default_ctx_size: int
    default_max_output: int
    default_tool_calling: bool
    default_vision: bool


MODEL_PRESETS: tuple[ModelPreset, ...] = (
    ModelPreset(
        model_id="inkling-2-mini",
        display_name="Inkling 2 Mini",
        default_ctx_size=262144,
        default_max_output=65536,
        default_tool_calling=True,
        default_vision=True,
    ),
    ModelPreset(
        model_id="qwen3.6-35b-a3b",
        display_name="Qwen3.6-35B-A3B",
        default_ctx_size=262144,
        default_max_output=65536,
        default_tool_calling=True,
        default_vision=True,
    ),
    ModelPreset(
        model_id="qwen3-coder-30b-a3b",
        display_name="Qwen3-Coder-30B-A3B",
        default_ctx_size=262144,
        default_max_output=65536,
        default_tool_calling=True,
        default_vision=False,
    ),
)

PRESET_BY_LABEL: dict[str, ModelPreset] = {p.display_name: p for p in MODEL_PRESETS}
PRESET_BY_ID: dict[str, ModelPreset] = {p.model_id: p for p in MODEL_PRESETS}


@dataclass
class ModelEntryState:
    preset: ModelPreset
    ctx_size: int
    max_output_tokens: int
    tool_calling: bool
    vision: bool

    @classmethod
    def from_preset(cls, preset: ModelPreset) -> ModelEntryState:
        return cls(
            preset=preset,
            ctx_size=preset.default_ctx_size,
            max_output_tokens=preset.default_max_output,
            tool_calling=preset.default_tool_calling,
            vision=preset.default_vision,
        )

    def reset_ctx_defaults(self) -> None:
        self.ctx_size = self.preset.default_ctx_size
        self.max_output_tokens = self.preset.default_max_output

    def max_input_tokens(self) -> int:
        # Keep maxInputTokens + maxOutputTokens within ctx_size so llama-server never rejects or truncates prematurely.
        return max(512, self.ctx_size - self.max_output_tokens)


# ---------------------------------------------------------------------------
# Helpers: Formatting, Path Resolution, Server Probe & JSON Builder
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
                    raise ValueError(f"Invalid context size: {raw!r} (e.g. 128K, 256K, or 262144)")
                value = int(digits.group(1))

    if not (512 <= value <= 1048576):
        raise ValueError("Context size must be between 512 and 1048576 (1M).")
    return value


def parse_bool_option(raw: str) -> bool:
    val = raw.strip().lower()
    if val == "true":
        return True
    if val == "false":
        return False
    raise ValueError(f"Expected 'true' or 'false', got {raw!r}.")


def default_opencode_config_path() -> Path:
    """Return the user-wide OpenCode config path for the current OS."""
    home = Path.home()
    if sys.platform.startswith("win"):
        appdata = Path(os.environ.get("APPDATA", home / "AppData" / "Roaming"))
        return appdata / "opencode" / "opencode.jsonc"
    if sys.platform == "darwin":
        return home / ".config" / "opencode" / "opencode.jsonc"
    xdg = os.environ.get("XDG_CONFIG_HOME", "").strip()
    base = Path(xdg) if xdg else home / ".config"
    return base / "opencode" / "opencode.jsonc"


def build_opencode_config(
    provider_name: str,
    provider_key: str,
    base_url: str,
    default_model: str,
    states: list[ModelEntryState],
) -> dict[str, object]:
    """Build the OpenCode opencode.jsonc object for the llama.cpp provider."""
    models: dict[str, object] = {}
    for state in states:
        inputs = ["text"]
        if state.vision:
            inputs.append("image")
        models[state.preset.model_id] = {
            "modelID": state.preset.model_id,
            "name": state.preset.display_name,
            "capabilities": {
                "tools": state.tool_calling,
                "input": inputs,
                "output": ["text"],
            },
            "limit": {
                "context": state.ctx_size,
                "input": state.max_input_tokens(),
                "output": state.max_output_tokens,
            },
        }

    return {
        "$schema": "https://opencode.ai/config.json",
        "model": f"{provider_key}/{default_model}",
        "providers": {
            provider_key: {
                "name": provider_name,
                "package": DEFAULT_PROVIDER_PACKAGE,
                "settings": {"baseURL": base_url},
                "models": models,
            }
        },
    }


def merge_opencode_config(existing_raw: str | None, provider_key: str, new_config: dict[str, object]) -> dict[str, object]:
    """Merge the generated config into an existing opencode.jsonc (JSONC comments allowed)."""
    if existing_raw is None or not existing_raw.strip():
        return new_config

    try:
        parsed = json.loads(strip_jsonc_comments(existing_raw))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Existing config is not valid JSON/JSONC: {exc}") from exc
    if not isinstance(parsed, dict):
        raise ValueError("Existing opencode.jsonc must be a JSON object.")

    merged = dict(parsed)
    providers = merged.get("providers")
    if not isinstance(providers, dict):
        providers = {}
    merged_providers = dict(providers)
    merged_providers[provider_key] = new_config["providers"][provider_key]  # type: ignore[index]
    merged["providers"] = merged_providers

    merged["model"] = new_config["model"]
    merged.setdefault("$schema", new_config["$schema"])
    return merged


def strip_jsonc_comments(text: str) -> str:
    """Remove // and /* */ comments and trailing commas outside string literals."""
    out: list[str] = []
    i = 0
    in_string = False
    length = len(text)
    while i < length:
        ch = text[i]
        if in_string:
            out.append(ch)
            if ch == "\\" and i + 1 < length:
                out.append(text[i + 1])
                i += 2
                continue
            if ch == '"':
                in_string = False
            i += 1
            continue
        if ch == '"':
            in_string = True
            out.append(ch)
            i += 1
            continue
        if ch == "/" and i + 1 < length and text[i + 1] == "/":
            while i < length and text[i] != "\n":
                i += 1
            continue
        if ch == "/" and i + 1 < length and text[i + 1] == "*":
            i += 2
            while i + 1 < length and not (text[i] == "*" and text[i + 1] == "/"):
                i += 1
            i += 2
            continue
        out.append(ch)
        i += 1
    cleaned = "".join(out)
    # Trailing commas are allowed in JSONC but not JSON.
    return re.sub(r",(\s*[}\]])|,(?=\s*$)", r"\1", cleaned)


def provider_selection_from_config(raw: str | None) -> tuple[str, str, str, str] | None:
    """Read (provider_key, provider_name, baseURL, model) from an existing opencode.jsonc."""
    if raw is None or not raw.strip():
        return None
    parsed = json.loads(strip_jsonc_comments(raw))
    if not isinstance(parsed, dict):
        return None
    model = str(parsed.get("model", ""))
    providers = parsed.get("providers")
    if not isinstance(providers, dict):
        return None

    preferred = model.split("/", 1)[0] if "/" in model else ""
    candidates = [preferred] if preferred in providers else []
    candidates += [k for k in providers if k != preferred]
    for key in candidates:
        entry = providers.get(key)
        if not isinstance(entry, dict):
            continue
        settings = entry.get("settings")
        base_url = ""
        if isinstance(settings, dict):
            base_url = str(settings.get("baseURL", ""))
        return key, str(entry.get("name", key)), base_url, model
    return None


def probe_server_models(endpoint: str) -> list[str]:
    """Query /v1/models on the server and return active model IDs."""
    normalized = endpoint.strip().rstrip("/")
    if not normalized.startswith(("http://", "https://")):
        raise ValueError("Server URL must start with http:// or https://.")
    # Accept either the provider base (`.../v1`) or a full chat endpoint.
    models_url = f"{normalized}/models" if normalized.endswith("/v1") else f"{normalized}/v1/models"

    request = Request(
        models_url,
        headers={"Authorization": f"Bearer {DEFAULT_API_KEY}"},
        method="GET",
    )
    try:
        with urlopen(request, timeout=4) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace").strip()
        raise RuntimeError(f"HTTP {exc.code}: {detail or exc.reason}") from exc
    except URLError as exc:
        raise RuntimeError(f"Could not connect to server: {exc.reason}") from exc

    if not isinstance(payload, dict) or not isinstance(payload.get("data"), list):
        raise ValueError("Server returned an invalid /v1/models response.")

    ids = [
        str(item["id"])
        for item in payload["data"]
        if isinstance(item, dict) and isinstance(item.get("id"), str) and item["id"].strip()
    ]
    if not ids:
        raise ValueError("Server /v1/models did not report an active model.")
    return ids


def probe_server_token_usage(endpoint: str) -> tuple[int | None, int, int, bool]:
    """Return (peak slot usage, one-slot context, active slots, is_estimate)."""
    normalized = endpoint.strip().rstrip("/")
    if normalized.endswith("/v1"):
        base_url = normalized[: -len("/v1")]
    elif normalized.endswith("/v1/chat/completions"):
        base_url = normalized[: -len("/v1/chat/completions")]
    elif normalized.endswith("/v1/responses"):
        base_url = normalized[: -len("/v1/responses")]
    elif normalized.endswith("/v1/messages"):
        base_url = normalized[: -len("/v1/messages")]
    else:
        base_url = normalized

    request = Request(
        f"{base_url}/slots",
        headers={"Authorization": f"Bearer {DEFAULT_API_KEY}"},
        method="GET",
    )
    try:
        with urlopen(request, timeout=4) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace").strip()
        raise RuntimeError(f"HTTP {exc.code}: {detail or exc.reason}") from exc
    except URLError as exc:
        raise RuntimeError(f"Could not read token usage: {exc.reason}") from exc

    if not isinstance(payload, list) or not all(isinstance(slot, dict) for slot in payload):
        raise ValueError("Server returned an invalid /slots response.")

    slot_contexts: list[int] = []
    active_usage: list[int] = []
    active_slots = 0
    usage_known = True
    usage_is_estimate = False
    for slot in payload:
        ctx = slot.get("n_ctx")
        if isinstance(ctx, int) and not isinstance(ctx, bool) and ctx > 0:
            slot_contexts.append(ctx)
        processing = bool(slot.get("is_processing"))
        if not processing:
            continue
        active_slots += 1

        used = next(
            (slot.get(key) for key in ("n_past", "n_tokens")
             if isinstance(slot.get(key), int) and not isinstance(slot.get(key), bool)
             and slot.get(key) >= 0),
            None,
        )
        if used is None:
            # Some builds expose prompt and generated counts instead of n_past.
            prompt = slot.get("n_prompt_tokens", slot.get("n_prompt_eval"))
            next_token = slot.get("next_token")
            decoded = next_token.get("n_decoded") if isinstance(next_token, dict) else slot.get("n_decoded")
            if (isinstance(prompt, int) and not isinstance(prompt, bool) and prompt >= 0
                    and isinstance(decoded, int) and not isinstance(decoded, bool) and decoded >= 0):
                used = prompt + decoded
            elif isinstance(decoded, int) and not isinstance(decoded, bool) and decoded >= 0:
                # Some llama.cpp builds expose only generated-token counts in /slots.
                # Show that as a lower bound instead of hiding all usage.
                used = decoded
                usage_is_estimate = True
        if used is None:
            usage_known = False
        else:
            active_usage.append(used)

    if not payload or not slot_contexts:
        raise ValueError("Server /slots did not report context capacity.")
    # Context windows belong to individual slots. Comparing one request to the
    # sum of all slot capacities under-reports usage when the server is parallel.
    # Show the busiest active slot, which is the closest match to a single chat's
    # context window. When idle, show zero against one slot's capacity.
    one_slot_ctx = max(slot_contexts)
    used_tokens = max(active_usage, default=0)
    return (used_tokens if usage_known else None, one_slot_ctx, active_slots, usage_is_estimate)


# ---------------------------------------------------------------------------
# Calm Dark Sage Configurator GUI
# ---------------------------------------------------------------------------
class ClientConfigApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("opencode_agent")
        self.geometry("880x690")
        self.minsize(740, 500)
        self.configure(bg=PALETTE["bg_main"])

        self._closing = False
        self._checking = False
        self._updating_fields = False
        self._after_probe_id: str | None = None

        self.model_states: dict[str, ModelEntryState] = {
            p.display_name: ModelEntryState.from_preset(p) for p in MODEL_PRESETS
        }
        default_preset = MODEL_PRESETS[0]

        self.endpoint_var = tk.StringVar(value=DEFAULT_ENDPOINT)
        self.model_var = tk.StringVar(value=default_preset.display_name)
        self.ctx_var = tk.StringVar(value=format_ctx_option(default_preset.default_ctx_size))
        self.max_out_var = tk.StringVar(value=str(default_preset.default_max_output))
        self.tool_calling_var = tk.StringVar(value="true" if default_preset.default_tool_calling else "false")
        self.input_var = tk.StringVar(value="text,image" if default_preset.default_vision else "text")
        self.provider_var = tk.StringVar(value=DEFAULT_PROVIDER_NAME)
        self.provider_key_var = tk.StringVar(value=DEFAULT_PROVIDER_KEY)
        self.default_model_var = tk.StringVar(value=default_preset.model_id)
        self.config_path_var = tk.StringVar(value=str(default_opencode_config_path()))

        self.summary_var = tk.StringVar(value="")
        self.token_usage_var = tk.StringVar(value="စတင်ချိတ်ဆက်နေသည်…")
        self.token_usage_detail_var = tk.StringVar(value="")
        self.subtitle_var = tk.StringVar(value=f"Target: {default_opencode_config_path()}")

        # Load an existing opencode.jsonc so Server URL / provider can be reused.
        self._load_existing_config()

        self._setup_styles()
        self._build_ui()
        self._bind_traces()
        self._update_summary()

        self._log_info("# OpenCode llama.cpp provider (opencode.jsonc)\n")
        self._log_preview(show_header=False)

        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.after(150, self._check_server_async)
        self.after(10000, self._poll_server_loop)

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

        for widget in ("TEntry", "TCombobox"):
            style.configure(
                widget,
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

        style.configure("Save.TButton", background=PALETTE["sage"], foreground=PALETTE["btn_fg"], bordercolor=PALETTE["sage"], font=("DejaVu Sans", 10, "bold"), padding=(14, 7))
        style.map("Save.TButton", background=[("active", PALETTE["sage_hover"])])

        style.configure("Check.TButton", background=PALETTE["teal"], foreground=PALETTE["btn_fg"], bordercolor=PALETTE["teal"], font=("DejaVu Sans", 10, "bold"), padding=(12, 7))
        style.map("Check.TButton", background=[("active", PALETTE["teal_hover"])])

        style.configure("Reset.TButton", background=PALETTE["rose"], foreground=PALETTE["btn_fg"], bordercolor=PALETTE["rose"], font=("DejaVu Sans", 10, "bold"), padding=(12, 7))
        style.map("Reset.TButton", background=[("active", PALETTE["rose_hover"])])

        style.configure("Soft.TButton", background=PALETTE["bg_input"], foreground=PALETTE["fg_primary"], bordercolor=PALETTE["border"], font=("DejaVu Sans", 9), padding=(10, 6))
        style.map("Soft.TButton", background=[("active", PALETTE["border"])])

    def _build_ui(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(4, weight=1)

        # 1. Header
        header = ttk.Frame(self, style="Main.TFrame", padding=(16, 12, 16, 8))
        header.grid(row=0, column=0, sticky="ew")
        header.columnconfigure(0, weight=1)

        left_h = ttk.Frame(header, style="Main.TFrame")
        left_h.grid(row=0, column=0, sticky="w")
        ttk.Label(left_h, text="opencode_agent", style="Title.TLabel").pack(anchor="w")
        ttk.Label(left_h, textvariable=self.subtitle_var, style="Sub.TLabel").pack(anchor="w", pady=(2, 0))

        self.status_badge = tk.Label(
            header,
            text="◐ Checking…",
            bg=PALETTE["bg_input"],
            fg=PALETTE["fg_muted"],
            font=("DejaVu Sans", 10, "bold"),
            padx=12,
            pady=6,
        )
        self.status_badge.grid(row=0, column=1, sticky="e")

        # 2. Live context usage from llama-server's /slots endpoint.
        usage_card = ttk.Frame(self, style="Card.TFrame", padding=(14, 10))
        usage_card.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 10))
        usage_card.columnconfigure(0, weight=1)
        usage_header = ttk.Frame(usage_card, style="Row.TFrame")
        usage_header.grid(row=0, column=0, sticky="ew")
        ttk.Label(usage_header, text="Context Token Usage", style="Field.TLabel").pack(side="left")
        ttk.Label(usage_header, textvariable=self.token_usage_var, style="Cmd.TLabel").pack(side="right")
        style = ttk.Style(self)
        style.configure("Usage.Horizontal.TProgressbar", troughcolor=PALETTE["bg_input"], background=PALETTE["sage"], bordercolor=PALETTE["border"])
        self.token_usage_bar = ttk.Progressbar(
            usage_card, style="Usage.Horizontal.TProgressbar", mode="determinate", maximum=100, value=0
        )
        self.token_usage_bar.grid(row=1, column=0, sticky="ew", pady=(8, 4))
        ttk.Label(usage_card, textvariable=self.token_usage_detail_var, style="Cmd.TLabel").grid(
            row=2, column=0, sticky="w"
        )

        # 3. Settings Card
        card = ttk.Frame(self, style="Card.TFrame", padding=(14, 12))
        card.grid(row=2, column=0, sticky="ew", padx=16, pady=(0, 10))
        card.columnconfigure(1, weight=1)

        # Row 0: Server URL & Active Model Preset
        ttk.Label(card, text="Server URL:", style="Field.TLabel").grid(row=0, column=0, sticky="w", padx=(0, 10), pady=4)
        url_row = ttk.Frame(card, style="Row.TFrame")
        url_row.grid(row=0, column=1, sticky="ew", pady=4)
        url_row.columnconfigure(0, weight=1)

        ttk.Entry(url_row, textvariable=self.endpoint_var).grid(row=0, column=0, sticky="ew", padx=(0, 12))
        ttk.Label(url_row, text="Model:", style="Field.TLabel").grid(row=0, column=1, padx=(0, 6))
        self.model_combo = ttk.Combobox(
            url_row,
            textvariable=self.model_var,
            values=[p.display_name for p in MODEL_PRESETS],
            state="readonly",
            width=22,
        )
        self.model_combo.grid(row=0, column=2)
        self.model_combo.bind("<<ComboboxSelected>>", self._on_model_selected)

        # Row 1: Context Size & Max Output Tokens
        ttk.Label(card, text="Context Size:", style="Field.TLabel").grid(row=1, column=0, sticky="w", padx=(0, 10), pady=4)
        ctx_row = ttk.Frame(card, style="Row.TFrame")
        ctx_row.grid(row=1, column=1, sticky="ew", pady=4)
        ctx_row.columnconfigure(0, weight=1)

        self.ctx_combo = ttk.Combobox(
            ctx_row,
            textvariable=self.ctx_var,
            values=[label for _, label in CTX_PRESETS],
        )
        self.ctx_combo.grid(row=0, column=0, sticky="ew", padx=(0, 12))
        self.ctx_combo.bind("<<ComboboxSelected>>", self._on_ctx_selected)

        ttk.Label(ctx_row, text="Max Output:", style="Field.TLabel").grid(row=0, column=1, padx=(0, 6))
        self.max_out_combo = ttk.Combobox(
            ctx_row,
            textvariable=self.max_out_var,
            values=MAX_OUTPUT_PRESETS,
            width=8,
        )
        self.max_out_combo.grid(row=0, column=2)

        # Row 2: tools, input, provider name/key, default model
        ttk.Label(card, text="Options:", style="Field.TLabel").grid(row=2, column=0, sticky="w", padx=(0, 10), pady=4)
        opt_row = ttk.Frame(card, style="Row.TFrame")
        opt_row.grid(row=2, column=1, sticky="ew", pady=4)

        ttk.Label(opt_row, text="tools:", style="Field.TLabel").pack(side="left", padx=(0, 4))
        ttk.Combobox(opt_row, textvariable=self.tool_calling_var, values=BOOL_OPTIONS, state="readonly", width=6).pack(
            side="left", padx=(0, 12)
        )

        ttk.Label(opt_row, text="input:", style="Field.TLabel").pack(side="left", padx=(0, 4))
        ttk.Combobox(opt_row, textvariable=self.input_var, values=INPUT_MODES, state="readonly", width=11).pack(
            side="left", padx=(0, 12)
        )

        ttk.Label(opt_row, text="Name:", style="Field.TLabel").pack(side="left", padx=(0, 4))
        ttk.Entry(opt_row, textvariable=self.provider_var, width=10).pack(side="left", padx=(0, 8))

        ttk.Label(opt_row, text="Key:", style="Field.TLabel").pack(side="left", padx=(0, 4))
        ttk.Entry(opt_row, textvariable=self.provider_key_var, width=10).pack(side="left")

        # Row 3: OpenCode opencode.jsonc Path + Browse
        ttk.Label(card, text="opencode.jsonc:", style="Field.TLabel").grid(row=3, column=0, sticky="w", padx=(0, 10), pady=4)
        path_row = ttk.Frame(card, style="Row.TFrame")
        path_row.grid(row=3, column=1, sticky="ew", pady=4)
        path_row.columnconfigure(0, weight=1)

        ttk.Entry(path_row, textvariable=self.config_path_var).grid(row=0, column=0, sticky="ew", padx=(0, 6))
        ttk.Button(path_row, text="Browse…", style="Soft.TButton", command=self._browse_config_path).grid(row=0, column=1)

        # Row 4: Live Summary Line
        ttk.Label(card, textvariable=self.summary_var, style="Cmd.TLabel").grid(
            row=4, column=0, columnspan=2, sticky="w", pady=(6, 0)
        )

        # 4. Colored Action Buttons Bar
        actions = ttk.Frame(self, style="Main.TFrame", padding=(16, 0, 16, 8))
        actions.grid(row=3, column=0, sticky="ew")

        ttk.Button(actions, text="▶ Save to OpenCode", style="Save.TButton", command=self._save_opencode_config).pack(
            side="left", padx=(0, 8)
        )
        ttk.Button(actions, text="↻ Check Server", style="Check.TButton", command=self._on_check_clicked).pack(
            side="left", padx=(0, 8)
        )
        ttk.Button(actions, text="↺ Reset Ctx Size", style="Reset.TButton", command=self._reset_ctx_size).pack(
            side="left", padx=(0, 14)
        )

        ttk.Button(actions, text="Copy JSON", style="Soft.TButton", command=self._copy_json).pack(side="left", padx=(0, 6))
        ttk.Button(actions, text="Preview JSON", style="Soft.TButton", command=self._log_preview).pack(side="left", padx=(0, 6))
        ttk.Button(actions, text="Clear Log", style="Soft.TButton", command=self._clear_log).pack(side="right")

        # 5. Log Console (replaces chatting box)
        console_wrap = ttk.Frame(self, style="Card.TFrame", padding=2)
        console_wrap.grid(row=4, column=0, sticky="nsew", padx=16, pady=(0, 14))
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
        self.console.tag_configure("muted", foreground=PALETTE["fg_muted"])

    def _bind_traces(self) -> None:
        self.endpoint_var.trace_add("write", self._on_endpoint_edited)
        for var in (
            self.ctx_var,
            self.max_out_var,
            self.tool_calling_var,
            self.input_var,
            self.provider_var,
            self.provider_key_var,
        ):
            var.trace_add("write", lambda *_: self._on_field_edited())
        self.config_path_var.trace_add("write", lambda *_: self._on_config_path_edited())

    # ------------------------------------------------------------------
    # State Synchronization & Validation
    # ------------------------------------------------------------------
    def _current_state(self) -> ModelEntryState:
        return self.model_states[self.model_var.get()]

    def _load_state_into_widgets(self, state: ModelEntryState) -> None:
        self._updating_fields = True
        try:
            self.ctx_var.set(format_ctx_option(state.ctx_size))
            self.max_out_var.set(str(state.max_output_tokens))
            self.tool_calling_var.set("true" if state.tool_calling else "false")
            self.input_var.set("text,image" if state.vision else "text")
        finally:
            self._updating_fields = False

    def _sync_widgets_into_state(self, strict: bool = False) -> bool:
        state = self._current_state()
        try:
            ctx = parse_ctx_size(self.ctx_var.get())
            max_out = int(self.max_out_var.get().strip())
            if max_out < 64 or max_out >= ctx:
                raise ValueError("Max Output must be >= 64 and smaller than Context Size.")
            tool_calling = parse_bool_option(self.tool_calling_var.get())
            vision = "image" in self.input_var.get().lower()
        except ValueError as exc:
            if strict:
                messagebox.showerror("Invalid Configuration", str(exc), parent=self)
            return False

        state.ctx_size = ctx
        state.max_output_tokens = max_out
        state.tool_calling = tool_calling
        state.vision = vision
        return True

    def _on_model_selected(self, _event: object = None) -> None:
        state = self._current_state()
        self.default_model_var.set(state.preset.model_id)
        self._load_state_into_widgets(state)
        self._update_summary()
        self._log(
            f"[model] Selected {state.preset.display_name} ({state.preset.model_id}) — "
            f"ctx={format_tokens_short(state.ctx_size)}, input={state.max_input_tokens()}, "
            f"output={state.max_output_tokens}, tools={str(state.tool_calling).lower()}, "
            f"vision={str(state.vision).lower()}\n",
            "muted",
        )

    def _on_ctx_selected(self, _event: object = None) -> None:
        try:
            ctx = parse_ctx_size(self.ctx_var.get())
            max_out = int(self.max_out_var.get().strip())
        except ValueError:
            return
        if max_out >= ctx:
            adjusted = max(512, ctx // 2)
            self._updating_fields = True
            try:
                self.max_out_var.set(str(adjusted))
            finally:
                self._updating_fields = False
            self._sync_widgets_into_state(strict=False)
            self._update_summary()

    def _on_field_edited(self) -> None:
        if self._updating_fields:
            return
        self._sync_widgets_into_state(strict=False)
        self._update_summary()

    def _on_config_path_edited(self) -> None:
        path = self.config_path_var.get().strip() or str(default_opencode_config_path())
        self.subtitle_var.set(f"Target: {path}")

    def _on_endpoint_edited(self, *_args: str) -> None:
        self._update_summary()
        if self._closing:
            return
        if self._after_probe_id is not None:
            self.after_cancel(self._after_probe_id)
        self._after_probe_id = self.after(700, self._check_server_async)

    def _update_summary(self) -> None:
        state = self._current_state()
        valid = self._sync_widgets_into_state(strict=False)
        if not valid:
            self.summary_var.set("Invalid Context Size or Max Output value.")
            return
        key = self.provider_key_var.get().strip() or DEFAULT_PROVIDER_KEY
        inputs = "[text, image]" if state.vision else "[text]"
        self.summary_var.set(
            f"{key}/{state.preset.model_id} · ctx: {format_tokens_short(state.ctx_size)} ({state.ctx_size}) · "
            f"input: {state.max_input_tokens():,} · output: {state.max_output_tokens:,} · "
            f"tools: {str(state.tool_calling).lower()} · input: {inputs}"
        )

    def _build_config_text(self, strict: bool = True) -> str | None:
        if not self._sync_widgets_into_state(strict=strict):
            return None
        base_url = self.endpoint_var.get().strip().rstrip("/")
        if strict and not base_url.startswith(("http://", "https://")):
            messagebox.showerror("Invalid Server URL", "Server URL must start with http:// or https://.", parent=self)
            return None
        provider_name = self.provider_var.get().strip() or DEFAULT_PROVIDER_NAME
        provider_key = self.provider_key_var.get().strip() or DEFAULT_PROVIDER_KEY
        default_model = self._current_state().preset.model_id
        self.default_model_var.set(default_model)
        config = build_opencode_config(
            provider_name=provider_name,
            provider_key=provider_key,
            base_url=base_url,
            default_model=default_model,
            states=[self.model_states[p.display_name] for p in MODEL_PRESETS],
        )
        return json.dumps(config, indent=2) + "\n"

    # ------------------------------------------------------------------
    # Action Button Handlers
    # ------------------------------------------------------------------
    def _reset_ctx_size(self) -> None:
        state = self._current_state()
        state.reset_ctx_defaults()
        self._load_state_into_widgets(state)
        self._update_summary()
        self._log(
            f"[reset] {state.preset.display_name} context reset to {format_ctx_option(state.ctx_size)} "
            f"(input={state.max_input_tokens()}, output={state.max_output_tokens}).\n",
            "warn",
        )

    def _copy_json(self) -> None:
        text = self._build_config_text(strict=True)
        if text is None:
            return
        self.clipboard_clear()
        self.clipboard_append(text)
        self._log("[copy] Copied opencode.jsonc config to clipboard.\n", "ready")

    def _log_preview(self, show_header: bool = True) -> None:
        text = self._build_config_text(strict=False)
        if text is None:
            self._log("[error] Cannot build config preview; check Context Size and Max Output.\n", "err")
            return
        if show_header:
            self._log("# Current opencode.jsonc preview:\n", "muted")
        self._log(text + "\n", "info")

    def _browse_config_path(self) -> None:
        current = Path(os.path.expanduser(self.config_path_var.get().strip() or str(default_opencode_config_path())))
        initial_dir = current.parent if current.parent.is_dir() else Path.home()
        chosen = filedialog.asksaveasfilename(
            parent=self,
            title="Select OpenCode opencode.jsonc",
            initialdir=str(initial_dir),
            initialfile=current.name or "opencode.jsonc",
            filetypes=[("JSONC files", "*.jsonc *.json"), ("All files", "*.*")],
        )
        if chosen:
            self.config_path_var.set(chosen)

    def _load_existing_config(self) -> None:
        target = Path(os.path.expandvars(os.path.expanduser(self.config_path_var.get().strip())))
        try:
            raw = target.read_text(encoding="utf-8") if target.is_file() else None
        except OSError:
            return
        try:
            selection = provider_selection_from_config(raw)
        except (ValueError, json.JSONDecodeError):
            return
        if not selection:
            return
        key, name, base_url, model = selection
        if key:
            self.provider_key_var.set(key)
        if name:
            self.provider_var.set(name)
        if base_url:
            self.endpoint_var.set(base_url)
        if "/" in model:
            model_id = model.split("/", 1)[1]
            matched = PRESET_BY_ID.get(model_id)
            if matched is not None:
                self.default_model_var.set(model_id)
                self.model_var.set(matched.display_name)
                self._load_state_into_widgets(ModelEntryState.from_preset(matched))

    def _save_opencode_config(self) -> None:
        text = self._build_config_text(strict=True)
        if text is None:
            return
        provider_key = self.provider_key_var.get().strip() or DEFAULT_PROVIDER_KEY
        new_config = json.loads(text)
        target = Path(os.path.expandvars(os.path.expanduser(self.config_path_var.get().strip()))).resolve()

        try:
            existing_raw = target.read_text(encoding="utf-8") if target.exists() else None
            merged = merge_opencode_config(existing_raw, provider_key, new_config)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps(merged, indent=2) + "\n", encoding="utf-8")
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            self._log(f"[error] Failed to save {target}: {exc}\n", "err")
            messagebox.showerror("Save Failed", str(exc), parent=self)
            return

        self._log(f"[saved] Updated {target} (provider={provider_key}).\n", "ready")

    # ------------------------------------------------------------------
    # Server Probe & Log Console
    # ------------------------------------------------------------------
    def _on_check_clicked(self) -> None:
        self._check_server_async(verbose=True)

    def _poll_server_loop(self) -> None:
        if self._closing:
            return
        self._check_server_async(verbose=False)
        self.after(10000, self._poll_server_loop)

    def _check_server_async(self, verbose: bool = False) -> None:
        self._after_probe_id = None
        if self._closing or self._checking:
            return
        endpoint = self.endpoint_var.get().strip()
        self._checking = True
        if verbose:
            self._log(f"[check] Probing {endpoint} ...\n", "muted")
        threading.Thread(
            target=self._probe_worker,
            args=(endpoint, verbose),
            daemon=True,
        ).start()

    def _probe_worker(self, endpoint: str, verbose: bool) -> None:
        try:
            model_ids = probe_server_models(endpoint)
        except (RuntimeError, ValueError, OSError, json.JSONDecodeError) as exc:
            self._schedule_ui(lambda err=str(exc): self._finish_probe(endpoint, verbose, error=err))
            return
        try:
            token_usage = probe_server_token_usage(endpoint)
            usage_error = None
        except (RuntimeError, ValueError, OSError, json.JSONDecodeError) as exc:
            token_usage = None
            usage_error = str(exc)
        self._schedule_ui(
            lambda: self._finish_probe(
                endpoint, verbose, model_ids=model_ids, token_usage=token_usage, usage_error=usage_error
            )
        )

    def _finish_probe(
        self,
        endpoint: str,
        verbose: bool,
        model_ids: list[str] | None = None,
        error: str | None = None,
        token_usage: tuple[int | None, int, int, bool] | None = None,
        usage_error: str | None = None,
    ) -> None:
        self._checking = False
        if self._closing or endpoint != self.endpoint_var.get().strip():
            return

        if error is not None or not model_ids:
            self.status_badge.configure(text="○ Unavailable", bg=PALETTE["bg_input"], fg=PALETTE["err"])
            self.token_usage_var.set("မရရှိနိုင်ပါ")
            self.token_usage_detail_var.set("Server ချိတ်ဆက်မှုကို စစ်ဆေးပါ။")
            self.token_usage_bar.configure(value=0)
            if verbose:
                self._log(f"[server] {error or 'Unavailable'}\n", "err")
            return

        active_id = model_ids[0]
        self.status_badge.configure(text=f"● Ready · {active_id}", bg=PALETTE["ok"], fg="#10201B")
        if verbose:
            self._log(f"[server] Ready — active model(s): {', '.join(model_ids)}\n", "ready")

        if token_usage is None:
            self.token_usage_var.set("Token usage မရရှိနိုင်ပါ")
            self.token_usage_detail_var.set(usage_error or "llama-server /slots endpoint ကို မဖတ်နိုင်ပါ။")
            self.token_usage_bar.configure(value=0)
        else:
            used_tokens, total_ctx, active_slots, usage_is_estimate = token_usage
            if used_tokens is None:
                self.token_usage_var.set(f"— / {total_ctx:,} tokens")
                self.token_usage_detail_var.set(
                    f"Active slot {active_slots} · Token usage is unavailable in this server version."
                )
                self.token_usage_bar.configure(value=0)
            else:
                ratio = min(100.0, used_tokens * 100.0 / total_ctx)
                count_text = f"≥ {used_tokens:,}" if usage_is_estimate else f"{used_tokens:,}"
                self.token_usage_var.set(f"{count_text} / {total_ctx:,} tokens  ({ratio:.1f}%)")
                state_text = f"{active_slots} active slots in use" if active_slots else "No active requests"
                if usage_is_estimate:
                    state_text += " · Prompt token count unavailable; showing generated-token lower bound."
                self.token_usage_detail_var.set(f"{state_text} · Updates every 10 seconds.")
                self.token_usage_bar.configure(value=ratio)

        matched = PRESET_BY_ID.get(active_id)
        if matched is not None and verbose and self.model_var.get() != matched.display_name:
            self.model_var.set(matched.display_name)
            self._on_model_selected()

    def _schedule_ui(self, callback: object) -> None:
        if self._closing:
            return
        try:
            self.after(0, callback)  # type: ignore[arg-type]
        except tk.TclError:
            if not self._closing:
                raise

    def _log(self, text: str, tag: str = "info") -> None:
        self.console.configure(state="normal")
        self.console.insert("end", text, tag)
        self.console.see("end")
        self.console.configure(state="disabled")

    def _log_info(self, text: str) -> None:
        self._log(text, "info")

    def _clear_log(self) -> None:
        self.console.configure(state="normal")
        self.console.delete("1.0", "end")
        self.console.configure(state="disabled")

    def _on_close(self) -> None:
        self._closing = True
        self.destroy()


def run_cli_check(endpoint: str) -> int:
    states = [ModelEntryState.from_preset(p) for p in MODEL_PRESETS]
    config = build_opencode_config(
        provider_name=DEFAULT_PROVIDER_NAME,
        provider_key=DEFAULT_PROVIDER_KEY,
        base_url=endpoint,
        default_model=MODEL_PRESETS[0].model_id,
        states=states,
    )
    print(f"Default OpenCode config path: {default_opencode_config_path()}")
    print("\n--- Generated opencode.jsonc ---")
    print(json.dumps(config, indent=2))
    try:
        ids = probe_server_models(endpoint)
        print(f"\nServer status: Ready ({', '.join(ids)})")
    except (RuntimeError, ValueError, OSError, json.JSONDecodeError) as exc:
        print(f"\nServer status: Unavailable ({exc})")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="OpenCode llama.cpp provider configurator")
    parser.add_argument("--check", action="store_true", help="Print config preview and probe server, then exit.")
    parser.add_argument("--endpoint", default=DEFAULT_ENDPOINT, help="llama.cpp OpenAI-compatible base URL (.../v1).")
    args = parser.parse_args()

    if args.check:
        return run_cli_check(args.endpoint)

    ClientConfigApp().mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
