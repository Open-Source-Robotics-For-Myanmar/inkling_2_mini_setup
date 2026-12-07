# $\color{#00c853}{\text{500K နှင့်အထက် Context ရနိုင်သော Coding Local Models}}$

[desktop_specs.md](desktop_specs.md) ပါ စက် (`RTX 3060 12 GB VRAM` + `64 GB RAM` + `llama.cpp` CUDA 13) ပေါ်တွင် **အနည်းဆုံး `500K` (`512K` မှ `1M`) Practical Context** အမှန်တကယ် ထောက်ပံ့နိုင်သော open-weight GGUF coding model 14 ခုကို performance အလိုက် rank စီထားသည်။

## $\color{red}{\text{၁။ Desktop Specification နှင့် 500K Context အခြေအနေ}}$

- **GPU / RAM**: `RTX 3060 12 GB` (`~11.6 GiB` free, `~360 GB/s`) + `64 GB RAM` (`~55 GiB` available)
- **ဘာကြောင့် Model အများစု `500K` မရသနည်း**: `Qwen2.5-Coder-14B/32B` (`32K–128K`)၊ `Phi-4` (`16K`)၊ `Gemma-3` (`128K`) စသည့် standard models များသည် native context `<= 128K` သာ ဖြစ်၍ `500K+` မရပါ။
- **`500K–1M` အတွက် အဓိကလိုအပ်ချက်**:
  1. **Native `1M` Model** သို့မဟုတ် **Native `256K` + YaRN `512K–1M`** support ရှိရမည်။
  2. `12 GB VRAM + 64 GB RAM` ထဲ ဆံ့စေရန် **`-ctk q4_0 -ctv q4_0 --parallel 1`** မဖြစ်မနေ သုံးရမည်။
  3. **Hybrid Attention (Gated DeltaNet / Mamba-2 / Sliding Window)** architecture ပါသော model များသည် `512K–1M` တွင် KV cache memory အလွန်သက်သာသဖြင့် standard full-attention models များထက် လက်တွေ့ပိုမြန်ပြီး တည်ငြိမ်သည်။

> **မှတ်ချက် (`t/s` တန်ဖိုးများ)**: `Inkling-2-Mini` (`512K` တွင် `9.1 t/s`၊ `1M` တွင် `6.0 t/s`) သာ ဤစက် (`192.168.1.34`) ပေါ်တွင် တကယ်တိုင်းတာထားသော benchmark ([01_inkling_2_mini_context_size_test.md](To_Learn/01_inkling_2_mini_context_size_test.md#L43-L45)) ဖြစ်ပြီး၊ ကျန် model များ၏ `t/s` မှာ `512K–1M` context (`q4_0` KV cache, `-np 1`) အတွက် ခန့်မှန်းနှုန်းများ ဖြစ်သည်။ Prompt အပြည့်နီးပါး (`300K+` tokens) ပို့ချိန်တွင် prefill ကြာချိန် တိုးလာမည်။

## $\color{red}{\text{၂။ 500K နှင့်အထက် Coding Models Rank စီခြင်း}}$

| Rank | Model (Params & Architecture) | Quant & Size | Context Support | Memory Fit (`512K–1M`, `q4_0` KV) | Speed (`t/s` at `512K–1M`) | Tool / Vision | အားသာချက် (Best For) |
|---|---|---|---|---|---|---|---|
| **1** | **Qwen3-Coder-30B-A3B-Instruct** (30B MoE, 3B active) | `Q4_K_M` (~18.6 GB) | Native `256K` → **YaRN `512K–1M`** | Hybrid VRAM + RAM (`-cmoe`) | `~10–20 t/s` *(ခန့်မှန်း)* | Tool ✅ / Vision ❌ | **အကောင်းဆုံး Agentic Coding**: repo-scale edits, multi-file debugging |
| **2** | **Qwen3.5-35B-A3B** (35B MoE, 3B active, Hybrid Gated DeltaNet) | `Q4_K_M` (~21.5 GB) | Native `256K` → **YaRN `512K–1M`** | Hybrid VRAM + RAM (`-cmoe`) | `~11–20 t/s` *(ခန့်မှန်း)* | Tool ✅ / Vision ✅ | **500K+ KV အသက်သာဆုံး MoE**: Gated DeltaNet ကြောင့် long-context coding + vision ကောင်း |
| **3** | **Qwen3-30B-A3B-Thinking-2507** (30B MoE, 3B active) | `Q4_K_M` (~18.6 GB) | Native `256K` → **YaRN `512K–1M`** | Hybrid VRAM + RAM (`-cmoe`) | `~10–20 t/s` *(ခန့်မှန်း)* | Tool ✅ / Vision ❌ | ခက်ခဲသော architecture / bug analysis (deep thinking mode) |
| **4** | **Qwen3-30B-A3B-Instruct-2507** (30B MoE, 3B active, Non-thinking) | `Q4_K_M` (~18.6 GB) | Native `256K` → **YaRN `512K–1M`** | Hybrid VRAM + RAM (`-cmoe`) | `~10–20 t/s` *(ခန့်မှန်း)* | Tool ✅ / Vision ❌ | Thinking overhead မပါဘဲ MoE 30B response ပိုမြန်လိုလျှင် |
| **5** | **NVIDIA-Nemotron-3-Nano-30B-A3B** (31.6B Mamba-2 + MoE, ~3.5B active) | `Q4_K_M` (~19.5 GB) | **Native `1M`** | Hybrid VRAM + RAM (`-cmoe`) | `~11–20 t/s` *(ခန့်မှန်း)* | Tool ✅ / Vision ❌ | Mamba-2 hybrid ဖြစ်၍ `1M` native context တွင် KV memory နည်းသည် |
| **6** | **Qwen3-VL-30B-A3B-Instruct** (30B MoE, 3B active) | `Q4_K_M` (~18.6 GB + `mmproj`) | Native `256K` → **YaRN `512K–1M`** | Hybrid VRAM + RAM (`-cmoe`) | `~9–18 t/s` *(ခန့်မှန်း)* | Tool ✅ / Vision ✅ | Large codebase + UI screenshot / diagram analysis |
| **7** | **Inkling-2-Mini** (26.4B Looped MoE, Sliding Window `1024`) | `UD-Q4_K_XL` (~17.6 GB + `mmproj` 0.64 GB) | **Native `1M`** | Hybrid VRAM + RAM (`-cmoe`) | **`9.1 t/s`** (`512K`) / **`6.0 t/s`** (`1M`) *(Measured)* | Tool ✅ / Vision ✅ | **လက်တွေ့တိုင်းတာပြီးသား 1M**: repo Q&A, long-context retrieval |
| **8** | **Qwen3.5-27B** (27B Dense, Hybrid Gated DeltaNet) | `Q4_K_M` (~16.8 GB) | Native `256K` → **YaRN `512K–1M`** | Partial RAM Offload (Dense) | `~4–8 t/s` *(ခန့်မှန်း)* | Tool ✅ / Vision ✅ | Dense 27B coding accuracy + Gated DeltaNet low KV (နှေးသော်လည်း တိကျ) |
| **9** | **Qwen2.5-14B-Instruct-1M** (14B Dense, Dual-Chunk Attention) | `Q4_K_M` (~9.0 GB) | **Native `1M`** (`1,010,000`) | Weights VRAM + KV RAM spill | `~8–15 t/s` *(ခန့်မှန်း)* | Tool ✅ / Vision ❌ | Native 1M training ပါဝင်၍ `512K–1M` retrieval တိကျသည် |
| **10** | **Qwen3.5-9B** (9B Dense, Hybrid Gated DeltaNet, Repo တွင်ပါပြီး) | `UD-Q4_K_XL` (~6.0 GB + `mmproj` 0.92 GB) | Native `256K` → **YaRN `512K–1M`** | **အများစု / 100% VRAM** (`256K–512K` တွင်) | `~25–38 t/s` *(ခန့်မှန်း)* | Tool ✅ / Vision ✅ | **500K+ မြန်နှုန်း Sweet Spot**: Gated DeltaNet ကြောင့် KV နည်းပြီး အမြန်ဆုံးထဲပါသည် |
| **11** | **GLM-4-9B-Chat-1M** (9B Dense) | `Q4_K_M` (~5.5 GB) | **Native `1M`** | Weights VRAM + KV RAM spill | `~12–20 t/s` *(ခန့်မှန်း)* | Tool ⚠️ / Vision ❌ | Native 1M context document / code reading |
| **12** | **Qwen2.5-7B-Instruct-1M** (7B Dense) | `Q4_K_M` (~4.7 GB) | **Native `1M`** | Weights VRAM + KV RAM spill | `~15–26 t/s` *(ခန့်မှန်း)* | Tool ✅ / Vision ❌ | Native 1M lightweight retrieval & summarization |
| **13** | **Qwen3-4B-Instruct-2507** (4B Dense, Non-thinking) | `Q4_K_M` (~2.5 GB) | Native `256K` → **YaRN `512K–1M`** | `512K`: Mostly VRAM / `1M`: KV RAM | `~35–60 t/s` (`512K`) / `~16–28 t/s` (`1M`) *(ခန့်မှန်း)* | Tool ✅ / Vision ❌ | `512K` တွင် VRAM ထဲနီးပါးဆံ့၍ response အလွန်မြန်သည် |
| **14** | **Qwen3-VL-4B-Instruct** (4B Dense) | `Q4_K_M` (~2.5 GB + `mmproj` 0.84 GB) | Native `256K` → **YaRN `512K–1M`** | `512K`: Mostly VRAM / `1M`: KV RAM | `~30–50 t/s` (`512K`) / `~14–24 t/s` (`1M`) *(ခန့်မှန်း)* | Tool ✅ / Vision ✅ | Vision ပါသော lightweight 4B model |

## $\color{red}{\text{၃။ အသုံးပြုပုံအလိုက် ရွေးချယ်ရန်}}$

- **500K+ တွင် အမြန်ဆုံးနှင့် အကောင်းဆုံး Sweet Spot (`Qwen3.5-9B`)**: Dense 9B ဖြစ်သော်လည်း Gated DeltaNet architecture ကြောင့် `512K`–`1M` တွင် standard attention models များလို KV cache RAM ထဲ အများကြီး မဖောင်းဘဲ `12 GB` VRAM ထဲတွင် မြန်မြန် (`~25–38 t/s` ခန့်မှန်း) run နိုင်သည်။
- **Coding Intelligence အမြင့်ဆုံး (`Qwen3-Coder-30B-A3B-Instruct` / `Qwen3.5-35B-A3B`)**: `64 GB` RAM ကို အသုံးချပြီး `-cmoe` ဖြင့် MoE 30B–35B quality ကို `512K–1M` context ဖြင့် သုံးနိုင်သည်။
- **Native 1M + Benchmark စစ်ပြီးသား (`Inkling-2-Mini`)**: [01_inkling_2_mini_context_size_test.md](To_Learn/01_inkling_2_mini_context_size_test.md) တွင် `512K` (`9.1 t/s`) နှင့် `1M` (`6.0 t/s`) ကို ဤစက်ပေါ်တွင် တကယ်စမ်းသပ်အောင်မြင်ပြီးသား ဖြစ်သည်။

## $\color{red}{\text{၄။ 500K နှင့် 1M Run ရန် အရေးကြီး Flags များ}}$

1. **KV Cache Quantization (မဖြစ်မနေထည့်ရန်)**:
   - `-ctk q4_0 -ctv q4_0 --parallel 1` ကို သုံးပါ (`f16` သုံးလျှင် `512K` မတိုင်ခင် OOM ဖြစ်မည်)။
2. **YaRN Scaling (`256K` Native → `512K` / `1M` တိုးလိုလျှင်)**:
   - `512K` (`524288`): `--ctx-size 524288 --rope-scaling yarn --rope-scale 2 --yarn-orig-ctx 262144`
   - `1M` (`1048576`): `--ctx-size 1048576 --rope-scaling yarn --rope-scale 4 --yarn-orig-ctx 262144`
   - *(Native `1M` ဖြစ်သော `Inkling-2-Mini`, `Nemotron-3-Nano`, `Qwen2.5-1M`, `GLM-4-1M` တို့တွင် YaRN flags ထည့်ရန် မလိုပါ။)*
3. **VRAM ချောင်စေရန် (`1M` တွင်)**:
   - Vision (`mmproj`) ပါသော model များတွင် `--no-mmproj-offload` ([server_app/app.py](server_app/app.py#L247-L248)) ထည့်ပါ (သို့ vision မသုံးပါက `mmproj` ဖြုတ်ထားပါ)။
4. **VS Code / Client Config**:
   - Server ကို `512K` (`524288`) သို့မဟုတ် `1M` (`1048576`) ထားလျှင် [client_app/app.py](client_app/app.py) သို့မဟုတ် [02_link_with_vs_code_(client_side).md](02_link_with_vs_code_(client_side).md) ရှိ `maxInputTokens` ကိုလည်း `516096` / `1040384` စသည်ဖြင့် လိုက်ညှိပါ။

## $\color{red}{\text{References}}$

- [desktop_specs.md](desktop_specs.md) — စက် hardware specification (`RTX 3060 12 GB`, `64 GB RAM`)
- [To_Learn/01_inkling_2_mini_context_size_test.md](To_Learn/01_inkling_2_mini_context_size_test.md) — `Inkling 2 Mini` `512K` (`9.1 t/s`) နှင့် `1M` (`6.0 t/s`) benchmark
- [01_inkling_2_mini_local_server_setup_(server_side).md](01_inkling_2_mini_local_server_setup_(server_side).md) — `llama.cpp` server setup
- [02_link_with_vs_code_(client_side).md](02_link_with_vs_code_(client_side).md) — VS Code `chatLanguageModels.json` ချိတ်ဆက်နည်း
- [server_app/app.py](server_app/app.py) — Local GGUF Model Server (`512K` / `1M` auto `q4_0` KV)
- [client_app/app.py](client_app/app.py) — VS Code Copilot Client Config GUI
- [Hugging Face — Qwen3-Coder-30B-A3B-Instruct](https://huggingface.co/Qwen/Qwen3-Coder-30B-A3B-Instruct)
- [Hugging Face — Qwen3.5-35B-A3B](https://huggingface.co/Qwen/Qwen3.5-35B-A3B)
- [Hugging Face — Qwen3.5-9B](https://huggingface.co/Qwen/Qwen3.5-9B)
- [Hugging Face — unsloth/Nemotron-3-Nano-30B-A3B](https://huggingface.co/unsloth/Nemotron-3-Nano-30B-A3B)
- [Hugging Face — Qwen2.5-14B-Instruct-1M-GGUF](https://huggingface.co/bartowski/Qwen2.5-14B-Instruct-1M-GGUF)
- [Hugging Face — glm-4-9b-chat-1m-GGUF](https://huggingface.co/bartowski/glm-4-9b-chat-1m-GGUF)
