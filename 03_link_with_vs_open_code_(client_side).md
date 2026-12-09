# $\color{#00c853}{\text{OpenCode နှင့် ချိတ်ဆက်ခြင်း}}$

Local `llama.cpp` server (`192.168.1.34:8081`) ပေါ်တွင် run ထားသော `Inkling 2 Mini`၊ `Qwen3.6-35B-A3B` နှင့် `Qwen3-Coder-30B-A3B` model များကို OpenCode တိုးချဲ့နိုင်သော OpenAI-compatible provider ဖြင့် ချိတ်ဆက်အသုံးပြုရန်။

## $\color{red}{\text{၁။ ကြိုတင်စစ်ရန်}}$

[01_inkling_2_mini_local_server_setup_(server_side).md](01_inkling_2_mini_local_server_setup_(server_side).md) သို့မဟုတ် [01_server_app/README.md](01_server_app/README.md) အတိုင်း `llama-server` ကို `--host 0.0.0.0 --port 8081` ဖြင့် run ထားရမည်။

OpenCode သုံးမည့် စက်မှ server သို့ ချိတ်ဆက်နိုင်ကြောင်း စစ်ပါ:

```bash
curl http://192.168.1.34:8081/v1/models
```

လက်ရှိ run နေသော model အတွက် `inkling-2-mini`၊ `qwen3.6-35b-a3b` သို့မဟုတ် `qwen3-coder-30b-a3b` alias ကို JSON response တွင် မြင်ရမည်။

OpenCode v2 ကို GitHub stable release `v2.4.6` ဖြင့် lock လုပ်ပြီး official v2 installer ဖြင့် install လုပ်ပါ:

```bash
curl -fsSL https://opencode.ai/v2/install | bash -s -- --version 2.4.6
opencode --version
# opencode v2.4.6
```

`--version 2.4.6` သည် random/latest release မဖြစ်စေဘဲ stable version တစ်ခုကို ပြန်လည်အတည်တကျ install လုပ်နိုင်သည်။ နောက်ပိုင်း stable release ကို update လုပ်ချင်ပါက `2.4.6` ကို ပြင်ပြီး တစ်ခါ ထပ် run ရမည်။

## $\color{red}{\text{၂။ OpenCode Config ဖိုင် ဖွင့်ရန်}}$

OpenCode က user-wide config ကို `~/.config/opencode/opencode.jsonc` နှင့် project-specific config ကို project root ရှိ `opencode.jsonc` တွင် ဖတ်သည်။ အသုံးပြုရလွယ်သော ဥပမာမှာ user-wide config ဖြစ်သည်:

```bash
mkdir -p ~/.config/opencode
vim ~/.config/opencode/opencode.jsonc
```

Project အတွင်းတွင်သာသုံးလိုလျှင် project root မှာ `opencode.jsonc` ဖန်တီးပါ။ Config locations အကြောင်း [OpenCode config documentation](https://opencode.ai/docs/config/) တွင်ကြည့်နိုင်သည်။

## $\color{red}{\text{၃။ llama.cpp Provider ထည့်သွင်းရန်}}$

အောက်ပါ config ကို `~/.config/opencode/opencode.jsonc` သို့မဟုတ် project root ရှိ `opencode.jsonc` ထဲတွင် ထည့်ပါ။ OpenCode ကို server စက်တစ်ခုတည်းပေါ်တွင် run ပါက `192.168.1.34` အစား `127.0.0.1` သုံးနိုင်သည်။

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

- `model`: OpenCode အတွက် default model ကို `llama-cpp/inkling-2-mini` ပုံစံဖြင့် သတ်မှတ်သည်။
- `modelID`: `llama-server` ရှိ `--alias` နှင့် တိတိကျကျ တူရမည်။
- `settings.baseURL`: llama.cpp OpenAI-compatible API base ဖြစ်သော `/v1` အထိ ထည့်ပါ။
- `capabilities.tools`: `--jinja` ဖြင့် tool calling run ထားသော model များတွင် `true` သုံးသည်။
- `input`: mmproj ပေါင်းထည့်ထားသော Inkling နှင့် Qwen3.6 တွင် `"image"` ထည့်နိုင်သည်။ mmproj မပါသော Qwen3-Coder တွင် `"text"` သာ ထားသည်။
- `limit.input + limit.output <= limit.context` ဖြစ်ရမည်။

## $\color{red}{\text{၄။ OpenCode တွင် Model ရွေးချယ်အသုံးပြုပုံ}}$

Project directory ထဲသို့ဝင်ပြီး OpenCode ကို ဖွင့်ပါ:

```bash
cd /path/to/your/project
opencode
```

TUI အတွင်း `/models` သို့ရိုက်ပြီး `llama-cpp/inkling-2-mini`၊ `llama-cpp/qwen3.6-35b-a3b` သို့မဟုတ် `llama-cpp/qwen3-coder-30b-a3b` ကို ရွေးပါ။

တစ်ကြိမ်တည်းသော prompt အတွက်:

```bash
opencode run --model llama-cpp/inkling-2-mini "Repository ကို အနှစ်ချုပ်ပြပါ"
```

Server ဘက်တွင် တစ်ကြိမ်လျှင် model တစ်ခုသာ run နိုင်သဖြင့် `/models` မှ ရွေးထားသော entry သည် server ပေါ် လက်ရှိ run နေသော `--alias` နှင့် တူရမည်။

- ရိုးရိုးမေးခွန်းများအတွက် Inkling ကို `--reasoning-effort none` ရှိသော server mode ဖြင့် သုံးနိုင်သည်။
- File edit နှင့် tool calling အတွက် `Qwen3.6-35B-A3B` ကို `--jinja` နှင့် run ထားလျှင် agentic task တွင် ပိုတည်ငြိမ်သည်။
- `Qwen3-Coder-30B-A3B` ကို coding task နှင့် tool call အတွက် သုံးနိုင်သည်။ `--jinja` နဲ့ chat template မပါလျှင် `<|im_start|>` tokenများ ထွက်လာနိုင်သည်။

## $\color{red}{\text{၅။ စမ်းသပ်ရန်နှင့် ပြဿနာဖြေရှင်းနည်း}}$

OpenCode တွင် prompt အနည်းငယ်ပို့ပြီး tool/file access ပုံမှန်အလုပ်လုပ်မလုပ် စမ်းပါ။

| ပြဿနာ | ဖြေရှင်းနည်း |
|---|---|
| ချိတ်ဆက်မရ (`Connection refused` / timeout) | `llama-server` run နေမနေနှင့် `--host 0.0.0.0 --port 8081` ဖြစ်မဖြစ် စစ်ပါ။ `curl http://192.168.1.34:8081/v1/models` ဖြင့် စစ်ပါ |
| Model မတွေ့ဘူး | `~/.config/opencode/opencode.jsonc` နဲ့ project `opencode.jsonc` သက်ဆိုင်ရာ config နဲ့ `package`၊ `providers.llama-cpp.models` entry များကို စစ်ပါ။ `/models` ထပ်ဖွင့်ပါ |
| Model error သို့မဟုတ် response မထွက် | Config ထဲက `modelID` နှင့် server လက်ရှိ run နေသော `--alias` တူမတူ စစ်ပါ |
| Tool call / file edit မအောင်မြင် | Server ကို `--jinja` ဖြင့် run ထားမထားနှင့် config ထဲ `capabilities.tools: true` ဖြစ်မဖြစ် စစ်ပါ |
| Qwen3-Coder တွင် `<\|im_start\|>` များ မြင်ရ | Server ဘက်တွင် `--jinja` ပါမပါနှင့် chat template ကို config မပါဘဲ လက်ခံနိုင်မလုပ်စစ်ပါ |
| Context ကြီး၍ နှေးခြင်း သို့မဟုတ် OOM | Server `--ctx-size` ကို `128K` (`131072`) သို့ လျှော့ပြီး config ရှိ `limit.context`၊ `limit.input`၊ `limit.output` ကိုပါ လျှော့ပါ |
| အဖြေတန်းလန်းရပ်သွားခြင်း | Server တွင် `--n-predict -1` ဖြစ်မဖြစ်နှင့် `limit.output` များသင့်တော်မတော် စစ်ပါ |

## $\color{red}{\text{References}}$

- [01_inkling_2_mini_local_server_setup_(server_side).md](01_inkling_2_mini_local_server_setup_(server_side).md) — Local `llama.cpp` server နှင့် model setup (Inkling / Qwen3.6 / Qwen3-Coder)
- [01_server_app/README.md](01_server_app/README.md) — Local GGUF Model Server GUI app
- [02_link_with_vs_code_(client_side).md](02_link_with_vs_code_(client_side).md) — VS Code Copilot ချိတ်ဆက်နည်း
- [02_client_app/README.md](02_client_app/README.md) — Client config GUI
- [desktop_specs.md](desktop_specs.md) — စက် specification (`192.168.1.34`)
