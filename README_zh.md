<h1 align="center"><img src="assets/hero.svg" width="100%" alt="QwenDive · 千跃"></h1>

<p align="center">
  <a href="https://huggingface.co/Qwen/Qwen4-35B-A3B-FP8"><img src="assets/model-weights.svg" height="24" alt="Hugging Face · Qwen4-35B-A3B-FP8"></a>
  <a href="https://www.bilibili.com/video/BV19vSJz9ERh"><img src="assets/bilibili.svg" height="24" alt="哔哩哔哩测试视频"></a>
  <a href="README.md"><img src="assets/lang-en.svg" height="24" alt="English"></a>
  <img src="assets/lang-zh-active.svg" height="24" alt="简体中文">
</p>

**千跃是可以随时打断的 Windows 桌面助手。** 按 `Alt+D` 圈出一个按钮，问“这个选项有什么用？”千跃会在旁边显示讲解。执行任务时，你也可以说“停一下，换左边那个”，或追加下一步。

| 优势 | 工作方式 |
| --- | --- |
| 边做边听 | 本地持续识别中英文，支持中途纠正、急停和任务排队。CAM++ 从已确认的指令学习声纹，减少旁人说话造成的误触发。 |
| 常用操作走本地 | 打开计算器、调音量、滚屏等直接调用 Windows，省去模型往返。 |
| 结合画面与控件定位 | Qwen4 同时参考 1080p 画面与 Windows UI 自动化控件树。视频和控制各用一条 WSS 连接，共用 TCP 8151。 |

**数据边界**　默认托盘休眠。唤醒后，麦克风音频留在本机，屏幕画面会传到你的网关。需要模型处理的请求还会发送转写文本、窗口和控件信息、声纹分数及近期操作摘要。

[查看讲解卡片](assets/callout_preview.png) · [架构与实测数据](docs/ARCHITECTURE.md) · [MIT 许可](LICENSE)

## 实测表现

项目测试中，Windows 笔记本 CPU 语音识别耗时 **80–240 ms**。双 48 GB RTX 4090 运行 Qwen4 时，预热后的 1080p 单步规划耗时 **550–1,100 ms**。两项均为分阶段耗时，端到端延迟还受网络和任务影响。

## 快速开始

两台机器分别克隆仓库，进入项目根目录，使用 Python 3.10–3.12。

```bash
git clone https://github.com/SSS-Sunshine/QwenDive.git
cd QwenDive
```

### 方案 A：云端 API Key（不用自己部署 GPU）

网关也可以直接调用托管的 OpenAI 兼容接口，例如 [Qwen Cloud](https://www.qwencloud.com) 的 `qwen4-35b-a3b`。API Key 只保存在网关侧的 `.env` 里，客户端仍然只用 `QWENDIVE_TOKEN` 连接网关。

1. 在 [Qwen Cloud 控制台](https://home.qwencloud.com/api-keys) 创建 API Key（Key 按区域创建：新加坡用 `ap-southeast-1.maas.qwencloudapi.com`，北京用 `cn-beijing.maas.qwencloudapi.com`，不能混用）。
2. 编辑 `.env`（单机运行时网关和客户端在同一台 Windows 上，可共用一份）：

```ini
QWENDIVE_SERVER=wss://127.0.0.1:8151/ws/skydive-native
QWENDIVE_TOKEN=换成一个强随机串
QWENDIVE_VLLM_URL=https://ap-southeast-1.maas.qwencloudapi.com/compatible-mode/v1
QWENDIVE_VLLM_MODEL=qwen4-35b-a3b
QWENDIVE_VLLM_API_KEY=sk-你的key
QWENDIVE_VLLM_API_STYLE=openai
```

3. 只启动网关，不需要运行 `serve_qwen4_vlm.sh`：
   - Windows：`pip install -r requirements-server.txt`，然后 `.\server\scripts\start_gateway.bat`
   - Linux：`pip install -r requirements-server.txt`，然后 `./server/scripts/start_gateway.sh 8151 127.0.0.1`
4. Windows 客户端照常：`pip install -r requirements-client.txt`、`winget install Gyan.FFmpeg`、`python scripts/download_models.py`、`.\client\start_qwendive.bat`。

说明：`QWENDIVE_VLLM_API_STYLE=openai` 会去掉 vLLM 专用的 `chat_template_kwargs` / `reasoning_effort`，改用顶层 `enable_thinking: false` 关闭思考，并给 JSON Schema 补上 `strict: true`。`qwen4-35b-a3b` 的 JSON Schema 模式不严格约束结构（仍返回合法 JSON）；需要严格 schema 可换 `qwen4-max` 等支持的模型。走云端时，屏幕截图和指令上下文会发给模型服务商。用 DeepSeek（含经 OpenAI 兼容路由转发的 DeepSeek V4.1 Flash 等视觉型号）时把 `QWENDIVE_VLLM_API_STYLE` 改成 `deepseek`，通过 `reasoning_effort: none` 关闭思考。

### 方案 B：自建 vLLM 服务端（Linux GPU）

单独安装支持 Qwen4 的 vLLM。启动脚本默认从 [Hugging Face](https://huggingface.co/Qwen/Qwen4-35B-A3B-FP8) 加载权重，也可通过 `MODEL_PATH` 指定本地目录。

```bash
cp .env.example .env
# 在 .env 中为 QWENDIVE_TOKEN 设置强随机密钥
pip install -r requirements-server.txt
./server/scripts/serve_qwen4_vlm.sh 0,1 8145 2 32768
# 在另一个终端的项目根目录启动网关
./server/scripts/start_gateway.sh 8151 0.0.0.0
```

### Windows 10 / 11 客户端 · PowerShell

```powershell
Copy-Item .env.example .env
# 编辑 .env，替换 YOUR_SERVER_HOST 并填入相同的 QWENDIVE_TOKEN
pip install -r requirements-client.txt
winget install Gyan.FFmpeg
python scripts/download_models.py
.\client\start_qwendive.bat
```

单击托盘图标唤醒或休眠，右键调整监听与审批设置。`Esc` 清除标注或急停，鼠标移至屏幕左上角也可急停。

## 致谢

Qwen · vLLM · XGrammar · sherpa-onnx · SenseVoice · Silero VAD · 3D-Speaker · OpenAI Skydive · MiniSkydive · OpenSkydive · FlashCUA · Agent S2 · StructAgent
