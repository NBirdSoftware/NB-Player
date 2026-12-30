"""NB Player's Qt interface and playback/recording orchestration."""
import os
import sys
import time
import ctypes
from pathlib import Path
from datetime import datetime
from collections import deque
from PySide6.QtCore import Qt, QTimer, QProcess, QStandardPaths, QPointF, QRectF, QSize
from PySide6.QtGui import QKeySequence, QShortcut, QFont, QIcon, QPixmap, QCursor, QPainter, QPen, QColor, QPolygonF, QPainterPath
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QFrame, QLabel, QPushButton,
    QSlider, QListWidget, QFileDialog, QMessageBox, QComboBox, QInputDialog,
    QDialog, QFormLayout, QDialogButtonBox, QCheckBox, QLineEdit, QSplitter,
    QStyle, QSizePolicy, QApplication
)
from .core import APP_ROOT, MEDIA_EXTS, clock, History, binary, clip_command, screen_command
from .engine import Engine, MPVError

STYLE = """
QWidget { background: #101b17; color: #ecebe4; font-family: 'Segoe UI'; font-size: 13px; }
QFrame#header, QFrame#controls { background: #172720; border: 1px solid #31463b; border-radius: 15px; }
QWidget#controlGroup { background: transparent; }
QLabel { background: transparent; }
QLabel#brand { font-size: 24px; font-weight: 700; color: #a2d7b6; }
QLabel#muted { color: #adbfb1; font-size: 12px; }
QLabel#title { font-size: 15px; font-weight: 600; color: #e9eee8; }
QPushButton { background: #21382e; color: #e5eee7; border: 1px solid #3a5748; border-radius: 8px; padding: 5px 9px; }
QPushButton:hover { background: #304b3d; border-color: #9cd0ae; }
QPushButton:pressed { background: #3c5949; }
QPushButton:disabled { color: #7c9385; background: #172a21; }
QPushButton#tool { background: transparent; border: 1px solid transparent; border-radius: 8px; padding: 4px; }
QPushButton#tool:hover { background: #304b3d; border-color: #4b6553; }
QPushButton#tool:pressed { background: #3c5949; }
QPushButton#primary { background: transparent; color: #e5eee7; border: 1px solid transparent; border-radius: 10px; padding: 0; }
QPushButton#primary:hover { background: #294a38; border-color: #4b6553; }
QPushButton#primary:pressed { background: #365b44; }
QPushButton#primary:focus { border-color: #91cfa9; }
QPushButton#recording { background: #922f3b; border-color: #df6675; color: white; }
QSlider::groove:horizontal { height: 6px; background: #395448; border-radius: 2px; }
QSlider::sub-page:horizontal { background: #85b998; border-radius: 2px; }
QSlider::handle:horizontal { background: #d6eddb; width: 14px; margin: -4px 0; border-radius: 7px; }
QSlider::groove:vertical { width: 5px; background: #395448; border-radius: 2px; }
QSlider::handle:vertical { background: #b4dec0; height: 13px; margin: 0 -5px; border-radius: 6px; }
QListWidget { background: #13241c; border: 1px solid #31463b; border-radius: 9px; padding: 5px; outline: none; }
QListWidget::item { padding: 9px; border-radius: 5px; }
QListWidget::item:selected { background: #345242; color: #fff5df; }
QComboBox, QLineEdit { background: #21382e; color: #e5eee7; border: 1px solid #3a5748; border-radius: 6px; padding: 5px; }
QComboBox QAbstractItemView { background: #1b2c23; color: #edf2ed; selection-background-color: #3b5847; }
QSplitter::handle { background: #101b17; width: 7px; }
QLabel#volumeValue { background: #21382e; color: #c5e4cd; border-radius: 9px; padding: 4px 6px; font-size: 11px; font-weight: 600; }
QToolTip { background: #233d2f; color: #e4f0e5; border: 1px solid #75a789; padding: 5px; }
"""

def button(label, handler, tooltip="", icon=None):
    b = QPushButton(label)
    b.clicked.connect(handler)
    if tooltip: b.setToolTip(tooltip)
    if icon is not None: b.setIcon(b.style().standardIcon(icon))
    return b

def control_icon(name, color="#e5eee7"):
    """Draw consistent, high-DPI line icons instead of platform-dependent glyphs."""
    pix = QPixmap(48, 48)
    pix.setDevicePixelRatio(2)
    pix.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    ink = QColor(color)
    painter.setPen(QPen(ink, 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    def line(*points):
        painter.drawPolyline(QPolygonF([QPointF(x,y) for x,y in points]))
    def rect(x,y,w,h,r=0):
        painter.drawRoundedRect(QRectF(x,y,w,h),r,r)
    def circle(x,y,r):
        painter.drawEllipse(QPointF(x,y),r,r)
    def fill_polygon(*points):
        old=painter.pen(); painter.setPen(Qt.PenStyle.NoPen); painter.setBrush(ink)
        painter.drawPolygon(QPolygonF([QPointF(x,y) for x,y in points]))
        painter.setBrush(Qt.BrushStyle.NoBrush); painter.setPen(old)
    def rounded_triangle(points):
        pts=[QPointF(x,y) for x,y in points]
        path=QPainterPath()
        for i,vertex in enumerate(pts):
            previous=pts[(i-1)%3]; following=pts[(i+1)%3]
            incoming=vertex+(previous-vertex)*.13
            outgoing=vertex+(following-vertex)*.13
            if i==0: path.moveTo(incoming)
            else: path.lineTo(incoming)
            path.quadTo(vertex,outgoing)
        path.closeSubpath()
        painter.fillPath(path,ink)
    def filled_round_rect(x,y,w,h,r):
        path=QPainterPath()
        path.addRoundedRect(QRectF(x,y,w,h),r,r)
        painter.fillPath(path,ink)
    if name == "play":
        rounded_triangle([(4.5,2.2),(22,12),(4.5,21.8)])
    elif name == "pause":
        filled_round_rect(5,3.5,5,17,1.1)
        filled_round_rect(14,3.5,5,17,1.1)
    elif name in ("prev","next"):
        # The reference-style paired arrows keep their playlist functionality.
        def triangle(points):
            if name=="prev": points=[(24-x,y) for x,y in points]
            rounded_triangle(points)
        triangle([(1.5,4.7),(11,12),(1.5,19.3)])
        triangle([(12.4,4.7),(22,12),(12.4,19.3)])
    elif name == "stop":
        filled_round_rect(4.5,4.5,15,15,1.8)
    elif name in ("volume","mute"):
        line((3,9),(7,9),(12,5),(12,19),(7,15),(3,15),(3,9))
        if name=="mute": line((16,9),(22,15)); line((22,9),(16,15))
        else:
            painter.drawArc(QRectF(9,7,10,10),-65*16,130*16)
            painter.drawArc(QRectF(8,3,17,18),-65*16,130*16)
    elif name in ("fullscreen","restore"):
        for x,y,sx,sy in [(4,4,1,1),(20,4,-1,1),(4,20,1,-1),(20,20,-1,-1)]:
            if name=="fullscreen": line((x+6*sx,y),(x,y),(x,y+6*sy))
            else: line((x,y+6*sy),(x+6*sx,y+6*sy),(x+6*sx,y))
    elif name=="open": line((3,19),(3,6),(9,6),(11,9),(21,9),(21,19),(3,19)); line((3,19),(7,12),(22,12),(21,19))
    elif name=="subtitles":
        rect(3,5,18,14,2); line((6,12),(10,12)); line((13,12),(18,12)); line((6,16),(15,16))
    elif name=="equalizer":
        for x,y in [(6,8),(12,15),(18,10)]: line((x,3),(x,21)); painter.fillRect(QRectF(x-2,y-2,4,4),ink)
    elif name=="mini": rect(3,4,18,16,2); rect(12,12,7,6,1)
    elif name=="playlist": 
        for y in [6,12,18]: line((4,y),(20,y)); 
    elif name=="camera":
        rect(3,7,18,13,2); line((7,7),(9,4),(15,4),(17,7)); circle(12,13.5,3.5)
    elif name=="clip":
        rect(3,5,18,14,2); line((8,5),(8,19)); line((16,5),(16,19)); line((3,10),(8,10)); line((16,14),(21,14))
    elif name=="record":
        circle(12,12,8); painter.setBrush(ink); circle(12,12,3.3)
    elif name=="plus": line((5,12),(19,12)); line((12,5),(12,19))
    elif name=="minus": line((5,12),(19,12))
    elif name=="save":
        rect(4,4,16,16,2); line((8,4),(8,10),(16,10),(16,4)); rect(8,14,8,6,1)
    painter.end()
    return QIcon(pix)

def icon_button(name, handler, tooltip, label="", primary=False):
    b = button(label,handler,tooltip)
    b.setAccessibleName(tooltip)
    b.setIcon(control_icon(name,"#e5eee7"))
    b.setIconSize(QSize(21,21))
    if primary:
        b.setObjectName("primary"); b.setFixedSize(42,42); b.setIconSize(QSize(35,35))
    elif not label:
        b.setObjectName("tool"); b.setFixedSize(34,34)
        if name in ("prev","next"):
            b.setFixedSize(40,36); b.setIconSize(QSize(29,29))
        elif name=="stop":
            b.setIconSize(QSize(24,24))
    else:
        b.setMinimumHeight(34)
    return b

class SeekSlider(QSlider):
    """Click anywhere on the seek track, then drag naturally."""
    def _position(self,event):
        margin=7
        width=max(1,self.width()-2*margin)
        return QStyle.sliderValueFromPosition(self.minimum(),self.maximum(),
            max(0,min(width,round(event.position().x())-margin)),width)
    def mousePressEvent(self,event):
        if event.button()==Qt.MouseButton.LeftButton:
            self.setSliderDown(True); self.setValue(self._position(event)); event.accept()
        else: super().mousePressEvent(event)
    def mouseMoveEvent(self,event):
        if self.isSliderDown():
            self.setValue(self._position(event)); event.accept()
        else: super().mouseMoveEvent(event)
    def mouseReleaseEvent(self,event):
        if event.button()==Qt.MouseButton.LeftButton and self.isSliderDown():
            self.setValue(self._position(event)); self.setSliderDown(False); event.accept()
        else: super().mouseReleaseEvent(event)

def stamp():
    return datetime.now().strftime("%Y%m%d-%H%M%S-%f")[:-3]

class Player(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("NB Player")
        self.logo_path = APP_ROOT / "assets" / "logo.png"
        icon_path = APP_ROOT / "assets" / "nbird.ico"
        if icon_path.is_file(): self.setWindowIcon(QIcon(str(icon_path)))
        self.resize(1280, 780)
        self.setMinimumSize(760, 440)
        self.setAcceptDrops(True)
        self.setStyleSheet(STYLE)
        self.engine = None
        self.files = []
        self.index = -1
        self.loaded = False
        self.pending_resume = False
        self.clip = None
        self.screen = None
        self.jobs = {}
        self.mini = False
        self.saved_geometry = None
        self.last_save = 0
        self.eof_seen = False
        self.fs_last_cursor = None
        self.fs_last_activity = 0.0
        self.fs_was_maximized = False
        self.compact_widgets = []
        self.playlist_visible = False
        self._volume_sync = False
        self._volume_key_time = -100.0
        self._volume_key_direction = 0
        self._native_held = 0
        self._native_repeat = 0.0
        self._user32 = None
        self.eq = [0] * 10
        self.eq_freqs = [31, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000]
        appdata = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation)
        self.history = History(Path(appdata) / "resume.json")
        self._layout()
        self._shortcuts()
        self.native_key_timer = QTimer(self)
        self.native_key_timer.setInterval(30)
        self.native_key_timer.timeout.connect(self._native_volume_tick)
        if sys.platform == "win32":
            try:
                self._user32=ctypes.WinDLL("user32",use_last_error=True)
                self._user32.GetForegroundWindow.restype=ctypes.c_void_p
                self._user32.GetAsyncKeyState.argtypes=[ctypes.c_int]
                self._user32.GetAsyncKeyState.restype=ctypes.c_short
                self.native_key_timer.start()
            except (OSError, AttributeError):
                self._user32=None
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.timer.start(250)
        self.fs_timer = QTimer(self)
        self.fs_timer.setInterval(90)
        self.fs_timer.timeout.connect(self._fullscreen_tick)
        QTimer.singleShot(0, self.init_engine)

    def _layout(self):
        root = QWidget(); self.setCentralWidget(root)
        outer = QVBoxLayout(root); self.outer = outer; outer.setContentsMargins(10, 10, 10, 10); outer.setSpacing(7)
        self.header = QFrame(objectName="header")
        h = QHBoxLayout(self.header); h.setContentsMargins(10, 5, 10, 5); h.setSpacing(5)
        logo = QPixmap(str(self.logo_path))
        if not logo.isNull():
            logo_label = QLabel()
            logo_label.setPixmap(logo.scaled(44, 44, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
            logo_label.setToolTip("NB Player")
            h.addWidget(logo_label)
        brand = QLabel("NB", objectName="brand")
        h.addWidget(brand)
        h.addWidget(QLabel("PLAYER", objectName="muted"))
        h.addStretch()
        h.addWidget(icon_button("open",self.open_files,"Open media (Ctrl+O)","Open"))
        h.addWidget(icon_button("subtitles",self.subtitles,"Subtitles and audio tracks (Ctrl+U)"))
        h.addWidget(icon_button("equalizer",self.equalizer,"10-band audio equalizer"))
        self.playlist_btn=icon_button("playlist",self.toggle_playlist,"Show playlist (Ctrl+L)")
        h.addWidget(self.playlist_btn)
        h.addWidget(icon_button("mini",self.toggle_mini,"Mini-player (Ctrl+M)"))
        outer.addWidget(self.header)
        self.split = QSplitter(Qt.Orientation.Horizontal)
        stage = QWidget(); stage_layout = QVBoxLayout(stage); stage_layout.setContentsMargins(0,0,0,0)
        self.track_title = QLabel("Choose a media file", objectName="title")
        self.track_title.setWordWrap(True)
        stage_layout.addWidget(self.track_title)
        self.video = QFrame()
        self.video.setAttribute(Qt.WidgetAttribute.WA_NativeWindow, True)
        self.video.setStyleSheet("background:#08090b; border:0;")
        self.video.setMinimumSize(180,100)
        self.video.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        stage_layout.addWidget(self.video, 1)
        self.info = QLabel("Local media • Drag files into the player", objectName="muted")
        stage_layout.addWidget(self.info)
        self.split.addWidget(stage)
        self.sidebar = QWidget(); sl = QVBoxLayout(self.sidebar); sl.setContentsMargins(2,0,0,0)
        top = QHBoxLayout(); top.addWidget(QLabel("Playlist", objectName="title")); top.addStretch()
        top.addWidget(icon_button("plus",self.open_files,"Add media"))
        top.addWidget(icon_button("minus",self.remove_item,"Remove selected"))
        sl.addLayout(top)
        self.list = QListWidget(); self.list.itemDoubleClicked.connect(lambda item: self.play_index(self.list.row(item)))
        sl.addWidget(self.list)
        playlist_buttons = QHBoxLayout()
        playlist_buttons.addWidget(icon_button("open",self.load_playlist,"Open saved playlist","Open list"))
        playlist_buttons.addWidget(icon_button("save",self.save_playlist,"Save playlist","Save list"))
        sl.addLayout(playlist_buttons)
        self.split.addWidget(self.sidebar); self.split.setStretchFactor(0, 4); self.split.setStretchFactor(1, 1); self.split.setSizes([950, 290])
        self.sidebar.hide()  # A cinema-first view; user can reopen the playlist.
        outer.addWidget(self.split, 1)
        self.controls = QFrame(objectName="controls")
        ctl = QVBoxLayout(self.controls); ctl.setContentsMargins(10,6,10,6); ctl.setSpacing(5)
        line = QHBoxLayout(); line.setSpacing(8)
        self.current = QLabel("00:00:00"); self.total = QLabel("00:00:00")
        self.seek = SeekSlider(Qt.Orientation.Horizontal); self.seek.setRange(0,10000); self.seek.setToolTip("Click or drag to seek"); self.seek.setAccessibleName("Playback timeline"); self.seek.sliderReleased.connect(self.seek_to)
        line.addWidget(self.current); line.addWidget(self.seek,1); line.addWidget(self.total); ctl.addLayout(line)
        row = QHBoxLayout(); row.setSpacing(5)
        self.capture_row = QWidget(); self.capture_row.setObjectName("controlGroup"); cr = QHBoxLayout(self.capture_row); cr.setContentsMargins(0,0,0,0); cr.setSpacing(4)
        self.shot_btn = icon_button("camera",self.screenshot,"Save screenshot (Ctrl+Shift+S)")
        self.clip_btn = icon_button("clip",self.toggle_clip,"Original-quality clip (Ctrl+R)","Clip")
        self.screen_btn = icon_button("record",self.toggle_screen,"Record desktop (Ctrl+Shift+R)","REC")
        for b in (self.shot_btn,self.clip_btn,self.screen_btn): cr.addWidget(b)
        self.rec_label = QLabel("Ready",objectName="muted"); cr.addWidget(self.rec_label); cr.addStretch()
        row.addWidget(self.capture_row,1)
        self.mini_spacer=QWidget(); self.mini_spacer.setObjectName("controlGroup"); row.addWidget(self.mini_spacer,1); self.mini_spacer.hide()
        transport=QWidget(); transport.setObjectName("controlGroup"); tr=QHBoxLayout(transport); tr.setContentsMargins(0,0,0,0); tr.setSpacing(4)
        tr.addWidget(icon_button("prev",self.previous,"Previous playlist item"))
        self.play_button=icon_button("play",self.toggle_play,"Play (Space)",primary=True); self._play_state=False
        tr.addWidget(self.play_button)
        tr.addWidget(icon_button("next",self.next,"Next playlist item"))
        stop_btn=icon_button("stop",self.stop,"Stop"); tr.addWidget(stop_btn); self.compact_widgets.append(stop_btn)
        row.addWidget(transport)
        options=QWidget(); options.setObjectName("controlGroup"); op=QHBoxLayout(options); op.setContentsMargins(0,0,0,0); op.setSpacing(5)
        op.addStretch()
        self.mute_btn=icon_button("volume",self.mute,"Mute / unmute (M)"); op.addWidget(self.mute_btn); self._muted=False
        self.volume=SeekSlider(Qt.Orientation.Horizontal); self.volume.setRange(0,100); self.volume.setValue(75); self.volume.setFixedWidth(88); self.volume.setToolTip("Volume: Up / Down arrows, or click / drag"); self.volume.setAccessibleName("Volume"); op.addWidget(self.volume)
        self.volume_value=QLabel("75%",objectName="volumeValue"); self.volume_value.setAlignment(Qt.AlignmentFlag.AlignCenter); self.volume_value.setFixedWidth(45); op.addWidget(self.volume_value)
        self.volume.valueChanged.connect(self._volume_changed)
        self.speed=QComboBox(); self.speed.addItems(["0.5×","0.75×","1×","1.25×","1.5×","2×"]); self.speed.setCurrentText("1×"); self.speed.setToolTip("Playback speed"); self.speed.setAccessibleName("Playback speed"); self.speed.currentTextChanged.connect(lambda x: self.set_prop("speed",x[:-1])); op.addWidget(self.speed); self.compact_widgets.append(self.speed)
        self.fs_exit=icon_button("fullscreen",self.toggle_fullscreen,"Fullscreen (F)"); op.addWidget(self.fs_exit)
        self.mini_restore=icon_button("restore",self.toggle_mini,"Exit mini-player (Ctrl+M)"); op.addWidget(self.mini_restore); self.mini_restore.hide()
        row.addWidget(options,1); ctl.addLayout(row); outer.addWidget(self.controls)
        self.statusBar().showMessage("Starting playback engine…")

    def _shortcuts(self):
        self.shortcuts = []
        for key, action in [("Ctrl+O",self.open_files),("Space",self.toggle_play),("Left",lambda:self.jump(-5)),("Right",lambda:self.jump(5)),("Up",lambda:self._volume_key(1)),("Down",lambda:self._volume_key(-1)),("M",self.mute),("F",self.toggle_fullscreen),("Escape",self.exit_fullscreen),("Ctrl+M",self.toggle_mini),("Ctrl+L",self.toggle_playlist),("Ctrl+U",self.subtitles),("Ctrl+Shift+S",self.screenshot),("Ctrl+R",self.toggle_clip),("Ctrl+Shift+R",self.toggle_screen)]:
            sc = QShortcut(QKeySequence(key), self); sc.activated.connect(action); self.shortcuts.append(sc)

    def init_engine(self):
        if self.engine: return True
        try:
            self.engine = Engine(int(self.video.winId()))
            self.engine.set("volume", self.volume.value())
            self.engine.set("mute", self._muted)
            self.statusBar().showMessage("Ready • Open a video or audio file", 8000)
            return True
        except Exception as e:
            self.statusBar().showMessage("Playback engine unavailable")
            QMessageBox.warning(self, "libmpv unavailable", str(e))
            return False

    def run(self, *args):
        if not self.engine: return False
        try: self.engine.command(*args); return True
        except MPVError as e: self.statusBar().showMessage(str(e), 6000); return False

    def set_prop(self, name, value):
        if self.engine:
            try: self.engine.set(name, value)
            except MPVError as e: self.statusBar().showMessage(str(e), 6000)

    def open_files(self):
        files, _ = QFileDialog.getOpenFileNames(self, "Open media", "", "Media ("+" ".join("*"+x for x in sorted(MEDIA_EXTS))+");;All files (*)")
        self.add_files(files, play=self.index < 0 or not self.loaded)

    def add_files(self, files, play=False):
        first = len(self.files)
        for f in files:
            p = Path(f)
            if p.is_file() and p.suffix.lower() in MEDIA_EXTS:
                self.files.append(str(p.resolve())); self.list.addItem(p.name)
                self.list.item(self.list.count()-1).setToolTip(str(p.resolve()))
        if play and len(self.files)>first: self.play_index(first)

    def play_index(self, index):
        if not 0 <= index < len(self.files): return
        if not self.engine and not self.init_engine(): return
        self.cancel_clip()
        self.save_position()
        self.index = index; self.loaded = False; self.pending_resume = True; self.eof_seen = False
        self.list.setCurrentRow(index)
        self.track_title.setText(Path(self.files[index]).name)
        self.set_prop("pause", False)
        if not self.run("loadfile", self.files[index], "replace"): self.pending_resume = False

    def remove_item(self):
        i = self.list.currentRow()
        if i < 0: return
        if i == self.index:
            self.stop(); self.index = -1; self.track_title.setText("Choose a media file")
        elif i < self.index: self.index -= 1
        self.files.pop(i); self.list.takeItem(i)

    def save_playlist(self):
        p,_ = QFileDialog.getSaveFileName(self,"Save playlist","NB-Playlist.m3u8","Playlist (*.m3u8)")
        if p:
            try: Path(p).write_text("#EXTM3U\n"+"\n".join(self.files)+"\n", encoding="utf-8")
            except (OSError, UnicodeError) as e: QMessageBox.warning(self,"Playlist",str(e))

    def load_playlist(self):
        p,_ = QFileDialog.getOpenFileName(self,"Open playlist","","Playlist (*.m3u *.m3u8)")
        if p:
            try:
                files = [str(Path(p).parent / x) for x in Path(p).read_text(encoding="utf-8-sig").splitlines() if x.strip() and not x.startswith("#")]
                self.add_files(files, play=not self.loaded)
            except (OSError, UnicodeError) as e: QMessageBox.warning(self,"Playlist",str(e))

    def dragEnterEvent(self,e):
        if e.mimeData().hasUrls(): e.acceptProposedAction()

    def dropEvent(self,e):
        self.add_files([u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()], play=True); e.acceptProposedAction()

    def previous(self):
        if self.index>0: self.play_index(self.index-1)
        elif self.loaded: self.run("seek", 0, "absolute")

    def next(self):
        if self.index+1 < len(self.files): self.play_index(self.index+1)

    def toggle_play(self):
        if not self.loaded:
            if self.files: self.play_index(max(0,self.index))
            else: self.open_files()
        elif self.engine.get("eof-reached") == "yes":
            self.run("seek",0,"absolute"); self.set_prop("pause",False)
        else: self.run("cycle","pause")

    def stop(self):
        self.cancel_clip(); self.save_position(); self.run("stop"); self.loaded = False; self.pending_resume=False
        self.seek.setValue(0); self.current.setText("00:00:00"); self.total.setText("00:00:00"); self._set_play_state(False)

    def seek_to(self):
        if self.loaded:
            self.cancel_clip()
            self.run("seek", self.seek.value()/10000*self.engine.number("duration"), "absolute+exact")

    def jump(self, delta):
        if self.loaded:
            self.cancel_clip(); self.run("seek", delta, "relative")

    def _set_play_state(self,playing):
        if self._play_state==playing: return
        self._play_state=playing
        self.play_button.setIcon(control_icon("pause" if playing else "play","#e5eee7"))
        label="Pause (Space)" if playing else "Play (Space)"
        self.play_button.setToolTip(label); self.play_button.setAccessibleName(label)

    def toggle_playlist(self):
        if self.isFullScreen() or self.mini: return
        self.playlist_visible=not self.playlist_visible
        self.sidebar.setVisible(self.playlist_visible)
        label=("Hide" if self.playlist_visible else "Show")+" playlist (Ctrl+L)"
        self.playlist_btn.setToolTip(label); self.playlist_btn.setAccessibleName(label)
        if self.playlist_visible:
            w=self.split.width()
            self.split.setSizes([max(1,int(w*.78)),max(1,int(w*.22))])

    def _refresh_volume(self):
        self.volume_value.setText("Mute" if self._muted else f"{self.volume.value()}%")
        self.mute_btn.setIcon(control_icon("mute" if self._muted else "volume"))
        label="Unmute (M)" if self._muted else "Mute (M)"
        self.mute_btn.setToolTip(label); self.mute_btn.setAccessibleName(label)

    def _volume_feedback(self):
        # A keyboard change must be visible even if fullscreen controls were hidden.
        if self.isFullScreen():
            self.fs_last_activity=time.monotonic()
            self.controls.show()

    def _volume_changed(self,value):
        if not self._volume_sync:
            self.set_prop("volume",value)
            if self._muted and value>0:
                self._muted=False
                self.set_prop("mute",False)
            self._volume_feedback()
        self._refresh_volume()

    def adjust_volume(self,delta):
        target=max(0,min(100,self.volume.value()+delta))
        if target!=self.volume.value():
            self.volume.setValue(target)
        elif self._muted and delta>0:
            self._muted=False
            self.set_prop("mute",False)
            self._refresh_volume()
        self._volume_feedback()

    def _volume_key(self,direction):
        # Avoid double steps if both Qt and the focused native video surface
        # deliver the same arrow press.
        now=time.monotonic()
        if self._volume_key_direction==direction and now-self._volume_key_time<0.085:
            return
        if QApplication.activeModalWidget() or QApplication.activePopupWidget():
            return
        self._volume_key_direction=direction
        self._volume_key_time=now
        self.adjust_volume(5*direction)

    def _native_arrow_state(self):
        # Windows-only fallback: inspect ONLY Up/Down while this player is
        # the foreground window. Do not process other apps' keyboard input.
        if self._user32 is None or self._user32.GetForegroundWindow()!=int(self.winId()):
            return 0
        if QApplication.activeModalWidget() or QApplication.activePopupWidget():
            return 0
        up=bool(self._user32.GetAsyncKeyState(0x26)&0x8000)
        down=bool(self._user32.GetAsyncKeyState(0x28)&0x8000)
        return int(up)-int(down)

    def _native_volume_tick(self):
        direction=self._native_arrow_state()
        now=time.monotonic()
        if not direction:
            self._native_held=0
            return
        if direction!=self._native_held:
            self._native_held=direction
            self._native_repeat=now+.32
            self._volume_key(direction)
        elif now>=self._native_repeat:
            self._native_repeat=now+.10
            self._volume_key(direction)

    def mute(self):
        self._muted=not self._muted
        self.set_prop("mute",self._muted)
        self._refresh_volume()
        self._volume_feedback()

    def subtitles(self):
        if not self.loaded: return
        choices = ["Add subtitle file", "Cycle subtitle track", "Toggle subtitle visibility", "Cycle audio track"]
        val, ok = QInputDialog.getItem(self,"Tracks","Action",choices,0,False)
        if not ok: return
        if val == choices[0]:
            p,_=QFileDialog.getOpenFileName(self,"Load subtitles","","Subtitles (*.srt *.ass *.ssa *.vtt *.sub);;All files (*)")
            if p: self.run("sub-add",p,"select")
        elif val == choices[1]: self.run("cycle","sub")
        elif val == choices[2]: self.run("cycle","sub-visibility")
        else: self.run("cycle","audio")

    def equalizer(self):
        dialog=QDialog(self); dialog.setWindowTitle("10-band audio equalizer")
        layout=QVBoxLayout(dialog); bands=QHBoxLayout(); sliders=[]; labels=[]
        for i,f in enumerate(self.eq_freqs):
            col=QVBoxLayout(); lab=QLabel(f"{self.eq[i]:+d} dB"); lab.setAlignment(Qt.AlignmentFlag.AlignCenter)
            s=QSlider(Qt.Orientation.Vertical); s.setRange(-12,12); s.setValue(self.eq[i]); s.setMinimumHeight(140)
            s.valueChanged.connect(lambda v, l=lab: l.setText(f"{v:+d} dB"))
            col.addWidget(lab); col.addWidget(s,alignment=Qt.AlignmentFlag.AlignHCenter); col.addWidget(QLabel(str(f)+" Hz"),alignment=Qt.AlignmentFlag.AlignHCenter)
            bands.addLayout(col); sliders.append(s)
        layout.addLayout(bands)
        reset=button("Reset",lambda:[s.setValue(0) for s in sliders]); layout.addWidget(reset)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel); buttons.accepted.connect(dialog.accept); buttons.rejected.connect(dialog.reject); layout.addWidget(buttons)
        if dialog.exec():
            self.eq=[s.value() for s in sliders]
            # Attenuate before boosted bands to reduce clipping.
            filters=[f"volume={-max(0,max(self.eq))}dB"]+[f"equalizer=f={f}:t=o:w=1:g={g}" for f,g in zip(self.eq_freqs,self.eq) if g]
            self.run("af","set","lavfi=["+",".join(filters)+"]" if any(self.eq) else "")

    def screenshot(self):
        if not self.loaded: return
        path,_=QFileDialog.getSaveFileName(self,"Save screenshot",str(Path.home()/("NB-"+stamp()+".png")),"PNG (*.png)")
        if path:
            if not path.lower().endswith(".png"): path += ".png"
            if self.run("screenshot-to-file",path,"subtitles"): self.statusBar().showMessage("Screenshot requested: "+path,5000)

    def toggle_clip(self):
        if self.clip:
            source,start,quality=self.clip; end=self.engine.number("time-pos") if self.loaded else 0
            self.cancel_clip()
            path,_=QFileDialog.getSaveFileName(self,"Save movie clip",str(Path.home()/("NB-Clip-"+stamp()+".mkv")),"Matroska video (*.mkv)")
            if path:
                if not path.lower().endswith(".mkv"): path += ".mkv"
                try: self.launch(clip_command(binary("ffmpeg"),source,path,start,end,quality), path, "clip")
                except (ValueError,OSError) as e: QMessageBox.warning(self,"Clip export",str(e))
            return
        if not self.loaded or not self.engine: return
        if self.screen: QMessageBox.information(self,"Recording","Stop screen recording first."); return
        quality,ok=QInputDialog.getItem(self,"Movie clip","Export quality",["Original","Super"],0,False)
        if not ok: return
        if QMessageBox.question(self,"Authorized media","Only export media you have permission to copy. Original mode copies streams and cuts may align to nearby keyframes. Start marking now?") != QMessageBox.StandardButton.Yes: return
        self.clip=(self.files[self.index],self.engine.number("time-pos"),quality); self.clip_btn.setText("Save clip"); self.clip_btn.setToolTip("Stop and save source clip (Ctrl+R)"); self.clip_btn.setAccessibleName("Stop and save clip"); self.clip_btn.setObjectName("recording"); self.refresh_button(self.clip_btn)

    def cancel_clip(self):
        if self.clip:
            self.clip=None; self.clip_btn.setText("Clip"); self.clip_btn.setToolTip("Original-quality clip (Ctrl+R)"); self.clip_btn.setAccessibleName("Original-quality clip"); self.clip_btn.setObjectName(""); self.refresh_button(self.clip_btn); self.rec_label.setText("Ready")

    def refresh_button(self,b):
        b.style().unpolish(b); b.style().polish(b); b.update()

    def toggle_screen(self):
        if self.screen:
            if self.screen.state() == QProcess.ProcessState.Running:
                self.screen.write(b"q\n"); self.screen_btn.setEnabled(False); self.rec_label.setText("Saving…")
            return
        if sys.platform != "win32":
            QMessageBox.information(self,"Screen capture","Desktop capture is available on Windows only."); return
        if self.clip: QMessageBox.information(self,"Recording","Finish your clip first."); return
        dlg=QDialog(self); dlg.setWindowTitle("Screen recording")
        form=QFormLayout(dlg); quality=QComboBox(); quality.addItems(["Full HD","4K","HD"])
        fps=QComboBox(); fps.addItems(["30","60"])
        audio=QLineEdit(); audio.setPlaceholderText("Optional: exact DirectShow audio input name")
        consent=QCheckBox("I may record the desktop and the media shown.")
        form.addRow("Maximum resolution",quality); form.addRow("Frame rate",fps); form.addRow("Audio device",audio); form.addRow(consent)
        note=QLabel("Records the full desktop, including other visible apps. Leave audio blank for silent video. Use Original clip mode for source-quality movie/audio."); note.setWordWrap(True); form.addRow(note)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel); buttons.button(QDialogButtonBox.StandardButton.Ok).setEnabled(False); consent.toggled.connect(buttons.button(QDialogButtonBox.StandardButton.Ok).setEnabled); buttons.accepted.connect(dlg.accept); buttons.rejected.connect(dlg.reject); form.addRow(buttons)
        if not dlg.exec(): return
        path,_=QFileDialog.getSaveFileName(self,"Save screen recording",str(Path.home()/("NB-Screen-"+stamp()+".mkv")),"Matroska video (*.mkv)")
        if not path: return
        if not path.lower().endswith(".mkv"): path += ".mkv"
        try: self.screen=self.launch(screen_command(binary("ffmpeg"),path,quality.currentText(),int(fps.currentText()),audio.text()),path,"screen")
        except (ValueError,OSError) as e: QMessageBox.warning(self,"Screen recording",str(e)); return
        self.screen_btn.setText("Stop REC"); self.screen_btn.setToolTip("Stop desktop recording (Ctrl+Shift+R)"); self.screen_btn.setAccessibleName("Stop desktop recording"); self.screen_btn.setObjectName("recording"); self.refresh_button(self.screen_btn); self.rec_label.setText("REC • Desktop")

    def launch(self, cmd, path, kind):
        proc=QProcess(self); proc.setProgram(cmd[0]); proc.setArguments(cmd[1:]); proc.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self.jobs[proc]={"path":path,"kind":kind,"log":deque(maxlen=20)}
        def read():
            if proc in self.jobs: self.jobs[proc]["log"].append(bytes(proc.readAllStandardOutput()).decode("utf-8","replace")[-2000:])
        proc.readyReadStandardOutput.connect(read)
        proc.finished.connect(lambda code,status:self.finish_job(proc,code))
        proc.errorOccurred.connect(lambda err:self.finish_job(proc,-1) if err==QProcess.ProcessError.FailedToStart else None)
        proc.start(); self.statusBar().showMessage("FFmpeg "+kind+" started…")
        return proc

    def finish_job(self,proc,code):
        j=self.jobs.pop(proc,None)
        if not j: return
        log="".join(j["log"])+bytes(proc.readAllStandardOutput()).decode("utf-8","replace")
        if j["kind"]=="screen":
            self.screen=None; self.screen_btn.setText("REC"); self.screen_btn.setToolTip("Record desktop (Ctrl+Shift+R)"); self.screen_btn.setAccessibleName("Record desktop"); self.screen_btn.setEnabled(True); self.screen_btn.setObjectName(""); self.refresh_button(self.screen_btn); self.rec_label.setText("Ready")
        if code==0 and Path(j["path"]).is_file() and Path(j["path"]).stat().st_size>0:
            self.statusBar().showMessage("Saved: "+j["path"],15000); QMessageBox.information(self,"Export complete",j["path"])
        else: QMessageBox.warning(self,"Recording/export failed",log[-3000:] or proc.errorString())
        proc.deleteLater()

    def save_position(self):
        if self.loaded and self.engine and 0<=self.index<len(self.files):
            try: self.history.put(self.files[self.index],self.engine.number("time-pos"),self.engine.number("duration"))
            except OSError: pass

    def poll(self):
        if not self.engine: return
        for event,reason,error in self.engine.events():
            if event==8 and self.pending_resume: # MPV_EVENT_FILE_LOADED
                self.loaded=True; self.pending_resume=False
                pos=self.history.get(self.files[self.index]); duration=self.engine.number("duration")
                if pos>0 and (not duration or pos<duration-10): self.run("seek",pos,"absolute")
            elif event==7 and reason==4: # MPV_END_FILE_REASON_ERROR
                self.loaded=False; self.pending_resume=False; self.cancel_clip(); self.statusBar().showMessage("Could not open media (mpv error "+str(error)+")",10000)
        if not self.loaded: return
        p=self.engine.number("time-pos"); d=self.engine.number("duration")
        self.current.setText(clock(p)); self.total.setText(clock(d))
        if d>0 and not self.seek.isSliderDown(): self.seek.setValue(min(10000,max(0,int(10000*p/d))))
        eof=self.engine.get("eof-reached")=="yes"
        if eof and not self.eof_seen and not self.clip and self.index+1<len(self.files):
            self.eof_seen=True; self.next(); return
        self.eof_seen=eof
        paused=self.engine.get("pause")=="yes" or eof
        self._set_play_state(not paused)
        muted=self.engine.get("mute")=="yes"
        if muted!=self._muted:
            self._muted=muted
            self._refresh_volume()
        if not self.volume.isSliderDown():
            actual=max(0,min(100,round(self.engine.number("volume",self.volume.value()))))
            if actual!=self.volume.value():
                self._volume_sync=True
                try: self.volume.setValue(actual)
                finally: self._volume_sync=False
        w=int(self.engine.number("width")); h=int(self.engine.number("height")); codec=self.engine.get("video-codec","Audio") or "Audio"
        hw=self.engine.get("hwdec-current","") or ""
        self.info.setText(("Audio" if not w else f"{w} × {h}  •  {codec}")+("  •  "+hw if hw and hw!="no" else ""))
        if self.clip: self.rec_label.setText("REC • "+clock(max(0,p-self.clip[1])))
        self.last_save+=1
        if self.last_save>=20: self.last_save=0; self.save_position()

    def toggle_fullscreen(self):
        if self.mini: self.toggle_mini()
        if self.isFullScreen():
            self.exit_fullscreen()
            return
        self.fs_was_maximized = self.isMaximized()
        self.header.hide(); self.sidebar.hide(); self.track_title.hide(); self.info.hide()
        self.statusBar().hide()
        self.outer.setContentsMargins(0, 0, 0, 0)
        self.outer.setSpacing(0)
        self.fs_exit.setIcon(control_icon("restore")); self.fs_exit.setToolTip("Exit fullscreen (Esc / F)"); self.fs_exit.setAccessibleName("Exit fullscreen")
        self.controls.hide()
        self.showFullScreen()
        self.fs_last_cursor = QCursor.pos()
        self.fs_last_activity = time.monotonic()
        self.fs_timer.start()

    def _fullscreen_tick(self):
        # Global cursor polling deliberately avoids relying on Qt mouse events:
        # the native libmpv child window can consume those events on Windows.
        if not self.isFullScreen():
            return
        cursor = QCursor.pos()
        local = self.centralWidget().mapFromGlobal(cursor)
        inside = self.centralWidget().rect().contains(local)
        moved = cursor != self.fs_last_cursor
        self.fs_last_cursor = cursor
        now = time.monotonic()
        near_bottom = inside and local.y() >= self.centralWidget().height() - 72
        over_bar = inside and self.controls.isVisible() and self.controls.geometry().contains(local)
        interacting = (self.seek.isSliderDown() or self.volume.isSliderDown()
                       or QApplication.activePopupWidget() is not None
                       or QApplication.activeModalWidget() is not None
                       or (over_bar and QApplication.mouseButtons() != Qt.MouseButton.NoButton))
        if interacting:
            self.fs_last_activity = now
            return
        if moved and (near_bottom or over_bar):
            self.fs_last_activity = now
            if self.controls.isHidden():
                self.controls.show()
        elif self.controls.isVisible() and (not inside or now - self.fs_last_activity >= 2.5):
            self.controls.hide()

    def exit_fullscreen(self):
        if self.isFullScreen():
            self.fs_timer.stop()
            self.outer.setContentsMargins(10, 10, 10, 10)
            self.outer.setSpacing(7)
            self.fs_exit.setIcon(control_icon("fullscreen")); self.fs_exit.setToolTip("Fullscreen (F)"); self.fs_exit.setAccessibleName("Fullscreen")
            self.controls.show()
            self.header.show(); self.sidebar.setVisible(self.playlist_visible); self.track_title.show(); self.info.show()
            self.statusBar().show()
            if self.fs_was_maximized:
                self.showMaximized()
            else:
                self.showNormal()

    def toggle_mini(self):
        self.exit_fullscreen()
        if not self.mini:
            self.saved_geometry=self.saveGeometry(); self.mini=True
            self.header.hide(); self.sidebar.hide(); self.track_title.hide(); self.info.hide(); self.capture_row.hide(); self.mini_spacer.show(); self.mini_restore.show()
            for widget in self.compact_widgets: widget.hide()
            self.setMinimumSize(350,220); self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint,True); self.resize(540,300); self.show()
            self.statusBar().showMessage("Ctrl+M to exit mini-player")
        else:
            self.mini=False; self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint,False); self.setMinimumSize(760,440)
            self.header.show(); self.sidebar.setVisible(self.playlist_visible); self.track_title.show(); self.info.show(); self.capture_row.show(); self.mini_spacer.hide(); self.mini_restore.hide()
            for widget in self.compact_widgets: widget.show()
            self.show()
            if self.saved_geometry: self.restoreGeometry(self.saved_geometry)

    def closeEvent(self,e):
        if self.jobs:
            QMessageBox.warning(self,"Recording in progress","Finish exports & stop screen recording before closing."); e.ignore(); return
        self.save_position(); self.timer.stop(); self.fs_timer.stop(); self.native_key_timer.stop()
        if self.engine: self.engine.close(); self.engine=None
        e.accept()
