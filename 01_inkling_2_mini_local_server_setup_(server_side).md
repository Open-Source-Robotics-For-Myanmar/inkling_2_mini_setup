# $\color{#00c853}{\text{Local Server တည်ဆောက်ခြင်း — Inkling 2 Mini, Bonsai, Qwen3-Coder}}$

Ubuntu 22.04 + RTX 3060 12 GB + RAM 64 GB ပေါ်မှာ model သုံးခု — **Inkling 2 Mini**၊ **Ternary Bonsai 2.5 27B** နှင့် **Qwen3-Coder-30B-A3B-Instruct** — ကို `llama.cpp` ဖြင့် run ရန်။ System CUDA (11.5) နှင့် driver ကို မပြောင်းပါ။ အဆင့် ၂–၃ ကို တစ်ကြိမ်သာ လုပ်ရပြီး၊ နောက်ကြိမ်များတွင် အဆင့် ၅ (Server စတင်ရန်) ကိုသာ run ပါ။

## $\color{red}{\text{၁။ ကြိုတင်စစ်ရန်}}$

```bash
nvidia-smi          # CUDA Version: 13.0 ပြရမည်
df -h "$HOME"       # Avail 47 GB အနည်းဆုံး (model သုံးခုလုံး — ၁၇.၆ + ၇.၇ + ၁၃.၈ GB)
```

## $\color{red}{\text{၂။ llama.cpp ဒေါင်းရန်}}$

RTX 3060 (`sm_86`) အတွက် `cuda13-older` build ကိုသုံးသည်။ ဒီ build တွင် `--moe-cache-mib auto` ပါဝင်ရမည်။

```bash
sudo apt install -y aria2
mkdir -p "$HOME/tools/inkling-llama" && cd "$HOME/tools/inkling-llama"
aria2c -x 16 -s 16 -c -o llama.tar.gz \
  https://github.com/unslothai/llama.cpp/releases/download/b12966-mix-e49c75f/app-b12966-mix-e49c75f-linux-x64-cuda13-older.tar.gz
mkdir -p llama.cpp && tar -xzf llama.tar.gz -C llama.cpp
./llama.cpp/llama-server --version
./llama.cpp/llama-server --help | grep -- --moe-cache-mib
```

ပြတ်သွားလျှင် `aria2c` command ကို ပြန် run ပါ (`-c` က ဆက်ယူသည်)။

## $\color{red}{\text{၃။ CUDA 13 library ထည့်ရန်}}$

`cuda13-older` က `libcudart.so.13`၊ `libcublas.so.13` လိုသည်။ မထည့်လျှင် error မပြဘဲ CPU-only ဖြစ်သည်။ Local folder ထဲသာ ထည့်မည် (`sudo` မလို)။

```bash
cd "$HOME/tools/inkling-llama"
mkdir -p wheels cuda13-libs
aria2c -x 16 -s 16 -c -d wheels \
  https://files.pythonhosted.org/packages/2e/24/d1558f3b68b1d26e706813b1d10aa1d785e4698c425af8db8edc3dced472/nvidia_cuda_runtime-13.0.96-py3-none-manylinux2014_x86_64.manylinux_2_17_x86_64.whl
aria2c -x 16 -s 16 -c -d wheels \
  https://files.pythonhosted.org/packages/28/d4/30e630055d8e0f7058cc0d39e562c965d692f4735537d3f02f45d579a280/nvidia_cublas-13.0.2.14-py3-none-manylinux_2_27_x86_64.whl
for w in wheels/*.whl; do python3 -m zipfile -e "$w" cuda13-libs; done
rm -rf wheels

export LD_LIBRARY_PATH="$HOME/tools/inkling-llama/cuda13-libs/nvidia/cu13/lib"
./llama.cpp/llama-server --list-devices
```

`CUDA0: NVIDIA GeForce RTX 3060` ပြရမည်။ `(none)` ပြလျှင် `LD_LIBRARY_PATH` ကို ပြန်စစ်ပါ။

## $\color{red}{\text{၄။ Model ဒေါင်းရန်}}$

Model သုံးခုလုံးကို **သီးသီးခြားခြား folder** ထဲထည့်ပါ။ တစ်ကြိမ်လျှင် server တစ်ခုသာ run နိုင်ပြီး GUI နှင့် VS Code မှာ လိုချင်တဲ့ model ကို ရွေးနိုင်သည်။

| Model | Folder | File နှင့် Size | VRAM / RAM |
|---|---|---|---|
| Inkling 2 Mini | `Inkling-2-Mini-GGUF` | `UD-Q4_K_XL` 17.6 GB + `mmproj-F16` 639 MB | `-cmoe` hybrid (expert cache RAM ထဲ) |
| Ternary Bonsai 2.5 27B | `Ternary-Bonsai-2.5-27B-GGUF` | `Q2_0` 7.67 GB + `mmproj-Q8_0` 629 MB | Dense ternary — VRAM ထဲဆံ့ |
| Qwen3-Coder-30B-A3B-Instruct | `Qwen3-Coder-30B-A3B-Instruct-GGUF` | `UD-Q3_K_XL` 13.8 GB (default) + `UD-Q2_K_XL` 11.8 GB (optional) | `-cmoe` hybrid (expert cache RAM ထဲ) |

Qwen3-Coder သည် **MoE** (30.5B total / 3.3B active) ဖြစ်ပြီး native `262K` context၊ Yarn ဖြင့် `1M` အထိ ရနိုင်သည်။ **Thinking မပါသော instruct model** (Vision မပါ၊ `mmproj` မလို) ဖြစ်ပြီး coding agent အတွက် tool calling ရှိသည်။ 12 GB VRAM အတွက် `UD-Q3_K_XL` ကို default ထားပြီး၊ VRAM ချောင်ချင်လျှင် `UD-Q2_K_XL` သို့မဟုတ် `UD-IQ2_XXS` (`10.3 GB`) ကို သုံးနိုင်သည်။

`hf download` ထက် `aria2c` (connection 16 ခု) က ပိုတည်ငြိမ်ပြီး မြန်သည်။

### $\color{cyan}{\text{Inkling 2 Mini (ကိုယ်ရှိပြီးသားဆိုလျှင် ကျော်ပါ)}}$

```bash
mkdir -p "$HOME/models/Inkling-2-Mini-GGUF" && cd "$HOME/models/Inkling-2-Mini-GGUF"
aria2c -x 16 -s 16 -k 1M -c \
  -o Inkling-2-Mini-UD-Q4_K_XL.gguf \
  https://huggingface.co/unsloth/Inkling-2-Mini-GGUF/resolve/main/Inkling-2-Mini-UD-Q4_K_XL.gguf
aria2c -x 16 -s 16 -k 1M -c \
  -o mmproj-F16.gguf \
  https://huggingface.co/unsloth/Inkling-2-Mini-GGUF/resolve/main/mmproj-F16.gguf
ls -l
```

- ပြတ်သွားလျှင် အလားတူ command ကို ပြန် run ပါ (`-c` က ဆက်ယူသည်)။
- URL တစ်ခုချင်းစီတွင် `-o` ဖြင့် အပြီးအပိုင် ဖိုင်နာမည် သတ်မှတ်ထားသောကြောင့် Hugging Face redirect ကြောင့် hash filename ဖြစ်မည်မဟုတ်ပါ။
- ပြီးလျှင် `Inkling-2-Mini-UD-Q4_K_XL.gguf` = `17629760736` byte၊ `mmproj-F16.gguf` = `639348160` byte ဖြစ်ရမည်။

### $\color{cyan}{\text{Coding Agent အတွက် Ternary Bonsai 2.5 27B ထည့်ရန်}}$

Inkling ကိုမဖျက်ဘဲ **Ternary Bonsai 2.5 27B** (Qwen3.8-27B base၊ hybrid attention၊ native `262K`၊ Tool Calling၊ Vision optional) ကို သီးခြား folder ထဲထည့်ပါ။ Ternary weights (1.76 bit/weight) ကြောင့် `Q2_0` ဖိုင်သည် `7.15 GB` ပဲ ရှိ၍ `mmproj` (`603 MB`) နှင့်တွဲလျှင် `RTX 3060 12 GB` VRAM ထဲ context အတော်ကြီးအထိ ဆံ့သည်။

> ⚠️ `PTQ1_0` / `PQ2_0` တို့သည် [PrismML-Eng/llama.cpp](https://github.com/PrismML-Eng/llama.cpp) fork binaries လိုပြီး၊ အထက်က Unsloth `b12966-mix` binary ကတော့ stock `llama.cpp` ဖြစ်လို့ 2-bit standard types ကို သာ ဖတ်နိုင်သည်။ `PTQ1_0` ကို stock build ကြိုးစားလျှင် unknown tensor type error ဖြစ်မည်။ ဒီနေရာမှာ `Q2_0` ဖိုင်ကို ပေးထားသည်မှာ လက်ရှိ Unsloth binary နဲ့ တိုက်ရိုက်အလုပ်လုပ်စေရန်ဖြစ်သည် (`Q2_0` ကို `b11556` နှင့် အထက် build လိုအပ်သဖြင့် `b12966` ဆိုလျှင် ပြဿနာမရှိပါ)။

```bash
mkdir -p "$HOME/models/Ternary-Bonsai-2.5-27B-GGUF" && cd "$HOME/models/Ternary-Bonsai-2.5-27B-GGUF"
aria2c -x 16 -s 16 -k 1M -c \
  -o Ternary-Bonsai-2.5-27B-Q2_0.gguf \
  https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF/resolve/main/Ternary-Bonsai-2.5-27B-Q2_0.gguf
aria2c -x 16 -s 16 -k 1M -c \
  -o Ternary-Bonsai-2.5-27B-mmproj-Q8_0.gguf \
  https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF/resolve/main/Ternary-Bonsai-2.5-27B-mmproj-Q8_0.gguf
ls -lh
```

- ပြီးလျှင် `Ternary-Bonsai-2.5-27B-Q2_0.gguf` = `7673194848` byte၊ `Ternary-Bonsai-2.5-27B-mmproj-Q8_0.gguf` = `629246976` byte ဖြစ်ရမည်။
- နောက်ဆက်တွဲ MTP (multi-token prediction) ကို သုံးလိုလျှင် `-mtp.gguf` ဖိုင်သည် PrismML fork လိုအပ်ပြီး `--spec-type draft-mtp` flags နှင့်သာ အလုပ်လုပ်သည်။

GUI ကတော့ `mmproj*.gguf` အမည်ဖြင့်သာ ရှာသောကြောင့် `Ternary-Bonsai-2.5-27B-mmproj-Q8_0.gguf` ကို အလိုအလျောက် ချိတ်ပေးမည် မဟုတ်ပါ။ Vision သုံးလိုလျှင် အဆိုပါဖိုင်ကို `mmproj-Q8_0.gguf` သို့ အမည်ပြောင်းပါ (`mv` ဖြင့်)။ alias ကို `bonsai-2.5-27b`၊ context ကို `131072` (`128K`) သို့မဟုတ် အများဆုံး `262144` (`256K`) နှင့် KV cache ကို `q8_0` သတ်မှတ်ပါ (`131072` ထက် ကြီးလျှင် KV size ကြီးလာသည်)။ Thinking toggle Off ဆိုလျှင် model card ၏ instruct sampling (`--temp 0.7 --top-p 0.8 --top-k 20 --presence-penalty 1.5`)၊ On ဆိုလျှင် thinking sampling (`--temp 1.0 --top-p 0.95 --top-k 20 --presence-penalty 0.0`) ကို GUI က အလိုအလျောက် ရွေးပေးသည်။ llama.cpp က `min_p` default `0.05` သုံးသဖြင့် `--min-p 0.0` ကို ထည့်ထားပြီး၊ tool calling အတွက် `--jinja`၊ file-edit response အတွက် `--n-predict -1` နှင့် VRAM ချောင်စေရန် `--no-mmproj-offload` ထည့်ထားသည်။

> ⚠️ Bonsai 2.5 သည် **reasoning model** ဖြစ်ပြီး default `xhigh` reasoning သုံးသည်။ `--n-predict` ကို `256` ကဲ့သို့ သေးသေးထားလျှင် thinking အလယ်တွင် ရပ်သွားပြီး အဖြေမထွက်ပါ။ `low` reasoning ကို မထောက်ပံ့ပါ (ရွေးလျှင် `xhigh` နှင့်တူစွာ ပြုမူသည်)။

### $\color{cyan}{\text{Coding Agent အတွက် Qwen3-Coder-30B-A3B-Instruct ထည့်ရန်}}$

**Qwen3-Coder-30B-A3B-Instruct** (MoE၊ 30.5B total / 3.3B active၊ native `262K`၊ non-thinking၊ tool calling၊ Vision မပါ) ကို သီးခြား folder ထဲထည့်ပါ။ `mmproj` မလိုပါ။

```bash
mkdir -p "$HOME/models/Qwen3-Coder-30B-A3B-Instruct-GGUF" && cd "$HOME/models/Qwen3-Coder-30B-A3B-Instruct-GGUF"
aria2c -x 16 -s 16 -k 1M -c \
  -o Qwen3-Coder-30B-A3B-Instruct-UD-Q3_K_XL.gguf \
  https://huggingface.co/unsloth/Qwen3-Coder-30B-A3B-Instruct-GGUF/resolve/main/Qwen3-Coder-30B-A3B-Instruct-UD-Q3_K_XL.gguf
ls -lh
```

- ပြီးလျှင် `Qwen3-Coder-30B-A3B-Instruct-UD-Q3_K_XL.gguf` = `13806312608` byte (`13.8 GB`) ဖြစ်ရမည်။
- ပြတ်သွားလျှင် အလားတူ command ကို ပြန် run ပါ (`-c` က ဆက်ယူသည်)။
- VRAM ချောင်ချင်လျှင် အောက်က အစားထိုး quant များကို ဒေါင်းနိုင်သည် (အမည်သာ ပြောင်း)။

```bash
# 11.8 GB — VRAM ချောင်ချင်၊ speed ပိုမြန်
aria2c -x 16 -s 16 -k 1M -c \
  -o Qwen3-Coder-30B-A3B-Instruct-UD-Q2_K_XL.gguf \
  https://huggingface.co/unsloth/Qwen3-Coder-30B-A3B-Instruct-GGUF/resolve/main/Qwen3-Coder-30B-A3B-Instruct-UD-Q2_K_XL.gguf
# 10.3 GB — OOM ဖြစ်ခဲ့လျှင် အပေါ့ဆုံး ရွေးချယ်မှု (optional)
aria2c -x 16 -s 16 -k 1M -c \
  -o Qwen3-Coder-30B-A3B-Instruct-UD-IQ2_XXS.gguf \
  https://huggingface.co/unsloth/Qwen3-Coder-30B-A3B-Instruct-GGUF/resolve/main/Qwen3-Coder-30B-A3B-Instruct-UD-IQ2_XXS.gguf
ls -lh
```

## $\color{red}{\text{၅။ Server စတင်ရန်}}$

အောက်က အဆင့် ၅.၁ / ၅.၂ / ၅.၃ မှ **တစ်ခုကိုသာ** ရွေး run ပါ (server တစ်ကြိမ်လျှင် model တစ်ခု)။ သုံးခုလုံးတွင် `cd` နှင့် `LD_LIBRARY_PATH` ကို အရင်ပြင်ထားရမည်။

```bash
cd "$HOME/tools/inkling-llama"
export LD_LIBRARY_PATH="$HOME/tools/inkling-llama/cuda13-libs/nvidia/cu13/lib"
```

### $\color{cyan}{\text{၅.၁ Inkling 2 Mini}}$

```bash
./llama.cpp/llama-server \
  --model "$HOME/models/Inkling-2-Mini-GGUF/Inkling-2-Mini-UD-Q4_K_XL.gguf" \
  --mmproj "$HOME/models/Inkling-2-Mini-GGUF/mmproj-F16.gguf" \
  --ctx-size 204800 \
  --n-predict -1 \
  --reasoning-effort none \
  --temp 1.0 \
  --top-p 1.0 \
  --top-k 0 \
  --min-p 0.0 \
  --presence-penalty 0.5 \
  --repeat-penalty 1.0 \
  --jinja \
  -ngl 99 \
  -cmoe --moe-cache-mib auto \
  --no-mmproj-offload \
  -fa on \
  --ubatch-size 256 \
  -ctk q8_0 -ctv q8_0 \
  --parallel 1 \
  --alias inkling-2-mini \
  --host 0.0.0.0 \
  --port 8081 \
  --slot-save-path "$HOME/tools/inkling-llama/slots"
```

`-cmoe --moe-cache-mib auto` က MoE expert weights ကို RAM ထဲထားပြီး မကြာခဏသုံးသော experts များကို GPU memory ထဲ auto-sized cache လုပ်ရန်ဖြစ်သည်။ RTX 3060 ၏ VRAM နေရာလွတ်ပေါ်မူတည်၍ generation ပိုမြန်နိုင်သော်လည်း တိကျသော tok/s ကို စက်ပေါ်တွင်တိုင်းတာရန်လိုသည်။ ဒီ option ပါသော b12966 build သို့မဟုတ် နောက်ပိုင်း build လိုအပ်သည်။

`--reasoning-effort none` သည် external thinking tokens အရှည်ကြီး မထွက်စေဘဲ `"hi"` ကဲ့သို့ ရိုးရိုးမေးခွန်းများကို မြန်မြန်ဖြေပေးပြီး Inkling ၏ looped layers များက repo ဖတ်ခြင်း/code ပြင်ခြင်းကို ဆက်လက်တွက်ချက်ပေးသည် (ပိုနက်နဲသော step-by-step thinking လိုမှသာ `low` သို့ ပြောင်းပါ)။ `--temp 1.0 --top-p 1.0 --top-k 0 --min-p 0.0` သည် Unsloth recommended sampling ဖြစ်ပြီး `--presence-penalty 0.5 --repeat-penalty 1.0` သည် Inkling loop မပတ်စေရန် ထည့်ထားသည်။ Chat လုပ်ရာတွင် **Ask** mode သည် ရိုးရိုးမေးခွန်းအတွက် ပိုသင့်တော်ပြီး **Agent** mode က tool definitions နှင့် system prompt အပိုများကြောင့် prompt prefill ပိုကြာနိုင်သည်။

နောက်တစ်ကြိမ် ဖွင့်လျှင် ဒီအဆင့်ကိုသာ run ပါ။ ပိတ်ရန် `Ctrl+C`။

### $\color{cyan}{\text{၅.၂ Ternary Bonsai 2.5 27B}}$

**Ternary Bonsai 2.5 27B** ကို GUI မသုံးဘဲ command line မှ run လိုပါက အထက်က Inkling command အစား ဒီ command ကိုသုံးပါ (Dense ternary ဖြစ်၍ `-cmoe` မလိုပါ; `--ubatch-size 512` နှင့် context `128K` ကို VRAM ဆံ့ဆံ့ထားသည်)။

```bash
./llama.cpp/llama-server \
  --model "$HOME/models/Ternary-Bonsai-2.5-27B-GGUF/Ternary-Bonsai-2.5-27B-Q2_0.gguf" \
  --mmproj "$HOME/models/Ternary-Bonsai-2.5-27B-GGUF/Ternary-Bonsai-2.5-27B-mmproj-Q8_0.gguf" \
  --ctx-size 131072 \
  --n-predict -1 \
  --temp 0.7 \
  --top-p 0.8 \
  --top-k 20 \
  --min-p 0.0 \
  --presence-penalty 1.5 \
  --repeat-penalty 1.0 \
  --jinja \
  -ngl 99 \
  --no-mmproj-offload \
  -fa on \
  --ubatch-size 512 \
  -ctk q8_0 -ctv q8_0 \
  --parallel 1 \
  --alias bonsai-2.5-27b \
  --host 0.0.0.0 \
  --port 8081 \
  --slot-save-path "$HOME/tools/inkling-llama/slots"
```

အထက်က sampling သည် model card ၏ **instruct (non-thinking)** values ဖြစ်သည်။ ပိုနက်နဲသော thinking လိုလျှင် `--temp 1.0 --top-p 0.95 --presence-penalty 0.0` ကို သုံးပါ။ `-np 1` / `--parallel 1` ကို 12 GB VRAM အတွက် မဖြစ်မနေ ထည့်ထားသည် (automatic parallel သည် slot 4 ခုအထိ KV ကို ဖြန့်လို့ OOM ဖြစ်တတ်သည်)။

> 🧪 MTP (speculative decoding) ဖြင့် decode ကို `1.5–1.8×` မြန်စေလိုလျှင် `Ternary-Bonsai-2.5-27B-PTQ1_0-mtp.gguf` နှင့် PrismML fork binary လိုအပ်ပြီး `--spec-type draft-mtp --spec-draft-n-min 0 --spec-draft-n-max 3 --spec-draft-p-min 0.1` ကို ထပ်ဖြည့်ရမည်။ ဒါသည် ဒီ guide ၏ default (Unsloth `b12966-mix`) binary ဖြင့် အလုပ်မလုပ်ပါ — preset နှင့် build ကို [mtp-cuda.json](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF/blob/main/presets/llama.cpp/mtp-cuda.json) တွင် စစ်ပါ။

### $\color{cyan}{\text{၅.၃ Qwen3-Coder-30B-A3B-Instruct}}$

Qwen3-Coder သည် MoE ဖြစ်လို့ Inkling လိုပဲ `-cmoe --moe-cache-mib auto` ကို သုံးသည် (expert weights ကို RAM ထဲ၊ မကြာခဏသုံးသော expert များကို VRAM cache)။ `--ubatch-size 512` နှင့် context `128K` (`131072`) ကို default ထားသည်။ Vision မပါသဖြင့် `--mmproj` မလိုပါ။

```bash
./llama.cpp/llama-server \
  --model "$HOME/models/Qwen3-Coder-30B-A3B-Instruct-GGUF/Qwen3-Coder-30B-A3B-Instruct-UD-Q3_K_XL.gguf" \
  --ctx-size 131072 \
  --n-predict -1 \
  --temp 0.7 \
  --top-p 0.8 \
  --top-k 20 \
  --min-p 0.0 \
  --repeat-penalty 1.05 \
  --jinja \
  -ngl 99 \
  -cmoe --moe-cache-mib auto \
  --no-mmproj-offload \
  -fa on \
  --ubatch-size 512 \
  -ctk q8_0 -ctv q8_0 \
  --parallel 1 \
  --alias qwen3-coder-30b-a3b \
  --host 0.0.0.0 \
  --port 8081 \
  --slot-save-path "$HOME/tools/inkling-llama/slots"
```

- Sampling (`--temp 0.7 --top-p 0.8 --top-k 20 --repeat-penalty 1.05`) သည် model card ၏ အကြံပြုတန်ဖိုးများ ဖြစ်ပြီး၊ `min_p` default `0.05` မကျပ်စေရန် `--min-p 0.0` ထည့်ထားသည်။ `--presence-penalty` မလိုပါ။
- **Thinking မပါ** သဖြင့် `--reasoning-effort` မထည့်ပါ။ `--no-mmproj-offload` ကို mmproj မရှိလျှင် ဖျက်နိုင်သည်။
- VRAM ချောင်ချင်လျှင် `UD-Q2_K_XL` (`11.8 GB`) သို့မဟုတ် `UD-IQ2_XXS` (`10.3 GB`) ကို `--model` ဖြင့် အစားထိုးပါ။
- `256K` (`262144`) ထက် ကြီးလိုလျှင် Yarn ကို ထပ်ဖြည့်ရမည် (ဥပမာ `512K`): `--ctx-size 524288 --rope-scaling yarn --rope-scale 2 --yarn-orig-ctx 262144`။
- 12 GB VRAM တွင် context ကြီးလွန်းလျှင် KV cache ကြောင့် OOM ဖြစ်နိုင်သဖြင့် `-ctk q4_0 -ctv q4_0` သို့မဟုတ် `--ctx-size` ကို လျှော့ပါ။

### $\color{cyan}{\text{ပြဿနာဖြေရှင်းနည်း (သုံးခုလုံးအတွက်)}}$

| ပြဿနာ | ဖြေရှင်းနည်း |
|---|---|
| `CUDA out of memory` | `--n-gpu-layers` ကို `4` သို့လျှော့ |
| Model load မအောင်မြင် | `--ctx-size 2048` |
| GPU မသုံး | `export LD_LIBRARY_PATH=...` ပါမပါ စစ် |
| VRAM အများကြီးကျန် | `--n-gpu-layers` ကို တိုး |
| Qwen3-Coder `CUDA out of memory` | `UD-Q2_K_XL`/`UD-IQ2_XXS` သို့ပြောင်း၊ `--ctx-size 131072` သို့မဟုတ် လျှော့၊ `-ctk q4_0 -ctv q4_0` |
| Qwen3-Coder `<\|im_start\|>` များ ထွက်လာ | `--jinja` ပါမပါ စစ် (build တွင် chat template မပါလျှင် Qwen3-Coder template ကို `--chat-template-file` ဖြင့် ပေးရမည်) |

## $\color{red}{\text{၆။ GUI နဲ့စမ်းသပ်ရန်}}$

Command line အစား [01_server_app/README.md](01_server_app/README.md) ရှိ `Local GGUF Model Server` GUI (`01_server_app/app.py`) ဖြင့် server ကို run ပြီး စမ်းသပ်နိုင်သည်။ (အဆင့် ၅ မှ CLI server run နေပါက အရင်ပိတ်ထားပါ။)

```bash
cd 01_server_app
./setup_env.sh   # ပထမအကြိမ် .venv နှင့် dependency များပြင်ဆင်ရန်
./run.sh --check # ဖိုင်လမ်းကြောင်းနှင့် server status ကြိုစစ်ရန် (optional)
./run.sh         # GUI ဖွင့်ရန်
```

1. **Model (.gguf)** dropdown မှ စမ်းလိုသော model (`Inkling-2-Mini-UD-Q4_K_XL.gguf`၊ `Ternary-Bonsai-2.5-27B-Q2_0.gguf` သို့မဟုတ် `Qwen3-Coder-30B-A3B-Instruct-UD-Q3_K_XL.gguf`) ကို ရွေးပါ။ GUI က `Alias` (`inkling-2-mini` / `bonsai-2.5-27b` / `qwen3-coder-30b-a3b`)၊ `Context Size` (`200K` / `128K` / `128K`) နှင့် folder တူရှိ `mmproj*.gguf` ကို အလိုအလျောက် ချိတ်ပေးမည် (Qwen3-Coder တွင် `mmproj` မရှိလျှင် Vision checkbox အလိုအလျောက် Off ဖြစ်ပြီး Thinking checkbox လည်း disabled ဖြစ်သည်)။
2. `KV Cache` (`q8_0`) နှင့် `Port` (`8081`) ကို စစ်ပြီး **▶ Start** ကို နှိပ်ပါ။ Live log ပြီးဆုံး၍ status badge တွင် **● Ready** ပြလာသည်အထိ စောင့်ပါ။
3. **Open Browser** ခလုတ် (သို့မဟုတ် browser မှ `http://127.0.0.1:8081`) ကို ဖွင့်ပြီး `llama.cpp` web UI မှ စာပို့စမ်းသပ်ပါ။ Terminal မှ စစ်လိုလျှင် (`model` ကို လက်ရှိ run နေသော alias ဖြင့် ပြောင်းပါ — `inkling-2-mini`၊ `bonsai-2.5-27b` သို့မဟုတ် `qwen3-coder-30b-a3b`):

```bash
curl http://127.0.0.1:8081/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"inkling-2-mini","messages":[{"role":"user","content":"မင်္ဂလာပါ"}],"max_tokens":128}'
```

Terminal မှ မေးခွန်းပေးလျှင် `max_tokens` ကို `2048`–`8192` ခန့် ပေးပါ (Bonsai သည် reasoning model ဖြစ်လို့ `128` လောဟ် thinking အလယ်တွင် ရပ်နိုင်သည်)။

## $\color{red}{\text{References}}$

- [Unsloth — Inkling 2 Mini Run Guide](https://unsloth.ai/docs/models/inkling-2-mini)
- [Unsloth llama.cpp release b12966-mix-e49c75f](https://github.com/unslothai/llama.cpp/releases/tag/b12966-mix-e49c75f)
- [Unsloth — Inkling 2 Mini GGUF](https://huggingface.co/unsloth/Inkling-2-Mini-GGUF)
- [PrismML — Ternary Bonsai 2.5 27B GGUF](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF) — `Q2_0` (stock), `PTQ1_0`/`PQ2_0` (PrismML fork), sampling params, `262K` ctx
- [PrismML-Eng/llama.cpp releases](https://github.com/PrismML-Eng/llama.cpp/releases) — `PTQ1_0` နှင့် MTP speculative decoding အတွက် fork binaries
- [Unsloth — Qwen3-Coder-30B-A3B-Instruct GGUF](https://huggingface.co/unsloth/Qwen3-Coder-30B-A3B-Instruct-GGUF) — `UD-Q3_K_XL` / `UD-Q2_K_XL` / `UD-IQ2_XXS` ဖိုင်များ၊ sampling (`temp 0.7`, `top_p 0.8`, `top_k 20`, `repeat 1.05`) နှင့် `262K` native context
- [Qwen3-Coder-30B-A3B-Instruct model card](https://huggingface.co/Qwen/Qwen3-Coder-30B-A3B-Instruct) — MoE 30.5B total / 3.3B active၊ non-thinking
- [Ternary Bonsai 2.5 MTP preset (CUDA)](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF/blob/main/presets/llama.cpp/mtp-cuda.json)
- [desktop_specs.md](desktop_specs.md) — စက် specification
- [01_server_app/README.md](01_server_app/README.md) — Local GGUF Model Server GUI app
VS Code Copilot နှင့် ဆက်လက်ချိတ်ဆက်ရန် [02_link_with_vs_code_(client_side).md](02_link_with_vs_code_(client_side).md) ကို ကြည့်ပါ။
