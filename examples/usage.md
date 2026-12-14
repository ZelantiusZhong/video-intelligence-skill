# Recipes

Replace all sample names and illustrative URLs with media you are authorized to process.

## Natural language

```text
$video-intelligence-skill 这段公开课值得完整观看吗？给三个关键时间点。lecture.mp4

$video-intelligence-skill 比较 talk.mp4 和 panel.wav 对利率变化的解释，分开列出数据、预测和证据不足之处。

$video-intelligence-skill 逐句转录 lesson.m4a，输出中英对照，标记不确定词，最后列出常用搭配。
```

## Reproducible CLI runs

```sh
# Sidecar captions use the same stem, such as lesson.vtt for lesson.mp4.
./scripts/vis.sh --mode transcript --speech captions -- 'lesson.mp4'

# Check the original audio even when a subtitle exists.
./scripts/vis.sh --mode language --speech whisper --language auto -- 'lesson.mp4'

# Extract more frames for a software demonstration.
./scripts/vis.sh --mode deep --interval 2 --width 1920 -- 'demo.mov'

# Use a private output root and omit video on a podcast series.
./scripts/vis.sh --output "$HOME/Videos/VIS-podcasts" --mode synthesis --no-frames -- 'a.m4a' 'b.wav'

# Check the configuration before processing.
./scripts/vis.sh --config examples/config.example.json --doctor
```

## Illustrative output from a synthetic lecture

**视频原文与画面**　[V1 00:00–00:07 · 语音] 苹果数量从 10 增至 20。[V1 00:10 · 画面] 幻灯片显示 `(20 − 10) / 10 = 100%`。

**外部查证**　未查证。示例使用合成教学数据。

**AI 推论**　只知道两个观测值。按固定增量推算会得到 30，按固定增长率推算会得到 40。现有数据无法区分这两种假设，不能据此可靠预测第三周。
