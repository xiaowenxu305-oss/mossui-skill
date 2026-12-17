# mossui 工作流：保存、打开、编辑（实测记录 2026-12-17）

## 位置与列出
- 工作流目录：`D:/mossui/ComfyUI/user/default/workflows/`。保存 = 把合法 JSON 文件放进这里，不需要注册。
- `GET http://127.0.0.1:8189/api/userdata?dir=workflows` → 文件名数组（当前：`["moss_image_t2i_bbox.json","pixel_knight_8bit_1080p.json"]`）
- `GET http://127.0.0.1:8189/api/userdata/workflows%2F<filename>` → 文件正文。
- 现成文件：
  - `pixel_knight_8bit_1080p.json` —— 像素骑士同款，纯文本提示词 + 自动裁切，可编辑。副本在 `assets/pixel_knight_8bit_1080p.workflow.json`。
  - `moss_image_t2i_bbox.json` —— 原始模板（含 CreateBoundingBoxes → MOSSImageLayoutPrompt → PreviewAny 布局分支），**没有改动，别覆盖**。

## 文件格式（ComfyUI 前端 v0.4）
- 顶层：`id`（uuid，新工作流换新 uuid）、`revision`(0)、`last_node_id`、`last_link_id`、`nodes`、`links`、`groups`([])、`config`({})、`extra`（含 ds: {scale, offset} 视图；非功能）、`version`(0.4)。
- link 是数组 `[linkId, originNodeId, originSlot, targetNodeId, targetSlot, "TYPE"]`（例如 `[10,9,0,16,0,"IMAGE"]` 表示 VAEDecode(9)输出→ImageCrop(16)输入）。改连接时 origin 节点的 outputs[slot].links 和 target 节点 inputs[slot].link 要同步；删除节点也要删它的 links。
- 节点：`{id, type, pos:[x,y], size:[w,h], flags:{}, order, mode:0, inputs:[{name,type,link,widget?}], outputs:[{name,type,links,slot_index?}], title?, properties:{"Node name for S&R": type}, widgets_values:[...], widgets_values_named:{...}}`。`widgets_values_named` 是同一组值的具名版；两个都要更新。新前端（1.55.16）保存的节点有这个字段。
- 带 widget 的输入在 `inputs` 里长这样：`{"localized_name":"文本","name":"text","type":"STRING","widget":{"name":"text"},"link":null}`。**若 text 的 link 非 null，以连线值为准，文本框不能直接编辑**；我们的正向/负向节点 text link 都是 null。

### 我们最终工作流的节点（照抄改值即可）
| id | type | widgets_values（数组顺序） | 备注 |
|---|---|---|---|
| 1 | UNETLoader | ["moss_image_base_bf16.safetensors","default"] | |
| 2 | SkipLayerGuidanceDiTSimple | ["", "22", 0, 1] | 具名：double_layers="", single_layers="22", start_percent=0, end_percent=1.0（模板快档 end 0.5） |
| 3 | CLIPLoader | ["qwen3.5_9b_int8_convrot.safetensors","moss_image","default"] | type 必须是 moss_image |
| 4 | VAELoader | ["flux2-vae.safetensors"] | |
| 5 | CLIPTextEncode | [正向提示词] | title "Positive Prompt (正向提示词)"；text link=null |
| 6 | CLIPTextEncode | [负向提示词] | title "Negative Prompt (负向提示词)" |
| 7 | EmptyFlux2LatentImage | [1920,1088,1] | width,height,batch_size；16 的倍数 |
| 8 | KSampler | [20261217,"fixed",50,3,"euler","sgm_uniform",1] | 顺序 = seed, control_after_generate, steps, cfg, sampler_name, scheduler, denoise。**API 里没有 control_after_generate 这一格** |
| 9 | VAEDecode | — | inputs samples(link8), vae(link9) |
| 16 | ImageCrop | [1920,1080,0,4] | width,height,x,y；inputs image(link10)→outputs IMAGE links [11]。旧版节点，UI 显示 DEPR 角标但可用 |
| 10 | SaveImage | ["pixel_knight_8bit"] | inputs images(link11), filename_prefix |
| 15 | MarkdownNote | [中文使用说明] | title "使用说明 · READ ME"；color "#223344"；bgcolor "#101820" |

最终 links（11 条）：
```json
[[1,1,0,2,0,"MODEL"],[2,2,0,8,0,"MODEL"],[3,3,0,5,0,"CLIP"],[4,3,0,6,0,"CLIP"],[5,5,0,8,1,"CONDITIONING"],[6,6,0,8,2,"CONDITIONING"],[7,7,0,8,3,"LATENT"],[8,8,0,9,0,"LATENT"],[9,4,0,9,1,"VAE"],[10,9,0,16,0,"IMAGE"],[11,16,0,10,0,"IMAGE"]]
```
last_node_id=16，last_link_id=11，extra.ds={"scale":0.62,"offset":[20,80]}。节点 pos/size 只为排版：1 在[40,60]、3[40,180]、4[40,320]、5[440,60] size[460,420]、6[440,520] size[460,120]、2[440,690]、7[940,60] size[300,106]、8[1280,60] size[320,576]、9[1640,60]、16[1900,60] size[300,200]、10[2260,60] size[560,600]、15[40,880] size[1260,420]。

### 常见修改
- 换提示词：节点5 `widgets_values[0] = 文本`、`widgets_values_named.text = 文本`（节点6 同理）。文本可含换行。
- 换 seed / 步数 / CFG / 采样器：节点8 `widgets_values` 的对应位置；同步 `widgets_values_named`。采样器合法值可查 `/object_info/KSampler`。
- 换尺寸：节点7 width/height 和 节点16 width/height/x/y 一起改；16:9 时生成 1920×1088→裁 1920×1080。ImageCrop 居中：x=(W-cw)//2，y=(H-ch)//2；我们 1920×1088→1920×1080 就是 x=0,y=4。若想完全不裁就删掉16把 link10、11 改回 9→10（不推荐，1088 不是 1080）。
- 想加 bbox 布局：参考 notes；或直接在 UI 里打开 `moss_image_t2i_bbox.json` 把节点12的 prompt 改掉。
- 新建工作流：复制 `pixel_knight_8bit_1080p.json`→改 uuid、标题、节点值→存新文件名。新增节点要给足 inputs/outputs/widgets_values/widgets_values_named（可参考同类型已有节点或直接从 UI 拖出新节点再保存来学格式）。

## 保存后在 mossui UI 打开（cua 实测）
能力快照（2026-12-17）：`cua.getCapabilities()` → sessionLocked=false，systemInput=false，keyboard=["window"]。CUA 桥：`var { connectCua } = await import("file:///D:/ds/resources/app.asar/dsh/node_modules/@deepseek-ai/dsh-cua/lib/bridge.js"); var cua = connectCua(() => tools.cua);`。若 DSH 路径变了重新找 dsh-cua/lib/bridge.js。
1. `const app = await cua.getApp("C:\\Users\\xxw\\AppData\\Local\\Programs\\Comfy Desktop\\Comfy Desktop.exe")`（或从 cua.listApps() 的 displayName "Comfy Desktop" 取 id）。`await app.getWindows()` 会看到 shell "Comfy Desktop · v1.3.0" 和主窗（title 以 `mossui · ` 开头、含 " - ComfyUI · Comfy Desktop v1.3.0"）。用主窗。
2. `let t = await win.getAccessibilityTree({maxElements:3000, details:true});` 读得到全部界面文本（含节点值、弹窗）。**不要用 getScreenshot：在这台上一直报 WINDOW_CHANGED**。
3. 打开侧栏：在 t 里找 `Button "工作流（w）"`，`await win.invoke(id)`（toggle：再 invoke 一次关闭）。打开后树里有 "搜索 工作流..." 和 TreeItem。写文件前列表里不会有新名字。
4. 刷新列表：侧栏里有 `Button "刷新"`。**注意顶部 shell 标题栏也有一个 helpText="刷新" 的按钮（会重载整个页面）**——别抓错。选侧栏那个（在 "工作流" 面板 / "搜索 工作流..." 附近；可用 details:true 看 bounds；或从整行上下文判断）。invoke 它。然后 TreeItem 名字出现（如 "pixel_knight_8bit_1080p"）。
5. 打开：`await win.click(treeItemId)`（TreeItem 只声明 Toggle，click 有效）。等 1.5–2 秒看标题：`mossui · pixel_knight_8bit_1080p - ComfyUI · ...`。标题中 **`*` 前缀 = 有草稿/未保存**；刚新建并首次打开时应无星号。再用整棵树文本核对关键词（如 "ImageCrop"、"20261217"）即可。
6. 用户说「保存工作流」，最低要求是写进 workflows 目录 + 用 userdata API 确认列出；如果希望用户看到已打开，再走 3–5。结束后侧栏留开无妨。 

工具经验：`invoke` 对普通 Button 和对话框按钮正常；对 Reka 的 `MenuItem` 曾「dispatched:true 但无效果」，改用 `win.click(id)`。菜单 `Group "工作流操作"` 用 `performAction(id,"ExpandCollapse.Expand")`（id 要选 Button 那行，不要选 Document 文本行）。

### 会看到的菜单/对话框
- 顶部 `Button "图形模式，工作流操作"` 的菜单：重命名、复制、添加到书签、保存、另存为、导出、导出(API)、清除工作流、删除工作流。
- 侧栏 TreeItem 右键：重命名、删除、插入、复制。删除 → 对话框 "删除工作流？" 列出 `workflows/<name>.json` → 点 "删除" → 文件真被删，标签页关闭并切到另一个。**只对我们的文件用**。
- 标签页（tree 顶部无名 `Button = "true"`/@"false"`，子节点是名字文本）右键：工作流操作菜单再加关闭标签/关闭左/右侧/其他标签。选「关闭标签」若该页有改动会弹 "保存更改？"（列出文件）→ 「仍然关闭」只是不保存地关闭（不会改磁盘文件）；「保存」会写盘——千万别在旧草稿上点保存。

## ⚠️ 草稿坑（同名更新不生效的原因）
- ComfyUI 前端把打开过的 workflow 作为草稿存进 Electron LocalStorage LevelDB：`C:/Users/xxw/AppData/Roaming/Comfy Desktop/Partitions/inst-1797481101227/Local Storage/leveldb`（分区 inst-... 属于 mossui；另有别的 inst-* 是别的东西）。键：`Comfy.Workflow.DraftIndex.v2:personal`（{v,order,entries:{<fnv1a hash>:{name,path,...}}}）、`Comfy.Workflow.Draft.v2:personal:<fnv1a(path)>`（{data:"<workflow JSON 字符串>",updatedAt}）。我们的路径 hash：moss_image_t2i_bbox.json=d21a6fca，pixel_knight_8bit_1080p.json=f206a244。相关键还有 LastOpenPaths/LastActivePath。
- 实测：先打开过旧版 pixel 文件（无 ImageCrop）→ 草稿保存。之后直接改同名磁盘文件加 ImageCrop → UI 还是旧内容；切到另一个 workflow 再切回仍旧；侧栏刷新只刷新列表；点顶部刷新重载页面 → 会恢复草稿（旧内容）且标题带 `*`，**磁盘文件仍是新版**。最后是把旧文件经侧栏「删除」删掉 → 草稿随条目清掉 → 再把新版写回同名 → 侧栏刷新 → 点开，才显示 ImageCrop。 
- 所以：**要更新已经打开过的工作流时，用新文件名最稳**（新路径没有草稿）；若必须同名：用 UI 侧栏右键删除（清草稿）→ 重新写文件 → 侧栏刷新 → 点开。不要对带星号的旧页点保存。
- 星号可信度：我们解码过原始模板的草稿与磁盘内容完全一致，但界面仍显示 `*`（重载/恢复后出现的脏标记）。关闭/重开它（对话框选「仍然关闭」再点开）后磁盘文件 mtime 没变。看到原始模板带星不必惊慌，不要点保存。
- 草稿在 LevelDB 里是二进制（UTF-16 存 JSON）。要读可用 `buf.toString("utf16le", start)` 找 `{......}` 平衡括号解析。修改 localStorage 最好别在应用开着时直接动 LevelDB。

## PNG 元数据里嵌工作流（可选）
- 最终 PNG 可同时带 `prompt`（API 请求 JSON 字符串）和 `workflow`（本工作流 UI JSON 字符串）。Pillow：`p = PngImagePlugin.PngInfo(); p.add_text("prompt", api_json_str); p.add_itxt("workflow", workflow_json_str); Image.save(path, pnginfo=p)`。拖进 ComfyUI 可读 UI 图；我们成品 D:/ds/outputs/pixel_knight_8bit_1920x1080.png 已这样嵌入最终版工作流（pixels 不变）。重存后要再嵌入一次才会是最新 workflow（本次已重嵌）。
