# $\color{#00c853}{\text{VS Code Copilot နှင့် ချိတ်ဆက်ခြင်း}}$

Local `llama.cpp` server (`192.168.1.34:8081`) ပေါ်က **Inkling 2 Mini**၊ **Qwen3.6-35B-A3B**၊ **Qwen3-Coder-30B-A3B** ကို VS Code Copilot Chat ၏ Custom Endpoint (BYOK) ဖြင့် ချိတ်ရန်။

## $\color{red}{\text{၁။ ကြိုတင်စစ်ရန်}}$

[01_inkling_2_mini_local_server_setup_(server_side).md](01_inkling_2_mini_local_server_setup_(server_side).md) သို့မဟုတ် [01_server_app/README.md](../01_server_app/README.md) အတိုင်း server ကို `--host 0.0.0.0 --port 8081` ဖြင့် run ထားပါ။

```bash
curl http://192.168.1.34:8081/v1/models
```

`inkling-2-mini`၊ `qwen3.6-35b-a3b` သို့မဟုတ် `qwen3-coder-30b-a3b` alias ကို JSON ဖြင့် ပြန်ရရမည်။

## $\color{red}{\text{၂။ Custom Endpoint ဖွင့်ရန်}}$

1. Chat panel → model picker → **Manage Models...** (သို့မဟုတ် `Ctrl+Shift+P` → `Chat: Manage Language Models`)။
2. **Add Models** > **Custom Endpoint** ရွေးပါ။
3. Wizard ပြီးလျှင် `chatLanguageModels.json` ဖွင့်လာမည်။

## $\color{red}{\text{၃။ Model Config ထည့်ရန်}}$

`chatLanguageModels.json` ထဲ အောက်ပါ config ကို ထည့်ပြီး save လုပ်ပါ။ Server နှင့် စက်တူလျှင် `192.168.1.34` အစား `127.0.0.1` သုံးနိုင်သည်။

```json
[
  {
    "name": "Llama.cpp",
    "vendor": "customendpoint",
    "apiKey": "local",
    "apiType": "chat-completions",
    "models": [
      {
        "id": "inkling-2-mini",
        "name": "Inkling 2 Mini",
        "url": "http://192.168.1.34:8081/v1/chat/completions",
        "toolCalling": true,
        "vision": true,
        "maxInputTokens": 196608,
        "maxOutputTokens": 65536
      },
      {
        "id": "qwen3.6-35b-a3b",
        "name": "Qwen3.6-35B-A3B",
        "url": "http://192.168.1.34:8081/v1/chat/completions",
        "toolCalling": true,
        "vision": true,
        "maxInputTokens": 196608,
        "maxOutputTokens": 65536
      },
      {
        "id": "qwen3-coder-30b-a3b",
        "name": "Qwen3-Coder-30B-A3B",
        "url": "http://192.168.1.34:8081/v1/chat/completions",
        "toolCalling": true,
        "vision": false,
        "maxInputTokens": 196608,
        "maxOutputTokens": 65536
      }
    ]
  }
]
```

- `id` သည် server ၏ `--alias` နှင့် တိတိကျကျ တူရမည်။ `apiKey` သည် local server အတွက် `"local"` သာ။
- `maxInputTokens + maxOutputTokens <= 262144` (server `--ctx-size`) ဖြစ်ရမည်။ app ၏ default များသည် `256K` context + `64K` output ဖြစ်၍ `maxInputTokens` အား `196608` (`256K - 64K`) သတ်မှတ်သည်။
- `vision`: mmproj ရှိသော Inkling / Qwen3.6 တွင် `true`၊ mmproj မပါသော Qwen3-Coder တွင် `false`။

### $\color{cyan}{\text{အသုံးပြုပုံ}}$

Server တစ်ကြိမ်လျှင် model တစ်ခုသာ run နိုင်သဖြင့် model picker တွင် လက်ရှိ run နေသော entry ကို ရွေးပါ။

- **Ask** mode — ရိုးရိုးမေးခွန်းအတွက် မြန်သည်။
- **Agent** mode — file edit / tool call အတွက်။ Qwen3.6 နှင့် Qwen3-Coder ကို `--jinja` ဖြင့် run ထားပါ။

## $\color{red}{\text{၄။ ပြဿနာဖြေရှင်းနည်း}}$

| ပြဿနာ | ဖြေရှင်းနည်း |
|---|---|
| ချိတ်ဆက်မရ | server run နေမနေ၊ `--host 0.0.0.0 --port 8081` ဖြစ်မဖြစ် စစ် |
| Model error | config ၏ `id` နှင့် `--alias` တူမတူ စစ် |
| Tool call မအောင်မြင် | `--jinja` နှင့် `toolCalling: true` စစ် |
| Qwen3-Coder တွင် `<\|im_start\|>` မြင်ရ | `--jinja` ပါမပါ စစ် |
| နှေး / OOM | `--ctx-size` ကို `128K` သို့ လျှော့ပြီး `maxInputTokens: 65536` / `maxOutputTokens: 65536` သို့ လျှော့ |
| အဖြေတန်လန်းရပ် | `--n-predict -1` နှင့် `maxOutputTokens` မနည်းလွန်း စစ် |

## $\color{red}{\text{References}}$

- [01_inkling_2_mini_local_server_setup_(server_side).md](01_inkling_2_mini_local_server_setup_(server_side).md) — server နှင့် model setup
- [01_server_app/README.md](../01_server_app/README.md) — GUI server app
- [02_copilot_client_app/README.md](../02_copilot_client_app/README.md) — config GUI
- [desktop_specs.md](desktop_specs.md) — စက် specification (`192.168.1.34`)
