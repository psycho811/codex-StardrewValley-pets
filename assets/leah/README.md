# 莉亚原版素材

用于本项目后续制作莉亚宠物的素材和动作预览，延续海莉、潘妮的原版像素处理方式。

## 已准备的文件

- `leah-original-sheet.png`：未经修改的 64×384 角色图集。
- `frames/`：47 个非空的 16×32 透明 PNG；39 号格为空，保留在原图和编号图中。
- `leah-frame-index.png`：完整帧号总览，从 0 开始、按原图从左到右再从上到下编号。
- `leah-original-portraits.png`、`portraits/`：原版头像图集和 9 个非空的 64×64 表情头像。
- `manifest.json`：裁切坐标、预览顺序、时长和像素校验记录。
- `../../dist/leah-previews/`：16 组动作 GIF、透明 PNG 帧条、动作概览和头像概览。
- `../../dist/leah-materials.zip`：上述素材、说明和预览的分享包。

## 动作分组

| 预览 | 帧号 | 文件 |
| --- | --- | --- |
| 正面行走 | 0–3 | `walking-front.gif` |
| 向右行走 | 4–7 | `walking-right.gif` |
| 背面行走 | 8–11 | `walking-back.gif` |
| 向左行走 | 12–15 | `walking-left.gif` |
| 挥动工具 | 16–19 | `tool.gif` |
| 侧身抬手 | 20 | `side-hand.gif` |
| 低头闭眼 | 21 | `head-down.gif` |
| 抬手姿势 | 22、23 | `raised-hand.gif` |
| 倾斜坐姿 | 24 | `leaning.gif` |
| 侧身亲吻姿势 | 25 | `kiss.gif` |
| 站立姿势备选 | 26、27 | `standing-variants.gif` |
| 半透明姿势 | 28、29 | `partial-alpha-poses.gif` |
| 侧身抱臂 | 30、31 | `folded-arms.gif` |
| 手持浅色板状物 | 32–35 | `held-board.gif` |
| 婚纱姿势 | 36–38 | `wedding.gif` |
| 花舞裙舞蹈 | 40–47 | `flower-dance.gif` |

分组名称按图中可见姿势描述，特殊动作的游戏内用途尚未逐项核实。
预览的播放顺序和时长用于选素材，不代表游戏内原始时序。
单帧预览保持静态；站立备选、婚纱等分组用于比较姿势，不表示它们构成连续动作。

## 像素与来源

原图来自 [StardewValley-Assets](https://github.com/Huu-Yuu/StardewValley-Assets)，固定仓库版本为 `59d08a87cf3cc2930b4bc4b7d93cbe60696c5437`。
复用已下载且校验过的素材压缩包，SHA-256 与 Git blob SHA-1 均已核对。
角色、头像 PNG 裁切后的 RGBA 像素与原图逐一核对；放大只用整数最近邻。
GIF 使用浅色背景呈现原图半透明像素，编码后的像素和完整播放时间轴已核对。
透明 PNG 帧条保留原图透明度。游戏素材的权利归原权利方所有。

## 九态宠物成品

已按用户指定映射生成九态宠物成品，完整定义见 [莉亚宠物动作定义](PET.md)。
安装包为 `../../dist/leah-pet.zip`，成品的两个文件在 `../../dist/leah/`。
九态预览在 `../../dist/leah-pet-previews/`；上面的 16 组全素材预览继续保留供选材。
图集结构、最终编码像素和 GIF 时间轴已通过校验，应用内播放尚未验证。

重新生成预览需要 Pillow：

```sh
python3 scripts/prepare_leah_materials.py
python3 scripts/build_leah_pet.py
```
