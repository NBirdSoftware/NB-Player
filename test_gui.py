"""Qt smoke tests: fake native playback engine, not actual video rendering."""
import os
import unittest
from unittest.mock import patch, Mock
from pathlib import Path
import tempfile
try:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication
    from PySide6.QtCore import QPoint, Qt, QSize
    from PySide6.QtTest import QTest
    from nbird.ui import Player, control_icon
    HAS_QT = True
except ImportError:
    HAS_QT = False

@unittest.skipUnless(HAS_QT, "PySide6 unavailable")
class GuiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
    def setUp(self):
        self.patch=patch.object(Player,"init_engine",return_value=False)
        self.patch.start()
        self.player=Player()
        self.player.show()
        self.app.processEvents()
    def tearDown(self):
        self.player.close()
        self.app.processEvents()
        self.patch.stop()
    def test_layout_modes(self):
        p=self.player
        self.assertEqual(p.windowTitle(),"NB Player")
        self.assertTrue(p.sidebar.isHidden())
        self.assertIn("#101b17",p.styleSheet())
        self.assertFalse(p.windowIcon().isNull())
        p.toggle_mini()
        self.app.processEvents()
        self.assertTrue(p.mini)
        self.assertTrue(p.sidebar.isHidden())
        self.assertLessEqual(p.width(),600)
        p.toggle_mini()
        self.assertFalse(p.mini)
        p.toggle_fullscreen()
        self.assertTrue(p.isFullScreen())
        self.assertTrue(p.controls.isHidden())
        self.assertTrue(p.statusBar().isHidden())
        p.exit_fullscreen()
        self.assertFalse(p.isFullScreen())
        self.assertFalse(p.controls.isHidden())
        self.assertFalse(p.statusBar().isHidden())
    def test_fullscreen_auto_hide(self):
        p=self.player
        p.toggle_fullscreen()
        self.app.processEvents()
        p.fs_timer.stop()
        center=p.centralWidget().mapToGlobal(QPoint(10,10))
        bottom=p.centralWidget().mapToGlobal(QPoint(10,p.centralWidget().height()-2))
        p.fs_last_cursor=center
        with patch("nbird.ui.QCursor.pos",return_value=bottom), patch("nbird.ui.time.monotonic",return_value=100.0):
            p._fullscreen_tick()
        self.assertFalse(p.controls.isHidden())
        with patch("nbird.ui.QCursor.pos",return_value=bottom), patch("nbird.ui.time.monotonic",return_value=103.0):
            p._fullscreen_tick()
        self.assertTrue(p.controls.isHidden())
        p.exit_fullscreen()
        self.assertFalse(p.controls.isHidden())
    def test_compact_controls(self):
        p=self.player
        self.assertEqual(p.play_button.width(),42)
        self.assertIn("#91cfa9",p.styleSheet())
        self.assertFalse(control_icon("prev").isNull())
        self.assertFalse(control_icon("next").isNull())
        self.assertFalse(p.play_button.icon().isNull())
        p._set_play_state(True)
        self.assertEqual(p.play_button.toolTip(),"Pause (Space)")
        p._set_play_state(False)
        self.assertEqual(p.play_button.toolTip(),"Play (Space)")
        p.toggle_fullscreen(); p.exit_fullscreen()
        self.assertTrue(p.sidebar.isHidden())
        p.toggle_playlist()
        self.assertFalse(p.sidebar.isHidden())
        p.toggle_fullscreen(); p.exit_fullscreen()
        self.assertFalse(p.sidebar.isHidden())
        p.toggle_playlist()
        self.assertTrue(p.sidebar.isHidden())
    def test_click_timeline(self):
        p=self.player
        self.app.processEvents()
        QTest.mouseClick(p.seek,Qt.MouseButton.LeftButton,pos=QPoint(p.seek.width()//2,p.seek.height()//2))
        self.assertTrue(4700<=p.seek.value()<=5300)
        self.assertFalse(p.seek.isSliderDown())
    def test_volume_keyboard_and_mute(self):
        p=self.player
        p.activateWindow(); p.setFocus(); self.app.processEvents()
        self.assertEqual(p.volume.value(),75)
        QTest.keyClick(p,Qt.Key.Key_Up)
        self.assertEqual(p.volume.value(),80)
        QTest.keyClick(p,Qt.Key.Key_Down)
        self.assertEqual(p.volume.value(),75)
        p.mute()
        self.assertEqual(p.volume_value.text(),"Mute")
        p.adjust_volume(5)
        self.assertFalse(p._muted)
        self.assertEqual(p.volume_value.text(),"80%")
        p.adjust_volume(500); self.assertEqual(p.volume.value(),100)
        p.adjust_volume(-500); self.assertEqual(p.volume.value(),0)
    def test_volume_engine_and_native_fallback(self):
        p=self.player
        engine=Mock(); p.engine=engine
        # Test native fallback repeat and duplicate suppression via simulated input.
        with patch.object(p,"_native_arrow_state",return_value=1), patch("nbird.ui.time.monotonic",return_value=100):
            p._native_volume_tick()
            p._volume_key(1)
        self.assertEqual(p.volume.value(),80)
        engine.set.assert_called_with("volume",80)
        with patch.object(p,"_native_arrow_state",return_value=1), patch("nbird.ui.time.monotonic",return_value=100.4):
            p._native_volume_tick()
        self.assertEqual(p.volume.value(),85)
        p.toggle_fullscreen()
        p.adjust_volume(5)
        self.assertFalse(p.controls.isHidden())
        p.exit_fullscreen()
        p.engine=None
    def test_filled_transport_icons(self):
        # Check the inner parts of both triangles are opaque, not outlines.
        image=control_icon("next").pixmap(QSize(24,24)).toImage()
        w,h=image.width(),image.height()
        self.assertGreater(image.pixelColor(round(w*.19),h//2).alpha(),230)
        self.assertGreater(image.pixelColor(round(w*.65),h//2).alpha(),230)
        self.assertLess(image.pixelColor(int(w*.48),h//2).alpha(),70)
    def test_filled_play_pause_stop(self):
        p=self.player
        self.assertIn("QPushButton#primary { background: transparent",p.styleSheet())
        self.assertEqual(p.play_button.iconSize(),QSize(35,35))
        for name,positions in {"play":[(.3,.5),(.5,.5)],"pause":[(.3,.5),(.7,.5)],"stop":[(.5,.5)]}.items():
            image=control_icon(name).pixmap(QSize(24,24)).toImage()
            for x,y in positions:
                color=image.pixelColor(int(image.width()*x),int(image.height()*y))
                self.assertGreater(color.alpha(),235)
                self.assertGreater(color.red(),210)
    def test_windows_icon_sizes(self):
        p=self.player
        available={(size.width(),size.height()) for size in p.windowIcon().availableSizes()}
        for n in (16,24,32,48,64,128,256):
            self.assertIn((n,n),available)
    def test_playlist(self):
        p=self.player
        with tempfile.TemporaryDirectory() as d:
            a=Path(d)/"sample.mp4"; a.touch()
            b=Path(d)/"sample.flac"; b.touch()
            c=Path(d)/"ignore.txt"; c.touch()
            p.add_files([a,b,c])
            self.assertEqual(p.list.count(),2)
            p.list.setCurrentRow(0)
            p.remove_item()
            self.assertEqual(p.files,[str(b.resolve())])

if __name__=="__main__": unittest.main()
