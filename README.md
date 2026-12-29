# 暖页 · WarmScroll

冬天看长文，手不想伸出被窝？用电脑摄像头就能翻页。**低头向下滚，抬头向上滚，回正就停。**

[**下载 Windows x64 便携版**](https://github.com/bigbiglin7-code/WarmScroll/releases/latest/download/WarmScroll-Windows-x64.zip)　·　[版本说明与校验值](https://github.com/bigbiglin7-code/WarmScroll/releases/latest)　·　[反馈问题](https://github.com/bigbiglin7-code/WarmScroll/issues)

适用于 Windows 10 / 11 x64。程序界面为简体中文，压缩包内含 Python 运行环境和识别模型。暖页动态使用 LGPLv3 的 Qt、PySide6 和 Shiboken6，详见[库源码与替换方法](THIRD_PARTY.md#qt)。

![暖页主窗口，摄像头关闭时显示一只围着围巾读书的猫，右侧可以调整角度、速度和方向](docs/warm-scroll.png)

## 第一次用

1. 下载上方的 **WarmScroll-Windows-x64.zip**。右键选择「全部解压」，打开解压后的文件夹，双击 **WarmScroll.exe**。GitHub 自动生成的 Source code 压缩包只包含源码。
2. 点击「打开练习页」，再切回暖页。想直接看文章也可以先打开网页。
3. 点击「开启摄像头」，阅读提示并选择是否同意。自然看着屏幕约两秒。坐着、靠着都行，按舒服的姿势校准。
4. 在预览里试试低头和抬头。确认方向后点「开始控制」，把鼠标停在要滚动的内容上，就能把手收起来了。

## 看文章，还是刷视频？

| 使用场景 | 选择 | 操作 |
| --- | --- | --- |
| 看长文、浏览网页 | 连续滚动 | 保持角度持续滚动，回正即停。单次持续约 10 秒后需回正再触发 |
| 逐条浏览 | 单次滚动 | 每个动作只发一格滚轮，回正后才能触发下一次 |
| 暂停或恢复 | 歪头暂停 | 向一侧歪头约 1 秒。回正再歪一次恢复，也可按 F8 |
| 换坐姿 | 重新校准 | 保持新姿势，按 F9。已暂停时先恢复 |
| 结束使用 | 关闭摄像头 | 点悬浮条上的 ×，或在主窗口点「关闭摄像头」 |

觉得动作太费劲，调小「触发角度」。看屏幕底部时容易误触，就调大一点。还可以反转方向或调慢连续滚动的速度。

## 隐私

暖页启动时摄像头关闭。点「开启摄像头」并同意提示后，视频帧在本机处理，暖页不保存或上传画面，不使用麦克风。**暂停滚动时摄像头仍然工作**，这样才能识别恢复动作。关闭摄像头后识别进程退出。

根据 [MediaPipe 官方说明](https://github.com/google-ai-edge/mediapipe#privacy-notice)，识别组件可能向 Google 发送接口性能和使用统计，用于维护和改进服务。另见 [Google 隐私政策](https://policies.google.com/privacy)。

运行目录可能存有角度、速度等偏好、字体缓存及简短的错误位置记录。反馈问题时请描述 Windows 版本、目标软件和操作步骤，无需提供人脸照片或视频。

## 没滚动怎么办？

- 先试练习页。确认已经点过「开始控制」，把鼠标移进页面，点一下正文，回正后再轻轻低头。
- 暖页模拟鼠标滚轮。部分播放器会调节音量，部分应用不响应滚轮。管理员权限窗口可能无法控制。按住 Ctrl、Alt 或 Shift 时会跳过滚轮输入。
- 识别不到脸、检测到多人、转头太多或画面中断时都会停。请检查镜头遮挡、光线和 Windows 相机权限。
- 部分笔记本需要按 Fn 加 F8 或 F9。快捷键不独占，前台程序也可能响应。
- 此版本未做代码签名。请从本仓库的 Releases 获取文件。可用 PowerShell 执行 `Get-FileHash .\WarmScroll-Windows-x64.zip -Algorithm SHA256` 并对照同版本的 `SHA256SUMS.txt`。

## 从源码运行

在 Windows x64 上安装 Python 3.13 后，进入仓库目录，用 PowerShell 执行以下命令。模型已包含在仓库里。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app\start.py
```

以下检查使用合成姿态、空白画面和隔离的 Windows 控件，不打开摄像头，不给当前桌面发送滚轮事件。

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
.\.venv\Scripts\python.exe tests\smoke_model.py
```

如需在本机构建自用便携包，请另取 [CPython 3.13.16 官方 x64 嵌入包](https://www.python.org/ftp/python/3.13.16/python-3.13.16-embed-amd64.zip)，保持 ZIP 格式，放在仓库目录，确保系统有 .NET Framework 4.x 的 C# 编译器。脚本先校验嵌入包和模型，再从虚拟环境中选取固定版本的依赖。输出目录中不能已有同名 ZIP。

```powershell
.\.venv\Scripts\python.exe scripts\build_windows.py .\python-3.13.16-embed-amd64.zip
```

## 授权

暖页可供个人非商业使用，源码公开供阅读。未额外授予改编、再发布或商用许可。欢迎分享本仓库链接。详见[使用范围](USAGE.md)与[第三方组件](THIRD_PARTY.md)。

---

**English** · WarmScroll is a hands-free mouse wheel for Windows x64. [Download the portable ZIP](https://github.com/bigbiglin7-code/WarmScroll/releases/latest/download/WarmScroll-Windows-x64.zip), extract it and run `WarmScroll.exe`. The interface is in Simplified Chinese. After camera consent and calibration, choose **开始控制** and point at a page. Tilt your chin down or up to scroll. Return to neutral to stop. F8 pauses and F9 recalibrates. Pausing keeps the camera on. The × on the floating bar turns it off. Video stays on the device. MediaPipe may report performance and usage metrics to Google. [Usage terms](USAGE.md) apply.
