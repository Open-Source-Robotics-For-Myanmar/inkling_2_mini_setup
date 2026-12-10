# $\color{#00c853}{\text{llama server Parameter များကို နားလည်ရန်}}$

[Server setup guide](./01_inkling_2_mini_local_server_setup_(server_side).md) ထဲက command တွေမှာ parameter အများကြီး ပါပါတယ်။ ဒီစာမျက်နှာမှာ အဲဒီ parameter တွေ ဘာလုပ်သလဲဆိုတာကို အုပ်စုခွဲပြီး ရိုးရိုးရှင်းရှင်း ရှင်းပြထားပါတယ်။

Server စတင်တဲ့အခါ setup guide ထဲက model အလိုက် command ကို သုံးပါ။ အောက်ပါအချက်တွေက parameter တစ်ခုချင်းရဲ့ ရည်ရွယ်ချက်ကို နားလည်ဖို့ အထောက်အကူပြုပါလိမ့်မယ်။

## $\color{red}{\text{အရင်ဆုံး သိထားရမည့်အချက်များ}}$

- Server တစ်ကြိမ်မှာ **model တစ်ခုသာ** ဖွင့်ပါ။
- Model သုံးမျိုးလုံးမှာ မူလ context က `256K` ဖြစ်ပါတယ်။ Context ကြီးလေ memory ပိုသုံးပြီး server နှေးနိုင်ပါတယ်။
- `CUDA out of memory` ဖြစ်ရင် `--ctx-size` ကို လျှော့ကြည့်ပါ။ Qwen3-Coder အတွက် `-ctk q4_0 -ctv q4_0` ကို မူလအတိုင်းထားပါ။
- Setup guide ထဲက sampling တန်ဖိုးတွေကို model အလိုက် သတ်မှတ်ထားတာဖြစ်လို့ အရင်ဆုံး မပြောင်းဘဲ သုံးပါ။

## $\color{red}{\text{Model နှင့် context}}$

| Parameter | အဓိပ္ပာယ် | Setup guide မှာ သုံးထားပုံ |
|---|---|---|
| `--model` | ဖွင့်မယ့် GGUF model ဖိုင် | Model တစ်ခုစီမှာ ဖိုင်လမ်းကြောင်း မတူပါ။ |
| `--mmproj` | ပုံတွေကို နားလည်ဖို့ အသုံးပြုတဲ့ vision ဖိုင် | Inkling နဲ့ Qwen3.6 မှာ သုံးတယ်။ Qwen3-Coder မှာ မပါဘူး။ |
| `--ctx-size` | Prompt နဲ့ အဖြေတို့အတွက် အသုံးပြုနိုင်တဲ့ context အရွယ် | `262144` က `256K` ဖြစ်တယ်။ |
| `--n-predict -1` | အဖြေထုတ်ရာမှာ server ဘက်က token အရေအတွက်ကို မကန့်သတ်ဘူး | Client က output limit သတ်မှတ်နိုင်သေးတယ်။ |
| `--parallel` | တစ်ချိန်တည်း လက်ခံမယ့် request အရေအတွက် | Setup guide မှာ `1` သုံးထားတယ်။ |

Qwen3.6 နဲ့ Qwen3-Coder ကို `256K` ထက် ပိုသုံးမယ်ဆိုရင် Yarn parameter တွေ ထပ်လိုပါတယ်။ ဥပမာ `--ctx-size 524288` နဲ့ `--rope-scale 2` က context ကို `512K` အဖြစ် တိုးဖို့ သုံးတာပါ။

## $\color{red}{\text{GPU နှင့် memory}}$

| Parameter | အဓိပ္ပာယ် |
|---|---|
| `-ngl 99` | Model layer တွေကို GPU ပေါ်တင်နိုင်သလောက် တင်တယ်။ Memory မလုံလောက်ရင် ဒီတန်ဖိုးကို လျှော့နိုင်တယ်။ |
| `-fa on` | Flash Attention ကို ဖွင့်ပြီး memory နဲ့ တွက်ချက်မှုကို ပိုထိရောက်စေတယ်။ |
| `-cmoe --moe-cache-mib auto` | MoE model ရဲ့ expert များကို RAM ထဲထားပြီး အသုံးများတဲ့အပိုင်းကို GPU memory ထဲ cache လုပ်တယ်။ |
| `--no-mmproj-offload` | Vision ဖိုင်ကို GPU memory ထဲ မတင်ဘဲ VRAM ချွေတာတယ်။ |
| `--ubatch-size` | Prompt ကို အပိုင်းငယ် ဘယ်လောက်စီ တွက်မလဲ သတ်မှတ်တယ်။ Inkling မှာ `256`၊ Qwen မှာ `512` သုံးထားတယ်။ |
| `-ctk`, `-ctv` | Key နဲ့ Value KV cache ကို ဘယ်အမျိုးအစားနဲ့ သိမ်းမလဲ ရွေးတယ်။ |

Qwen3-Coder က `256K` context မှာ VRAM ပိုလိုတဲ့အတွက် `-ctk q4_0 -ctv q4_0` သုံးထားပါတယ်။ `q8_0` ပြောင်းရင် VRAM မလုံလောက်နိုင်ပါတယ်။

## $\color{red}{\text{အဖြေထုတ်ပုံနှင့် tool calling}}$

| Parameter | အဓိပ္ပာယ် |
|---|---|
| `--jinja` | Model ရဲ့ chat template ကို သုံးတယ်။ Tool calling အတွက်လည်း လိုအပ်တယ်။ |
| `--reasoning-effort` | Inkling ရဲ့ thinking အဆင့်ကို သတ်မှတ်တယ်။ `none` က ပုံမှန်အဖြေ၊ `low` က thinking အနည်းငယ် ဖြစ်တယ်။ |
| `--chat-template-kwargs` | Qwen3.6 ရဲ့ chat template မှာ thinking ကို ဖွင့်/ပိတ်တယ်။ |
| `--temp` | အဖြေမှာ စကားလုံးရွေးချယ်မှု ဘယ်လောက်ကွဲပြားမလဲ သတ်မှတ်တယ်။ နည်းလေ ပိုတည်ငြိမ်လေ ဖြစ်တယ်။ |
| `--top-p`, `--top-k`, `--min-p` | နောက်ထွက်မယ့် token ရွေးချယ်မှုကို ကန့်သတ်တယ်။ Model အလိုက် setup guide ပါတန်ဖိုးကို သုံးပါ။ |
| `--presence-penalty` | အရင်ကပြောပြီးသား အကြောင်းအရာကို ထပ်ပြောတာ လျှော့ပေးတယ်။ |
| `--repeat-penalty` | ထပ်နေတဲ့ စကားလုံးနဲ့ token တွေကို လျှော့ပေးတယ်။ |

ဒီတန်ဖိုးတွေကို တစ်ခုချင်း စမ်းပြောင်းတာထက် setup guide ထဲက model သက်ဆိုင်ရာတန်ဖိုးအတိုင်း စသုံးတာ ပိုသင့်တော်ပါတယ်။

## $\color{red}{\text{Network နှင့် သိမ်းဆည်းမှု}}$

| Parameter | အဓိပ္ပာယ် |
|---|---|
| `--alias` | Client က ခေါ်သုံးမယ့် model ID ဖြစ်တယ်။ VS Code သို့မဟုတ် OpenCode config ထဲက ID နဲ့ တူရမယ်။ |
| `--host 0.0.0.0` | Network ပေါ်က အခြားစက်တွေ ချိတ်နိုင်အောင် ဖွင့်တယ်။ |
| `--port 8081` | Server သုံးမယ့် port ဖြစ်တယ်။ Client URL မှာလည်း ဒီ port ကို သုံးရမယ်။ |
| `--slot-save-path` | Server ရဲ့ slot data သိမ်းမယ့် folder ကို သတ်မှတ်တယ်။ |

`LD_LIBRARY_PATH` က llama-server parameter မဟုတ်ပါ။ ဒီ setup မှာ local CUDA 13 library ကို ရှာတွေ့ဖို့ server မစခင် သတ်မှတ်ပေးတာပါ။

## $\color{red}{\text{References}}$

- [Server setup guide](./01_inkling_2_mini_local_server_setup_(server_side).md) — Model တစ်ခုချင်းစီအတွက် command အပြည့်အစုံ
- [Server app guide](../01_server_app/README.md) — GUI ဖြင့် model server ဖွင့်နည်း
- [Inkling context size tests](../To_Learn/01_inkling_2_mini_context_size_test.md) — Context အရွယ်အစား စမ်းသပ်ချက်များ
