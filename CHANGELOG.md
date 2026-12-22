# 择影 PixSort 1.1.1 · 2026-12-22

- 网格、单张预览和双图对比共用一个主窗口，切换视图时保留同一条标题栏。
- 修复退出预览后无法拖动窗口的问题，退出时恢复全屏前的窗口状态并释放鼠标捕获。

- Grid, single-photo preview and side-by-side comparison now share one window and title bar.
- Fixed title bar dragging after leaving preview. Exiting preview releases mouse capture and restores the window from full screen.

# 择影 PixSort 1.1.0 · 2026-12-22

- 新增宣墨雕版风格的浅色和深色画廊主题，更新品牌铭牌。
- 统一界面字体，内置 T1 静态字体，离线也能保持一致的排版。
- 优化全库处理时的内存占用和运行性能，清理冗余代码与资源。
- 安装包支持自定义安装路径，程序目录提供本地卸载入口。

- Added light and dark gallery themes inspired by ink and woodblock prints and refreshed the PixSort nameplate.
- Unified interface typography and bundled T1 static fonts for consistent offline rendering.
- Reduced memory use and improved performance across the photo library. Removed redundant code and resources.
- Added custom installation paths and an uninstall shortcut in the application folder.

# 择影 PixSort 1.0.0 · 2026-12-16

原创代码与文档采用 [MIT 许可证](LICENSE)，品牌和 Logo 权利另行保留。

首个正式编号。内部测试版使用过更高的版本号，1.0.0 可接续 1.8.1 的选片记录。
升级前请关闭程序并备份原片和「选片数据」。

- 使用择影 PixSort 标识，标题栏按屏幕缩放绘制图标和文字。
- 界面与 CSV 选片清单、TXT 使用说明可独立选择简体中文或英文。
- 支持本地照片分析、相似分组、人工调整、半星评分、精选分类和复制导出。
- 新一轮选片会先保存图库，再刷新列表。评分文件损坏时保留原文件，暂停写入。
- 默认安装语言文件无效时回退到中文。应用和安装程序统一使用 1.0.0。

- HEIC 改用 pi-heif 只读解码。旧安装包升级时仅清理哈希匹配的旧组件。
- 安装版迁移到当前用户目录，便携版保留原路径。增加自动备份、手动备份、恢复和失败回滚。
- 新增中英文许可、隐私说明及第三方声明。

## English

The first numbered release follows internal build 1.8.1. Back up your photos
and the adjacent 选片数据 folder first. Existing catalogs remain compatible.

This release includes a scalable header, independent display and report
languages, offline analysis, similar photo groups, half-star ratings and
collection exports. Starting a new round preserves the current selection
if saving fails. Unreadable ratings are protected from overwriting.
