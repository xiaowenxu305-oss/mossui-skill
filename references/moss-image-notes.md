# MOSS-Image-Base 备注（2026-12-17 整理）

来源：本次对话中读过的 OpenMOSS/MOSS-Image USERGUIDE 要点 + 本机 mossui 实测。以后不用再上网找这些。

## 模型与限制
- MOSS-Image-Base：约 5B 单流 DiT（Muon 训练）+ Qwen 系文本编码器（本机 int8：qwen3.5_9b_int8_convrot）+ FLUX.2 系 VAE（flux2-vae）。
- Base 没做 CFG 蒸馏 → 官方推荐：**≥50 steps，CFG 3.0（3–6），shift 5，Euler，sgm_uniform**。
- 原生 ComfyUI 0.42.1 支持：CLIPLoader type=`moss_image`，原生模型默认 shift 5。不要把旧插件的 ModelSamplingSD3 搬到原生工作流；要调 shift 用 ModelSamplingAuraFlow（multiplier 1）。
- 分辨率：推荐总像素 1M / 1.5M / 2M；可外推 0.25M(512²)–4M(2K)；任意宽高比，但 **width、height 必须是 16 的正整数倍**。1080 = 16×67.5 → 不能直接给 EmptyFlux2LatentImage；**16:9 1080p 用 1920×1088 生成，再居中裁上下各 4px**（UI 工作流里由 ImageCrop[1920,1080,0,4] 自动做；API 用脚本的 `--crop 1920x1080`）。
- 文本编码上限约 4096 tokens；英文最稳，中文也支持。自然语言或 tag 序列都行。
- 推荐负向词：`nsfw, worst quality, bad anatomy, watermark, jpeg artifact`。
- SLG：跳过 uncond 的单层 22（24、26 也可以）。模板的 SkipLayerGuidanceDiTSimple 值是 [double_layers="", single_layers="22", start_percent=0, end_percent=0.5]；我们用 start=0 → end=1.0、50 步，成品很好。社区提到 SLG 可能让二次元过艳；要更写实可关掉 SLG，但可能细节塌。
- 模板快速档（kijai PR 的设置）：25 步、CFG 2.5、er_sde、simple、SLG end 0.5 → 1024² 用时约 53 秒，质量也不错。
- 机器：RTX 5070 12GB（12820 MiB，加载模型后约用 9GB）；RAM 34GB。首次调用会花时间加载模型；不要同时在队列里塞多个 1080p 任务。

## 本次实测
| 项目 | 值 |
|---|---|
| 模型/编码器/VAE | moss_image_base_bf16.safetensors / qwen3.5_9b_int8_convrot.safetensors（type=moss_image） / flux2-vae.safetensors |
| 尺寸 | 1920×1088（2.09MP）→ 裁 1920×1080（16:9） |
| 采样 | 50 steps · CFG 3.0 · euler · sgm_uniform · denoise 1.0 |
| SLG | SkipLayerGuidanceDiTSimple，single_layers="22"，start=0.0，end=1.0，double_layers="" |
| seed | 20261217 |
| 耗时 | 208.73 秒（UI 任务队列记录）；API 等到完成约 210 秒 |
| 成品 | D:/ds/outputs/pixel_knight_8bit_1920x1080.png（PNG，1920×1080，约 2.18MB）|
| 原始输出 | D:/mossui/ComfyUI/output/pixel_knight_8bit_00001_.png（1920×1088）|
| API 请求 | 见 references/api_prompt_template.json；完整成功样例原件在 D:/ds/outputs/pixel_knight/api_prompt.json（会话产物可能被清理，模板已另行保存）|
| 工作流 | D:/mossui/ComfyUI/user/default/workflows/pixel_knight_8bit_1080p.json（含 ImageCrop，可直接在 UI 运行）|

模板快速档的旧输出：moss_image_00001_.png（1024×1024，53.01s，anime girl with sign），仅历史参考。

## 提示词写法
- 写法：**英文 + 描述「已完成画面」的长自然语言**。按「媒介/风格 → 主体（外观、服饰、动作、手持物、与别的东西的关系）→ 环境前景/背景 → 运动/气氛 → 时间/光线/色调 → 风格限定与排除」来写。MOSS-Image 对"both armored hands hold a massive two-handed greatsword upright... tip planted in the grass"这种关系句执行得不错。
- 像素风可用（且实测有效的）措辞：`8-bit pixel art ... crisp hard-edged square pixels, chunky pixel clusters, dark pixel outlines, limited retro color palette, ordered dithering in the sky, flat shaded forms, no anti-aliasing, no blur, no text, no watermark`。负向加：`blurry, smooth gradient, anti-aliasing, photorealistic, 3d render, text, signature, logo`。
- 注意：它输出的其实是**高分辨率像素风插画**：1920×1080 成品有 ~210,000 个唯一颜色，没有严格的 2×2/4×4 像素格（1:1 看边缘有亚像素混色）。对一般用户已经非常适合「8-bit 风格」。如果用户硬性要求「真·8-bit / 小色板 / 大像素块」，再后处理：
  1. LANCZOS 缩到逻辑分辨率（960×540 或 640×360），
  2. 量化到 32–128 色（Pillow `quantize(method=MAXCOVERAGE / MEDIANCUT, dither=FLOYDSTEINBERG 或 NONE)`），
  3. NEAREST 放大回 1920×1080。
  实测：960×540 + 128色 + 无抖动 比较接近原图且像素格清晰；640×360 + 48/64色 无抖动 色块更粗但细节损失；480×270 + 32色 + FS 抖动的盔甲会发紫/发麻。默认先直接交付生成图，别擅自后处理；要做时先告诉用户 / 或作为附加版本。
- 文字渲染是 MOSS 的强项：要画面中写字就把内容用引号写出，可加 
 控制换行；不想出现文字就在正向写 no text，负向加 text, signature, logo。

## Layout（bbox）提示词（实验性，可选）
普通文字提示已够用；要精确摆位时才用。模型接受的 JSON 格式：
~~~json
{
  "summary": {"caption": "整张图的描述与风格"},
  "items": [
    {"label": "object", "caption": "A flat blue mountain illustration in the lower center.", "bbox": [-192, -288, 384, 288]},
    {"label": "text", "caption": "Large dark-blue uppercase title centered at the top.", "text": "EXPLORE", "bbox": [-416, -384, -288, 384]}
  ],
  "bbox_coord_space": "abs_centralized",
  "bbox_format": "yxyx"
}
~~~
- bbox = **[y_min, x_min, y_max, x_max]**，单位像素，相对画布中心（x 向右、y 向下）；1024×1024 画布 x/y 范围为 -512..512。等价于「常规左上角 x,y 减去 W/2、H/2」。
- label 可用 object / character / text；可选 "palette"（最多 5 色）。
- UI 模板用 CreateBoundingBoxes → MOSSImageLayoutPrompt(prompt, element, width, height, character_boxes) → PreviewAny → 正向 CLIPTextEncode.text。CreateBoundingBoxes.editor_state 是左上角像素的 [{x,y,width,height, metadata:{type:"obj"|"text", text, desc, palette}},...]。
- 本机原始 bbox 工作流仍然存在：`D:/mossui/ComfyUI/user/default/workflows/moss_image_t2i_bbox.json`（别覆盖它）。
- 实测的像素骑士只用了纯文本提示词，没有用 bbox。

## 报错速查
- HTTP 400 / node_errors：多半是宽高不是 16 倍数、模型文件名写错、节点连接有误。
- PowerShell 发中文要用 UTF-8 bytes；Python 脚本已经处理。
- /prompt 立刻返回，/history 轮询才会看到结果；别把 prompt_id 当成品。
- 4090 之类无关；本机是 8189。如果连不上，先确认 mossui 在跑（process "python D:/mossui/standalone-env/python.exe" / 端口 8189），**不要转去 8188**。
