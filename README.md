<div align="center">

# $\color{#00c853}{\text{Inkling 2 Mini Local Setup — llama.cpp + Coding Agents}}$

**A local coding agent that writes, builds and tests ROS 2 packages and nodes.**

![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue)
![Models](https://img.shields.io/badge/models-Inkling%202%20Mini%20%7C%20Qwen3.6%2F3--Coder-purple)
![Quant](https://img.shields.io/badge/GGUF-llama.cpp-lightgrey)
![Clients](https://img.shields.io/badge/clients-VS%20Code%20Copilot%20%7C%20OpenCode-blueviolet)

[Model ရွေးချယ်မှု](#model-selection) · [Quick Start](#quick-start) · [Client GUI](#client-gui) · [Time Logs](#task-time-logs)

</div>

RTX 3060 (12 GB) + 64 GB RAM ရှိသော Ubuntu 22.04 desktop တစ်လုံးပေါ်မှာ open-weight coding model များ (**Inkling 2 Mini**, **Qwen3.6-35B-A3B**, **Qwen3-Coder-30B-A3B-Instruct**) ကို `llama.cpp` ဖြင့် local server အဖြစ် run ပြီး **VS Code Copilot** နှင့် **OpenCode** တို့မှ OpenAI-compatible endpoint အနေဖြင့် ချိတ်သုံးရန် repository ဖြစ်သည်။

Cloud API မလိုပါ။ Model ဖိုင် GGUF များကို disk ပေါ်တွင်ထားပြီး GPU + RAM hybrid offload (`-cmoe --moe-cache-mib auto`) ဖြင့် 12 GB VRAM ထဲမှာ ဖွင့်နိုင်သည့် quant များကိုသာ အသုံးပြုထားသည်။

![llama.cpp server running](./assets/server.png)

> ပုံတွင် `llama-server` က `~20–40 tok/s` prompt eval နှင့် `~13 tok/s` generation ဖြင့် slot အများ အလှည့်ကျ လုပ်ဆောင်နေသည်ကို တွေ့ရသည်။

## $\color{red}{\text{ဤ Repo က ဘာတွေ လုပ်ပေးသလဲ}}$

| အပိုင်း | ဘာလဲ | ဘယ်မှာ |
|---|---|---|
| Local server (CLI) | `llama.cpp` CUDA 13 build နှင့် model သုံးခုအတွက် run command များ | `README/01_...server_side.md` |
| Local server (GUI) | Model ရွေး၊ context/KV/vision/thinking ချိန်၊ Start/Stop နှိပ်ရုံဖြင့် run စေသော Tkinter app | `01_server_app/` |
| VS Code Copilot | Custom Endpoint (BYOK) ဖြင့် ချိတ် | `README/02_link_with_vs_code_(client_side).md` |
| VS Code config GUI | `chatLanguageModels.json` ကို GUI မှရေးပေးသည် | `02_copilot_client_app/` |
| OpenCode | `llama-cpp` provider (`opencode.jsonc`) ဖြင့် ချိတ် | `README/03_link_with_vs_open_code_(client_side).md` |
| OpenCode config GUI | `opencode.jsonc` ကို merge လုပ်ပြီး ရေးပေးသည် | `03_opencode_client_app/` |
| ရွေးချယ်မှု | Model ၅ ခုကို speed/quality နှိုင်းယှဉ်ထားသော rank table | `README/99_recommended_models.md` |
| Spec | စက်၏ hardware အခြေအနေ နှင့် local hosting သုံးသပ်ချက် | `README/desktop_specs.md` |

<a id="model-selection"></a>
## $\color{red}{\text{Model ရွေးချယ်မှု (12 GB VRAM)}}$

| Model | Size / Active | Quant (default) | Speed (12 GB) | Vision | အသုံးပြုသည့်နေရာ |
|---|---|---|---|---|---|
| **Inkling 2 Mini** | 26.2B / 3.4B active | `UD-Q4_K_XL` 17.6 GB (hybrid) | ~12–22 tok/s | ✅ | SWE-bench 79.2% — multi-file repo-wide edit |
| **Qwen3.6-35B-A3B** | 35B / ~3B active (MoE) | `UD-IQ3_S` 13.7 GB | ~14–24 tok/s | ✅ | newest MoE, tool calling, thinking ဖွင့်/ပိတ် |
| **Qwen3-Coder-30B-A3B** | 30.5B / 3.3B active (MoE) | `UD-Q3_K_XL` 13.8 GB | ~15–25 tok/s | ❌ | syntax တိကျ၊ `rclcpp`/`rclpy`/CMake |

အသေးစိတ်ကို [`README/99_recommended_models.md`](./README/99_recommended_models.md) တွင် ကြည့်ပါ။

## $\color{red}{\text{ပုံစံ (Architecture)}}$

```text
  $HOME/tools/inkling-llama/llama.cpp/llama-server   --host 0.0.0.0 --port 8081
        ▲ alias: inkling-2-mini | qwen3.6-35b-a3b | qwen3-coder-30b-a3b
        │  OpenAI-compatible /v1/chat/completions
        ├── VS Code Copilot Chat  (chatLanguageModels.json)
        └── OpenCode              (opencode.jsonc → providers.llama-cpp)
```

- Server တစ်ကြိမ်လျှင် **model တစ်ခုသာ** run နိုင်သည်။ Client ဘက်မှာ လက်ရှိ run နေသော `--alias` နှင့် ကိုက်ညီသည့် entry ကို ရွေးပါ။
- `id` / `modelID` သည် `--alias` နှင့် တိတိကျကျ တူရမည်။

<a id="quick-start"></a>
## $\color{red}{\text{စတင်အသုံးပြုရန် (Quick Start)}}$

**၁။ Server + Model ပြင်ဆင်**

[`README/01_inkling_2_mini_local_server_setup_(server_side).md`](./README/01_inkling_2_mini_local_server_setup_(server_side).md) ကို အစဉ်လိုက် လုပ်ပါ — llama.cpp release ဒေါင်း၊ CUDA 13 lib ထည့်၊ model ဒေါင်း၊ server run။ ပထမအကြိမ်သာ အဆင့် ၂–၄ လုပ်ရပြီး နောက်ကြိမ်များတွင် server run ရုံပါ။

**၂။ (သို့) GUI ဖြင့် run**

```bash
cd 01_server_app
./setup_env.sh   # ပထမအကြိမ်သာ
./run.sh         # GUI ဖွင့် → Model ရွေး → ▶ Start
```

**၃။ Client ချိတ်**

```bash
curl http://192.168.1.34:8081/v1/models   # alias များ မြင်ရမည်
```

| Client | လုပ်ရန် |
|---|---|
| VS Code Copilot | `Ctrl+Shift+P` → `Chat: Manage Language Models` → Custom Endpoint → JSON config ထည့် |
| OpenCode | `~/.config/opencode/opencode.jsonc` တွင် `providers.llama-cpp` ထည့် (သို့) `03_opencode_client_app` GUI ကိုသုံး |

<a id="client-gui"></a>
## $\color{red}{\text{Client GUI များ}}$

### $\color{cyan}{\text{Local GGUF Model Server}}$

`01_server_app/app.py` သည် single-file Tkinter app ဖြစ်ပြီး `llama-server` command ကို အလိုအလျောက် တည်ဆောက်ပေးသည်။ Model ရွေးလိုက်လျှင် context ကို `256K` ဖြင့် စတင်ပြီး dropdown မှ `2K` မှ `1M` အထိ ပြောင်းနိုင်သည်။ KV cache (`q8_0` / `q4_0` — Qwen3-Coder တွင် `q4_0`), `mmproj` vision ချိတ်, `-cmoe`, `-fa on`, `-ngl 99` တို့ကို model အလိုက် ချိန်ပေးသည်။ Thinking toggle, Vision toggle, Parallel (1–4), Host/Port, Start/Stop/Restart နှင့် live log console ပါသည်။

### $\color{cyan}{\text{VS Code Copilot Client Config}}$

Dropdown မှ Model / Context Size / Max Output / `toolCalling` / `vision` / `apiType` ရွေးပြီး `~/.config/Code/User/chatLanguageModels.json` သို့ တိုက်ရိုက်သိမ်းပေးသည်။ `/v1/models` နှင့် `/slots` ကို စစ်ပြီး server status နှင့် context token usage progress bar ကို ပြသည် (10 စက္ကန့်တိုင်း update)။

### $\color{cyan}{\text{OpenCode Client Config}}$

`~/.config/opencode/opencode.jsonc` ထဲက `providers.llama-cpp` entry ကို **merge** လုပ်ပြီး ရေးပေးသည် (ရှိပြီးသား provider/model မပျက်၊ JSONC comment ပါ parse နိုင်သည်)။ Model/Context/Max Output/tools/input(image) ကို ရွေးနိုင်သည်။

## $\color{red}{\text{Copilot နဲ့ OpenCode ကို ဘာကြောင့် သုံးသလဲ}}$

- **VS Code Copilot Agent** — VS Code ထဲမှာပဲ file တွေဖတ်၊ ပြင်ပြီး coding task တွေကို ဆက်လုပ်နိုင်တဲ့ ရင်းနှီးလွယ်သော UI ဖြစ်သည်။ မြန်မာလို instruction ရိုက်ပေးနိုင်ပြီး အဖြေက အသုံးပြုနေသော local model ပေါ်မူတည်သည်။ VS Code ကို နေ့စဉ်သုံးသူအတွက် စတင်သုံးရလွယ်သည်။
- **OpenCode** — terminal အခြေပြု coding workflow ကို ကြိုက်သူအတွက် သင့်တော်သည်။ ဘယ်ဖိုင်တွေကို context ထဲထည့်မလဲ ရွေးချယ်ထိန်းချုပ်ပြီး task အလိုက် token သုံးစွဲမှုကို လျှော့ချနိုင်သည်။ Conversation ရှည်လာလျှင် အဟောင်းတွေကို summary လုပ်ပြီး နေရာလွတ်ပေးသော automatic compaction ကို ပုံမှန်ဖွင့်ထားသည် ([အသေးစိတ်](https://opencode.ai/docs/compaction/))။ သို့သော် server ရဲ့ `--ctx-size` ကန့်သတ်ချက်ကို မကျော်နိုင်သလို limit မဖြစ်အောင် အာမခံတာလည်း မဟုတ်ပါ။ Token ပမာဏက task၊ model နဲ့ ပေးထားသော context အပေါ် မူတည်သည်။
- **နှစ်ခုလုံးကို ထားရသည့်အကြောင်း** — Copilot က ရင်းနှီးလွယ်သော VS Code UI နဲ့ မြန်မာလို prompt ပေးရန် အဆင်ပြေပြီး၊ OpenCode က terminal workflow နဲ့ context ကို ကိုယ်တိုင်ထိန်းချုပ်ရန် အဆင်ပြေသည်။ ဒီ repo မှာ နှစ်ခုလုံးက cloud API မဟုတ်ဘဲ တူညီသော local `llama.cpp` server ကို ချိတ်သုံးသည်။

## $\color{red}{\text{အရေးကြီးစရာများ}}$

- **Driver/CUDA မပြောင်း** — system CUDA မထိ၊ `LD_LIBRARY_PATH` ဖြင့် local CUDA 13 lib ကိုသာ ညွှန်သည်။
- **`--jinja` မဖြစ်မနေလို** — tool calling နှင့် chat template အတွက်။ မပါလျှင် Qwen model များမှာ `<|im_start|>` များ အဖြေထဲ ထွက်လာနိုင်သည်။
- **`--n-predict -1`** — thinking model များမှာ output လမ်းခုလတ် ရပ်ခြင်းကို ရှောင်ရန်။
- **Qwen3-Coder တွင် `-ctk q4_0 -ctv q4_0`** — layer 48 လုံး full attention ဖြစ်လို့ `256K` context ကို 12 GB ထဲ ဆံ့စေရန်။
- **`maxInputTokens + maxOutputTokens <= context`** — `context` သည် client config ထဲကတန်ဖိုးဖြစ်ပြီး server `--ctx-size` နဲ့လည်း ကိုက်ညီရမည်။ Default `256K` အတွက် input နဲ့ output ပေါင်းလဒ်ကို `262144` မကျော်စေရပါ။
- **Server တစ်ခုသာ** — GUI နှင့် CLI ကို တစ်ချိန်တည်း run မလုပ်ပါ။ ရှိပြီးသား ရှင်းပါ။

## $\color{red}{\text{Folder အဖွဲ့စည်းပုံ}}$

```text
inkling_2_mini_setup/
├── README.md                      # ဒီဖိုင်
├── assets/                        # README ပုံများ (server, copilot, opencode)
├── README/
│   ├── 01_inkling_2_mini_local_server_setup_(server_side).md
│   ├── 02_link_with_vs_code_(client_side).md
│   ├── 03_link_with_vs_open_code_(client_side).md
│   ├── 99_recommended_models.md
│   └── desktop_specs.md
├── 01_server_app/                 # Tkinter GUI server runner
├── 02_copilot_client_app/         # VS Code Copilot config GUI
├── 03_opencode_client_app/        # OpenCode config GUI
├── To_Learn/                      # context size စမ်းသပ်ချက်များ
├── Question_&_Answer/             # Q&A
└── .output_analysis/              # Copilot / OpenCode task time logs
```

<a id="task-time-logs"></a>
## $\color{red}{\text{လက်တွေ့ စမ်းသပ်ချက် (Task Time Logs)}}$

အလားတူ task များကို client နှစ်ခုစီဖြင့် run ပြီး ကြာချိန်ကို `.output_analysis/` တွင် မှတ်ထားသည် (6-task benchmark: greeting → repo read → `turtlesim` ROS 2 package → radius adjust → infinity loop)။

| Client | Model | Total duration |
|---|---|---|
| OpenCode | Inkling 2 Mini | 50 mins 7 secs |
| OpenCode | Qwen3.6-35B-A3B | 2 mins 55 secs |
| OpenCode | Qwen3-Coder-30B-A3B | 6 mins 49 secs |
| VS Code Copilot | Inkling 2 Mini | 57 mins |
| VS Code Copilot | Qwen3.6-35B-A3B | 6 mins 20 secs |
| VS Code Copilot | Qwen3-Coder-30B-A3B | 13 mins 16 secs |

### $\color{cyan}{\text{OpenCode + Qwen3.6-35B-A3B (ROS 2 turtlesim task)}}$

![OpenCode session](./assets/opencode.png)

ပုံတွင် OpenCode က `Qwen3.6-35B-A3B` (`~38.9 tok/s`) ဖြင့် `turtlesim_circle` package ကို ဖန်တီး၊ `package.xml` တွင် `geometry_msgs` dependency ထည့်၊ `CMakeLists.txt` ကို `ament` target ဖြင့် ပြင်၊ ထပ်ဖွင့်ထားသော `circle_node` နှစ်ခုကို `pkill` ဖြင့် ရှင်းပေးနေသည်ကို တွေ့ရသည်။

### $\color{cyan}{\text{VS Code Copilot (Inkling 2 Mini)}}$

![VS Code Copilot](./assets/copilot.png)

Model picker တွင် `Inkling 2 Mini · 131K` ကို ရွေးထားပြီး Agent mode ဖြင့် markdown setup guide ကို ဖတ်ကာ instruct ပေးနေသည်။

## $\color{red}{\text{References}}$

- [01 — Local Server Setup (server side)](./README/01_inkling_2_mini_local_server_setup_(server_side).md)
- [02 — VS Code Copilot (client side)](./README/02_link_with_vs_code_(client_side).md)
- [03 — OpenCode (client side)](./README/03_link_with_vs_open_code_(client_side).md)
- [99 — Recommended Models](./README/99_recommended_models.md)
- [Desktop Specs](./README/desktop_specs.md)
- [Server App](./01_server_app/README.md) · [Copilot Client App](./02_copilot_client_app/README.md) · [OpenCode Client App](./03_opencode_client_app/README.md)
- [Unsloth — GGUF model များ](https://huggingface.co/unsloth) · [llama.cpp](https://github.com/ggml-org/llama.cpp) · [OpenCode config docs](https://opencode.ai/docs/config/)
