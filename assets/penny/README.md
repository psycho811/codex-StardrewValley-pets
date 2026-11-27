# 潘妮当前使用的素材

这里只保留当前九种宠物状态使用的原版帧、来源记录和动作说明。
完整映射与安装说明见 [潘妮宠物动作定义](PET.md)。

## 保留文件

- `penny-original-sheet.png`：未经改写的 64×384 原版图集，作为重建源文件。
- `frames/`：当前使用的 16 个 16×32 透明 PNG，帧号为 0、4–7、12–15、18、19、23–27。
- `penny-used-frame-index.png`：仅展示当前使用帧的编号图。
- `penny-original-source.json`：来源、固定仓库版本及下载校验记录。
- `manifest.json`：当前使用帧的裁切坐标、文件路径及像素校验记录。
- `PET.md`：九种动画映射、慢速翻书、静态悬停及应用限制说明。

当前九种状态的预览统一放在 `dist/penny-previews/`，使用动画槽名命名。
安装包位于 `dist/penny/`，便于分享的压缩包为 `dist/penny-pet.zip`。

## 清理范围

已移除未采用的头像、花舞、婚纱、泳装、亲吻、端盘、其他表情、正面和背面行走预览，
以及旧版完整动作预览、重复帧条、放大图和完整素材压缩包。
旧的全素材预览脚本已移除，当前构建只导出正在使用的 16 个原版帧。
清理记录和临时备份位置见 `build/penny/preview-cleanup.json`。

## 来源与验证

素材来自 [StardewValley-Assets 仓库](https://github.com/Huu-Yuu/StardewValley-Assets)，
固定版本 `59d08a87cf3cc2930b4bc4b7d93cbe60696c5437`，源文件为资源包的 `Characters/Penny..png`。
完整原图保留原始校验值；只做裁切和整数最近邻放大，不重绘、改色、镜像或平滑。
当前帧的 RGBA 像素、最终无损 WebP 图集及 GIF 预览时间轴均经过校验。
游戏素材的权利归原权利方所有。

## 重新生成

在项目根目录运行（需要 Pillow）：

```sh
python3 scripts/build_penny_pet.py
```
