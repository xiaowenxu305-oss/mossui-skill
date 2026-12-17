# mossui-skill

**DeepSeek Harness（DSH）技能：直接调用本机 mossui（ComfyUI）里的 MOSS-Image-Base 生成图片。**

装好后，对 DSH 说「用 mossui 生成一张……」，Agent 会自动加载这个技能，按保存好的接口、节点和实测参数一条命令出图，不需要上网查文档，也不用手工拼 ComfyUI 工作流。

![8-bit 像素骑士 · 落日草原](assets/pixel_knight_8bit_1920x1080.png)

> 样例：**8-bit 像素骑士 · 落日草原**，1920×1080（16:9），MOSS-Image-Base，seed 20261217，50 步，约 209 秒（RTX 5070）。完整提示词与参数见 [references/example_pixel_knight.md](references/example_pixel_knight.md)。

## 仓库内容

| 路径 | 说明 |
|---|---|
| [SKILL.md](SKILL.md) | 技能主入口：触发时机、本机服务与模型、标准生图流程、已验证参数 |
| [scripts/mossui_run.py](scripts/mossui_run.py) | 一条命令完成提交 / 等待 / 复制 / 裁剪的 Python 脚本（仅依赖标准库；裁剪用 Pillow） |
| [references/api_prompt_template.json](references/api_prompt_template.json) | 可直接 POST 给 `/prompt` 的 API 工作流模板 |
| [references/moss-image-notes.md](references/moss-image-notes.md) | MOSS-Image-Base 的采样建议、提示词写法、像素化后处理与布局框格式 |
| [references/workflow-editing.md](references/workflow-editing.md) | mossui 工作流 JSON 结构、保存 / 打开 / 修改方法，以及 ComfyUI 草稿坑 |
| [references/example_pixel_knight.md](references/example_pixel_knight.md) | 像素骑士样例的完整提示词、负向词、seed 与成品信息 |
| [assets/pixel_knight_8bit_1920x1080.png](assets/pixel_knight_8bit_1920x1080.png) | 像素骑士成品图（PNG 元数据里嵌有 API prompt 与可编辑工作流） |
| [assets/pixel_knight_8bit_1080p.workflow.json](assets/pixel_knight_8bit_1080p.workflow.json) | mossui / ComfyUI 前端可编辑工作流（含自动裁切到 1920×1080 的 ImageCrop 节点） |

## 环境要求

- **Windows**（在 Windows + NVIDIA GeForce RTX 5070 12GB 上实测）。
- 本机 **mossui**：`D:/mossui` 下的 ComfyUI 0.42.1，API 地址 `http://127.0.0.1:8189`（注意：8188 是另一个 ComfyUI，不是 mossui）。
- 已放置以下 MOSS-Image 模型（本仓库**不包含**权重）：
  - `ComfyUI/models/diffusion_models/moss_image_base_bf16.safetensors`
  - `ComfyUI/models/text_encoders/qwen3.5_9b_int8_convrot.safetensors`
  - `ComfyUI/models/vae/flux2-vae.safetensors`
- DSH 可加载用户技能（`~/.dsh/skills/`），Python 用 `D:/mossui/ComfyUI/.venv/Scripts/python.exe`（带 Pillow）。

> 技能里的绝对路径（`D:/mossui`、`C:/Users/xxw`）按作者的电脑写成；在其他机器上安装时改成自己的路径即可。

## 安装

把仓库放到 DSH 的用户技能目录并命名为 `mossui`：

```powershell
git clone https://github.com/xiaowenxu305-oss/mossui-skill.git "$env:USERPROFILE/.dsh/skills/mossui"
```

DSH 会热加载 `~/.dsh/skills` 下的技能；看到技能目录里出现 `mossui` 即可。

## 使用

在 DSH 里直接说：

> 用 mossui 生成一张 16:9 的 8-bit 像素风……，1080p。

或者直接运行脚本（在仓库目录下）：

```powershell
& 'D:/mossui/ComfyUI/.venv/Scripts/python.exe' scripts/mossui_run.py `
  --prompt-file prompt.txt --seed 20261217 --crop 1920x1080 --out result.png
```

默认参数（已实测）：

- 模型：`moss_image_base_bf16.safetensors` + `qwen3.5_9b_int8_convrot.safetensors` + `flux2-vae.safetensors`
- 采样：**50 步 · CFG 3.0 · euler · sgm_uniform**，SLG 跳过第 22 层（0 → 1.0），denoise 1.0
- 尺寸：**1920×1088**（MOSS 要求宽高为 16 的倍数，1080 不是）→ `--crop 1920x1080` 上下各裁 4px，得到精确的 16:9 1080p
- 速度：1024×1024 @25 步 ≈ 53 秒；1920×1088 @50 步 ≈ 209 秒

快速预览档：`--steps 25 --cfg 2.5 --sampler er_sde --scheduler simple --slg-end 0.5`。

## 工作流

- 在 mossui 的「工作流」侧栏中，样例工作流名为 `pixel_knight_8bit_1080p`（模板对应的 `moss_image_t2i_bbox.json` 保持原样）。
- 打开后可直接改正向提示词、种子、步数、CFG、采样器，点「运行」即可；`ImageCrop` 节点会自动把 1920×1088 裁成 1920×1080。
- 工作流 JSON 结构、如何在 mossui UI 打开/刷新，以及**直接改磁盘上已打开的 workflow 不生效（草稿缓存）**的坑，都写在 [references/workflow-editing.md](references/workflow-editing.md)。

## 说明

- 模型与采样建议来自 [OpenMOSS/MOSS-Image](https://github.com/OpenMOSS/MOSS-Image) 的 USERGUIDE 及本机实测，样例图片由 MOSS-Image-Base 在本机生成。
- 这是社区个人技能，与 OpenMOSS、ComfyUI、DeepSeek 官方无关。
- 本仓库未附带许可证文件，如需开源请自行添加。
