# Video Intelligence Skill · VIS

[English](README.md) · [各 Agent 安装指南](docs/agents.md) · [调用示例](examples/usage.md) · [更新记录](CHANGELOG.md)

把有权访问的视频、课程和播客整理为**带时间戳的原文、画面和可核对的证据**。没有字幕时也能在本地转录。宿主 Agent 默认用中文分析，保留重要英文术语，并把视频内容、外部核查与 AI 推论分开。

**v0.1.0** · MIT · 优先适配 Apple Silicon · Python 3.11+ · macOS 与 Linux 命令行

## 安装与首次使用

将仓库放在长期保留的位置。准备 Python 3.12、curl、FFmpeg 6 以上版本和 FFprobe，在仓库根目录运行

```sh
./install.sh codex
./scripts/vis.sh --doctor
```

使用 Homebrew 时可运行 `brew install python@3.12 ffmpeg`。需要指定解释器时用 `PYTHON=python3.12 ./install.sh codex`。苹果本地 OCR 需要 Swift 编译器和 macOS SDK。Linux 需要 venv 支持及对应的二进制依赖包。尚未验证 Windows。

安装器将独立环境和模型放在 `~/.local/share/video-intelligence-skill`，下载约 148 MB 的多语言 base 模型并验证 SHA-256，以符号链接注册技能。不会编辑终端启动配置。可改用 `./install.sh claude`、`./install.sh gemini` 或仅安装运行环境的 `./install.sh none`。详见[适配与卸载](docs/agents.md)。

在下一轮 Codex 对话中直接发送

```text
$video-intelligence-skill 请用学术分析模式看这节课，结合 PPT 和原文解释研究方法、
关键公式和证据局限。标出时间戳。lecture.mp4
```

也可以把文件名换成单个或多个链接。例如要求“比较这两个视频对同一数据的解释，指出哪些结论相互矛盾”。链接和文件必须真实可访问，并且你有权处理。

## 工作原理

1. **获取与探测**　yt-dlp 配合 Deno、EJS 获取单条视频，也可直接读取本地文件。FFprobe 检查时长和轨道。支持范围随平台、地区、登录要求和提取器版本变化，覆盖可访问的 YouTube、Bilibili、公开课、讲座、访谈、新闻及播客等。
2. **转录**　优先使用可用的同名 VTT/SRT、在线人工字幕或唯一内嵌文字字幕。没有合适字幕时由 whisper.cpp 在本地转录。自动模式会根据停顿切分并重复检测语言。保留时间戳、低可信标记、字幕说话人和左右声道提示。
3. **画面**　结合定时采样和场景变化提取 JPEG。macOS 可用 Apple Vision 在本地识别文字。支持视觉的 Agent 对照原图解释 PPT、图表、公式、实验、演示步骤和屏幕操作。
4. **分析**　[标准技能入口](SKILL.md)规定证据边界，[分析模式](references/modes.md)规定交付内容。对无字幕素材先评估原生能力。只有宿主确实提供可用的音视频输入、素材传输获得许可且不会产生未经批准的额外费用时，才优先使用 GPT-6.3 Astra。缺失部分走本地流程。

## 八种模式

| 参数 | 用途 |
|---|---|
| `quick` | 快速摘要、适合人群、是否值得看及重点时段 |
| `deep` | 章节、核心论点、论证链条和关键证据 |
| `academic` | 理论框架、研究设计、实证结果、文献与科研启发 |
| `critical` | 隐含假设、逻辑缺陷、证据强度与事实核查 |
| `financial` | 经济机制、数据口径、预测情景和风险 |
| `language` | 原文与译文逐段对齐、术语、搭配及地道表达 |
| `synthesis` | 跨视频对比、矛盾、来源独立性与交叉验证 |
| `transcript` | 原语言完整转录、时间戳及 SRT |

## 本地命令与输出

```sh
./scripts/vis.sh --mode academic -- 'lecture.mp4'
./scripts/vis.sh --mode synthesis -- 'https://example.org/talk.mp4' 'interview.wav'
./scripts/vis.sh --speech whisper --no-frames -- 'podcast.m4a'
```

请把示例链接替换为获授权的链接。命令行负责生成证据，JSON 里保存所选模式。翻译、事实查证和完整分析由读取技能的 Agent 完成。默认不调用任何额外收费 API。

默认目录为 `~/Videos/VIS`。批次清单按输入顺序记录结果及错误。成功项的 `folder` 指向 `evidence.json`、`frames.json`、`transcript.txt` 和 `transcript.srt`，图片路径相对于该目录解析。没有语音时文本可能为空。重新运行相同输入可复用下载和逐段缓存。远端内容有更新时可加 `--refresh`。

将[示例配置](examples/config.example.json)复制到 `~/.local/share/video-intelligence-skill/config.json`，或使用 `--config FILE`。命令参数优先。默认串行处理，每次 3 个 CPU 线程，每 180 秒保存进度，图片宽度上限 1280 像素。[参数和常见故障](docs/runtime.md)列出了模型、路径、阈值及恢复方法。

## 限制与隐私

- 转录可能混淆同音字、专有名词或快速切换的语言。置信分值不能保证正确。声道提示不能证明说话人身份。采样会遗漏瞬时画面，图表和公式须核对原图。
- 不绕过登录、付费、地区或 DRM 限制，不抓取整个播放列表或直播。遇到限制时请提供有权处理的本地副本。
- 模型、下载文件、转录和缓存留在本机，默认不会自动清理。云端 Agent 读取证据仍可能发生数据传输。严格离线时仅使用本地命令和本地文件。详见[隐私说明](docs/privacy.md)。
- 卸载时运行 `./uninstall.sh codex`，其他宿主替换对应名称。脚本仅移除匹配的注册链接，保留共享运行环境、项目、模型和证据。移动仓库前先解除注册。

## 测试与许可

用已安装依赖的 Python 运行 `python -m unittest discover -s tests -v`。离线测试在临时目录生成素材。macOS 默认安装后可执行 `python3 tests/smoke_macos.py`，使用系统语音验证四语转录。参见[发布检查](docs/release.md)。

VIS 源码采用 [MIT 许可](LICENSE)。外部工具、模型和系统框架分别适用[各自的许可条款](docs/dependencies.md)。
