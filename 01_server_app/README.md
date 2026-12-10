# $\color{#00c853}{\text{Local GGUF Model Server App}}$

ဒီ Tkinter app က `llama.cpp` ရဲ့ `llama-server` ကို ဖွင့်ပေးပါတယ်။ Model ရွေးပြီး server ကို GUI ကနေ Start, Stop, Restart လုပ်နိုင်ပါတယ်။

![Local GGUF Model Server](./assets/gui_app.png)

## $\color{red}{\text{ဘာလုပ်ပေးသလဲ}}$

- `$HOME/models` အောက်က `.gguf` model တွေကို ရှာပေးတယ်။ မတွေ့ရင် `Browse…` နဲ့ ရွေးနိုင်တယ်။
- Model အလိုက် alias နဲ့ KV cache အမျိုးအစားကို သတ်မှတ်ပေးတယ်။
- Model folder ထဲမှာ `mmproj*.gguf` ရှိရင် Vision အတွက် ချိတ်ပေးတယ်။
- Server command နဲ့ live log ကို GUI ထဲမှာ ပြတယ်။
- Server အခြေအနေကို `--check` နဲ့ command line မှ စစ်နိုင်တယ်။

## $\color{red}{\text{Model မူလသတ်မှတ်ချက်များ}}$

Model တစ်ခုကို ရွေးလိုက်တဲ့အခါ အောက်ပါ default များကို သုံးပါတယ်။

| Model | Context | KV cache | Vision | Thinking |
|---|---:|---|---|---|
| Inkling 2 Mini | `256K` | `q8_0` | `mmproj` ရှိလျှင် | ဖွင့်/ပိတ်နိုင် |
| Qwen3.6-35B-A3B | `256K` | `q8_0` | `mmproj` ရှိလျှင် | ဖွင့်/ပိတ်နိုင် |
| Qwen3-Coder-30B-A3B | `256K` | `q4_0` | မရ | မရ |

Context ကို dropdown မှ `2K` မှ `1M` အထိ ရွေးနိုင်ပါတယ်။ `256K` ကျော်တဲ့ Qwen model တွေအတွက် app က Yarn RoPE scaling ကို ထည့်ပေးပါတယ်။ Context ကြီးလေလေ RAM/VRAM ပိုသုံးပြီး server ပိုနှေးနိုင်ပါတယ်။

Qwen3-Coder ရဲ့ 48 layer လုံး full attention ဖြစ်တဲ့အတွက် 12 GB VRAM ပေါ် `256K` context သုံးရာမှာ `q4_0` KV cache ကို default ထားပါတယ်။ KV cache ကို `q8_0`, `q4_0` သို့မဟုတ် `f16` အဖြစ် ပြောင်းနိုင်ပါတယ်။

## $\color{red}{\text{Server ရွေးချယ်စရာများ}}$

- `Thinking` — Inkling နဲ့ Qwen3.6 အတွက် ဖွင့်/ပိတ်နိုင်ပါတယ်။ Qwen3-Coder-Instruct မှာ thinking မပါလို့ ဒီရွေးချယ်မှုကို ပိတ်ထားပါတယ်။
- `Vision` — Model နဲ့ `mmproj` ဖိုင်က ပံ့ပိုးမှ ဖွင့်နိုင်ပါတယ်။
- `Parallel` — တစ်ပြိုင်နက် request slot `1` မှ `4` အထိ ရွေးနိုင်ပါတယ်။
- `Host`, `Port`, `Alias` — Server လိပ်စာ၊ port နဲ့ model ID ကို သတ်မှတ်ပါတယ်။ Client config ထဲက model ID ဟာ `Alias` နဲ့ တူရပါမယ်။
- `Start`, `Stop`, `Restart` — Server ကို ထိန်းချုပ်ပါတယ်။ တစ်ချိန်တည်းမှာ server တစ်ခုသာ run ပါ။

App က model တွေအတွက် `--jinja`, `--n-predict -1`, `-ngl 99`, `-fa on` နဲ့ `-cmoe --moe-cache-mib auto` ကို သတ်မှတ်ပေးပါတယ်။ CUDA 13 library ကို `LD_LIBRARY_PATH` မှတစ်ဆင့် သုံးပြီး system CUDA ကို မပြောင်းပါ။

## $\color{red}{\text{အသုံးပြုပုံ}}$

ပထမဦးစွာ [server setup guide](../README/01_inkling_2_mini_local_server_setup_(server_side).md) အတိုင်း `llama.cpp` နဲ့ model ဖိုင်တွေကို ပြင်ဆင်ပါ။ ပြီးလျှင် repo root ကနေ ဒီ command တွေကို run ပါ။

```bash
cd 01_server_app
./setup_env.sh   # ပထမအကြိမ် environment ပြင်ရန်
./run.sh         # GUI ဖွင့်ရန်
```

GUI ထဲမှာ model ရွေးပြီး `Start` ကိုနှိပ်ပါ။ Server တစ်ကြိမ်လျှင် model တစ်ခုသာ run နိုင်ပါတယ်။ VS Code သို့မဟုတ် OpenCode မှာလည်း server ပေါ် လက်ရှိ run နေတဲ့ model နဲ့ ကိုက်ညီသော entry ကို ရွေးပါ။

GUI မဖွင့်ဘဲ configuration နဲ့ server status စစ်ရန်:

```bash
./run.sh --check
```

## $\color{red}{\text{လိုအပ်သော ဖိုင်များ}}$

- `llama-server` — ပုံမှန်အားဖြင့် `$HOME/tools/inkling-llama/llama.cpp/llama-server` မှာ ရှိရမယ်။
- CUDA 13 libraries — ပုံမှန်အားဖြင့် `$HOME/tools/inkling-llama/cuda13-libs/nvidia/cu13/lib` မှာ ရှိရမယ်။
- Model files — `$HOME/models` အောက်မှာ ထားပါ။ Vision သုံးမယ်ဆိုရင် model နဲ့ `mmproj*.gguf` ကို folder တူမှာ ထားပါ။
- Python — `python3-venv` နဲ့ Tkinter လိုပါတယ်။ Ubuntu မှာ Tkinter မရှိရင် `sudo apt install python3-tk` ကို run ပါ။

## $\color{red}{\text{ဖိုင်များ}}$

- [app.py](./app.py) — Tkinter GUI နဲ့ server runner
- [requirements.txt](./requirements.txt) — Python package များ
- [setup_env.sh](./setup_env.sh) — Virtual environment ပြင်ဆင်ရန်
- [run.sh](./run.sh) — App ဖွင့်ရန်
- [assets/gui_app.png](./assets/gui_app.png) — GUI ပုံ

## $\color{red}{\text{References}}$

- [Local server setup guide](../README/01_inkling_2_mini_local_server_setup_(server_side).md)
- [Model recommendations](../README/99_recommended_models.md)
- [Inkling context size tests](../To_Learn/01_inkling_2_mini_context_size_test.md)
