from pathlib import Path
import sys
from PySide6.QtCore import Qt, QRectF, QPointF, QSize
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPixmap, QFont, QIcon
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (QWidget, QLabel, QFrame, QHBoxLayout, QVBoxLayout,
                               QAbstractButton, QPushButton, QToolTip, QSlider)

ROOT = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parents[1]))
ASSETS = ROOT / 'assets'
INK = '#292e2b'
DIM = '#626963'
ACCENT = '#c14a25'
GREEN = '#256c54'
CW = Qt.CursorShape.PointingHandCursor
MID = Qt.AlignmentFlag.AlignCenter
AA = QPainter.RenderHint.Antialiasing
NO = Qt.PenStyle.NoPen

STYLE = """
QWidget { font-family: 'Microsoft YaHei UI','PingFang SC'; font-size:14px; color:#292e2b; }
QWidget#panel { background:#f7f6f1; }
QFrame#card { background:#fffefa; border:1px solid #e5e3db; border-radius:18px; }
QFrame#segment { background:#f1f0eb; border-radius:11px; }
QPushButton { background:#f1f0eb; border-radius:10px; padding:0px 12px; font-weight:500; }
QPushButton:hover { background:#e7e6dd; }
QPushButton:pressed { background:#dfddd5; }
QPushButton:disabled { color:#939790; background:#e7e6df; }
QPushButton#primary { background:#cd512a; color:white; font-weight:600; font-size:15px; border-radius:12px; }
QPushButton#primary:hover { background:#b9411d; }
QPushButton#primary:pressed { background:#993f25; }
QPushButton#primary:disabled { background:#e2ded6; color:#766f64; }
QPushButton#mode { border-radius:8px; background:transparent; color:#626963; padding:0px 6px; }
QPushButton#mode:hover { background:#e9e7df; }
QPushButton#mode:checked { background:#fffefa; color:#ad411e; font-weight:600; border:1px solid #e6e1d6; }
QPushButton#plain { color:#42665a; background:transparent; padding:0px 4px; font-size:13px; }
QPushButton#plain:hover { background:#e6eee6; }
QPushButton#key { border:1px solid #dcded5; border-bottom:2px solid #d2d5ca; background:#fffefa; padding:0px 5px; border-radius:6px; font:600 13px 'Segoe UI'; }
QPushButton#key:hover { background:#fcf1de; }
QPushButton#key:disabled { color:#6a706a; }
QSlider::groove:horizontal { height:5px; border-radius:2px; background:#e9e8e1; }
QSlider::sub-page:horizontal { background:#417b64; border-radius:2px; }
QSlider::handle:horizontal { width:14px; border-radius:9px; background:#fffefa; border:3px solid #366e57; margin:-7px 0; }
QSlider::handle:horizontal:hover { border:3px solid #194f39; }
QSlider::sub-page:horizontal:disabled { background:#d2d7d0; }
QSlider::handle:horizontal:disabled { border-color:#c8cfc8; }
QToolTip {color:#fff; background:#343f37; padding:6px; border:0px;}
"""

def box(parent=None, row=False, gap=0, margins=(0,0,0,0)):
    lay = (QHBoxLayout if row else QVBoxLayout)(parent)
    lay.setContentsMargins(*margins)
    lay.setSpacing(gap)
    return lay


def label(text, size=14, color=INK, weight=400):
    w = QLabel(text)
    w.setStyleSheet(f'font-size:{size}px; color:{color}; font-weight:{weight}; background:transparent;')
    w.setTextFormat(Qt.TextFormat.PlainText)
    return w


def button(text, name='', h=38, tip=''):
    btn = QPushButton(text)
    btn.setObjectName(name)
    btn.setCursor(CW)
    btn.setFixedHeight(h)
    if tip:
        btn.setToolTip(tip)
    return btn


def card():
    w = QFrame()
    w.setObjectName('card')
    return w


class Slider(QSlider):
    def wheelEvent(self, event):
        event.ignore()


class Switch(QAbstractButton):
    def __init__(self, title, tip):
        super().__init__()
        self.setCheckable(True)
        self.setText(title)
        self.setAccessibleName(title)
        self.setToolTip(tip)
        self.setFixedHeight(32)
        self.setCursor(CW)

    def sizeHint(self):
        return QSize(133, 32)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(AA)
        p.setPen(QColor(INK))
        p.drawText(self.rect(), Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter, self.text())
        x = self.width()-38
        p.setPen(NO)
        p.setBrush(QColor('#34755a' if self.isChecked() else '#c2c8c1'))
        p.drawRoundedRect(QRectF(x,5,38,22),11,11)
        p.setBrush(QColor('white'))
        p.drawEllipse(QPointF(x+(27 if self.isChecked() else 11),16),8,8)
        if self.hasFocus():
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor('#477761'),1,Qt.PenStyle.DotLine))
            p.drawRoundedRect(self.rect().adjusted(1,1,-1,-1),6,6)


class View(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedSize(330,227)
        self.rest = QSvgRenderer(str(ASSETS/'rest.svg'))
        self.image = None
        self.progress = 0

    def frame(self, data=None):
        self.image = None
        if data:
            photo = QPixmap()
            if photo.loadFromData(data):
                self.image = photo
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHints(AA | QPainter.RenderHint.SmoothPixmapTransform)
        bounds = QRectF(self.rect())
        clip = QPainterPath()
        clip.addRoundedRect(bounds, 12,12)
        p.setClipPath(clip)
        if self.image is None:
            self.rest.render(p,bounds)
            return
        p.fillRect(bounds,QColor('#1e2825'))
        size = self.image.size().scaled(self.size(),Qt.AspectRatioMode.KeepAspectRatio)
        target = QRectF(0,0,size.width(),size.height())
        target.moveCenter(bounds.center())
        p.drawPixmap(target,self.image,QRectF(self.image.rect()))
        if self.progress:
            p.fillRect(QRectF(0,self.height()-6,self.width()*self.progress,6),QColor('#ffd479'))


class Gauge(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedHeight(30)
        self.delta = 0
        self.threshold = 6
        self.active = False

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(AA)
        width = self.width()
        c = width/2
        font = p.font()
        font.setPixelSize(12)
        p.setFont(font)
        p.setPen(QColor(DIM))
        p.drawText(QRectF(0,0,28,30),MID,'抬头')
        p.drawText(QRectF(width-28,0,28,30),MID,'低头')
        scale = (c-42)/16
        p.setPen(NO)
        p.setBrush(QColor('#eeece5'))
        p.drawRoundedRect(QRectF(40,12,width-80,6),3,3)
        edge = self.threshold*scale
        p.setBrush(QColor('#d0e5d9'))
        p.drawRoundedRect(QRectF(c-edge,12,edge*2,6),3,3)
        p.setPen(QPen(QColor('#79a591'),2))
        for x in (c-edge,c+edge):
            p.drawLine(QPointF(x,9),QPointF(x,21))
        p.setPen(QPen(QColor('#fffefa'),2))
        p.setBrush(QColor('#d9572d' if abs(self.delta) >= self.threshold else '#36765c') if self.active else QColor('#9ca59e'))
        p.drawEllipse(QPointF(c+max(-16,min(16,self.delta))*scale,15),7,7)


class Mini(QWidget):
    """Non-activating, draggable controls. No pictures ever shown here."""
    def __init__(self, owner):
        super().__init__(None, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint |
                         Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        # macOS hides tool windows of background apps by default.
        self.setAttribute(Qt.WidgetAttribute.WA_MacAlwaysShowToolWindow)
        self.setFixedSize(255,48)
        self.owner = owner
        self.positioned = False
        self.drag = None
        self.status = '回正就绪'
        self.color = '#a4d9bb'
        self.progress = 0
        row = box(self,True,4,(8,6,8,6))
        row.addStretch(1)
        self.pause = button('暂停','',32,'F8  暂停或恢复滚动')
        self.pause.clicked.connect(owner.toggle)
        self.restore = button('设置','',32,'回到预览和设置，停止滚动')
        self.restore.clicked.connect(owner.expand)
        self.stop = button('×','',32,'关闭摄像头，返回主窗口')
        self.stop.clicked.connect(owner.stop_camera)
        for b,w in [(self.pause,46),(self.restore,46),(self.stop,30)]:
            b.setFixedWidth(w)
            row.addWidget(b)
        self.setStyleSheet("""
        QPushButton { background:#43504a; color:white; font-weight:400; padding:0; font-size:13px; border-radius:8px; }
        QPushButton:hover { background:#56695f; }
        """)
        self.stop.setStyleSheet('QPushButton{font:20px "Segoe UI";background:transparent;} QPushButton:hover{background:#ac4123;}')
        self.setToolTip('拖动可移动 • 双击返回设置')

    def appear(self):
        if not self.positioned:
            screen = self.owner.screen().availableGeometry()
            self.move(screen.right()-self.width()-22,screen.top()+26)
            self.positioned = True
        self.show()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(AA)
        p.setPen(QPen(QColor('#64796d'),1))
        p.setBrush(QColor('#29342f'))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(1,1,-1,-1),15,15)
        p.setPen(NO)
        p.setBrush(QColor(self.color))
        p.drawEllipse(QPointF(17,24),4.5,4.5)
        if self.progress:
            p.drawRoundedRect(QRectF(26,38,72*self.progress,2),1,1)
        p.setPen(QColor('#fffef8'))
        p.drawText(QRectF(30,0,86,48),Qt.AlignmentFlag.AlignVCenter|Qt.AlignmentFlag.AlignLeft,self.status)

    def mousePressEvent(self, event):
        if event.button()==Qt.MouseButton.LeftButton:
            self.drag = event.globalPosition().toPoint()-self.pos()

    def mouseMoveEvent(self,event):
        if self.drag is not None:
            self.move(event.globalPosition().toPoint()-self.drag)

    def mouseReleaseEvent(self, event):
        self.drag = None

    def mouseDoubleClickEvent(self, event):
        self.owner.expand()

    def closeEvent(self, event):
        event.ignore()
        self.owner.stop_camera()
