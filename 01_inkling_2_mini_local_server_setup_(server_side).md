# $\color{#00c853}{\text{Inkling 2 Mini Local Server တည်ဆောက်ခြင်း}}$

Ubuntu 22.04 + RTX 3060 12 GB + RAM 64 GB ပေါ်မှာ Inkling 2 Mini ကို `llama.cpp` ဖြင့် run ရန်။ System CUDA (11.5) နှင့် driver ကို မပြောင်းပါ။

## $\color{red}{\text{၁။ ကြိုတင်စစ်ရန်}}$

```bash
nvidia-smi          # CUDA Version: 13.0 ပြရမည်
df -h "$HOME"       # Avail 25 GB အနည်းဆုံး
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

`UD-Q4_K_XL` (17.6 GB) နှင့် vision projector `mmproj-F16.gguf` (639 MB)။

`hf download` ထက် `aria2c` (connection 16 ခု) က ပိုတည်ငြိမ်ပြီး မြန်သည်။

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

### $\color{cyan}{\text{Coding နှင့် Vision အတွက် Qwen ထည့်ရန်}}$

Inkling ကိုမဖျက်ဘဲ Qwen3-VL-4B ကို သီးခြား folder ထဲထည့်ပါ။ `Q4_K_M` model ဖိုင်သည် 2.5 GB ခန့်ဖြစ်ပြီး vision projector (`mmproj`) သည် 0.84 GB ခန့်ဖြစ်သည်။

```bash
mkdir -p "$HOME/models/Qwen3-VL-4B-Instruct-GGUF" && cd "$HOME/models/Qwen3-VL-4B-Instruct-GGUF"
aria2c -x 16 -s 16 -k 1M -c \
  -o Qwen3VL-4B-Instruct-Q4_K_M.gguf \
  https://huggingface.co/Qwen/Qwen3-VL-4B-Instruct-GGUF/resolve/main/Qwen3VL-4B-Instruct-Q4_K_M.gguf
aria2c -x 16 -s 16 -k 1M -c \
  -o mmproj-Qwen3VL-4B-Instruct-F16.gguf \
  https://huggingface.co/Qwen/Qwen3-VL-4B-Instruct-GGUF/resolve/main/mmproj-Qwen3VL-4B-Instruct-F16.gguf
```

Server GUI ကိုဖွင့်ပြီး **Model (.gguf)** dropdown မှ `Qwen3VL-4B-Instruct-Q4_K_M.gguf` ကိုရွေးပါ။ Folder တူမှာရှိတဲ့ `mmproj` ကို GUI ကအလိုအလျောက်ချိတ်ပြီး alias ကို `qwen3vl-4b-instruct`၊ context ကို `400K` သတ်မှတ်ပေးပါမယ်။ Model ရဲ့ native context က `256K` ဖြစ်ပြီး `400K` အတွက် YaRN `1.5625×` extension သုံးသည်။ Tool calling အတွက် `--jinja` ဖွင့်ပြီး file-edit response ရှည်နိုင်တာကြောင့် Qwen server ကို `--n-predict -1` (EOS သို့မဟုတ် context ပြည့်သည်အထိ generate လုပ်ရန်) သတ်မှတ်ပေးသည်။ Desktop မှာ RAM `64 GB` ရှိလို့ စမ်းနိုင်သော်လည်း `400K` ကို live benchmark မလုပ်ရသေးပါ။ Context အပြည့်နီးပါးကို အသုံးပြုလျှင် KV cache အတွက် system RAM အများအပြားသုံးပြီး generation နှေးနိုင်သလို OOM ဖြစ်နိုင်သည်။ အဲဒီလိုဖြစ်ပါက `256K` သို့ လျှော့ပါ။

## $\color{red}{\text{၅။ Server စတင်ရန်}}$

```bash
cd "$HOME/tools/inkling-llama"
export LD_LIBRARY_PATH="$HOME/tools/inkling-llama/cuda13-libs/nvidia/cu13/lib"

./llama.cpp/llama-server \
  --model "$HOME/models/Inkling-2-Mini-GGUF/Inkling-2-Mini-UD-Q4_K_XL.gguf" \
  --mmproj "$HOME/models/Inkling-2-Mini-GGUF/mmproj-F16.gguf" \
  --ctx-size 262144 \
  --n-predict -1 \
  --reasoning-effort low \
  --jinja \
  -ngl 99 \
  -cmoe \
  --no-op-offload \
  --no-mmproj-offload \
  -fa on \
  --ubatch-size 512 \
  -ctk q4_0 -ctv q4_0 \
  --parallel 1 \
  --alias inkling-2-mini \
  --host 0.0.0.0 \
  --port 8081 \
  --slot-save-path "$HOME/tools/inkling-llama/slots"
```

`-cmoe --moe-cache-mib auto` က MoE expert weights ကို RAM ထဲထားပြီး မကြာခဏသုံးသော experts များကို GPU memory ထဲ auto-sized cache လုပ်ရန်ဖြစ်သည်။ RTX 3060 ၏ VRAM နေရာလွတ်ပေါ်မူတည်၍ generation ပိုမြန်နိုင်သော်လည်း တိကျသော tok/s ကို စက်ပေါ်တွင်တိုင်းတာရန်လိုသည်။ ဒီ option ပါသော b12966 build သို့မဟုတ် နောက်ပိုင်း build လိုအပ်သည်။

`--reasoning-effort low` က client က effort မသတ်မှတ်သည့်အခါ reasoning ကို low အဆင့်မှာထားသည်။ Chat လုပ်ရာတွင် **Ask** mode သည် ရိုးရိုးမေးခွန်းအတွက် ပိုသင့်တော်ပြီး **Agent** mode က tool definitions နှင့် system prompt အပိုများကြောင့် prompt prefill ပိုကြာနိုင်သည်။

နောက်တစ်ကြိမ် ဖွင့်လျှင် ဒီအဆင့်ကိုသာ run ပါ။ ပိတ်ရန် `Ctrl+C`။

Qwen3-VL ကို GUI မသုံးဘဲ command line မှ run လိုပါက အထက်က Inkling command အစား ဒီ command ကိုသုံးပါ (`-cmoe` နှင့် `--reasoning-effort` မပါ)။

```bash
./llama.cpp/llama-server \
  --model "$HOME/models/Qwen3-VL-4B-Instruct-GGUF/Qwen3VL-4B-Instruct-Q4_K_M.gguf" \
  --mmproj "$HOME/models/Qwen3-VL-4B-Instruct-GGUF/mmproj-Qwen3VL-4B-Instruct-F16.gguf" \
  --ctx-size 307200 \
  --n-predict -1 \
  --repeat-penalty 1.1 \
  --presence-penalty 0.5 \
  -ngl 99 \
  --no-kv-offload \
  -fa on \
  --ubatch-size 512 \
  -ctk q4_0 -ctv q4_0 \
  --rope-scaling yarn \
  --rope-scale 1.171875 \
  --yarn-orig-ctx 262144 \
  --jinja \
  --parallel 1 \
  --alias qwen3vl-4b-instruct \
  --host 0.0.0.0 \
  --port 8081 \
  --slot-save-path "$HOME/tools/inkling-llama/slots"
```

| ပြဿနာ | ဖြေရှင်းနည်း |
|---|---|
| `CUDA out of memory` | `--n-gpu-layers` ကို `4` သို့လျှော့ |
| Model load မအောင်မြင် | `--ctx-size 2048` |
| GPU မသုံး | `export LD_LIBRARY_PATH=...` ပါမပါ စစ် |
| VRAM အများကြီးကျန် | `--n-gpu-layers` ကို တိုး |

## $\color{red}{\text{၆။ GUI နဲ့စမ်းသပ်ရန်}}$

Command line အစား [server_app/README.md](server_app/README.md) ရှိ `Local GGUF Model Server` GUI (`server_app/app.py`) ဖြင့် server ကို run ပြီး စမ်းသပ်နိုင်သည်။ (အဆင့် ၅ မှ CLI server run နေပါက အရင်ပိတ်ထားပါ။)

```bash
cd server_app
./setup_env.sh   # ပထမအကြိမ် .venv နှင့် dependency များပြင်ဆင်ရန်
./run.sh --check # ဖိုင်လမ်းကြောင်းနှင့် server status ကြိုစစ်ရန် (optional)
./run.sh         # GUI ဖွင့်ရန်
```

1. **Model (.gguf)** dropdown မှ စမ်းလိုသော model (`Inkling-2-Mini-UD-Q4_K_XL.gguf` သို့မဟုတ် `Qwen3VL-4B-Instruct-Q4_K_M.gguf`) ကို ရွေးပါ။ GUI က `Alias`၊ `Context Size` (`128K` / `400K`) နှင့် folder တူရှိ `mmproj` ကို အလိုအလျောက် ချိတ်ပေးမည်။
2. `KV Cache` (`q4_0`) နှင့် `Port` (`8081`) ကို စစ်ပြီး **▶ Start** ကို နှိပ်ပါ။ Live log ပြီးဆုံး၍ status badge တွင် **● Ready** ပြလာသည်အထိ စောင့်ပါ။
3. **Open Browser** ခလုတ် (သို့မဟုတ် browser မှ `http://127.0.0.1:8081`) ကို ဖွင့်ပြီး `llama.cpp` web UI မှ စာပို့စမ်းသပ်ပါ။ Terminal မှ စစ်လိုလျှင် (`Qwen3-VL` အတွက် `model` ကို `qwen3vl-4b-instruct` ပြောင်းပါ):

```bash
curl http://127.0.0.1:8081/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"inkling-2-mini","messages":[{"role":"user","content":"မင်္ဂလာပါ"}],"max_tokens":128}'
```

VS Code Copilot နှင့် ဆက်လက်ချိတ်ဆက်ရန် [02_link_with_vs_code.md](02_link_with_vs_code.md) ကို ကြည့်ပါ။

## $\color{red}{\text{References}}$

- [Unsloth — Inkling 2 Mini Run Guide](https://unsloth.ai/docs/models/inkling-2-mini)
- [Unsloth llama.cpp release b12966-mix-e49c75f](https://github.com/unslothai/llama.cpp/releases/tag/b12966-mix-e49c75f)
- [Unsloth — Inkling 2 Mini GGUF](https://huggingface.co/unsloth/Inkling-2-Mini-GGUF)
- [Qwen3-VL-4B-Instruct GGUF](https://huggingface.co/Qwen/Qwen3-VL-4B-Instruct-GGUF)
- [Qwen3-VL-4B-Instruct model card](https://huggingface.co/Qwen/Qwen3-VL-4B-Instruct) — native `256K` context
- [desktop_specs.md](desktop_specs.md) — စက် specification
- [server_app/README.md](server_app/README.md) — Local GGUF Model Server GUI app
- [02_link_with_vs_code.md](02_link_with_vs_code.md) — VS Code Copilot နှင့် ချိတ်ဆက်နည်း
