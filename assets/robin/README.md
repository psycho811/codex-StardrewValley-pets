# 罗宾原版角色素材

包含 36 个有效 16×32 角色帧、5 个 64×96 木工场景帧和 6 个 64×64 头像。16 组动作 GIF、2 个动作动态总览、1 个头像轮播和 6 个单头像 GIF，共 25 个 GIF。

打开 `gallery.html` 可查看全部 GIF。透明 PNG 裁切、原始图集、编号图、坐标和校验记录完整保留。

## 日常角色动作

| 动作 | 原图帧号 | 预览 |
| --- | --- | --- |
| 正面站立 | 0 | [GIF](previews/robin-stand.gif) |
| 正面行走 | 0、1、2、3 | [GIF](previews/robin-walk-front.gif) |
| 向右行走 | 4、5、6、7 | [GIF](previews/robin-walk-right.gif) |
| 背面行走 | 8、9、10、11 | [GIF](previews/robin-walk-back.gif) |
| 向左行走 | 12、13、14、15 | [GIF](previews/robin-walk-left.gif) |
| 正面喝饮料 | 16、17、18、17 | [GIF](previews/robin-drink.gif) |
| 正面叉腿站姿 | 19 | [GIF](previews/robin-wide-stance.gif) |
| 侧身手部动作 | 20、21、22、21 | [GIF](previews/robin-side-hands.gif) |
| 侧身站姿变化 | 23、27 | [GIF](previews/robin-side-pose.gif) |
| 侧身挥动工具 | 24、25、26、25 | [GIF](previews/robin-tool.gif) |
| 健身垫动作 | 28、29、30、31 | [GIF](previews/robin-exercise.gif) |
| 正面抬手姿势 | 32、33 | [GIF](previews/robin-hand-to-face.gif) |
| 正面抱臂姿势 | 34、35 | [GIF](previews/robin-folded-arms.gif) |

[全部动作动态总览](previews/robin-all-actions.gif)

## 木工场景大图

| 动作 | 原图帧号 | 预览 |
| --- | --- | --- |
| 木工场景挥动工具 | 0、1 | [GIF](previews/robin-work-tool.gif) |
| 木工场景手部动作 | 2、3 | [GIF](previews/robin-work-side-hands.gif) |
| 木工场景侧身姿势 | 4 | [GIF](previews/robin-work-side-pose.gif) |

[全部动作动态总览](previews/robin-work-all-actions.gif)

## 头像

[6 个头像轮播](previews/robin-portraits.gif)；每个头像的独立静态 GIF 见 `previews/robin-portrait-00.gif` 至 `05.gif`。

## 来源与验证

沿用项目已有的 [StardewValley-Assets 素材仓库](https://github.com/Huu-Yuu/StardewValley-Assets)，固定版本 `59d08a87cf3cc2930b4bc4b7d93cbe60696c5437`。提取时核对资源包 SHA-256 和 Git blob SHA-1，详见 `robin-original-source.json`。

源文件为 `Characters/Robin..png`、`LooseSprites/robinAtWork..png` 和 `Portraits/Robin..png`。此包保留资源包中的原版素材，不代表覆盖游戏所有版本新增的素材。

角色帧从 0 开始，按从左到右、从上到下排列；木工场景大图采用独立的 0–4 帧编号。全部有效帧被 GIF 覆盖，无空格。

PNG 逐格核对原始 RGBA 像素，仅裁切和整数最近邻放大。GIF 在浅色背景合成，并逐段核对编码后解码像素及完整时长。健身垫上的紫色底座是原图的一部分，原样保留。

动作名称描述可见姿势，分组顺序和时长仅用于选素材，不代表游戏实际动画逻辑。单姿势 GIF 保持静止；动态总览每 6 秒整体重启。

完整包：项目根目录 `dist/robin-materials.zip`。原版游戏素材的权利归原权利方所有。

重新生成（需要 Pillow 12.3 或兼容版本及 macOS 中文字体）：

```sh
python3 scripts/prepare_robin_materials.py
```

已按用户指定的九类动画完成组装，映射见 [宠物动作定义](PET.md)，成品位于项目根目录 `dist/robin/`，九态 GIF 和动态总览位于 `dist/robin-previews/`。
