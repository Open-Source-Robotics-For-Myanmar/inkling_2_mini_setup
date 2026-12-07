# $\color{#00c853}{\text{Local GGUF Model Server App}}$

`llama.cpp` CUDA 13 server ပေါ်က GGUF model များကို **Calm Dark Sage** အရောင်ဖြင့် ရိုးရှင်းစွာ run နိုင်သော single-file Tkinter application ([app.py](./app.py)) ဖြစ်သည်။

![Local GGUF Model Server](./assets/gui_app.png)

## $\color{red}{\text{အဓိက လုပ်ဆောင်ချက်များ}}$

- **Model ရွေးချယ်မှု (`.gguf`)**: `$HOME/models` အောက်ရှိ `.gguf` model များကို အလိုအလျောက် ရှာပေးပြီး dropdown သို့မဟုတ် `Browse…` ဖြင့် ရွေးချယ်နိုင်သည်။ Model ရွေးချယ်မှုအလိုက် server alias နှင့် context default ပြောင်းပေးသည် (Inkling `128K`, Qwen3-VL-4B `400K`)။ Qwen3-VL ရဲ့ `mmproj` ကို folder တူမှာထားပါက Vision အတွက် အလိုအလျောက်ချိတ်ပေးသည်။ Qwen3-VL ၏ native context က `256K` ဖြစ်ပြီး `400K` ကို YaRN scaling ဖြင့်စမ်းသပ်အသုံးပြုသည်; OOM ဖြစ်ပါက context ကိုလျှော့ပါ။
- **Context Size Dropdown (`2K` မှ `1M`)**: Inkling အတွက် default သည် `128K (131072)` ဖြစ်ပြီး Qwen3-VL-4B အတွက် `400K (409600)` နှင့် `--jinja` သုံးပြီး VS Code tool call/file-edit payload ကို ကိုင်တွယ်စေသည်။ နှစ်မျိုးလုံး `--n-predict -1` နှင့် `--ubatch-size 512` ကိုသုံးသည်။ Inkling တွင် `-cmoe`၊ Qwen3-VL တွင် `--no-kv-offload` ကိုသုံးပြီး model နှစ်ခုစလုံးကို GPU ပေါ်တင်ရန် `-ngl 99 -fa` သတ်မှတ်ထားသည်။ KV cache type ကို UI မှ `q8_0`, `q4_0` သို့မဟုတ် `f16` ရွေးနိုင်သည်။
- **ရိုးရှင်းသော ထိန်းချုပ်မှု**: လိုအပ်သော KV Cache (`q8_0` / `q4_0` / `f16`)၊ Host၊ Port၊ Alias၊ `Start` / `Stop` / `Restart` နှင့် Live Log console သာ ပါဝင်သည်။ `--slot-save-path` ကို `~/tools/inkling-llama/slots` အဖြစ် သတ်မှတ်ပြီး မရှိသေးလျှင် အလိုအလျောက် ဖန်တီးပေးသည်။

## $\color{red}{\text{အသုံးပြုပုံ}}$

Qwen ကိုသုံးလိုလျှင် [setup guide](../01_inkling_2_mini_local_server_setup.md) မှာ model ကို `$HOME/models` သို့ download လုပ်ပြီး dropdown ကနေရွေးပါ။ GUI မှာ တစ်ကြိမ်လျှင် model တစ်ခုသာ run နိုင်သည်။ VS Code မှာလည်း server ပေါ် လက်ရှိ run နေသော model နဲ့ ကိုက်ညီသည့် model entry ကိုရွေးပါ။

```bash
cd /home/mr_robot/Desktop/Git/inkling_2_mini_setup/server_app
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

- [../01_inkling_2_mini_local_server_setup.md](../01_inkling_2_mini_local_server_setup.md)
- [../To_Learn/01_inkling_2_mini_context_size_test.md](../To_Learn/01_inkling_2_mini_context_size_test.md)
