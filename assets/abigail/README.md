# 阿比盖尔原版素材

沿用本项目海莉、潘妮的素材来源，保留原始像素，只做裁切和整数最近邻放大。

- `abigail-original-sheet.png`：64×416 原版角色图集，每格 16×32。
- `frames/`：49 个有效角色格的透明 PNG，名称对应原图帧号。
- `abigail-frame-index.png`：完整 52 格编号图；39、50、51 是原图纯色占位格，不导出为角色帧。
- `abigail-original-portraits.png`：128×320 原版头像图集。
- `portraits/` 与 `abigail-portrait-index.png`：10 个 64×64 原版头像格及编号图；保留重复姿势。
- `abigail-actions-overview.png`：17 组姿势和动作的概览。
- `previews/`：17 个循环 GIF，供挑选动作。
- `manifest.json`：裁切坐标、帧顺序、预览时长与像素校验记录。
- `abigail-original-source.json`：固定仓库版本、资源包成员路径及校验值。
- 项目根目录的 `dist/abigail-materials.zip`：上述完整素材包。

## 预览动作

| 内容 | 原图帧号 |
| --- | --- |
| 正面站立 | 0 |
| 正面、向右、背面、向左行走 | 0–3、4–7、8–11、12–15 |
| 正面吹笛 | 16–19 |
| 背面姿势变化 | 20–22 |
| 身体抬起姿势 | 23 |
| 蹲下姿势变化 | 24–27 |
| 害羞捂脸 | 28、29 |
| 朝右伸手 | 30、31 |
| 举手惊讶姿势 | 32 |
| 朝左亲吻姿势 | 33 |
| 侧面吹笛 | 34、35；另一组为 48、49 |
| 婚纱姿势 | 36–38 |
| 花舞节跳舞 | 40–47 |

帧号从 0 开始，按原图从左到右、从上到下排列。动作名称描述可见姿势。
预览的排序、站立过渡和时长为了便于检查而安排，不代表游戏实际动画或应用内触发行为。
完整可选素材保留在本目录。另已按用户指定的九种状态完成组装，
动作映射及成品说明见 [阿比盖尔宠物动作定义](PET.md)。
九态预览在 `dist/abigail-previews/`，成品在 `dist/abigail/`，安装包为 `dist/abigail-pet.zip`。

## 来源和验证

来源：[StardewValley-Assets](https://github.com/Huu-Yuu/StardewValley-Assets)，
固定版本 `59d08a87cf3cc2930b4bc4b7d93cbe60696c5437`。
资源包已经与该版本记录的 Git blob SHA-1 核对一致。
角色图和头像来自资源包的 `Characters/Abigail..png` 与 `Portraits/Abigail..png`。

导出的 PNG 逐格核对原始 RGBA 像素。GIF 使用浅色底呈现半透明像素，
其编码结果与合成后的预期像素、完整时间轴逐一核对；PNG 保留原始透明度。
不重绘、不改色、不镜像、不平滑。原版游戏素材的权利归原权利方所有。

重新生成预览、裁切和压缩包（在项目根目录运行，需要 Pillow）：

```sh
python3 scripts/prepare_abigail_assets.py
```
