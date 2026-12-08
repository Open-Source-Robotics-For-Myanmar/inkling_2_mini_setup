# $\color{#00c853}{\text{VS Code Copilot Client Config App}}$

`app.py` သည် [01_server_app/app.py](../01_server_app/app.py) နှင့် ဒီဇိုင်းတူညီပြီး local `llama.cpp` server (`192.168.1.34:8081`) ကို VS Code Copilot `chatLanguageModels.json` နှင့် ချိတ်ဆက်ရန် Tkinter GUI configurator ဖြစ်သည်။

![VS Code Copilot Client Config](./assets/client_app.png)

## $\color{red}{\text{အဓိက လုပ်ဆောင်ချက်များ}}$

- **Dropdown Settings**: `Model` (`Inkling 2 Mini` / `Ternary Bonsai 2.5 27B` / `Qwen3-Coder-30B-A3B`)၊ `Context Size` (`2K` မှ `1M`)၊ `Max Output` (`2048`–`524288`)၊ `toolCalling` (`true`/`false`)၊ `vision` (`true`/`false`) နှင့် `apiType` (`chat-completions`/`responses`/`messages`) တို့ကို ရွေးချယ်နိုင်သည်။
- **Colored Action Buttons**:
  - `▶ Save to VS Code`: `~/.config/Code/User/chatLanguageModels.json` (သို့ ရွေးချယ်ထားသော JSON ဖိုင်) ထဲသို့ config ကို တိုက်ရိုက်သိမ်းပေးသည်။
  - `↻ Check Server`: `GET /v1/models` ကို စစ်ဆေးပြီး server ပေါ် run နေသော model ကို status badge တွင် ပြသသည်။
  - `↺ Reset Ctx Size`: ရွေးထားသော model ၏ `Context Size` နှင့် `Max Output` ကို မူလ default (`Inkling` `200K`/`64K`၊ `Bonsai 2.5` `128K`/`48K`၊ `Qwen3-Coder` `128K`/`64K`) သို့ ပြန်ချိန်ပေးသည်။
  - `Copy JSON` / `Preview JSON` / `Clear Log`: JSON config ကူးယူခြင်းနှင့် Log console ရှင်းလင်းခြင်း။
- **Context Token Usage**: `llama-server /slots` မှ active slot များထဲ usage အများဆုံးရှိသော slot ကို ၎င်း၏ context capacity နှင့် နှိုင်းပြီး progress bar ပြသည်။ Server က prompt token count မပေးလျှင် generated token အရေအတွက်ကို lower bound အဖြစ် `≥` ဖြင့်ပြသည်။ Idle ဖြစ်ချိန်တွင် `0` ပြသည်။ 10 စက္ကန့်တိုင်း update လုပ်သည်။ `/slots` မရနိုင်သော server တွင် usage မပြနိုင်ပါ။

## $\color{red}{\text{အသုံးပြုပုံ}}$

```bash
cd 02_client_app
./setup_env.sh   # ပထမအကြိမ် environment နှင့် Tkinter စစ်ရန်
./run.sh --check # JSON preview နှင့် server status CLI မှ စစ်ရန်
./run.sh         # GUI ဖွင့်ရန်
```

Linux တွင် Tkinter မရှိပါက `sudo apt install python3-tk` ဖြင့် install လုပ်ပါ။ `requirements.txt` တွင် third-party PyPI dependency မရှိပါ။

## $\color{red}{\text{References}}$

- [client_app/app.py](app.py) — VS Code Copilot Client Config GUI
- [../02_link_with_vs_code_(client_side).md](../02_link_with_vs_code_(client_side).md) — VS Code `chatLanguageModels.json` ချိတ်ဆက်နည်း
- [../01_server_app/README.md](../01_server_app/README.md) — Local GGUF Model Server GUI app
