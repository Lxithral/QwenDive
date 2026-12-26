# QwenDive（千跃）

**全双工端云协同桌面副驾驶（Full-Duplex Voice & Vision Desktop Co-Pilot）**  
基于开源 **`Qwen4-35B-A3B-FP8`** + 端侧 **`SenseVoice-Small int8` / `Silero VAD v5` / `CAM++` 自适应声纹** + **Windows 原生 C++ COM UIA** + **单端口双 WSS H.264 AUD 流式传输**。

![QwenDive Callout Preview](assets/callout_preview.png)

---

## ✨ 核心特性

- **端侧极速语音，0 音频公网上传**：在 Windows 笔记本 CPU 本地完成 `Silero VAD v5`（629 KB）+ `SenseVoice-Small int8`（228 MB，锁定中英混说、0 日语误出、自带 AED 声学事件过滤），每句仅上传 `~150 B` 文本。
- **免录入 3 区间自适应声纹锁 + 四层选择性执行**：`3D-Speaker CAM++`（27 MB，`~50 ms`）无需手动录 5 秒音频，前 2 条真实指令自动学习并持久化主人声纹；结合 L0–L3 门控与会议软件感知，只执行对它说的话，忽略旁人聊天与视频外放。
- **真全双工执行中实时纠偏**：动作执行中途继续说话 100% 持续记录不丢句——喊停秒级 `barge_in`、纠正提醒（如“Antigravity 在下面开着呢”）立刻 `live_steering` 掉头修正、“然后/再打开…”自动进入任务队列接续执行。
- **零大模型本地 `< 20 ms` 快捷动作**：高频应用启动、音量调节、滚屏、编辑快捷键、百度/B 站直达搜索直接在本地 Win32 秒执行。
- **1080p H.264 AUD + 原生 C++ COM UIA 融合**：单公网端口（`8151/TCP`）双 WSS 通道，1080p 屏幕流仅 `8–15 KB/s`（`err=0`）；常驻 STA 线程 `76–91 ms` 穿透 Electron/Chrome/VS Code 13+ 层 DOM 提取控件精确坐标。
- **XGrammar 100% 合法 JSON + StructAgent 因果账本**：vLLM 原生 `json_schema` 硬件级结构化解码（强制 `enable_thinking: False`），维护 `plan / completed / next_step` 多步闭环、动作后新鲜帧同步与反敷衍屏幕真讲解兜底。
- **1:1 极简隐私优先桌面 UI**：默认托盘待机（0 麦克风句柄、0 录屏、**默认静音不外放语音**）；`WDA_EXCLUDEFROMCAPTURE` 隐身 7 瓣云朵球；`Alt+D` 双向屏幕红笔圈选；任意位置就近毛玻璃 **Callout 卡片**；本地 SQLite 情景记忆与异步后台 PowerShell 子任务（高危命令弹窗审批）。

---

## 🏗️ 整体架构

```mermaid
flowchart LR
    subgraph Client["Windows 客户端 (client/)"]
        Audio["WASAPI 16kHz -> Silero VAD v5\nSenseVoice-Small int8 (仅中英)\nCAM++ 3区间自适应声纹"]
        Local["<20ms 本地快捷键\nSQLite 情景记忆\n异步后台 PowerShell 子任务"]
        Sense["FFmpeg 1080p H.264 AUD (8~15 KB/s)\n原生 C++ COM UIA (76~91ms)"]
        UI["PyQt5 极简桌面层 (WDA隐身)\n7瓣云朵球 · Alt+D 红笔 · 就近 Callout"]
    end

    subgraph Server["Linux GPU 服务器 (server/)"]
        GW["0-GPU CPU 网关 :8151\nFastAPI + PyAV (err=0)\nL2快滤 · StructAgent账本 · 实时纠偏"]
        VLM["vLLM :8145\nQwen4-35B-A3B-FP8 (TP=2)\nPrefix Cache + XGrammar json_schema"]
    end

    Audio -->|"本地直达"| Local
    Audio -->|"~150B UTF-8 文本 (0音频上传)"| GW
    Sense -->|"独立 WSS 视频通道 + UIA"| GW
    GW --> VLM --> GW --> UI
```

更完整的技术细节、模块设计与实测指标见 **[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)**。

---

## 📂 目录结构

```text
QwenDive/
├── client/                     # Windows 端侧全双工客户端
│   ├── qwendive_app.py         # PyQt5 极简 UI、托盘待机、H.264 AUD 推流、Win32 执行、画笔与 Callout
│   ├── edge_audio.py           # 本地 Silero VAD v5 + SenseVoice-Small int8 + CAM++ 自适应声纹
│   ├── local_shortcuts.py      # 零大模型 <20ms 本地快捷操作
│   ├── uia_inspector.py        # 常驻 STA 线程原生 C++ COM UIA 控件树提取
│   ├── memory_store.py         # 本地 SQLite 情景记忆与关键帧缩略图回溯
│   ├── subtask_runner.py       # 异步后台 PowerShell 子任务与高危命令安全门控
│   └── start_qwendive.bat      # Windows 单实例托盘启动脚本
├── server/                     # Linux 端 0-GPU 网关与 vLLM 启动脚本
│   ├── gateway.py              # QwenDive-Gateway v5.0 (FastAPI + PyAV + XGrammar + StructAgent)
│   ├── voice_pipeline.py       # L1/L2 选择性执行快滤与快通规则
│   └── scripts/
│       ├── serve_qwen4_vlm.sh          # vLLM Qwen4-35B-A3B-FP8 启动脚本
│       ├── start_gateway.sh            # 0-GPU CPU 网关 (:8151 HTTPS/WSS) 启动脚本
│       └── generate_self_signed_cert.sh # 自签名 TLS 证书生成脚本
├── scripts/
│   └── download_models.py      # 一键下载端侧 ONNX 权重至 client/models/
├── docs/
│   └── ARCHITECTURE.md         # 完整技术栈与架构白皮书
├── .env.example                # 环境变量配置模板
├── requirements-client.txt     # Windows 客户端依赖
└── requirements-server.txt     # Linux CPU 网关依赖
```

---

## 🚀 快速开始

### 1. 服务器端部署（Linux + 2× 48 GB GPU）

```bash
# 1) 克隆仓库并配置环境变量
git clone https://github.com/SSS-Sunshine/QwenDive.git
cd QwenDive
cp .env.example .env
# 编辑 .env，设置一个强随机 QWENDIVE_TOKEN

# 2) 启动 Qwen4-35B-A3B-FP8（vLLM，默认监听 127.0.0.1:8145）
MODEL_PATH=/path/to/Qwen4-35B-A3B-FP8 ./server/scripts/serve_qwen4_vlm.sh 0,1 8145 2 32768

# 3) 安装 0-GPU CPU 网关依赖并启动（默认监听 0.0.0.0:8151 HTTPS/WSS）
pip install -r requirements-server.txt
./server/scripts/start_gateway.sh 8151 0.0.0.0
```

> 网关仅需对外开放单个端口 **`8151/TCP`**（同时承载 `/ws/skydive-native` 控制通道与 `/ws/skydive-video` 视频通道），显存占用 **`0 MiB`**。  
> 健康检查：`curl -k https://YOUR_SERVER_HOST:8151/api/health`

### 2. 客户端部署（Windows 10 / 11）

```powershell
# 1) 安装 Python 依赖（推荐 Python 3.10 - 3.12）
pip install -r requirements-client.txt

# 2) 安装 FFmpeg（用于 1080p H.264 AUD 零延迟抓屏）
winget install Gyan.FFmpeg

# 3) 一键下载端侧语音与声纹 ONNX 权重（Silero VAD + SenseVoice-Small int8 + CAM++）
python scripts/download_models.py

# 4) 配置服务器地址与密钥
copy .env.example .env
# 编辑 .env，填入 QWENDIVE_SERVER=wss://YOUR_SERVER_HOST:8151/ws/skydive-native 与 QWENDIVE_TOKEN

# 5) 启动（默认静默驻留右下角系统托盘，0 麦克风/录屏占用）
.\client\start_qwendive.bat
# 或直接唤醒启动：
python client/qwendive_app.py --wake
```

---

## 🎛️ 交互与快捷键

| 操作 | 效果 |
| :--- | :--- |
| **单击右下角托盘图标** | 唤醒 / 休眠（休眠时彻底关闭麦克风句柄与 FFmpeg 推流） |
| **右键托盘图标** | 切换静音/语音回复、监听策略、安全确认模式、打开诊断日志、退出 |
| **`Alt + D`** | 开启/退出双向屏幕红笔模式（画完松手即自动穿透并随下句发给 Qwen4） |
| **`Esc`** | 清除屏幕红笔标注 / 急停当前动作 |
| **鼠标移至屏幕左上角 `(0, 0)`** | 硬件级急停 Failsafe |

---

## 📊 实测性能基准

| 指标 | 实测结果 | 环境 |
| :--- | :---: | :--- |
| `Qwen4-35B-A3B-FP8` 纯文本解码 | **`163.6 tok/s`**（`TTFT 42.5 ms`） | 2× 48 GB RTX 4090 (TP=2) |
| `Qwen4-35B-A3B-FP8` 4 并发吞吐 | **`492.2 tok/s`** | 2× 48 GB RTX 4090 (TP=2) |
| 1080p 原图 + XGrammar JSON 规划 | **`162.5 tok/s`**，热单步 **`550–1,100 ms`**，合法率 **`100%`** | Prefix Cache + FP8 KV |
| 端侧 `SenseVoice-Small int8` | **`80–240 ms`**，日语误出 **`0`** | Windows 笔记本 CPU |
| 端侧 `CAM++` 自适应声纹 | **`~50 ms`**（主人 `0.72–0.91` vs 他人 `0.03–0.28`） | 2 句免录入自学习 |
| 原生 C++ COM UIA 控件抓取 | **`76–91 ms`**（28~227 深层控件） | Electron / Edge / Win32 |
| 1080p H.264 AUD 实时解码 | **`10–18 ms`**，`err=0`，码率 `8–15 KB/s` | 单公网 NAT `8151/TCP` |

---

## 🙏 致谢与参考

QwenDive 的交互与工程设计借鉴了以下优秀项目：
- **Qwen / vLLM / XGrammar**：高性能多模态 MoE 大脑与 Logit 级结构化 JSON 解码
- **sherpa-onnx / SenseVoice / Silero VAD / 3D-Speaker CAM++**：极速端侧多模态语音与声纹识别
- **OpenAI Skydive / MiniSkydive / OpenSkydive / FlashCUA / Agent S2 / StructAgent**：桌面交互美学、本地快捷键、双向画笔、实时纠偏与因果状态账本范式

## 📄 License

[MIT License](LICENSE)
