# $\color{#00c853}{\text{VS Code Copilot နှင့် ချိတ်ဆက်ခြင်း}}$

Local `llama.cpp` server (`192.168.1.34:8081`) ပေါ်တွင် run ထားသော `Inkling 2 Mini` နှင့် `Qwen3-VL-4B-Instruct` model များကို VS Code Copilot Chat ၏ Custom Endpoint (BYOK) ဖြင့် ချိတ်ဆက်အသုံးပြုရန်။

## $\color{red}{\text{၁။ ကြိုတင်စစ်ရန်}}$

[01_inkling_2_mini_local_server_setup.md](01_inkling_2_mini_local_server_setup.md) သို့မဟုတ် [server_app/README.md](server_app/README.md) အတိုင်း `llama-server` ကို `--host 0.0.0.0 --port 8081` ဖြင့် run ထားရမည်။

VS Code သုံးမည့် စက်မှ server သို့ ချိတ်ဆက်နိုင်ကြောင်း စစ်ပါ:

```bash
curl http://192.168.1.34:8081/v1/models
```

လက်ရှိ run နေသော model ၏ alias (`inkling-2-mini` သို့မဟုတ် `qwen3vl-4b-instruct`) ကို JSON response အဖြစ် ပြန်ရရမည်။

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
        "maxInputTokens": 65536,
        "maxOutputTokens": 65536
      },
      {
        "id": "qwen3vl-4b-instruct",
        "name": "Qwen3 VL 4B Instruct",
        "url": "http://192.168.1.34:8081/v1/chat/completions",
        "toolCalling": true,
        "vision": true,
        "maxInputTokens": 344064,
        "maxOutputTokens": 65536
      }
    ]
  }
]
```

- `apiKey`: Local `llama-server` တွင် authentication မလိုသော်လည်း config schema အတွက် `"local"` ထည့်ထားသည်။
- `id`: `llama-server` ၏ `--alias` (`inkling-2-mini`၊ `qwen3vl-4b-instruct`) နှင့် တိတိကျကျ တူရမည်။
- `maxInputTokens` / `maxOutputTokens`:
  - `inkling-2-mini`: Server `--ctx-size 131072` (128K) တွင် thinking + answer တန်းလန်းမရပ်စေရန် output `65536` (`64K`) နှင့် input `65536` (`64K`) ခွဲထားသည် (`65536 + 65536 = 131072`)။
  - `qwen3vl-4b-instruct`: Server `--ctx-size 409600` (400K) မှ output `65536` (`64K`) ချန်ပြီး input `344064` (`336K`) ထားသည်။ Server ဘက်တွင် `256K` (`262144`) သို့ လျှော့ပါက `maxInputTokens` ကိုလည်း လိုက်လျှော့ပါ (`maxInputTokens + maxOutputTokens <= ctx-size`)။
- `toolCalling` / `vision`: နှစ်မျိုးလုံး `mmproj` ချိတ်ထားပြီး tool calling (`Qwen3-VL` တွင် `--jinja`) ပါဝင်၍ `true` ထားသည်။

### $\color{cyan}{\text{Model ရွေးချယ်အသုံးပြုပုံ}}$

Server ဘက်တွင် တစ်ကြိမ်လျှင် model တစ်ခုသာ run နိုင်သောကြောင့် VS Code Chat model picker တွင် server ပေါ် လက်ရှိ run နေသော model (`Inkling 2 Mini` သို့မဟုတ် `Qwen3 VL 4B Instruct`) နှင့် ကိုက်ညီသည့် entry ကို ရွေးပါ။

- ရိုးရိုးမေးခွန်းများအတွက် **Ask** mode က prompt prefill ပိုမြန်သည်။
- File edit နှင့် tool calling အတွက် **Agent** mode ကို သုံးနိုင်ပြီး `--jinja` ပါသော `Qwen3 VL 4B Instruct` က ပိုသင့်တော်သည်။

## $\color{red}{\text{၄။ စမ်းသပ်ရန်နှင့် ပြဿနာဖြေရှင်းနည်း}}$

VS Code Chat တွင် ရွေးထားသော model ဖြင့် စာတိုတစ်ကြောင်း ပို့စမ်းပါ။

| ပြဿနာ | ဖြေရှင်းနည်း |
|---|---|
| ချိတ်ဆက်မရ (`Connection refused` / timeout) | Server run နေမနေနှင့် `--host 0.0.0.0 --port 8081` ဖြစ်မဖြစ် စစ်ပါ (`curl http://192.168.1.34:8081/v1/models`) |
| Model error သို့မဟုတ် response မထွက် | VS Code config ထဲက `id` နှင့် server တွင် လက်ရှိ run နေသော `--alias` တူမတူ စစ်ပါ |
| Tool call / file edit မအောင်မြင် | `Qwen3-VL` ကို `--jinja` ဖြင့် run ထားမထားနှင့် `toolCalling: true` စစ်ပါ |
| Context ကြီး၍ နှေးခြင်း သို့မဟုတ် OOM | Server `--ctx-size` ကို `256K` (`262144`) သို့ လျှော့ပြီး JSON ထဲက `maxInputTokens` ကိုပါ လိုက်လျှော့ပါ |
| အဖြေတန်းလန်းရပ်သွားခြင်း | Server တွင် `--n-predict -1` ဖြစ်မဖြစ်နှင့် VS Code JSON ထဲက `maxOutputTokens` (`2048` ကဲ့သို့ နည်းမနေရန်) စစ်ပါ |

## $\color{red}{\text{References}}$

- [01_inkling_2_mini_local_server_setup.md](01_inkling_2_mini_local_server_setup.md) — Local `llama.cpp` server နှင့် model setup
- [server_app/README.md](server_app/README.md) — Local GGUF Model Server GUI app
- [desktop_specs.md](desktop_specs.md) — စက် specification (`192.168.1.34`)

