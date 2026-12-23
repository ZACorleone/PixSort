# 择影 PixSort 1.1.1

[下载 Windows x64 安装包 · Download installer](https://github.com/ZACorleone/PixSort/releases/download/v1.1.1/PixSort-1.1.1-Windows-x64.exe) · [更新说明与校验值 · Release notes and checksums](https://github.com/ZACorleone/PixSort/releases/tag/v1.1.1)

Windows 本地选片工具 · Offline photo culling for Windows

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) · Windows x64 · 简体中文 / English

择影帮助摄影师在本机完成相似照片分组、双图对比、半星评分和精选导出。界面语言与报告语言可独立选择。

> **说明**：目前软件内的自动打分仅作为选片辅助，仅供参考，并非评鉴一张摄影作品好坏的真正标准。

![择影单张预览与评分](docs/zh-review.png)

## 开源许可 · License

Copyright (c) 2026 ZA.Corleone. Original code and documentation are released under the [MIT License](LICENSE).
保留版权与许可声明后，可自由修改、商用及分发代码。品牌与 Logo 权利另行保留。
See [brand rights](COPYRIGHT.txt) and [third-party notices](THIRD_PARTY_NOTICES.md) for assets, models and dependencies.

## 使用

1. 在 Windows 10/11 x64 上启动 PixSort，导入照片或文件夹。可使用网格、单张和对比视图。
2. 按文件格式、摄影题材、星级等筛选，调整推荐条件，手动确认照片，加入精选库并分类。AI 建议仅供参考。
3. 点击顶栏 **中 / EN** 分别设置界面和输出文件语言。可使用中文界面导出英文清单，反之亦可。更多操作菜单可以导出 CSV、保存 TXT 使用说明及查看版本。
4. 导出原片时复制文件。迁移或升级前先退出程序，备份原片和选片记录。安装版使用 %LOCALAPPDATA%\PixSort 下的 Data、Cache 和 Backup，便携版使用程序旁的「选片数据」。卸载保留选片记录。
5. 在「更多操作」中选择「立即备份」「打开备份目录」或「恢复备份」。自动备份最多保留最近 7 份，手动备份和恢复前备份自行管理。升级后首次启动时，若 Data 不存在，会复制原安装目录的旧记录并保留旧文件。备份不包含原片。
6. 在「许可与隐私」查看[用户许可](docs/Terms-zh.txt)及[隐私说明](docs/Privacy-zh.txt)。

照片分析在本地运行。选片数据可能包含绝对路径、缩略图、分析结果、人工评审和评分。
请勿将数据目录、照片或个人导出文件提交到仓库。目录需要写入权限。

## Development

[macOS 本地构建（Apple Silicon）](docs/macos.md)

PixSort runs locally on Windows x64. Import photos, compare similar frames,
rate favorites and export copies. Choose interface and CSV/TXT languages
independently in the top bar. Use More actions to back up before upgrading. Installed copies use
%LOCALAPPDATA%\PixSort. Portable copies keep 选片数据 beside the executable.

> **Note:** Automated scores are intended as a culling aid for reference only and do not represent a standard for judging the quality or artistic merit of a photograph.

Use 64-bit CPython 3.12 in a fresh environment. The offline AI archive is separate from Git. You can start the UI without the archive.
For full inference, tests and packaging, place the matching archive beside the checkout.
The restore command verifies files against [ai/manifest.json](ai/manifest.json).
See [model sources](ai/SOURCES.txt). If the archive is unavailable, skip the model,
full test and packaging steps. The program can still review photos without AI suggestions.

![English import view](docs/en-home.png)

```powershell
py -3.12 -m venv .venv
$python = ".\.venv\Scripts\python.exe"
& $python -m pip install -r requirements-build.txt
& $python tools/models.py ..\PixSort-1.0.0-Offline-AI-Windows-x64.zip
& $python tools/models.py
& $python tests/run.py
& $python app.py --self-test
& $python app.py
```

The regression runner uses synthetic samples and isolated catalogs. For the
native title bar test on Windows 11 run the following in a desktop session.

```powershell
$env:PYTHONPATH = $PWD.Path
& $python tests/test_caption.py
```

## Windows build

Install Inno Setup 6 (tested with 6.7.3). Set the compiler path if ISCC.exe
is outside PATH. Use a fresh source folder and an unmodified virtual environment.
The version and copyright metadata are defined in [version.py](version.py).
The build writes a new PyInstaller runtime under dist and an installer under release.

```powershell
.\build.ps1 -Python $python -Iscc ISCC.exe -LocalEntry
.\installer\test-package.ps1 -Language en
.\installer\test-package.ps1 -Language zh
.\installer\test-local-entry.ps1
```

For upgrade testing use the optional -PreviousInstaller parameter with a trusted
earlier PixSort installer supporting PACKAGETEST. The tests install and uninstall
in new directories under build. The optional local-entry tool registers the
uninstaller for a matching direct-run build. Keep it internal.

When distributing binaries, review [third-party licenses](THIRD_PARTY_NOTICES.md)
and provide corresponding library sources as applicable. The Windows build uses
pi-heif 1.4.0 for decoding. Run the optional stress test with python tests/stress.py.
