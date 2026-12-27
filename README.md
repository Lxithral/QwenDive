<h1 align="center"><img src="assets/hero.svg" width="100%" alt="QwenDive · 千跃"></h1>

<p align="center">
  <a href="https://huggingface.co/Qwen/Qwen4-35B-A3B-FP8"><img src="assets/model-weights.svg" height="24" alt="Hugging Face · Qwen4-35B-A3B-FP8"></a>
  <a href="https://www.bilibili.com/video/BV19vSJz9ERh"><img src="assets/bilibili.svg" height="24" alt="Bilibili Demo"></a>
  <img src="assets/lang-en-active.svg" height="24" alt="English">
  <a href="README_zh.md"><img src="assets/lang-zh.svg" height="24" alt="简体中文"></a>
</p>

**QwenDive is a Windows copilot you can interrupt.** Press `Alt+D`, circle a button, and ask what it does. QwenDive shows an explanation beside it. While a task runs, you can correct the target, say stop, or queue the next step.

| Advantage | How it works |
| --- | --- |
| Talk while it works | On-device recognition keeps listening in Chinese and English. CAM++ learns your voice from confirmed commands to reduce accidental triggers. |
| Skip the model for everyday actions | Windows handles shortcuts such as opening Calculator, adjusting volume, and scrolling locally. |
| Point to a control | Qwen4 combines 1080p video with the Windows UI Automation tree. Video and control use separate WSS connections on one TCP port, 8151. |

**Privacy** The client starts asleep in the tray. When awake, it streams the screen to your gateway. Microphone audio stays on your PC. Model requests include transcripts, window and control details, speaker scores, and a summary of recent activity.

[Callout preview](assets/callout_preview.png) · [Architecture and benchmarks (Chinese)](docs/ARCHITECTURE.md) · [MIT license](LICENSE)

## Performance

In project tests, transcription took **80–240 ms** on a Windows laptop CPU. A warm 1080p planning step took **550–1,100 ms** on two 48 GB RTX 4090 GPUs. These are per-stage measurements. Network and task complexity also affect response time.

## Quick start

Clone the repository on both machines and run the following steps from the project root with Python 3.10–3.12.

```bash
git clone https://github.com/SSS-Sunshine/QwenDive.git
cd QwenDive
```

### Option A: hosted API key (no GPU server)

The gateway can also call a hosted OpenAI-compatible chat API, such as the `qwen4-35b-a3b` model on [Qwen Cloud](https://www.qwencloud.com). The API key lives only in `.env` on the gateway side; the client still connects with `QWENDIVE_TOKEN`.

1. Create an API key in the [Qwen Cloud console](https://home.qwencloud.com/api-keys). Keys are region-specific: Singapore uses `ap-southeast-1.maas.qwencloudapi.com`, Beijing uses `cn-beijing.maas.qwencloudapi.com`.
2. Edit `.env` (one file can serve both gateway and client when everything runs on one Windows laptop):

```ini
QWENDIVE_SERVER=wss://127.0.0.1:8151/ws/skydive-native
QWENDIVE_TOKEN=change-me-to-a-strong-token
QWENDIVE_VLLM_URL=https://ap-southeast-1.maas.qwencloudapi.com/compatible-mode/v1
QWENDIVE_VLLM_MODEL=qwen4-35b-a3b
QWENDIVE_VLLM_API_KEY=sk-your-key
QWENDIVE_VLLM_API_STYLE=openai
```

3. Start only the gateway; skip `serve_qwen4_vlm.sh`:
   - Windows: `pip install -r requirements-server.txt`, then `.\server\scripts\start_gateway.bat`
   - Linux: `pip install -r requirements-server.txt`, then `./server/scripts/start_gateway.sh 8151 127.0.0.1`
4. Set up the Windows client as usual.

`QWENDIVE_VLLM_API_STYLE=openai` drops the vLLM-only `chat_template_kwargs` / `reasoning_effort` fields, disables thinking through top-level `enable_thinking: false`, and marks JSON schemas `strict: true`. `qwen4-35b-a3b` returns valid JSON but does not enforce the schema; pick a schema-capable model such as `qwen4-max` if you need strict enforcement. With a hosted API, screen frames and command context are sent to that provider. For DeepSeek models (including vision-capable DeepSeek V4.1 Flash behind an OpenAI-compatible router), use `QWENDIVE_VLLM_API_STYLE=deepseek`, which disables thinking through `reasoning_effort: none`.

### Option B: self-hosted vLLM server (Linux GPU)

Install a Qwen4-compatible vLLM separately. The launcher loads weights from [Hugging Face](https://huggingface.co/Qwen/Qwen4-35B-A3B-FP8) by default. Set `MODEL_PATH` to use a local copy.

```bash
cp .env.example .env
# Set a strong random QWENDIVE_TOKEN in .env
pip install -r requirements-server.txt
./server/scripts/serve_qwen4_vlm.sh 0,1 8145 2 32768
# Start the gateway in a second terminal from the repository root
./server/scripts/start_gateway.sh 8151 0.0.0.0
```

### Windows 10 / 11 client · PowerShell

```powershell
Copy-Item .env.example .env
# In .env, replace YOUR_SERVER_HOST and set the same QWENDIVE_TOKEN
pip install -r requirements-client.txt
winget install Gyan.FFmpeg
python scripts/download_models.py
.\client\start_qwendive.bat
```

Click the tray icon to wake or sleep. Right-click for listening and approval settings. Press `Esc` to clear annotations or stop an action, or move the pointer to the top-left corner to stop.

## Acknowledgments

Qwen · vLLM · XGrammar · sherpa-onnx · SenseVoice · Silero VAD · 3D-Speaker · OpenAI Skydive · MiniSkydive · OpenSkydive · FlashCUA · Agent S2 · StructAgent
