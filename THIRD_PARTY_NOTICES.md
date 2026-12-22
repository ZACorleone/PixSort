择影 PixSort 1.1.1 · 第三方组件 / Third-party components

原创部分的使用条款不限制第三方许可。安装版附带 licenses 目录，模型声明位于 _internal/ai。与安装包一起提供的 PixSort-1.0.0-Library-Sources.zip 收录下列 LGPL 组件的上游源码、版本、来源和校验值。允许按各许可替换、重新链接和调试库。退出程序后先备份 _internal，再使用相同架构、兼容接口和相同文件名的库替换对应文件。不要覆盖照片或图库。重新运行应用验证，必要时还原原库。

Third-party terms take precedence for the respective components. The accompanying PixSort-1.0.0-Library-Sources.zip contains source archives, versions, checksums and upstream links. Source code is provided separately alongside the installer, without a fee. The libraries below are used without PixSort-specific patches. Keep all notices with redistributed components. The application does not limit your rights to modify, replace or relink these libraries or reverse engineer to debug those changes. Close PixSort, back up _internal and replace matching shared libraries with ABI-compatible Windows x64 builds of the same names. Restart the application to test. Restore the previous files if required.

• Qt 6.12.1, PySide6 and Shiboken6 6.12.1, copyright The Qt Company Ltd. and contributors. LGPL v3, shared libraries under _internal/PySide6 and _internal/shiboken6. Includes Qt Core, GUI, Widgets, Network, SVG, image formats and translations. See licenses/LGPL-3.0.txt and GPL-3.0.txt.
https://download.qt.io/archive/qt/6.12/6.12.1/submodules/
https://github.com/qtproject/pyside-pyside-setup/tree/v6.12.1

• pi-heif 1.4.0 Windows wheel, LGPL v3. BSD-3-Clause wrapper. Actual runtime versions reported by libheif_info() are libheif 1.23.0 and libde265 1.1.1. The bundled upstream notice names older releases. The runtime uses HEVC decoding only. Replace the DLLs beside _pi_heif in _internal. MinGW runtime notices and GCC exception are in licenses.
https://pypi.org/project/pi-heif/1.4.0/
https://github.com/strukturag/libheif/tree/v1.23.0
https://github.com/strukturag/libde265/tree/v1.1.1

• rawpy 0.28.0 (MIT), LibRaw 0.22.2 (LGPL 2.1), _internal/rawpy. GPL demosaic packs are disabled. License texts accompany the wrapper.
https://pypi.org/project/rawpy/0.28.0/
https://www.libraw.org/download

• Python 3.12 (PSF), Pillow, PyYAML and PyInstaller with its bootloader exception. See notices in licenses. NumPy and bundled component terms are in _internal/numpy-2.5.5.dist-info/licenses. Inno Setup terms are in licenses/InnoSetup.txt.

• Local inference uses CLIP ViT-B/32 and its Xenova ONNX conversion (MIT), YuNet (MIT), MobileFaceNet facial expression recognition (Apache 2.0), NanoDet (Apache 2.0) and ONNX Runtime 1.22.1 (MIT). See _internal/ai/SOURCES.txt, ThirdPartyNotices.txt and adjacent license files for attribution and upstream sources.

• 内置静态字体 / Bundled static fonts — Inter, Instrument Serif, Cormorant Garamond, IBM Plex Mono. SIL OFL 1.1，详见 / See _internal/fonts/OFL.txt.
