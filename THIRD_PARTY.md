# 暖页的第三方组件

第三方组件各自遵循原许可证。暖页自有部分的使用条款不限制这些许可证授予的权利。第三方作者及项目名称仅用于注明来源。

## Qt

**暖页动态链接 Qt、PySide6 Essentials 和 Shiboken6 6.10.2，使用 GNU LGPL 第 3 版。** 版权归 The Qt Company Ltd. 及各贡献者所有。随附 [LGPLv3](licenses/LGPL-3.0.txt) 和它引用的 [GPLv3](licenses/GPL-3.0.txt) 全文。发行包仅选取运行所需的上游库和插件，未修改这些库的代码。

可从 Qt 官方免费获取对应版本的源码。若默认镜像无法连接，可在「镜像与校验值」页面选择其他下载站。

| 组件 | 6.10.2 源码 ZIP | 镜像与校验值 |
| --- | --- | --- |
| Qt Core、Gui、Widgets 及 Windows、离屏、样式、ICO、JPEG 插件 | [qtbase](https://download.qt.io/archive/qt/6.10/6.10.2/submodules/qtbase-everywhere-src-6.10.2.zip) | [Qt Base 镜像](https://download.qt.io/archive/qt/6.10/6.10.2/submodules/qtbase-everywhere-src-6.10.2.zip.mirrorlist) |
| Qt SVG 及 SVG 图像、图标插件 | [qtsvg](https://download.qt.io/archive/qt/6.10/6.10.2/submodules/qtsvg-everywhere-src-6.10.2.zip) | [Qt SVG 镜像](https://download.qt.io/archive/qt/6.10/6.10.2/submodules/qtsvg-everywhere-src-6.10.2.zip.mirrorlist) |
| PySide6 与 Shiboken6 | [pyside-setup](https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.10.2-src/pyside-setup-everywhere-src-6.10.2.zip) | [Qt for Python 镜像](https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.10.2-src/pyside-setup-everywhere-src-6.10.2.zip.mirrorlist) |

你可以依照 LGPL 修改和替换这些库、重新链接应用，并为调试对这些库所作的修改而进行必要的逆向工程。

1. 退出暖页，备份解压目录中的 `runtime/Lib/site-packages/PySide6/` 和 `runtime/Lib/site-packages/shiboken6/`。
2. 用兼容 Windows x64 和 CPython 3.13 的库替换相应文件。保持接口、二进制兼容性、文件名及 `PySide6/plugins/` 子目录结构一致。
3. 重新启动暖页即可加载替换后的动态库。如果加载失败，退出并还原备份。

Qt 内含的其他组件及各自声明见 [Qt 6.10 第三方许可清单](https://doc.qt.io/qt-6.10/licenses-used-in-qt.html) 和上述源码包。

## MediaPipe 和人脸关键点模型

MediaPipe 0.10.33 及原版 Face Landmarker 模型使用 [Apache License 2.0](licenses/Apache-2.0.txt)。版权归 The MediaPipe Authors 及相关权利人所有。

- `assets/face_landmarker.task` 为 [Google 提供的 float16 版本 1](https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task)，未改动。模型组成、来源和许可见[模型卡](https://huggingface.co/litert-community/MediaPipe-FaceLandmarker)。
- SHA-256 为 `64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff`。
- 画面在设备端处理。关于性能及使用指标，请查阅 [MediaPipe 隐私说明](https://github.com/google-ai-edge/mediapipe#privacy-notice)。

## Windows 运行环境

- [CPython 3.13.16](https://www.python.org/downloads/release/python-31316/) 使用官方 Windows x64 嵌入包。为加载应用及依赖，发行包调整了 `python313._pth` 搜索路径。Python 及其所含组件的许可见 `runtime/LICENSE.txt`。
- OpenCV Contrib Python 4.13.0.92 的许可和第三方声明见 `runtime/Lib/site-packages/opencv_contrib_python-4.13.0.92.dist-info/`。本发行包不含 OpenCV 的 FFmpeg 视频插件。
- FlatBuffers 25.12.19，Copyright 2014 Google Inc. All rights reserved. 适用 [Apache License 2.0](licenses/Apache-2.0.txt)。sounddevice 附带的 [PortAudio 许可证](licenses/PortAudio.txt) 亦随包提供。
- NumPy、Pillow、Matplotlib 及其他 Python 包的版本和上游许可文件保留在发行包的 `runtime/Lib/site-packages/*.dist-info/` 目录中。各组件的版权、担保限制及其他条款以原文为准。

## Mac 测试版

Mac 测试版使用相同版本的上述组件，由 [PyInstaller](https://pyinstaller.org/) 6.22.3 打包，其启动程序按带例外条款的 GPL 第 2 版分发，允许用于任何许可的应用。

- Qt、PySide6 与 Shiboken6 为独立的动态库，位于 `WarmScroll.app/Contents/Frameworks/PySide6/` 和 `shiboken6/`。替换兼容 macOS arm64 与 CPython 3.13 的库后，执行 `codesign --force --deep --sign - WarmScroll.app` 重新签名即可运行。
- OpenCV 的 macOS 库附带 FFmpeg 等组件，许可见 `Contents/Resources/opencv_contrib_python-4.13.0.92.dist-info/`。
- 其他 Python 包的许可在 `Contents/Resources/*.dist-info/`，其余许可文本在 `Contents/Resources/licenses/`。
