import sys
import ctypes
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QIcon
from nbird.core import APP_ROOT
from nbird.ui import Player

def main():
    # Give Windows a stable taskbar identity before any window is created.
    if sys.platform == "win32":
        try:
            fn = ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID
            fn.argtypes = [ctypes.c_wchar_p]
            fn.restype = ctypes.c_long
            fn("NBPlayer.Desktop")
        except (OSError, AttributeError):
            pass
    app = QApplication(sys.argv)
    icon = APP_ROOT / "assets" / "nbird.ico"
    if icon.is_file():
        app.setWindowIcon(QIcon(str(icon)))
    app.setApplicationName("NBird Player")  # Keep the existing resume-history path.
    app.setApplicationDisplayName("NB Player")
    app.setOrganizationName("NBird")
    window = Player()
    window.show()
    if len(sys.argv) > 1:
        window.add_files(sys.argv[1:], play=True)
    return app.exec()

if __name__ == "__main__":
    sys.exit(main())
