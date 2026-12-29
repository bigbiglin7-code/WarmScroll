"""暖页 — local camera scrolling for Windows."""
import json
from time import monotonic

from PySide6.QtCore import Qt, QEvent, QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QWidget, QFrame, QButtonGroup

from gesture import Controller, Options, Reading
from host import DATA, INPUT_HELP, Hotkeys, Wheel, input_allowed, over_page
from session import Camera
from widgets_ui import (Mini, Gauge, Slider, Switch, View, card, button, label, box,
                        ASSETS, MID, INK, DIM, ACCENT, GREEN, STYLE)

PREFS = DATA/'settings.json'
SPEEDS = [0.95, 0.55, 0.34, 0.21, 0.13]
SPEED_TEXT = ['很慢','慢速','适中','快速','很快']
ERRORS = {
    'model': ('识别模型未能启动', '请检查安装目录中的模型和运行环境是否完整。'),
    'camera': ('摄像头打开失败', '请关闭正占用摄像头的应用，检查镜头遮挡和相机权限。'),
    'detect': ('识别中断', '请重新打开摄像头。若多次失败，请重启暖页。'),
    'disconnected': ('摄像头连接已中断', '请检查摄像头是否可用，然后重新开启。'),
    'timeout': ('摄像头响应超时', '请确认相机权限已开启，并关闭占用摄像头的应用。'),
    'input': ('已停止滚动', INPUT_HELP),
}
# Full-size heading, full-size help, floating label
STATES = {
    'off': ('低头下滚，抬头上滚','开启摄像头后，自然看向屏幕，等待自动校准。','已关闭'),
    'loading': ('正在加载本地模型','请稍等，首次启动可能需要几秒。','正在启动'),
    'opening': ('正在打开摄像头','请自然看向屏幕，保持头部稳定。','打开相机'),
    'missing': ('还没看到你的脸','请让脸部进入画面，检查光线和镜头遮挡。','未看到脸'),
    'multiple': ('画面里有多个人','为防止误触，请让画面中只保留一个人。','检测到多人'),
    'far': ('请稍微靠近镜头','请让整张脸清晰地出现在画面中。','请靠近些'),
    'align': ('请面向屏幕','转头或歪头幅度较大时，滚动会停止。','请面向屏幕'),
    'steady': ('请保持自然姿势','等头部稳定后，会重新自动校准。','请保持不动'),
    'calibration': ('正在校准','保持平时看屏幕的姿势，先别抬头或低头。','校准中'),
    'ready': ('试试轻轻低头或抬头','这里仅预览。开始控制后，把鼠标放在页面内。','已就绪'),
    'hold': ('再保持一下','短暂点头不会触发滚动，回正就能停。','保持一下'),
    'up': ('向上滚动','预览中，不会影响其他窗口。回正即可停止。','↑  向上滚动'),
    'down': ('向下滚动','预览中，不会影响其他窗口。回正即可停止。','↓  向下滚动'),
    'center': ('请回到刚才的自然姿势','回正后可以再次滚动。换了坐姿可按 F9 重新校准。','请回正'),
    'paused': ('已暂停滚动','摄像头仍开启。按 F8 恢复，或点击下方按钮关闭摄像头。','已暂停'),
    'pausing': ('继续歪头即可暂停','回正后再歪头一次即可恢复。','即将暂停'),
    'resuming': ('继续歪头即可恢复','恢复后先回正，再抬头或低头。','即将恢复'),
    'stale': ('正在等待摄像头','画面恢复前不会滚动。','等待画面'),
    'pointer': ('请把鼠标移到页面内','鼠标停在桌面或悬浮条上时不会滚动。','请移入页面'),
}


def read_prefs():
    try:
        obj = json.loads(PREFS.read_text(encoding='utf-8'))
        if isinstance(obj,dict):
            return obj
    except (OSError, ValueError):
        pass
    return {}


class Window(QWidget):
    def __init__(self, factory=Camera, settings=True, consent=None):
        super().__init__()
        self.factory = factory
        self.consent = consent
        self.settings = settings
        self.camera = None
        self.controller = Controller()
        self.live = False
        self.wheel = Wheel()
        self.hotkeys = Hotkeys()
        self.last = ''
        self.until = 0
        self.notice = None
        self.setObjectName('panel')
        self.setWindowTitle('暖页 · 头控滚动')
        self.setWindowIcon(QIcon(str(ASSETS/'mark.ico')))
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint, False)
        self.setStyleSheet(STYLE)
        self.build()
        self.mini = Mini(self)
        self.mini.setWindowIcon(self.windowIcon())
        self.load()
        self.change_options()
        self.show_state(Reading('off'))
        self.adjustSize()
        self.setFixedSize(self.sizeHint())
        self.timer = QTimer(self)
        self.timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.timer.setInterval(20)
        self.timer.timeout.connect(self.tick)

    def build(self):
        layout = box(self,margins=(24,18,24,21))
        top = box(row=True,gap=10)
        logo = label('')
        logo.setPixmap(QIcon(str(ASSETS/'mark.svg')).pixmap(36,36))
        top.addWidget(logo)
        top.addWidget(label('暖页',23,INK,700))
        top.addWidget(label('头控滚动',14,DIM))
        top.addStretch()
        self.privacy = label('●  摄像头已关闭',13,GREEN,500)
        top.addWidget(self.privacy)
        top.addWidget(label(' ·  本机识别，不保存画面',13,DIM))
        layout.addLayout(top)
        layout.addSpacing(17)
        cols = box(row=True,gap=16)
        layout.addLayout(cols)
        left = card()
        left.setFixedWidth(362)
        col = box(left,margins=(16,16,16,13))
        self.view = View()
        col.addWidget(self.view,0,MID)
        col.addSpacing(12)
        head = box(row=True,gap=6)
        self.status = label('',17,INK,600)
        head.addWidget(self.status)
        head.addStretch()
        self.angle = label('',13,GREEN,600)
        head.addWidget(self.angle)
        col.addLayout(head)
        self.info = label('',13,DIM)
        self.info.setFixedSize(328,46)
        self.info.setWordWrap(True)
        col.addSpacing(2)
        col.addWidget(self.info)
        col.addSpacing(4)
        self.gauge = Gauge()
        col.addWidget(self.gauge)
        cols.addWidget(left)
        right = card()
        right.setFixedWidth(352)
        opts = box(right,margins=(21,19,21,16))
        opts.addWidget(label('滚动方式',16,INK,600))
        opts.addSpacing(10)
        segment = QFrame()
        segment.setObjectName('segment')
        modes = box(segment,True,2,(4,4,4,4))
        self.continuous = button('连续滚动','mode',34)
        self.single = button('单次滚动','mode',34)
        self.mode = QButtonGroup(self)
        for btn in (self.continuous,self.single):
            btn.setCheckable(True)
            self.mode.addButton(btn)
            modes.addWidget(btn,1)
        opts.addWidget(segment)
        opts.addSpacing(6)
        self.mode_tip = label('',13,DIM)
        opts.addWidget(self.mode_tip)
        opts.addSpacing(19)

        def slider(title,lo,hi,tip):
            header = box(row=True)
            header.addWidget(label(title,14,INK,600))
            header.addStretch()
            value = label('',13,GREEN,600)
            header.addWidget(value)
            opts.addLayout(header)
            s = Slider(Qt.Orientation.Horizontal)
            s.setRange(lo,hi)
            s.setPageStep(1)
            s.setAccessibleName(title)
            s.setToolTip(tip)
            s.setFixedHeight(29)
            opts.addSpacing(2)
            opts.addWidget(s)
            return s,value
        self.threshold,self.threshold_label = slider('触发角度',3,12,'角度越小，动作越轻就能触发。容易误触时调大。')
        opts.addSpacing(9)
        self.speed,self.speed_label = slider('滚动速度',1,5,'仅对连续滚动生效')
        opts.addStretch(1)
        opts.addSpacing(10)
        divider = QFrame()
        divider.setStyleSheet('background:#ebe9e1;')
        divider.setFixedHeight(1)
        opts.addWidget(divider)
        opts.addSpacing(10)
        switches = box(row=True,gap=18)
        self.tilt = Switch('歪头暂停','向肩膀方向歪头约 1 秒，回正再歪一次恢复。')
        self.flip = Switch('反转方向','开启后，低头上滚，抬头下滚。')
        switches.addWidget(self.tilt,1)
        switches.addWidget(self.flip,1)
        opts.addLayout(switches)
        self.tilt_tip = label('',12,DIM)
        self.tilt_tip.setFixedHeight(25)
        opts.addWidget(self.tilt_tip)
        cols.addWidget(right)
        layout.addSpacing(18)
        bar = box(row=True,gap=8)
        self.f8 = button('F8','key',26)
        self.f9 = button('F9','key',26)
        self.f8.clicked.connect(self.toggle)
        self.f9.clicked.connect(self.recalibrate)
        bar.addWidget(self.f8)
        bar.addWidget(label('暂停 / 恢复',13,DIM))
        bar.addSpacing(8)
        bar.addWidget(self.f9)
        bar.addWidget(label('重新校准',13,DIM))
        bar.addStretch()
        self.practice = button('打开练习页','plain',36,'在默认浏览器中打开本地练习页')
        self.practice.clicked.connect(self.practice_page)
        bar.addWidget(self.practice)
        self.off = button('关闭摄像头','',42)
        self.off.clicked.connect(self.stop_camera)
        bar.addWidget(self.off)
        self.action = button('开启摄像头','primary',46)
        self.action.setFixedWidth(158)
        self.action.clicked.connect(self.primary)
        bar.addWidget(self.action)
        layout.addLayout(bar)

    def load(self):
        s = read_prefs() if self.settings else {}
        self.threshold.setValue(s['angle'] if type(s.get('angle')) is int else 6)
        self.speed.setValue(s['speed'] if type(s.get('speed')) is int else 3)
        self.tilt.setChecked(s.get('tilt') is not False)
        self.flip.setChecked(s.get('reverse') is True)
        (self.single if s.get('single') is True else self.continuous).setChecked(True)
        for w in (self.tilt,self.flip,self.single):
            w.toggled.connect(self.change_options)
        for w in (self.threshold,self.speed):
            w.valueChanged.connect(self.change_options)

    def change_options(self):
        threshold = self.threshold.value()
        single = self.single.isChecked()
        speed = self.speed.value()
        tilt = self.tilt.isChecked()
        self.controller.options = Options(threshold,SPEEDS[speed-1],single,self.flip.isChecked(),tilt)
        self.mode_tip.setText('每次只滚一格，回正后再触发。适合刷短视频。' if single else
                              '保持角度持续滚动，回正就停。适合看长文。')
        self.threshold_label.setText(f'{threshold}°  ·  ' + ('灵敏' if threshold<5 else '适中' if threshold<9 else '稳健'))
        self.speed_label.setText('单次固定一格' if single else SPEED_TEXT[speed-1])
        self.speed.setEnabled(not single)
        self.tilt_tip.setText('向一侧歪头约 1 秒暂停，回正再歪一次恢复。' if tilt else '按 F8 或点击悬浮条上的按钮暂停和恢复。')
        self.gauge.threshold = threshold
        self.gauge.update()
        if self.camera:
            self.controller.reset_movement()
        else:
            self.status.setText('低头上滚，抬头下滚' if self.flip.isChecked() else '低头下滚，抬头上滚')

    def save(self):
        if not self.settings:
            return
        s = dict(angle=self.threshold.value(),speed=self.speed.value(),single=self.single.isChecked(),
                 tilt=self.tilt.isChecked(),reverse=self.flip.isChecked())
        if s != read_prefs():
            try:
                PREFS.parent.mkdir(parents=True,exist_ok=True)
                temp = PREFS.with_suffix('.tmp')
                temp.write_text(json.dumps(s, indent=2),encoding='utf-8')
                temp.replace(PREFS)
            except OSError:
                pass

    def practice_page(self):
        from PySide6.QtGui import QDesktopServices
        from PySide6.QtCore import QUrl
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(ASSETS/'practice.html')))

    def primary(self):
        if self.camera is None:
            self.begin()
        elif self.controller.paused:
            self.toggle()
        elif self.controller.base:
            self.compact()

    def begin(self):
        if self.camera is not None:
            return
        if self.consent is not None:
            if not self.consent(self):
                return
            self.consent = None
        self.controller.calibrate()
        self.notice = None
        self.until = 0
        try:
            self.camera = self.factory()
        except Exception:
            self.stop_camera(error='model')
            return
        self.hotkeys.register()
        self.timer.start()
        self.show_state(Reading('loading'))

    def compact(self):
        if self.camera is None or self.controller.paused or not self.controller.base:
            return
        if not input_allowed(self):
            return
        self.save()
        self.controller.reset_movement()
        self.camera.preview.clear()
        self.view.frame()
        self.live = True
        self.show_state(Reading('center'))
        self.mini.appear()
        self.showMinimized()

    def expand(self):
        self.live = False
        self.mini.hide()
        self.controller.reset_movement()
        if self.camera:
            self.camera.preview.set()
            self.show_state(Reading('paused' if self.controller.paused else 'center'))
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type()==QEvent.Type.WindowStateChange and getattr(self,'live',False) and not self.isMinimized():
            self.live = False
            self.mini.hide()
            self.controller.reset_movement()
            if self.camera:
                self.camera.preview.set()

    def stop_camera(self, *args, error=None, closing=False):
        self.timer.stop()
        self.hotkeys.close()
        self.mini.hide()
        was_live = self.live
        self.live = False
        camera,self.camera = self.camera,None
        if camera is not None:
            camera.shutdown()
        self.controller.calibrate()
        self.view.frame()
        self.show_state(Reading('off'))
        if error:
            title,msg = ERRORS[error]
            self.status.setText(title)
            self.info.setText(msg)
            self.action.setText('重试')
        if not closing and (was_live or self.isMinimized()):
            self.showNormal()
            self.raise_()

    def closeEvent(self, event):
        self.save()
        self.stop_camera(closing=True)
        event.accept()

    def toggle(self):
        if self.camera is None:
            return
        self.controller.toggle()
        self.show_state(Reading('paused' if self.controller.paused else
                                'center' if self.controller.base else 'calibration'))

    def recalibrate(self):
        if self.camera is None or self.controller.paused:
            return
        self.controller.calibrate()
        self.show_state(Reading('calibration'))

    def show_state(self, r):
        state = r.state
        powered = self.camera is not None
        paused = self.controller.paused
        calibrated = self.controller.base is not None
        title,help_text,mini = STATES[state]
        if state == 'off' and self.flip.isChecked():
            title = '低头上滚，抬头下滚'
        if state=='calibration':
            title += f'  {round(100*r.progress)}%'
        if state == 'ready' and self.controller.options.reverse:
            title = '方向已反转，低头上滚'
        if state=='center' and self.controller.options.single:
            title='回正后可再次触发'
        if state=='paused' and self.controller.options.tilt and calibrated:
            help_text='摄像头仍开启。回正后歪头约 1 秒，或按 F8 恢复。'
        show_angle = calibrated and state in ('ready','center','hold','up','down')
        signature = (state,paused,calibrated,powered,title,help_text,self.live)
        if self.last != signature:
            self.last = signature
            self.privacy.setText('●  摄像头已开启' if powered else '●  摄像头已关闭')
            self.off.setVisible(powered)
            self.practice.setVisible(not powered)
            self.action.setText('开启摄像头' if not powered else '恢复识别' if paused else
                                '开始控制' if calibrated else '等待校准…')
            self.action.setEnabled(not powered or paused or calibrated)
            self.f8.setEnabled(powered)
            self.f9.setEnabled(powered and not paused)
            self.status.setText(title)
            self.info.setText(help_text)
            self.mini.pause.setText('恢复' if paused else '暂停')
            self.mini.status = mini
            self.mini.color = ('#ffb288' if state in ('up','down') else '#a2ebc3'
                               if state in ('ready','hold') else '#ffd48f')
            self.mini.update()
        if self.live:
            if self.mini.progress != r.progress:
                self.mini.progress = r.progress
                self.mini.update()
            return
        self.angle.setText(f'{abs(r.delta):.1f}°' if show_angle else '')
        self.gauge.active = show_angle
        self.gauge.delta = r.delta if show_angle else 0
        self.gauge.update()
        self.view.progress = r.progress
        self.view.update()

    def tick(self):
        if not self.camera:
            return
        for key in self.hotkeys.poll():
            if key=='F8':
                self.toggle()
            elif key=='F9':
                self.recalibrate()
        packet = self.camera.poll()
        if packet is None:
            return
        kind = packet[0]
        if kind=='error':
            self.stop_camera(error=packet[1])
            return
        if kind=='opening':
            self.show_state(Reading('opening'))
            return
        if kind=='stale':
            self.view.frame()
            self.show_state(self.controller.feed(monotonic(),None,'stale'))
            return
        _,stamp,pose,reason,photo = packet
        if photo and not self.live:
            self.view.frame(photo)
        r = self.controller.feed(stamp,pose,reason)
        if self.live and r.steps:
            if not over_page():
                self.controller.reset_movement()
                r = Reading('pointer')
            elif not self.wheel.send(r.steps):
                self.stop_camera(error='input')
                return
        if r.steps or r.state=='pointer':
            self.notice,self.until = r,monotonic()+0.35
        elif self.notice and monotonic()<self.until and r.state=='center':
            r = self.notice
        else:
            self.notice = None
        self.show_state(r)
