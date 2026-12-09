# $\color{#00c853}{\text{Inkling 2 Mini အတွက် Desktop သတ်မှတ်ချက်}}$

ဖတ်ရှုသည့်အချိန်: 2026-12-01  
စက်: Ubuntu 22.04.5 LTS, x86-64

## $\color{red}{\text{Desktop Hardware}}$

| အရောင် | အစိတ်အပိုင်း | စက်တွင်တွေ့ရှိချက် | Inkling 2 Mini နှင့် နှိုင်းယှဉ်ချက် |
|---|---|---|---|
| 🟢 | CPU | Intel Core i7-11700, 8 cores / 16 threads, 2.50 GHz (အမြင့်ဆုံး 4.90 GHz) | လုံလောက်သော desktop CPU ဖြစ်သည်။ Model card မှာ CPU အနည်းဆုံးလိုအပ်ချက် သီးခြားမဖော်ပြထားပါ။ |
| 🟢 | GPU | NVIDIA GeForce RTX 3060 LHR (GA106) | NVIDIA GPU ကို အသုံးပြုနိုင်သည်။ |
| 🟢 | RAM | 64 GB ထည့်ထားသည် (Linux က 62.7 GiB ခန့်မြင်သည်)၊ စစ်ချိန်တွင် 55 GiB ခန့် available | CPU/RAM offload စမ်းရန် RAM ပမာဏကောင်းသည်။ |
| 🔴 | VRAM | 12 GB GDDR6 (စစ်ချိန်တွင် 394 MiB သုံးနေပြီး 11.6 GiB ခန့်ကျန်) | Official model card က အခြား GPU များအတွက် VRAM 32 GB နှင့်အထက်ကို အကြံပြုထားသည်။ 12 GB သည် အကြံပြုချက်အောက်ရှိသည်။ |
| 🟢 | GPU compute capability | 8.6 | RTX 3060 ၏ Ampere compute capability ဖြစ်သည်။ |
| 🟢 | NVIDIA driver / CUDA | Driver 580.196.11၊ CUDA 13.0 | `nvidia-smi` က ဖော်ပြသည့် driver နှင့် CUDA version ဖြစ်သည်။ |

အရောင်အဓိပ္ပာယ်: 🟢 တွေ့ရှိချက် သို့မဟုတ် အသုံးပြုနိုင်မှုကောင်း၊ 🟡 ကန့်သတ်ချက်ဖြင့် စမ်းသပ်နိုင်၊ 🔴 official အကြံပြုချက်မမီ။ CPU အတွက် official minimum မရှိသဖြင့် အရောင်သည် အထွေထွေသုံးသပ်ချက်သာဖြစ်သည်။

## $\color{red}{\text{Local Hosting သုံးသပ်ချက်}}$

Thinking Machines ၏ model card အရ Inkling 2 Mini checkpoint သည် NVFP4 နှင့် MXFP8 ရောစပ်ထားသော 20 GB ခန့်ဖြစ်ပြီး၊ အခြား GPU/platform များအတွက် VRAM 32 GB နှင့်အထက်ကို အကြံပြုထားသည်။ ဒီ desktop ၏ RTX 3060 တွင် VRAM 12 GB သာရှိသောကြောင့် official checkpoint ကို GPU တစ်ခုတည်းပေါ် အပြည့်တင်ရန် မလုံလောက်ပါ။

စတင်စမ်းသပ်ရန် quantized GGUF ကို `llama.cpp` ဖြင့်သုံးပြီး RAM ထဲသို့အချို့ offload လုပ်နိုင်သည်။ သို့သော် runtime, quantization, context length ပေါ်မူတည်၍ အမြန်နှုန်းနှင့် အလုပ်လုပ်နိုင်မှုကွာနိုင်ပြီး၊ 1M-token အမြင့်ဆုံး context ကို ဒီစက်ပေါ်မှာ အပြည့်အသုံးပြုနိုင်မည်ဟု မယူဆသင့်ပါ။ Model card က quantized GGUF နှင့် `llama.cpp` ကို ဖော်ပြထားသော်လည်း ဤတိကျသော desktop configuration ကို အတည်ပြုထားခြင်း မဟုတ်ပါ။

### $\color{cyan}{\text{အကျဉ်းချုပ်}}$

ဒီစက်တွင် Inkling 2 Mini ကို local server အဖြစ် စမ်းသပ်နိုင်ဖွယ်ရှိသော်လည်း၊ **12 GB VRAM ကြောင့် quantized GGUF နှင့် RAM offload လမ်းကြောင်းကိုသာ စတင်စမ်းသပ်ရန် သင့်တော်သည်**။ ပိုမိုပြည့်စုံသော GPU inference အတွက် 32 GB နှင့်အထက် VRAM ကို ရည်မှန်းပါ။

## $\color{red}{\text{References}}$

- [Thinking Machines Lab — Inkling 2 Mini Model Card](https://thinkingmachines.ai/model-card/inkling-2-mini/) — checkpoint အရွယ်အစား၊ အကြံပြု hardware နှင့် software။
- [Hugging Face — Inkling 2 Mini](https://huggingface.co/thinkingmachines/Inkling-2-Mini) — official model files နှင့် inference နည်းလမ်းများ။
- [Hugging Face Transformers — Inkling 2 Mini](https://huggingface.co/docs/transformers/model_doc/inkling2_loop) — model architecture နှင့် Transformers အသုံးပြုပုံ။
- Desktop specification များကို `192.168.1.34` ပေါ်ရှိ စက်မှ SSH ဖြင့် `lscpu`, `free`, `/proc/meminfo`, `lspci`, `nvidia-smi` command များဖြင့် ဖတ်ယူထားသည်။
