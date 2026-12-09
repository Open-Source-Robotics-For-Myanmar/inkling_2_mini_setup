# $\color{#00c853}{\text{OpenCode Client Config App}}$

`app.py` သည် [01_server_app/app.py](../01_server_app/app.py) နှင့် ဒီဇိုင်းတူ Tkinter GUI ဖြစ်ပြီး local `llama.cpp` server (`192.168.1.34:8081`) ကို OpenCode ၏ OpenAI-compatible provider (`opencode.jsonc`) နှင့် ချိတ်ရန်။

![OpenCode Client Config](./assets/client_app.png)

## $\color{red}{\text{အဓိက လုပ်ဆောင်ချက်များ}}$

- **Dropdown Settings**: `Model` (`Inkling 2 Mini` / `Qwen3.6-35B-A3B` / `Qwen3-Coder-30B-A3B`), `Context Size` (`2K` မှ `1M`), `Max Output` (`2048`–`524288`), `tools` (`true`/`false`) နှင့် `input` (`text` / `text,image`)။
- **Colored Action Buttons**:
  - `▶ Save to OpenCode`: `~/.config/opencode/opencode.jsonc` (သို့မဟုတ် ရွေးထားသော ဖိုင်) ထဲသို့ `providers.llama-cpp` entry ကို merge လုပ်ပြီး သိမ်းသည်။ ရှိပြီးသား provider/model များ မပျက်ပါ ("JSONC comment ပါဖိုင်ကိုပါ parse လုပ်နိုင်သည်)।
  - `↻ Check Server`: `GET /v1/models` ဖြင့် server ပေါ် run နေသော model ကို status badge တွင် ပြသည်။
  - `↺ Reset Ctx Size`: ရွေးထားသော model ရဲ့ `Context Size`/`Max Output` ကို default (`256K`/`64K`) သို့ ပြန်ချိန်သည်။
  - `Copy JSON` / `Preview JSON` / `Clear Log`: config ကူးယူခြင်းနှင့် log ရှင်းလင်းခြင်း။
- **Existing Config Reuse**: ဖိုင်ရှိပြီးသားဆိုလျှင် ဖွင့်ချိန်တွင် `baseURL` နှင့် provider key/name ကို အလိုအလျောက် ပြန်ဖတ်သည်။
- **Context Token Usage**: `llama-server /slots` မှ busy slot ကို context capacity နှင့် နှိုင်းပြီး progress bar ပြသည် (10 စက္ကန့်တိုင်း update)။

## $\color{red}{\text{အသုံးပြုပုံ}}$

```bash
cd 03_opencode_client_app
./setup_env.sh   # ပထမအကြိမ် environment နှင့် Tkinter စစ်ရန်
./run.sh --check # opencode.jsonc preview နှင့် server status CLI မှ စစ်ရန်
./run.sh         # GUI ဖွင့်ရန်
```

Linux တွင် Tkinter မရှိပါက `sudo apt install python3-tk` ဖြင့် install လုပ်ပါ။ `requirements.txt` တွင် third-party PyPI dependency မရှိပါ။

## $\color{red}{\text{References}}$

- [app.py](app.py) — OpenCode Client Config GUI
- [../03_link_with_vs_open_code_(client_side).md](../03_link_with_vs_open_code_(client_side).md) — `opencode.jsonc` ချိတ်ဆက်နည်း
- [../01_server_app/README.md](../01_server_app/README.md) — Local GGUF Model Server GUI app
