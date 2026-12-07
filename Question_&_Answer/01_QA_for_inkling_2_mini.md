## $\color{red}{\text{Q1. VRAM နှင့် RAM ပေါင်းသုံးလို့ရအောင် လုပ်လို့ရလား}}$

**လုပ်လို့ရပါတယ် — လက်ရှိ setup ကလည်း VRAM (`12 GB`) နဲ့ System RAM (`64 GB`) ကို Hybrid ပေါင်းသုံးနေပြီးသား ဖြစ်ပါတယ်။**

### $\color{cyan}{\text{လက်ရှိ VRAM နှင့် RAM ပေါင်းသုံးနေပုံ}}$

- `Inkling 2 Mini` (`UD-Q4_K_XL`, `17.6 GB`) သည် `RTX 3060` ၏ `12 GB` VRAM ထဲ အပြည့်မဆံ့ပါ ([desktop_specs.md](desktop_specs.md#L21-L23))။
- ထို့ကြောင့် [01_inkling_2_mini_local_server_setup_(server_side).md](01_inkling_2_mini_local_server_setup_(server_side).md#L98-L107) နှင့် [server_app/app.py](server_app/app.py#L229-L231) တွင် `-cmoe --moe-cache-mib auto` နှင့် `-ctk q4_0 -ctv q4_0` ကို သုံးထားသည်။
- ယင်း flag များက Attention layers နှင့် မကြာခဏသုံးသော MoE experts များကို GPU VRAM (`12 GB`) ထဲ auto-cache လုပ်ပေးပြီး ကျန် MoE expert weights များကို System RAM (`64 GB`) ထဲထား၍ တပြိုင်နက် ပေါင်းသုံးပေးသည်။
- [01_inkling_2_mini_context_size_test.md](To_Learn/01_inkling_2_mini_context_size_test.md#L26) benchmark အရ `128K` (`131072`) baseline တွင် **VRAM `10,430 MiB` + System RAM `17.3 GiB`** ကို တပြိုင်နက် ပေါင်းသုံးနေပြီး `1M` (`1048576`) context အထိပင် VRAM + RAM (`~10.2 GiB` VRAM + `~28.5 GiB` RAM) ဖြင့် run နိုင်သည်။

### $\color{cyan}{\text{RAM ပေါင်းသုံးသော်လည်း ဘာကြောင့် နှေးနေသေးသလဲ}}$

- **Bandwidth ကွာခြားချက်**: VRAM + RAM ပေါင်းသုံးခြင်းက **Model အရွယ်အစားကြီးခြင်းနှင့် Context ရှည်ခြင်း** ကို ဆံ့အောင် ကူညီပေးသော်လည်း System RAM + PCIe bandwidth သည် GPU VRAM ထက် အဆပေါင်းများစွာ နှေးသောကြောင့် prompt prefill (`~84 tok/s`) နှင့် generation (`~13.7 tok/s`) မြန်နှုန်းကို RAM speed က ကန့်သတ်ထားသည်။
- **VS Code Copilot တွင် ပိုနှေးရခြင်း**: `192.168.1.34:8081` မှာ `"hi"` ဟု တိုက်ရိုက်ပို့လျှင် ~10–20 tokens သာ ဝင်သော်လည်း၊ VS Code Copilot Chat ([02_link_with_vs_code_(client_side).md](02_link_with_vs_code_(client_side).md)) တွင် System prompt + Workspace context + `toolCalling` JSON schemas များကြောင့် prompt tokens ထောင်ချီ ဝင်လာသဖြင့် prefill စောင့်ချိန် မိနစ်ပိုင်း ကြာတတ်သည်။

### $\color{cyan}{\text{Inkling 2 Mini ကို Local မှာ မြန်အောင် ချိန်ညှိနည်းများ}}$

- **Reasoning tokens လျှော့ချခြင်း**: `--reasoning-effort low` (သို့မဟုတ် non-thinking အတွက် `none`) သုံးခြင်းဖြင့် output မထွက်ခင် thinking တွက်ချိန် လျော့ကျပြီး response ပိုမြန်လာမည်။
- **VRAM နေရာလွတ် ပိုဖွင့်ပေးခြင်း**: Vision မသုံးပါက `mmproj-F16.gguf` (`639 MB`) ကို ဖြုတ်ထားခြင်း သို့မဟုတ် `--no-mmproj-offload` ([server_app/app.py](server_app/app.py#L247-L248)) သုံးခြင်းဖြင့် MoE experts များ VRAM ထဲ ပို cache နိုင်သည်။
- **Quantization အသေး ပြောင်းစမ်းခြင်း**: `UD-Q4_K_XL` (`~17.63 GB`) အစား `UD-IQ4_XS` (`~15.73 GB`)၊ `UD-Q3_K_XL` (`~13.63 GB`)၊ `UD-IQ3_XXS` (`~11.66 GB`) သို့မဟုတ် `UD-Q2_K_XL` (`~9.14 GB`) ကို သုံးလျှင် `12 GB` VRAM ထဲ weight ပိုဆံ့ (သို့မဟုတ် အပြည့်နီးပါးဆံ့) ၍ RAM offload နည်းပြီး token response ပိုမြန်နိုင်သည် *(သတိ: `Q3`/`Q2` တွင် coding/reasoning တိကျမှု လျော့နိုင်သည်)*။
- **VS Code Prompt Size လျှော့ခြင်း**: **Ask** mode သုံးခြင်း သို့မဟုတ် `chatLanguageModels.json` တွင် `"toolCalling": false` စမ်းသုံးခြင်းဖြင့် VS Code မှ prompt tokens ထောင်ချီ ပို့နေခြင်းကို လျှော့ချနိုင်သည်။

## $\color{red}{\text{Q2. KV Cache f16၊ q8 နှင့် q4 ဘာကွာလဲ၊ ဘာက ပိုပေါ့လဲ}}$

`llama.cpp` (`-ctk` / `-ctv`) နှင့် [server_app/app.py](server_app/app.py#L74) ရှိ `Inkling 2 Mini` KV Cache options များဖြစ်သော `f16`၊ `q8_0` နှင့် `q4_0` တို့တွင် **`q4_0` က အပေါ့ဆုံး (memory အသက်သာဆုံး)** ဖြစ်ပြီး အလေးဆုံးမှ အပေါ့ဆုံးသို့ **`f16` → `q8_0` → `q4_0`** ဖြစ်သည်။

| KV Type | Memory အသုံးပြုမှု | အရည်အသွေး (Accuracy) | သင့်တော်သည့် Context |
|---|---|---|---|
| `f16` | အများဆုံး (`128K` တွင် `4096 MiB` ခန့်) | မူလအပြည့် (အမြင့်ဆုံး) | Context အသေး/အလတ် (`360K` ကျော်လျှင် OOM ဖြစ်နိုင်) |
| `q8_0` | `f16` ၏ **ထက်ဝက်ခန့် (~50%)** | `f16` နှင့် မကွာသလောက် ကောင်း | `128K`–`288K` (`294912`) နေ့စဉ်သုံး sweet spot (`~13.0 tok/s`) |
| `q4_0` | **`f16` ၏ ~1/4 ခန့် (အပေါ့ဆုံး)** | Context အလွန်ရှည်သော ကိန်းဂဏန်းအသေးစိတ်တွင် အနည်းငယ်လျော့နိုင် | `512K` (`524288`) နှင့် `1M` (`1048576`) context များ |

- [01_inkling_2_mini_context_size_test.md](To_Learn/01_inkling_2_mini_context_size_test.md#L42-L43) `512K` benchmark အရ `q4_0` (`9,702 MiB` VRAM, `19.9 GiB` RAM, `9.1 tok/s` gen) သည် memory ပိုပေါ့သောကြောင့် `q8_0` (`8,756 MiB` VRAM, `25.3 GiB` RAM, `6.5 tok/s` gen) ထက် GPU layers ပိုဆံ့ပြီး မြန်နှုန်းပါ ပိုမြန်သည်။
- [server_app/app.py](server_app/app.py#L813-L816) GUI တွင် `q4_0` ကို default ထားပြီး `128K`–`288K` ရွေးလျှင် `q8_0`၊ `512K`–`1M` ရွေးလျှင် `q4_0` သို့ အလိုအလျောက် ချိန်ညှိပေးသည်။

## $\color{red}{\text{Q3. VRAM တိုးသင့်သလား နှင့် ဘယ်လောက်မြန်လာနိုင်သလဲ}}$

**`Inkling 2 Mini` ကို မြန်မြန်သုံးချင်ရင် VRAM တိုးခြင်း (model တစ်ခုလုံး GPU VRAM ထဲ ဆံ့အောင်ထည့်ခြင်း) က အဓိကအကျဆုံး ဖြစ်ပါတယ်။**

### $\color{cyan}{\text{VRAM အနည်းဆုံး ဘယ်လောက်လိုမလဲ}}$

- **အနည်းဆုံး `24 GB` VRAM** (ဥပမာ RTX 3090 / RTX 4090): `UD-Q4_K_XL` (`17.63 GB`) + `mmproj` (`0.64 GB`) + `q4_0`/`q8_0` KV cache (`128K` ctx တွင် ~1–2 GB) ကို RAM offload မပါဘဲ **GPU VRAM ထဲ 100% အပြည့်** တင်နိုင်သည်။ (`16 GB` VRAM ကတ်များတွင်မူ `UD-Q4_K_XL` အပြည့်မဆံ့သေးဘဲ `UD-IQ4_XS` `~15.73 GB` သို့မဟုတ် RAM offload အနည်းငယ် လိုသေးသည်။)
- **အကြံပြု `32 GB+` VRAM** (ဥပမာ RTX 5090 32 GB): [desktop_specs.md](desktop_specs.md#L21) ပါ Thinking Machines model card အကြံပြုချက်အတိုင်း official checkpoint (`~20 GB`, NVFP4/MXFP8) နှင့် context ရှည်များကို အပြည့်သုံးနိုင်သည်။

### $\color{cyan}{\text{Token Speed ခန့်မှန်းချက်}}$

`tok/s` သည် VRAM ပမာဏ (`GB`) တစ်ခုတည်းပေါ် မူတည်ခြင်းမဟုတ်ဘဲ **GPU Memory Bandwidth (`GB/s`)** နှင့် **Inference Engine** (`llama.cpp` vs `vLLM`/`SGLang`) ပေါ် မူတည်သည်-

| Setup | VRAM | Prompt Prefill | Generation (`tok/s`) | မှတ်ချက် |
|---|---|---|---|---|
| လက်ရှိ RTX 3060 + RAM offload | `12 GB` | `~84.3 tok/s` | `~13.7 tok/s` | [01_inkling_2_mini_context_size_test.md](To_Learn/01_inkling_2_mini_context_size_test.md#L26) တွင် တိုင်းတာထားချက် |
| **RTX 3090 / 4090** (`936–1008 GB/s`) | `24 GB` | `1,000+ tok/s` ခန့် | သိသိသာသာ ပိုမြန် | RAM offload ပျောက်သွား၍ prefill နှင့် decode များစွာတက်နိုင် (`llama.cpp` GGUF တွင် loop count ပေါ်မူတည်၍ benchmark လုပ်ရန်လို) |
| **32 GB+ GPU** (official NVFP4 + `vLLM`/`SGLang`) | `32 GB+` | `1,000+ tok/s` | `~200+ tok/s` (reported) | Model card/community report များအရ active params `3.4B–5.4B` MoE ဖြစ်၍ အလွန်မြန်နိုင် |

## $\color{red}{\text{Q4. Online မှ VRAM ရနိုင်သလား နှင့် Solution များ}}$

**ရနိုင်ပါတယ် — `Inkling 2 Mini` ကို Online Cloud GPU များပေါ်တွင် တင်၍ VS Code မှ ချိတ်သုံးနိုင်သလို Paid (Pay-as-you-go) နှင့် Free tier နည်းလမ်းများ ရှိပါတယ်။**

### $\color{cyan}{\text{၁။ အခမဲ့ Cloud GPU များ}}$

- **Kaggle Notebooks (`Dual T4 — 2 × 16 GB = 32 GB VRAM`)**: အပတ်စဉ် ~30 GPU hours အခမဲ့ရသည် (phone verification လို)။ `llama.cpp` tensor split (`-ts 1,1`) ဖြင့် `Inkling-2-Mini-UD-Q4_K_XL` (`17.63 GB`) ကို T4 နှစ်လုံးပေါ် တင်စမ်းနိုင်သော်လည်း session max 12 နာရီ၊ idle timeout နှင့် tunnel (`cloudflared`/`ngrok`) လိုသည်။
- **Lightning AI Studios (`L4 24 GB` / `T4 16 GB`)**: လစဉ် free credits (~15+ GPU hours ဝန်းကျင်) ရပြီး workspace persist ဖြစ်သည်။ `L4 (24 GB)` ရပါက `UD-Q4_K_XL` ကို GPU 1 လုံးတည်းပေါ် 100% VRAM ဖြင့် စမ်းနိုင်သော်လည်း credit ကုန်လျှင် ရပ်သည်။
- **Google Colab Free (`T4 — 16 GB VRAM`)**: Dynamic quota နှင့် ~90 min idle timeout ရှိပြီး `16 GB` သာဖြစ်၍ `UD-Q4_K_XL` (`17.63 GB`) အပြည့်မဆံ့ပါ (`UD-IQ4_XS` `~15.73 GB` သို့မဟုတ် `UD-Q3_K_XL` `~13.63 GB` ကို `mmproj` မပါဘဲ စမ်းနိုင်သည်)။
- **Hugging Face Spaces (ZeroGPU)**: Web demo UI များအတွက်သာ shared GPU ခဏပေးခြင်းဖြစ်၍ VS Code Copilot API server အဖြစ် အမြဲသုံးရန် မသင့်တော်ပါ။

### $\color{cyan}{\text{၂။ Pay-as-you-go Cloud GPU များ}}$

- **Vast.ai / RunPod / Modal**: လစဉ်ကြေး မပေးရဘဲ သုံးသည့်နာရီအလိုက်သာ ကျသင့်သည် (`RTX 3090 / 4090 24 GB` သို့မဟုတ် `L4 24 GB` ကို ~$0.15–$0.40/hr ဝန်းကျင်)။ `Inkling-2-Mini-UD-Q4_K_XL` ကို RAM offload မပါဘဲ 100% VRAM ဖြင့် run နိုင်ပြီး `32 GB+` GPU ငှားပါက official NVFP4/MXFP8 checkpoint ကို `vLLM`/`SGLang` ဖြင့်ပင် run နိုင်သည်။

### $\color{cyan}{\text{၃။ Local RTX 3060 ပေါ်တွင် Inkling 2 Mini အမြန်ဆုံးသုံးနည်း}}$

- ငွေထပ်မကုန်ဘဲ local `12 GB` VRAM ပေါ်မှာပဲ `Inkling 2 Mini` ကို response အမြန်ဆုံးရအောင် သုံးလိုပါက-
  1. `UD-Q4_K_XL` (`~17.63 GB`) အစား `UD-IQ3_XXS` (`~11.66 GB`) သို့မဟုတ် `UD-Q3_K_XL` (`~13.63 GB`) ကို စမ်းသုံးပါ (VRAM cache hit များစွာတက်၍ token generation မြန်လာနိုင်သည်; accuracy tradeoff ကို စစ်ရန်လို)။
  2. `--reasoning-effort low` (သို့ `none`)၊ `-ctk q4_0 -ctv q4_0`၊ `--no-mmproj-offload` (သို့ vision မလိုလျှင် `mmproj` ဖြုတ်) နှင့် context size (`32K`–`64K`) လျှော့ထားပါ။
  3. VS Code တွင် **Ask** mode (`"toolCalling": false`) ဖြင့် prompt tokens နည်းအောင် သုံးပါ။

## $\color{red}{\text{References}}$

- [01_inkling_2_mini_local_server_setup_(server_side).md](01_inkling_2_mini_local_server_setup_(server_side).md)
- [02_link_with_vs_code_(client_side).md](02_link_with_vs_code_(client_side).md)
- [desktop_specs.md](desktop_specs.md)
- [To_Learn/01_inkling_2_mini_context_size_test.md](To_Learn/01_inkling_2_mini_context_size_test.md)
- [server_app/app.py](server_app/app.py)
- [Unsloth — Inkling 2 Mini GGUF](https://huggingface.co/unsloth/Inkling-2-Mini-GGUF)
