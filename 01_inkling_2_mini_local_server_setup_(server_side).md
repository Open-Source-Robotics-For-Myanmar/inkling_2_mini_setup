# $\color{#00c853}{\text{Local Server တည်ဆောက်ခြင်း — Inkling 2 Mini, Qwen3.6, Qwen3-Coder}}$

Ubuntu 22.04 + RTX 3060 12 GB + RAM 64 GB ပေါ်မှာ model သုံးခု — **Inkling 2 Mini**၊ **Qwen3.6-35B-A3B** နှင့် **Qwen3-Coder-30B-A3B-Instruct** — ကို `llama.cpp` ဖြင့် run ရန်။ System CUDA (11.5) နှင့် driver ကို မပြောင်းပါ။ အဆင့် ၂–၃ ကို တစ်ကြိမ်သာ လုပ်ရပြီး၊ နောက်ကြိမ်များတွင် အဆင့် ၅ (Server စတင်ရန်) ကိုသာ run ပါ။

## $\color{red}{\text{၁။ ကြိုတင်စစ်ရန်}}$

```bash
nvidia-smi          # CUDA Version: 13.0 ပြရမည်
df -h "$HOME"       # Avail 66 GB အနည်းဆုံး (model သုံးခုလုံး — ၁၇.၆ + ၁၃.၇ + ၁၃.၈ GB)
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
| Qwen3.6-35B-A3B | `Qwen3.6-35B-A3B-GGUF` | `UD-IQ3_S` 13.7 GB (default) + `UD-IQ2_M` 11.5 GB + `mmproj-F16` 899 MB | `-cmoe` hybrid (expert cache RAM ထဲ) |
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

### $\color{cyan}{\text{Coding Agent အတွက် Qwen3.6-35B-A3B ထည့်ရန်}}$

Inkling ကိုမဖျက်ဘဲ **Qwen3.6-35B-A3B** (MoE 35B total / ~3B active၊ Vision Encoder ပါ၊ Multimodal၊ native `262K`၊ Yarn ဖြင့် `1M` အထိ၊ thinking / non-thinking နှစ်မျိုး၊ tool calling) ကို သီးခြား folder ထဲထည့်ပါ။ `mmproj-F16` (`899 MB`) နှင့်တွဲလျှင် RViz/Gazebo screenshot စစ်တာလို Vision task လုပ်နိုင်သည်။

```bash
mkdir -p "$HOME/models/Qwen3.6-35B-A3B-GGUF" && cd "$HOME/models/Qwen3.6-35B-A3B-GGUF"
# default — 13.7 GB (အရည်အသွေး ပိုကောင်း)
aria2c -x 16 -s 16 -k 1M -c \
  -o Qwen3.6-35B-A3B-UD-IQ3_S.gguf \
  https://huggingface.co/unsloth/Qwen3.6-35B-A3B-GGUF/resolve/main/Qwen3.6-35B-A3B-UD-IQ3_S.gguf
# vision projector
aria2c -x 16 -s 16 -k 1M -c \
  -o mmproj-F16.gguf \
  https://huggingface.co/unsloth/Qwen3.6-35B-A3B-GGUF/resolve/main/mmproj-F16.gguf
ls -lh
```

- ပြီးလျှင် `Qwen3.6-35B-A3B-UD-IQ3_S.gguf` = `13676723168` byte၊ `mmproj-F16.gguf` = `899283680` byte ဖြစ်ရမည်။
- ပြတ်သွားလျှင် အလားတူ command ကို ပြန် run ပါ (`-c` က ဆက်ယူသည်)။
- VRAM ပိုချောင်ချင်လျှင် `UD-IQ2_M` (`11522702304` byte၊ `11.5 GB`) ဒေါင်းပြီး `--model` ဖြင့် အစားထိုးပါ။

```bash
# 11.5 GB — VRAM ချောင်ချင်၊ OOM ဖြစ်ခဲ့လျှင် ဒီဖိုင်ကို သုံးပါ
aria2c -x 16 -s 16 -k 1M -c \
  -o Qwen3.6-35B-A3B-UD-IQ2_M.gguf \
  https://huggingface.co/unsloth/Qwen3.6-35B-A3B-GGUF/resolve/main/Qwen3.6-35B-A3B-UD-IQ2_M.gguf
ls -lh
```

GUI မှာ dropdown ကနေ `Qwen3.6-35B-A3B-UD-IQ3_S.gguf` ကို ရွေးပါ။ alias ကို `qwen3.6-35b-a3b`၊ context ကို `262144` (`256K`) နှင့် KV cache ကို `q8_0` သတ်မှတ်ပါ။ Thinking toggle Off ဆိုလျှင် instruct sampling (`--temp 0.7 --top-p 0.8 --top-k 20 --presence-penalty 1.5`)၊ On ဆိုလျှင် thinking sampling (`--temp 1.0 --top-p 0.95 --top-k 20 --presence-penalty 1.5`) ကို GUI က `--chat-template-kwargs '{"enable_thinking": true/false}'` နှင့်အတူ အလိုအလျောက် ရွေးပေးသည်။ `min_p` default `0.05` မကျပ်စေရန် `--min-p 0.0`၊ tool calling အတွက် `--jinja`၊ file-edit response အတွက် `--n-predict -1` နှင့် VRAM ချောင်စေရန် `--no-mmproj-offload` ထည့်ထားသည်။

> ⚠️ Qwen3.6 သည် **thinking ပါသော model** ဖြစ်သည်။ `--n-predict` ကို `256` ကဲ့သို့ သေးသေးထားလျှင် thinking အလယ်တွင် ရပ်သွားပြီး အဖြေမထွက်ပါ။ Thinking Off လုပ်လိုလျှင် `--chat-template-kwargs '{"enable_thinking": false}'` ကို သုံးပါ။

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
  --ctx-size 262144 \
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

### $\color{cyan}{\text{၅.၂ Qwen3.6-35B-A3B}}$

**Qwen3.6-35B-A3B** ကို GUI မသုံးဘဲ command line မှ run လိုပါက အထက်က Inkling command အစား ဒီ command ကိုသုံးပါ (MoE ဖြစ်၍ `-cmoe --moe-cache-mib auto` လိုပါသည်; `--ubatch-size 512` နှင့် context `256K` ကို VRAM ဆံ့ဆံ့ထားသည်)။

```bash
./llama.cpp/llama-server \
  --model "$HOME/models/Qwen3.6-35B-A3B-GGUF/Qwen3.6-35B-A3B-UD-IQ3_S.gguf" \
  --mmproj "$HOME/models/Qwen3.6-35B-A3B-GGUF/mmproj-F16.gguf" \
  --chat-template-kwargs '{"enable_thinking": false}' \
  --ctx-size 262144 \
  --n-predict -1 \
  --temp 0.7 \
  --top-p 0.8 \
  --top-k 20 \
  --min-p 0.0 \
  --presence-penalty 1.5 \
  --repeat-penalty 1.0 \
  --jinja \
  -ngl 99 \
  -cmoe --moe-cache-mib auto \
  --no-mmproj-offload \
  -fa on \
  --ubatch-size 512 \
  -ctk q8_0 -ctv q8_0 \
  --parallel 1 \
  --alias qwen3.6-35b-a3b \
  --host 0.0.0.0 \
  --port 8081 \
  --slot-save-path "$HOME/tools/inkling-llama/slots"
```

အထက်က sampling သည် model card ၏ **instruct (non-thinking)** values ဖြစ်သည်။ thinking mode လိုလျှင် `--chat-template-kwargs '{"enable_thinking": true}'` နှင့် `--temp 1.0 --top-p 0.95 --presence-penalty 1.5` ကို သုံးပါ (precise coding task ဆိုလျှင် `--temp 0.6 --presence-penalty 0.0`)။ `-np 1` / `--parallel 1` ကို 12 GB VRAM အတွက် မဖြစ်မနေ ထည့်ထားသည် (automatic parallel သည် slot 4 ခုအထိ KV ကို ဖြန့်လို့ OOM ဖြစ်တတ်သည်)။

- VRAM ချောင်ချင်လျှင် `--model` ကို `UD-IQ2_M` (`11.5 GB`) ဖြင့် အစားထိုးပါ။
- `256K` (`262144`) ထက် ကြီးလိုလျှင် Yarn ကို ထပ်ဖြည့်ရမည်: `--ctx-size 524288 --rope-scaling yarn --rope-scale 2 --yarn-orig-ctx 262144`။
- Vision မလိုလျှင် `--mmproj` နှင့် `--no-mmproj-offload` ကို ဖျက်နိုင်သည် (VRAM ပိုကျန်မည်)။
- MTP (speculative decoding) ဖြင့် decode မြန်စေလိုလျှင် `unsloth/Qwen3.6-35B-A3B-MTP-GGUF` မှ ဖိုင်ကို ဒေါင်းပြီး `--spec-type draft-mtp --spec-draft-n-max 2` ကို ထပ်ဖည့်ပါ (`-np 1` သာ ရသည်)။

### $\color{cyan}{\text{၅.၃ Qwen3-Coder-30B-A3B-Instruct}}$

Qwen3-Coder သည် MoE ဖြစ်လို့ Inkling လိုပဲ `-cmoe --moe-cache-mib auto` ကို သုံးသည် (expert weights ကို RAM ထဲ၊ မကြာခဏသုံးသော expert များကို VRAM cache)။ `--ubatch-size 512` နှင့် context `256K` (`262144`) ကို default ထားသည်။ Vision မပါသဖြင့် `--mmproj` မလိုပါ။

> ⚠️ Qwen3-Coder သည် layer **48 ခုလုံး full attention** (sliding window မပါ) ဖြစ်လို့ `256K` တွင် KV cache က `q8_0` ဆိုရင် `~12 GiB` ရှိပြီး 12 GB VRAM ထဲ မဆံ့ပါ။ ဒါကြောင့် ဒီ command တွင် `-ctk q4_0 -ctv q4_0` (`~6 GiB`) ကို သုံးထားသည်။ VRAM မဆံ့သေးလျှင် `-ngl` ကို လျှော့ပြီး KV ကို CPU ဖက်သို့ ရွှေ့ပါ။

```bash
./llama.cpp/llama-server \
  --model "$HOME/models/Qwen3-Coder-30B-A3B-Instruct-GGUF/Qwen3-Coder-30B-A3B-Instruct-UD-Q3_K_XL.gguf" \
  --ctx-size 262144 \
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
  -ctk q4_0 -ctv q4_0 \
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
| Qwen3-Coder `CUDA out of memory` | `UD-Q2_K_XL`/`UD-IQ2_XXS` သို့ပြောင်း၊ `-ctk q4_0 -ctv q4_0` သုံး (ဒါကို default ထားပြီးသား)၊ `--ctx-size 131072` သို့မဟုတ် လျှော့၊ သို့မဟုတ် `-ngl` ကို လျှော့၍ KV ကို CPU ဖက်သို့ ရွှေ့ |
| Qwen3-Coder `<\|im_start\|>` များ ထွက်လာ | `--jinja` ပါမပါ စစ် (build တွင် chat template မပါလျှင် Qwen3-Coder template ကို `--chat-template-file` ဖြင့် ပေးရမည်) |

## $\color{red}{\text{၆။ GUI နဲ့စမ်းသပ်ရန်}}$

Command line အစား [01_server_app/README.md](01_server_app/README.md) ရှိ `Local GGUF Model Server` GUI (`01_server_app/app.py`) ဖြင့် server ကို run ပြီး စမ်းသပ်နိုင်သည်။ (အဆင့် ၅ မှ CLI server run နေပါက အရင်ပိတ်ထားပါ။)

```bash
cd 01_server_app
./setup_env.sh   # ပထမအကြိမ် .venv နှင့် dependency များပြင်ဆင်ရန်
./run.sh --check # ဖိုင်လမ်းကြောင်းနှင့် server status ကြိုစစ်ရန် (optional)
./run.sh         # GUI ဖွင့်ရန်
```

1. **Model (.gguf)** dropdown မှ စမ်းလိုသော model (`Inkling-2-Mini-UD-Q4_K_XL.gguf`၊ `Qwen3.6-35B-A3B-UD-IQ3_S.gguf` သို့မဟုတ် `Qwen3-Coder-30B-A3B-Instruct-UD-Q3_K_XL.gguf`) ကို ရွေးပါ။ GUI က `Alias` (`inkling-2-mini` / `qwen3.6-35b-a3b` / `qwen3-coder-30b-a3b`)、`Context Size` (`256K` / `256K` / `256K`)、`KV Cache` (Inkling / Qwen3.6 → `q8_0`၊ Qwen3-Coder → `q4_0`) နှင့် folder တူရှိ `mmproj*.gguf` ကို အလိုအလျောက် ချိတ်ပေးမည် (Qwen3.6 နှင့် Inkling တွင် `mmproj` ရှိ၍ Vision checkbox On ဖြစ်ပြီး Thinking toggle လည်း ဖွင့်နိုင်သည်။ Qwen3-Coder တွင် `mmproj` မရှိလျှင် Vision checkbox အလိုအလျောက် Off ဖြစ်ပြီး Thinking checkbox လည်း disabled ဖြစ်သည်)။
2. `KV Cache` (Inkling / Qwen3.6 → `q8_0`၊ Qwen3-Coder → `q4_0`) နှင့် `Port` (`8081`) ကို စစ်ပြီး **▶ Start** ကို နှိပ်ပါ။ Live log ပြီးဆုံး၍ status badge တွင် **● Ready** ပြလာသည်အထိ စောင့်ပါ။
3. **Open Browser** ခလုတ် (သို့မဟုတ် browser မှ `http://127.0.0.1:8081`) ကို ဖွင့်ပြီး `llama.cpp` web UI မှ စာပို့စမ်းသပ်ပါ။ Terminal မှ စစ်လိုလျှင် (`model` ကို လက်ရှိ run နေသော alias ဖြင့် ပြောင်းပါ — `inkling-2-mini`၊ `qwen3.6-35b-a3b` သို့မဟုတ် `qwen3-coder-30b-a3b`):

```bash
curl http://127.0.0.1:8081/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"inkling-2-mini","messages":[{"role":"user","content":"မင်္ဂလာပါ"}],"max_tokens":128}'
```

Terminal မှ မေးခွန်းပေးလျှင် `max_tokens` ကို `2048`–`8192` ခန့် ပေးပါ (Qwen3.6 သည် thinking mode ဖြစ်လို့ `128` လောက် ပေးလျှင် thinking အလယ်တွင် ရပ်နိုင်သည်)။

## $\color{red}{\text{References}}$

- [Unsloth — Inkling 2 Mini Run Guide](https://unsloth.ai/docs/models/inkling-2-mini)
- [Unsloth llama.cpp release b12966-mix-e49c75f](https://github.com/unslothai/llama.cpp/releases/tag/b12966-mix-e49c75f)
- [Unsloth — Inkling 2 Mini GGUF](https://huggingface.co/unsloth/Inkling-2-Mini-GGUF)
- [Unsloth — Qwen3.6-35B-A3B GGUF](https://huggingface.co/unsloth/Qwen3.6-35B-A3B-GGUF) — `UD-IQ3_S` / `UD-IQ2_M` / `mmproj-F16` ဖိုင်များ၊ `262K` native context (Yarn ဖြင့် `1M`) နှင့် sampling params
- [Unsloth — Qwen3.6 Run Guide](https://docs.unsloth.ai/models/qwen3.6) — thinking / non-thinking sampling နှင့် `--chat-template-kwargs`
- [Unsloth — Qwen3.6-35B-A3B MTP GGUF](https://huggingface.co/unsloth/Qwen3.6-35B-A3B-MTP-GGUF) — `--spec-type draft-mtp` speculative decoding
- [Unsloth — Qwen3-Coder-30B-A3B-Instruct GGUF](https://huggingface.co/unsloth/Qwen3-Coder-30B-A3B-Instruct-GGUF) — `UD-Q3_K_XL` / `UD-Q2_K_XL` / `UD-IQ2_XXS` ဖိုင်များ၊ sampling (`temp 0.7`, `top_p 0.8`, `top_k 20`, `repeat 1.05`) နှင့် `262K` native context
- [Qwen3-Coder-30B-A3B-Instruct model card](https://huggingface.co/Qwen/Qwen3-Coder-30B-A3B-Instruct) — MoE 30.5B total / 3.3B active၊ non-thinking
- [desktop_specs.md](desktop_specs.md) — စက် specification
- [01_server_app/README.md](01_server_app/README.md) — Local GGUF Model Server GUI app
VS Code Copilot နှင့် ဆက်လက်ချိတ်ဆက်ရန် [02_link_with_vs_code_(client_side).md](02_link_with_vs_code_(client_side).md) ကို ကြည့်ပါ။
