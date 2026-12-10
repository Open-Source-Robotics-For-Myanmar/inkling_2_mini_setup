# $\color{#00c853}{\text{OpenCode နှင့် ချိတ်ဆက်ခြင်း}}$

Local `llama.cpp` server (`192.168.1.34:8081`) ပေါ်က **Inkling 2 Mini**၊ **Qwen3.6-35B-A3B**၊ **Qwen3-Coder-30B-A3B** ကို OpenCode ၏ OpenAI-compatible provider ဖြင့် ချိတ်ရန်။

## $\color{red}{\text{၁။ ကြိုတင်စစ်ရန်}}$

[01_inkling_2_mini_local_server_setup_(server_side).md](01_inkling_2_mini_local_server_setup_(server_side).md) သို့မဟုတ် [01_server_app/README.md](../01_server_app/README.md) အတိုင်း server ကို `--host 0.0.0.0 --port 8081` ဖြင့် run ထားပါ။

```bash
curl http://192.168.1.34:8081/v1/models
```

`inkling-2-mini`၊ `qwen3.6-35b-a3b` သို့မဟုတ် `qwen3-coder-30b-a3b` alias ကို မြင်ရမည်။

OpenCode v2 ကို stable `v2.4.6` ဖြင့် install လုပ်ပါ:

```bash
curl -fsSL https://opencode.ai/v2/install | bash -s -- --version 2.4.6
opencode --version
```

update လုပ်လိုလျှင် `2.4.6` ကို ပြင်ပြီး ပြန် run ပါ။

## $\color{red}{\text{၂။ Config ဖိုင် ဖွင့်ရန်}}$

User-wide config ကို `~/.config/opencode/opencode.jsonc`၊ project config ကို project root ရှိ `opencode.jsonc` တွင် ဖတ်သည်။

```bash
mkdir -p ~/.config/opencode
vim ~/.config/opencode/opencode.jsonc
```

Config location အသေးစိတ်ကို [OpenCode config documentation](https://opencode.ai/docs/config/) တွင် ကြည့်ပါ။

## $\color{red}{\text{၃။ llama.cpp Provider ထည့်ရန်}}$

Server နှင့် စက်တူလျှင် `192.168.1.34` အစား `127.0.0.1` သုံးနိုင်သည်။

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "model": "llama-cpp/inkling-2-mini",
  "providers": {
    "llama-cpp": {
      "name": "llama.cpp",
      "package": "@opencode/ai/providers/openai-compatible",
      "settings": {
        "baseURL": "http://192.168.1.34:8081/v1"
      },
      "models": {
        "inkling-2-mini": {
          "modelID": "inkling-2-mini",
          "name": "Inkling 2 Mini",
          "capabilities": {
            "tools": true,
            "input": ["text", "image"],
            "output": ["text"]
          },
          "limit": {
            "context": 262144,
            "input": 196608,
            "output": 65536
          }
        },
        "qwen3.6-35b-a3b": {
          "modelID": "qwen3.6-35b-a3b",
          "name": "Qwen3.6-35B-A3B",
          "capabilities": {
            "tools": true,
            "input": ["text", "image"],
            "output": ["text"]
          },
          "limit": {
            "context": 262144,
            "input": 196608,
            "output": 65536
          }
        },
        "qwen3-coder-30b-a3b": {
          "modelID": "qwen3-coder-30b-a3b",
          "name": "Qwen3-Coder-30B-A3B",
          "capabilities": {
            "tools": true,
            "input": ["text"],
            "output": ["text"]
          },
          "limit": {
            "context": 262144,
            "input": 131072,
            "output": 65536
          }
        }
      }
    }
  }
}
```

- `modelID` သည် server ၏ `--alias` နှင့် တိတိကျကျ တူရမည်။
- `limit.input + limit.output <= limit.context` (`262144`) ဖြစ်ရမည်။
- `input` တွင် mmproj ရှိသော Inkling / Qwen3.6 အတွက် `"image"` ထည့်နိုင်သည်။ Qwen3-Coder တွင် `"text"` သာ။

## $\color{red}{\text{၄။ အသုံးပြုပုံ}}$

```bash
cd /path/to/your/project
opencode
```

`/models` မှ `llama-cpp/inkling-2-mini`၊ `llama-cpp/qwen3.6-35b-a3b` သို့မဟုတ် `llama-cpp/qwen3-coder-30b-a3b` ကို ရွေးပါ။ တစ်ကြိမ်တည်း prompt အတွက်:

```bash
opencode run --model llama-cpp/inkling-2-mini "Repository ကို အနှစ်ချုပ်ပြပါ"
```

Server တစ်ကြိမ်လျှင် model တစ်ခုသာ run နိုင်သဖြင့် ရွေးထားသော entry သည် လက်ရှိ `--alias` နှင့် တူရမည်။

- ရိုးရိုးမေးခွန်းအတွက် Inkling ကို `--reasoning-effort none` ဖြင့် သုံးပါ။
- File edit / tool calling အတွက် Qwen3.6 နှင့် Qwen3-Coder ကို `--jinja` ဖြင့် run ထားပါ။

## $\color{red}{\text{၅။ ပြဿနာဖြေရှင်းနည်း}}$

| ပြဿနာ | ဖြေရှင်းနည်း |
|---|---|
| ချိတ်ဆက်မရ | server run နေမနေ၊ `--host 0.0.0.0 --port 8081` ဖြစ်မဖြစ် စစ် |
| Model မတွေ့ | `providers.llama-cpp.models` entry နှင့် `package` စစ်ပြီး `/models` ပြန်ဖွင့် |
| Model error | `modelID` နှင့် `--alias` တူမတူ စစ် |
| Tool call မအောင်မြင် | `--jinja` နှင့် `capabilities.tools: true` စစ် |
| Qwen3-Coder တွင် `<\|im_start\|>` မြင်ရ | `--jinja` ပါမပါ စစ် |
| နှေး / OOM | `--ctx-size` ကို `128K` သို့ လျှော့ပြီး `limit.*` ကိုပါ လျှော့ |
| အဖြေတန်လန်းရပ် | `--n-predict -1` နှင့် `limit.output` စစ် |

## $\color{red}{\text{References}}$

- [01_inkling_2_mini_local_server_setup_(server_side).md](01_inkling_2_mini_local_server_setup_(server_side).md) — server နှင့် model setup
- [01_server_app/README.md](../01_server_app/README.md) — GUI server app
- [02_link_with_vs_code_(client_side).md](02_link_with_vs_code_(client_side).md) — VS Code Copilot ချိတ်ဆက်နည်း
- [02_copilot_client_app/README.md](../02_copilot_client_app/README.md) — config GUI
- [desktop_specs.md](desktop_specs.md) — စက် specification (`192.168.1.34`)
