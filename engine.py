"""Minimal ctypes binding to the stable libmpv client API (no Python wrapper needed)."""
import ctypes as C
import ctypes.util
import os
from pathlib import Path
from .core import APP_ROOT, EXE_ROOT

class MPVError(RuntimeError):
    pass

class Engine:
    def __init__(self, wid):
        self._dll_dirs = []
        self.lib = self._load()
        self._bind()
        self.handle = self.lib.mpv_create()
        if not self.handle:
            raise MPVError("mpv_create failed")
        try:
            for name, value in {
                "wid": str(wid), "vo": "gpu", "hwdec": "auto-safe",
                "keep-open": "yes", "idle": "yes", "input-default-bindings": "no",
                "osc": "no", "input-vo-keyboard": "no", "config": "no",
            }.items():
                self._check(self.lib.mpv_set_option_string(self.handle, name.encode(), value.encode()))
            self._check(self.lib.mpv_initialize(self.handle))
        except Exception:
            self.close()
            raise

    def _load(self):
        candidates = []
        if os.name == "nt":
            for root in dict.fromkeys([EXE_ROOT, APP_ROOT]):
                bin_dir = root / "bin"
                if bin_dir.is_dir():
                    self._dll_dirs.append(os.add_dll_directory(str(bin_dir)))
                    candidates.extend(str(bin_dir / n) for n in ("libmpv-2.dll", "mpv-2.dll", "libmpv-1.dll") if (bin_dir/n).exists())
            candidates += ["libmpv-2.dll", "mpv-2.dll"]
        else:
            candidates += [ctypes.util.find_library("mpv"), "libmpv.so.2"]
        errors = []
        for candidate in filter(None, candidates):
            try: return C.CDLL(candidate)
            except OSError as e: errors.append(str(e))
        raise MPVError("Cannot load libmpv. Install the 64-bit shared library and dependencies in bin. " + "; ".join(errors))

    def _bind(self):
        signatures = {
            "mpv_create": (C.c_void_p, []),
            "mpv_initialize": (C.c_int, [C.c_void_p]),
            "mpv_set_option_string": (C.c_int, [C.c_void_p, C.c_char_p, C.c_char_p]),
            "mpv_set_property_string": (C.c_int, [C.c_void_p, C.c_char_p, C.c_char_p]),
            "mpv_get_property_string": (C.c_void_p, [C.c_void_p, C.c_char_p]),
            "mpv_command": (C.c_int, [C.c_void_p, C.POINTER(C.c_char_p)]),
            "mpv_free": (None, [C.c_void_p]),
            "mpv_error_string": (C.c_char_p, [C.c_int]),
            "mpv_terminate_destroy": (None, [C.c_void_p]),
            "mpv_wait_event": (C.POINTER(Event), [C.c_void_p, C.c_double]),
        }
        for name, (rest, args) in signatures.items():
            f = getattr(self.lib, name); f.restype = rest; f.argtypes = args

    def _check(self, code):
        if code < 0:
            raise MPVError(self.lib.mpv_error_string(code).decode("utf-8", "replace"))

    def command(self, *args):
        data = (C.c_char_p * (len(args)+1))(*[str(x).encode("utf-8") for x in args], None)
        self._check(self.lib.mpv_command(self.handle, data))

    def set(self, name, value):
        if isinstance(value, bool): value = "yes" if value else "no"
        self._check(self.lib.mpv_set_property_string(self.handle, name.encode(), str(value).encode()))

    def get(self, name, default=None):
        ptr = self.lib.mpv_get_property_string(self.handle, name.encode())
        if not ptr: return default
        try: return C.string_at(ptr).decode("utf-8", "replace")
        finally: self.lib.mpv_free(ptr)

    def number(self, name, default=0.0):
        try: return float(self.get(name, default))
        except (ValueError, TypeError): return default

    def events(self):
        # Copy values before the next wait_event invalidates the native pointer.
        while True:
            e = self.lib.mpv_wait_event(self.handle, 0).contents
            if e.event_id == 0: break
            reason = error = None
            if e.event_id == 7 and e.data:
                end = C.cast(e.data, C.POINTER(EndFile)).contents
                reason, error = end.reason, end.error
            yield e.event_id, reason, error

    def close(self):
        if getattr(self, "handle", None):
            self.lib.mpv_terminate_destroy(self.handle)
            self.handle = None
        for d in self._dll_dirs: d.close()
        self._dll_dirs.clear()

class Event(C.Structure):
    _fields_ = [("event_id", C.c_int), ("error", C.c_int), ("reply_userdata", C.c_uint64), ("data", C.c_void_p)]

class EndFile(C.Structure):
    _fields_ = [("reason", C.c_int), ("error", C.c_int)]
