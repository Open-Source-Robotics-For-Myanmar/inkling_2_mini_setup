# $\color{#00c853}{\text{Local GGUF Model Server App}}$

`llama.cpp` CUDA 13 server ပေါ်က GGUF model များကို **Calm Dark Sage** အရောင်ဖြင့် ရိုးရှင်းစွာ run နိုင်သော single-file Tkinter application ([app.py](./app.py)) ဖြစ်သည်။

![Local GGUF Model Server](./assets/gui_app.png)

## $\color{red}{\text{အဓိက လုပ်ဆောင်ချက်များ}}$

- **Model ရွေးချယ်မှု (`.gguf`)**: `$HOME/models` အောက်ရှိ `.gguf` model များကို အလိုအလျောက် ရှာပေးပြီး dropdown သို့မဟုတ် `Browse…` ဖြင့် ရွေးချယ်နိုင်သည်။ Model ရွေးချယ်မှုအလိုက် server alias၊ context နှင့် KV cache default ပြောင်းပေးသည် (Inkling `256K` / `q8_0`, Qwen3.6-35B-A3B `256K` / `q8_0`, Qwen3-Coder-30B-A3B `256K` / `q4_0` (native `256K`, Yarn ဖြင့် `1M`။ `256K` ကျော်လျှင် `--rope-scaling yarn` အလိုအလျောက်ထည့်ပေးသည်))။ `mmproj` ကို folder တူမှာထားပါက Vision အတွက် အလိုအလျောက်ချိတ်ပေးပြီး VRAM ချောင်စေရန် `--no-mmproj-offload` သုံးသည်။ `mmproj` ဖိုင်သည် `mmproj*.gguf` အမည်ဖြင့်သာ ရှိရမည် (Qwen3-Coder တွင် mmproj မရှိသဖြင့် Vision checkbox အလိုအလျောက် off ဖြစ်သည်)။
- **Context Size Dropdown (`2K` မှ `1M`)**: Inkling အတွက် default သည် `256K (262144)` (`--ubatch-size 256`, `-cmoe --moe-cache-mib auto`, `--reasoning-effort none`, Unsloth sampling & anti-loop `--temp 1.0 --top-p 1.0 --top-k 0 --min-p 0.0 --presence-penalty 0.5 --repeat-penalty 1.0`) ဖြစ်ပြီး Qwen3.6-35B-A3B အတွက် `256K (262144)` (`--ubatch-size 512`, `-cmoe --moe-cache-mib auto`, thinking Off ဆိုလျှင် instruct sampling `--temp 0.7 --top-p 0.8 --top-k 20 --presence-penalty 1.5`၊ On ဆိုလျှင် `--temp 1.0 --top-p 0.95 --presence-penalty 1.5` နှင့် `--chat-template-kwargs '{"enable_thinking": true/false}'`) ကိုသုံးသည်။ Qwen3-Coder-30B-A3B အတွက် `256K (262144)` (`--ubatch-size 512`, `-cmoe --moe-cache-mib auto`, `-ctk q4_0 -ctv q4_0`, `--temp 0.7 --top-p 0.8 --top-k 20 --min-p 0.0 --repeat-penalty 1.05`) ကိုသုံးသည် — 48 layer လုံး full attention ဖြစ်လို့ KV cache ကို `q4_0` ထားမှ 12 GB ထဲ ဆံ့သည်။ သုံးမျိုးလုံး `--jinja` နှင့် `--n-predict -1` သုံးပြီး GPU ပေါ်တင်ရန် `-ngl 99 -fa on` သတ်မှတ်ထားသည်။ KV cache type ကို UI မှ `q8_0`, `q4_0` သို့မဟုတ် `f16` ရွေးနိုင်သည်။
- **ရိုးရှင်းသော ထိန်းချုပ်မှု**: `KV Cache` (`q8_0` / `q4_0` / `f16`)၊ `Thinking` On/Off toggle (default Off: Inkling `none` / Qwen3.6 instruct sampling၊ On ဖွင့်လျှင် Inkling `low` / Qwen3.6 thinking sampling `--temp 1.0 --top-p 0.95` + `enable_thinking: true`။ Qwen3-Coder-Instruct တွင် thinking မပါသဖြင့် toggle ကို disabled ထားသည်)၊ `Vision` toggle၊ `Parallel` (`1`–`4`, default `1`), Host၊ Port၊ Alias၊ `Start` / `Stop` / `Restart` နှင့် Live Log console ပါဝင်သည်။ `--slot-save-path` ကို `~/tools/inkling-llama/slots` အဖြစ် သတ်မှတ်ပြီး မရှိသေးလျှင် အလိုအလျောက် ဖန်တီးပေးသည်။

## $\color{red}{\text{အသုံးပြုပုံ}}$

Model ကို သုံးလိုလျှင် [setup guide](../README/01_inkling_2_mini_local_server_setup_(server_side).md) မှာ model ကို `$HOME/models` သို့ download လုပ်ပြီး dropdown ကနေရွေးပါ။ Inkling 2 Mini၊ Qwen3.6-35B-A3B နှင့် Qwen3-Coder-30B-A3B-Instruct သုံးခုလုံးကို dropdown တွင် ရှာတွေ့ပါမည်။ GUI မှာ တစ်ကြိမ်လျှင် model တစ်ခုသာ run နိုင်သည်။ VS Code မှာလည်း server ပေါ် လက်ရှိ run နေသော model နဲ့ ကိုက်ညီသည့် model entry ကိုရွေးပါ။

```bash
cd /home/hmue_gyi/Desktop/Git/inkling_2_mini_setup/01_server_app
./setup_env.sh   # ပထမအကြိမ် .venv နှင့် requirements.txt စစ်ရန်
./run.sh         # GUI ဖွင့်ရန်
```

CLI စစ်ဆေးရန်-

```bash
./run.sh --check
```

## $\color{red}{\text{ဖိုင်ဖွဲ့စည်းပုံ}}$

- [app.py](./app.py) — Self-contained Tkinter GUI နှင့် `llama-server` runner (အခြား local module မလိုပါ)
- [requirements.txt](./requirements.txt) — Pinned dependencies (`psutil==7.2.2`, `requests==2.34.2`)
- [setup_env.sh](./setup_env.sh) နှင့် [run.sh](./run.sh) — `.venv` တည်ဆောက်ရန်နှင့် app ဖွင့်ရန် scripts
- [assets/gui_app.png](./assets/gui_app.png) — Application UI ပုံ

## $\color{red}{\text{References}}$

References:

- [../README/01_inkling_2_mini_local_server_setup_(server_side).md](../README/01_inkling_2_mini_local_server_setup_(server_side).md)
- [../README/99_recommended_models.md](../README/99_recommended_models.md)
- [../To_Learn/01_inkling_2_mini_context_size_test.md](../To_Learn/01_inkling_2_mini_context_size_test.md)
