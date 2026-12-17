# 已验证样例：8-bit 像素骑士 · 落日草原（1920×1080）

![像素骑士样例](../assets/pixel_knight_8bit_1920x1080.png)

- 用户原话要点：8bit 风格像素骑士，全身板甲，手持双手剑靠着大树，一望无际的大草原，微风轻吹，傍晚接近日落，16:9，1080p。
- 成品：`D:/ds/outputs/pixel_knight_8bit_1920x1080.png`（1920×1080；本技能 `assets/` 下有副本）
- 模型原始输出：`D:/mossui/ComfyUI/output/pixel_knight_8bit_00001_.png`（1920×1088，PNG 元数据 prompt 是 API 格式）
- 工作流：`D:/mossui/ComfyUI/user/default/workflows/pixel_knight_8bit_1080p.json`（原件副本在 ../assets/pixel_knight_8bit_1080p.workflow.json）。在 mossui 的「工作流」侧栏名就是 `pixel_knight_8bit_1080p`。
- 生成参数：MOSS-Image-Base bf16；1920×1088；seed **20261217**；steps **50**；cfg **3.0**；`euler` / `sgm_uniform`；SLG single_layers "22"，start 0.0，end 1.0；negative 见下。耗时 **208.73s**。裁切：居中 1920×1080（上下各 4px）。
- API 请求原件：`D:/ds/outputs/pixel_knight/api_prompt.json`（10 节点，无 ImageCrop —— 生成 1088 后离线裁切。UI 工作流有 ImageCrop 和说明便签，可直接运行得到 1080）。

## 正向提示词（原文，1,557 字符）

8-bit pixel art, a wide widescreen retro video game illustration of a lone knight resting against a giant tree in an endless prairie at sunset. A knight in full steel plate armor — closed great helm with a narrow eye slit, layered pauldrons, breastplate, gauntlets, greaves and sabatons, a long crimson cloak — leans against the thick gnarled trunk of an enormous ancient tree, body turned three-quarters toward the viewer. Both armored hands hold a massive two-handed greatsword upright in front of him, the long blade pointing down with its tip planted in the grass and its wide crossguard beneath his hands. The old tree stands on the left, its rough dark bark and huge canopy of deep green leaves spreading across the top of the picture. To the right, an endless flat sea of tall wild grass rolls to the horizon under an immense evening sky. Gentle wind sweeps over the plain: waves of golden-green grass bend to one side, the knight's cloak and the tree's leaves stream sideways, a few blades of grass and small leaves drift through the air. It is late evening, just before sunset; a huge golden-orange sun touches the horizon, the sky glows in bands of violet, magenta, burnt orange and gold, and warm rim light outlines the armor and the tree trunk against the dusk. Long shadows fall across the foreground grass. Authentic 8-bit pixel art with crisp hard-edged square pixels, chunky pixel clusters, dark pixel outlines, a limited retro color palette, ordered dithering in the sky, flat shaded forms, no anti-aliasing, no blur, no text, no watermark.

## 负向提示词

nsfw, worst quality, bad anatomy, watermark, jpeg artifact, text, signature, logo, blurry, smooth gradient, anti-aliasing, photorealistic, 3d render, extra limbs, extra swords, deformed hands, lowres

## 备注
- 该提示词结构：风格开头（8-bit pixel art, wide widescreen retro video game illustration）→ 主体（a lone knight in full steel plate armor… leans against the thick gnarled trunk of an enormous ancient tree… both armored hands hold a massive two-handed greatsword upright… tip planted in the grass…）→ 环境（endless flat sea of tall wild grass… the old tree stands on the left…）→ 风（waves of golden-green grass bend… cloak and leaves stream sideways… blades of grass and small leaves drift）→ 日落（huge golden-orange sun touches horizon, sky bands of violet/magenta/burnt orange/gold, warm rim light, long shadows）→ 像素风技术词与排除。
- 成品效果：现代高分辨率像素风（~210k 唯一色），骑士板甲（头盔、肩甲、胸甲、护手、腿甲、铁靴）、红色披风、金色十字护手的大剑、粗壮古树、被风吹斜的草原与飘叶、落日与紫橙渐变天空都在；构图左侧树+骑士、右侧草原+落日，16:9 很开阔。
- 若用户说「不够像素，要真正的 8-bit」，参考 moss-image-notes.md 的后处理；这一张我们交付的是原生成图。
