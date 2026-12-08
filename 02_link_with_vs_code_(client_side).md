# $\color{#00c853}{\text{VS Code Copilot နှင့် ချိတ်ဆက်ခြင်း}}$

Local `llama.cpp` server (`192.168.1.34:8081`) ပေါ်တွင် run ထားသော `Inkling 2 Mini`၊ `Ternary Bonsai 2.5 27B` နှင့် `Qwen3-Coder-30B-A3B` model များကို VS Code Copilot Chat ၏ Custom Endpoint (BYOK) ဖြင့် ချိတ်ဆက်အသုံးပြုရန်။

## $\color{red}{\text{၁။ ကြိုတင်စစ်ရန်}}$

[01_inkling_2_mini_local_server_setup_(server_side).md](01_inkling_2_mini_local_server_setup_(server_side).md) သို့မဟုတ် [01_server_app/README.md](01_server_app/README.md) အတိုင်း `llama-server` ကို `--host 0.0.0.0 --port 8081` ဖြင့် run ထားရမည်။

VS Code သုံးမည့် စက်မှ server သို့ ချိတ်ဆက်နိုင်ကြောင်း စစ်ပါ:

```bash
curl http://192.168.1.34:8081/v1/models
```

လက်ရှိ run နေသော model ၏ alias (`inkling-2-mini`၊ `bonsai-2.5-27b` သို့မဟုတ် `qwen3-coder-30b-a3b`) ကို JSON response အဖြစ် ပြန်ရရမည်။

## $\color{red}{\text{၂။ VS Code တွင် Custom Endpoint ဖွင့်ရန်}}$

1. VS Code Chat panel ကို ဖွင့်ပြီး model picker မှ **Manage Models...** ကို နှိပ်ပါ (သို့မဟုတ် Command Palette `Ctrl+Shift+P` မှ `Chat: Manage Language Models` ကို ရွေးပါ)။
2. **Add Models** > **Custom Endpoint** ကို ရွေးပါ။
3. Wizard ပြီးလျှင် VS Code က `chatLanguageModels.json` ဖိုင်ကို ဖွင့်ပေးပါမည်။

## $\color{red}{\text{၃။ Model Config ထည့်သွင်းရန်}}$

`chatLanguageModels.json` ထဲတွင် အောက်ပါ config ကို ထည့်ပြီး save လုပ်ပါ (VS Code ကို server စက်တစ်ခုတည်းပေါ်မှာ run ပါက `192.168.1.34` အစား `127.0.0.1` သုံးနိုင်သည်)။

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
        "maxInputTokens": 139264,
        "maxOutputTokens": 65536
      },
      {
        "id": "bonsai-2.5-27b",
        "name": "Ternary Bonsai 2.5 27B",
        "url": "http://192.168.1.34:8081/v1/chat/completions",
        "toolCalling": true,
        "vision": true,
        "maxInputTokens": 81920,
        "maxOutputTokens": 49152
      },
      {
        "id": "qwen3-coder-30b-a3b",
        "name": "Qwen3-Coder-30B-A3B",
        "url": "http://192.168.1.34:8081/v1/chat/completions",
        "toolCalling": true,
        "vision": false,
        "maxInputTokens": 65536,
        "maxOutputTokens": 65536
      }
    ]
  }
]
```

- `apiKey`: Local `llama-server` တွင် authentication မလိုသော်လည်း config schema အတွက် `"local"` ထည့်ထားသည်။
- `id`: `llama-server` ၏ `--alias` (`inkling-2-mini`၊ `bonsai-2.5-27b`၊ `qwen3-coder-30b-a3b`) နှင့် တိတိကျကျ တူရမည်။
- `maxInputTokens` / `maxOutputTokens`:
  - `inkling-2-mini`: Server `--ctx-size 204800` (200K) တွင် thinking + answer တန်းလန်းမရပ်စေရန် output `65536` (`64K`) နှင့် input `139264` (`136K`) ခွဲထားသည် (`139264 + 65536 = 204800`)။
  - `bonsai-2.5-27b`: Server `--ctx-size 131072` (128K) တွင် output `49152` (`48K`) ချန်ပြီး input `81920` (`80K`) ထားသည် (`81920 + 49152 = 131072`)။ `256K` (262144) သုံးလျှင် output `65536`၊ input `196608`။ `maxInputTokens + maxOutputTokens <= ctx-size` ဖြစ်ရမည်။
  - `qwen3-coder-30b-a3b`: Server `--ctx-size 131072` (128K) တွင် input `65536` (`64K`) နှင့် output `65536` (`64K`) ခွဲထားသည် (`65536 + 65536 = 131072`)။ Server တွင် `256K` (262144) သို့မဟုတ် `512K` (Yarn) သုံးလျှင် input ကို `196608` သို့မဟုတ် `393216` အထိ တိုးနိုင်သည်။
- `toolCalling` / `vision`: `--jinja` ပါဝင်၍ tool calling အတွက် `true` ထားသည်။ `vision` ကို mmproj ရှိသော Inkling နှင့် Bonsai တွင်သာ `true` ထားပြီး၊ `qwen3-coder-30b-a3b` တွင် mmproj မပါသဖြင့် `false` ဖြစ်သည် (`true` ထားလျှင် image input ပို့ပေမဲ့ server က လက်ခံမည်မဟုတ်ပါ)။

### $\color{cyan}{\text{Model ရွေးချယ်အသုံးပြုပုံ}}$

Server ဘက်တွင် တစ်ကြိမ်လျှင် model တစ်ခုသာ run နိုင်သောကြောင့် VS Code Chat model picker တွင် server ပေါ် လက်ရှိ run နေသော model (`Inkling 2 Mini`၊ `Ternary Bonsai 2.5 27B` သို့မဟုတ် `Qwen3-Coder-30B-A3B`) နှင့် ကိုက်ညီသည့် entry ကို ရွေးပါ။

- ရိုးရိုးမေးခွန်းများအတွက် **Ask** mode က prompt prefill ပိုမြန်ပြီး Inkling တွင် `--reasoning-effort none`၊ Bonsai တွင် thinking Off (instruct sampling) ထားသဖြင့် `"hi"` ကဲ့သို့ အဖြေများ ချက်ချင်းပြန်ဖြေသည်။
- File edit နှင့် tool calling အတွက် **Agent** mode ကို သုံးနိုင်ပြီး `--jinja` နှင့် anti-loop sampling ပါသော `Ternary Bonsai 2.5 27B` က SWE-bench 75.6 / Terminal-Bench 60.1 ဖြင့် agentic task တွင် ပိုတည်ငြိမ်သည်။
- `Qwen3-Coder-30B-A3B` သည် coding သီးသန့် MoE ဖြစ်ပြီး thinking မပါသဖြင့် response သည်ချက်ချင်း (thinking tokens မပေးရပါ) ထွက်လာသည်။ `min_p` default မကျပ်စေရန် server ဘက်တွင် `--min-p 0.0` ထားထားပြီး၊ Agent mode ဖြင့် file edit/tool call လုပ်နိုင်သည်။

## $\color{red}{\text{၄။ စမ်းသပ်ရန်နှင့် ပြဿနာဖြေရှင်းနည်း}}$

VS Code Chat တွင် ရွေးထားသော model ဖြင့် စာတိုတစ်ကြောင်း ပို့စမ်းပါ။

| ပြဿနာ | ဖြေရှင်းနည်း |
|---|---|
| ချိတ်ဆက်မရ (`Connection refused` / timeout) | Server run နေမနေနှင့် `--host 0.0.0.0 --port 8081` ဖြစ်မဖြစ် စစ်ပါ (`curl http://192.168.1.34:8081/v1/models`) |
| Model error သို့မဟုတ် response မထွက် | VS Code config ထဲက `id` နှင့် server တွင် လက်ရှိ run နေသော `--alias` တူမတူ စစ်ပါ |
| Tool call / file edit မအောင်မြင် | `Ternary Bonsai 2.5` / `Qwen3-Coder` ကို `--jinja` ဖြင့် run ထားမထားနှင့် `toolCalling: true` စစ်ပါ |
| Qwen3-Coder တွင် `<\|im_start\|>` များ မြင်ရ | Server ဘက်တွင် `--jinja` ပါမပါ စစ် (chat template မပါလျှင် `--chat-template-file` လိုအပ်) |
| Context ကြီး၍ နှေးခြင်း သို့မဟုတ် OOM | Server `--ctx-size` ကို `200K` (`204800`) သို့ လျှော့ပြီး JSON ထဲက `maxInputTokens` ကိုပါ လိုက်လျှော့ပါ |
| အဖြေတန်းလန်းရပ်သွားခြင်း | Server တွင် `--n-predict -1` ဖြစ်မဖြစ်နှင့် VS Code JSON ထဲက `maxOutputTokens` (`2048` ကဲ့သို့ နည်းမနေရန်) စစ်ပါ |

## $\color{red}{\text{References}}$

- [01_inkling_2_mini_local_server_setup_(server_side).md](01_inkling_2_mini_local_server_setup_(server_side).md) — Local `llama.cpp` server နှင့် model setup (Inkling / Bonsai / Qwen3-Coder)
- [01_server_app/README.md](01_server_app/README.md) — Local GGUF Model Server GUI app
- [02_client_app/README.md](02_client_app/README.md) — Client config GUI (model team သုံးခု)
- [desktop_specs.md](desktop_specs.md) — စက် specification (`192.168.1.34`)

