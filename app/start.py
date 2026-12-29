"""GUI entry point. Camera and ML imports are deferred until explicit use."""
from pathlib import Path
import os
import sys

import host

os.environ['MPLCONFIGDIR'] = str(host.DATA/'matplotlib')
os.environ['OPENCV_LOG_LEVEL'] = 'ERROR'
os.environ['OPENCV_VIDEOIO_MSMF_ENABLE_HW_TRANSFORMS'] = '0'
os.environ['OPENCV_AVFOUNDATION_SKIP_AUTH'] = '1'  # host.camera_allowed asks instead.
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'
sys.dont_write_bytecode = True


def camera_consent(parent):
    """Ask once per session, before any MediaPipe import or camera access."""
    from PySide6.QtWidgets import QMessageBox
    box = QMessageBox(parent)
    box.setWindowTitle('开启摄像头之前')
    box.setText('暖页使用摄像头识别抬头、低头和歪头。')
    box.setInformativeText(
        '画面在本机处理，暖页不保存或上传画面。暂停滚动时，摄像头仍会工作，以便识别恢复动作。'
        '\n\n根据 Google 的说明，MediaPipe 可能向 Google 发送接口性能和使用统计，'
        '用于维护和改进服务。详情请看随附的说明。'
        '\n\n同意上述处理并开启摄像头吗？')
    accept = box.addButton('同意并开启', QMessageBox.ButtonRole.AcceptRole)
    cancel = box.addButton('取消', QMessageBox.ButtonRole.RejectRole)
    box.setDefaultButton(cancel)
    box.setEscapeButton(cancel)
    box.exec()
    return box.clickedButton() is accept and host.camera_allowed(parent)


def main():
    if sys.argv[1:] == ['--check']:
        from check import check
        return check()
    instance = host.Instance()
    if not instance.first:
        return 0
    from PySide6.QtWidgets import QApplication
    from PySide6.QtCore import QTimer
    from panel import Window
    app = QApplication(sys.argv[:1])
    app.setApplicationName('暖页')
    w = Window(consent=camera_consent)
    app.setWindowIcon(w.windowIcon())
    w.show()
    def wakeup():
        if instance.woken():
            w.expand()
    timer = QTimer()
    timer.timeout.connect(wakeup)
    timer.start(300)
    def cleanup():
        if w.camera:
            w.stop_camera(closing=True)
        instance.close()
    app.aboutToQuit.connect(cleanup)
    return app.exec()


def report(error_type,error,trace):
    # Store code locations only, never video data, poses, paths or frame locals.
    import traceback
    try:
        lines = [error_type.__name__]
        for x in traceback.extract_tb(trace):
            lines.append(f'{Path(x.filename).name} [{x.lineno}] {x.name}')
        host.DATA.mkdir(parents=True,exist_ok=True)
        (host.DATA/'error.txt').write_text('\n'.join(lines),encoding='utf-8')
    except OSError:
        pass
    host.fatal('程序遇到异常，已停止运行。请重开暖页。\n错误类型  '+error_type.__name__)
    sys.exit(1)


if __name__ == '__main__':
    from multiprocessing import freeze_support
    freeze_support()
    sys.excepthook = report
    sys.exit(main())
