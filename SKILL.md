---
name: mossui
description: "本机 mossui 直连生图：D:/mossui 的 ComfyUI（http://127.0.0.1:8189）+ MOSS-Image-Base。用户说用 mossui / 本地 ComfyUI / MOSS-Image 做图、像素画、插画、海报，或要修改/保存 mossui 工作流时加载。内含可直接跑的脚本、已验证的采样参数、1080p 裁切方法和踩坑记录，无需上网查文档或反复探测。"
---

# mossui · 本机 MOSS-Image 生图

## 何时使用 / 第一反应
- 用户说「用 mossui / 本地 comfy / MOSS-Image 做图」→ **直接用本技能**。不要用内置 `generate_image`（DSH imagegen 渠道未配密钥），不要上网查 MOSS-Image 文档，不要先跑一轮体检。
- 直接生图 → 运行 `scripts/mossui_run.py`（见下），生成后看一次成品图并用 `present` 交付。
- 用户要保存/修改工作流 → 看「工作流」一节和 `references/workflow-editing.md`。

## 本机事实（2026-12-17 实测）
| 项 | 值 |
|---|---|
| 服务 | http://127.0.0.1:8189 · ComfyUI 0.42.1 · 无鉴权 |
| 注意 | 8188 是另一个 ComfyUI（Comfy Desktop 默认），**不是 mossui** |
| 目录 | D:/mossui · ComfyUI 在 D:/mossui/ComfyUI |
| Python | D:/mossui/ComfyUI/.venv/Scripts/python.exe（有 Pillow）；或 DSH 的 tools.load_workspace_dependencies() |
| GPU | NVIDIA GeForce RTX 5070 12GB · torch 2.12.1+cu130 · Python 3.13.12 |
| 扩散模型 | D:/mossui/ComfyUI/models/diffusion_models/moss_image_base_bf16.safetensors（9.47GB） |
| 文本编码器 | D:/mossui/ComfyUI/models/text_encoders/qwen3.5_9b_int8_convrot.safetensors（9.08GB） |
| VAE | D:/mossui/ComfyUI/models/vae/flux2-vae.safetensors（0.31GB） |
| 输出 | D:/mossui/ComfyUI/output/（SaveImage 自动加 _00001_ 序号） |
| 工作流 | D:/mossui/ComfyUI/user/default/workflows/ |
| 日志 | D:/mossui/logs/comfyui.log |
| UI | Comfy Desktop v1.3.0，窗口标题 `mossui · <工作流名> - ComfyUI · Comfy Desktop v1.3.0`；生图不需要操作 UI |

本机只有这三个 MOSS-Image 模型文件；CLIPLoader 的 type 用 `moss_image`。接口：`/queue`、`/history/{id}`、`/system_stats`、`/object_info/{节点}`、`/api/userdata?dir=workflows`。

## 直接生图（默认：质量优先，已调好）
把提示词写进 UTF-8 文件（或直接 `--prompt`），然后：

```powershell
& 'D:/mossui/ComfyUI/.venv/Scripts/python.exe' 'C:/Users/xxw/.dsh/skills/mossui/scripts/mossui_run.py' `
  --prompt-file 'D:/ds/outputs/my_idea/prompt.txt' `
  --seed 123456 --out 'D:/ds/outputs/my_idea/result.png'
```

脚本默认值 = 已验证的平衡点：**width=1920 height=1088, steps=50, cfg=3.0, sampler=euler, scheduler=sgm_uniform, SLG single_layers=22 start=0 end=1.0**，negative=推荐负向词，不指定 seed 时随机并回报，prefix=`mossui`。脚本自己提交 /prompt、每 5s 轮询 /history（最多 1200s）、找到输出、复制/裁剪、最后打印一行 JSON 摘要（prompt_id、seed、source、output、width、height、seconds）。

- **16:9 1080p 的标准做法**：模型要求宽高是 **16 的倍数**，1080 不是 → 生 **1920×1088**，再 `--crop 1920x1080`（脚本居中裁：上下各 4px，得到精确 16:9 的 1920×1080）。**最终就要 1920×1080**。不要直接传 1080 给 EmptyFlux2LatentImage。
- 其他常用尺寸：1024×1024（默认模板，1MP）、1536×1024、1024×1536、1920×1088；0.25MP–4MP 可外推，推荐 1M/1.5M/2M。
- 速度参考（RTX 5070）：1024×1024 @25步/cfg2.5/er_sde/simple ≈ **53 秒**；1920×1088 @50步/cfg3/euler/sgm_uniform ≈ **209 秒**。一次只排一个 1080p 任务；脚本超时默认 1200s。
- 快速预览参数（省时、质量略降；内置模板的设置）：`--steps 25 --cfg 2.5 --sampler er_sde --scheduler simple --slg-end 0.5`。
- 用户没说路径时：写到当前工作区的 `outputs/<任务名>/`（这个工作区是 D:/ds）。把最终图 `present` 出来，用绝对路径 markdown 嵌入。给用户看的最终图要用 PNG。
- 出来之后只用 `read_image` 看一次：确认主体/构图/文字要求 + 尺寸。没大问题就交付；明显不对再换 seed/改提示词重生成。不要把流程拖成多轮验证。

### 脚本不行时：直接调 API
`POST http://127.0.0.1:8189/prompt`，UTF-8 JSON body：`{"prompt": {…节点字典…}, "client_id": "dsh-mossui"}`。
- 完整可抄模板：`references/api_prompt_template.json`（把 PROMPT/NEGATIVE/WIDTH/HEIGHT/SEED/PREFIX 换掉）。
- 节点：1 UNETLoader → 2 SkipLayerGuidanceDiTSimple → 8 KSampler；3 CLIPLoader → 5/6 CLIPTextEncode → 8；7 EmptyFlux2LatentImage → 8 → 9 VAEDecode → 10 SaveImage。
- 响应 `{"prompt_id": "...", "number": N, "node_errors": {...}}`。然后 `GET /history/<prompt_id>`；完成时 `outputs["10"].images[0].filename` 是文件名，文件在 D:/mossui/ComfyUI/output/。
- HTTP 400 / node_errors：看文本；最常见是宽高不是 16 的倍数，或模型名写错。
- PowerShell 发中文 JSON 时必须用 UTF-8 bytes：`$bytes=[Text.Encoding]::UTF8.GetBytes($body); Invoke-RestMethod -Uri ... -Method Post -ContentType 'application/json; charset=utf-8' -Body $bytes`。更省事：用脚本。
- /prompt 不等生成完就返回；必须轮询 /history，别把 prompt_id 当成品。

## 提示词（已验证）
- **英文、自然语言、描述「已经完成的画面」**最稳。主体、服装、动作与关系、景别、光线、配色、媒介风格都写明；MOSS-Image 对长描述响应好（text encoder 支持约 4096 tokens）。
- 负向词默认：`nsfw, worst quality, bad anatomy, watermark, jpeg artifact`；可追加风格排除：`blurry, smooth gradient, anti-aliasing, photorealistic, 3d render, text, signature, logo`。
- 像素风关键词实际有效：`8-bit pixel art ... crisp hard-edged square pixels, chunky pixel clusters, dark pixel outlines, limited retro color palette, ordered dithering, flat shaded forms, no anti-aliasing, no blur, no text, no watermark`。注意它产出的是「高分辨率像素风插画」（颜色数十万），不是字面意义的低色数 8-bit 位图；若用户硬性要求真·硬像素/小色板，再做后处理（见 notes）。
- 已验证样例（像素骑士落日草原）：`references/example_pixel_knight.md`（完整 prompt、seed 20261217、成品路径、工作流）。
- 官方简介：Base 未做 CFG 蒸馏，推荐 ≥50 步、CFG 3.0（3–6）、shift 5（原生默认）、Euler、SLG 跳过第 22 层（22/24/26 都行）。细节与 layout 提示词格式在 `references/moss-image-notes.md`。

## 工作流（可编辑，保存在 mossui）
- 现成可编辑工作流：**D:/mossui/ComfyUI/user/default/workflows/pixel_knight_8bit_1080p.json**（像素骑士同款，含中文使用说明）。别覆盖原始模板 `moss_image_t2i_bbox.json`。`assets/pixel_knight_8bit_1080p.workflow.json` 是副本。
- 该 JSON 是 ComfyUI 前端 v0.4 图：UNETLoader(1)、SkipLayerGuidanceDiTSimple(2)、CLIPLoader(3)、VAELoader(4)、Positive CLIPTextEncode(5)、Negative CLIPTextEncode(6)、EmptyFlux2LatentImage(7)、KSampler(8)、VAEDecode(9)、SaveImage(10)、MarkdownNote(15)、ImageCrop(16)。`ImageCrop` = [1920,1080,0,4] 自动把 1088 裁成 1080，所以用户在 UI 点「运行」也会直接得到 1920×1080。
- 常见修改：提示词 = 节点5的 `widgets_values[0]` 和 `widgets_values_named.text`（要把节点5 inputs.text 的 link 置 null，让它是可编辑文本框）；种子/步数/CFG/采样器 = 节点8的 `widgets_values`（**UI 顺序是 [seed, "fixed", steps, cfg, sampler, scheduler, denoise]**，比 API 多一个 control_after_generate）；尺寸 = 节点7 的 width/height **同时**改节点16 ImageCrop。完整字段、links 和安全改法见 `references/workflow-editing.md`。
- **给用户保存新工作流**：写一个**新文件名**的 `<name>.json` 到 workflows 目录（新 UUID 的 id；revision 0；version 0.4…）；GET /api/userdata?dir=workflows 能列出就说明 mossui 已识别；在 UI 「工作流（w）」侧栏点「刷新」可见。需要当场打开见 reference。
- **坑**：mossui 会把打开过的 workflow 作为草稿存进 Comfy Desktop 的 LocalStorage。同名文件已在 UI 打开时，直接改磁盘文件 UI 不会重新读取（刷新页面还会恢复旧草稿并显示 `*`）。最稳做法 = **另存新文件名**，再在侧栏刷新并点开；若必须同名更新，见 reference 的「同名更新流程」。
- 用户要求「保存到 mossui」= 把文件放进上述 workflows 目录；若要「打开」，再用 `references/workflow-editing.md` 里的 cua 步骤。截图 API 在这个 Comfy Desktop 上会报 WINDOW_CHANGED；用 `getAccessibilityTree({maxElements:3000})` 读界面文本并点元素。

## 交付与收尾
- 最终文件在会话工作区如 `D:/ds/outputs/<任务名>/`；用 `present` 发布最终图（需要时附 prompt/params）。回复里链接用绝对路径、尖括号包住。
- 用户只要一张图就交付一张，不要把多个候选堆给用户；不要动原始模板。需要优化才换 seed/微调提示词再跑一次。
- 输出目录里出现过成品示例：D:/ds/outputs/pixel_knight_8bit_1920x1080.png（1920×1080）。PNG 的元数据里同时写入了 `prompt`（API 格式）和 `workflow`（UI 图）。

## 按需资料
- `references/api_prompt_template.json` — 可直接 POST 的 API prompt 模板（占位符）。
- `references/moss-image-notes.md` — MOSS 官方参数/提示词建议、模型限制、像素化后处理、bbox layout 格式。
- `references/workflow-editing.md` — 工作流 JSON 字段表、保存/打开/删除、草稿坑与 UI 自动化实操。
- `references/example_pixel_knight.md` — 已验证的像素骑士样例（完整 prompt + 参数 + 产物）。
- `scripts/mossui_run.py` — 一条命令出图（stdlib；--crop 用 Pillow）。
