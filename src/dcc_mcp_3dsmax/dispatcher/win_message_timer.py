"""Wake the Max UI dispatcher through a private Win32 message window."""

from __future__ import annotations

import ctypes as c
import logging
import threading
from ctypes import wintypes as w
from typing import Callable, Optional

logger = logging.getLogger(__name__)

_WM_PUMP = 0x8137
_HWND_MESSAGE = w.HWND(-3)
# Direct Core HTTP queue posts need a periodic wake even without a Python
# poke. In Max 2022 posted messages still arrive when Qt timeouts stall.
_POLL_SECONDS = 0.08
_WNDPROC = c.WINFUNCTYPE(c.c_ssize_t, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
_user32 = c.WinDLL("user32", use_last_error=True)
_kernel32 = c.WinDLL("kernel32", use_last_error=True)


class _WindowClass(c.Structure):
    _fields_ = [
        ("style", w.UINT),
        ("proc", _WNDPROC),
        ("class_extra", c.c_int),
        ("window_extra", c.c_int),
        ("instance", w.HANDLE),
        ("icon", w.HANDLE),
        ("cursor", w.HANDLE),
        ("brush", w.HANDLE),
        ("menu", w.LPCWSTR),
        ("class_name", w.LPCWSTR),
    ]


_kernel32.GetModuleHandleW.argtypes = [w.LPCWSTR]
_kernel32.GetModuleHandleW.restype = w.HANDLE
_user32.RegisterClassW.argtypes = [c.POINTER(_WindowClass)]
_user32.RegisterClassW.restype = w.WORD
_user32.UnregisterClassW.argtypes = [w.LPCWSTR, w.HANDLE]
_user32.UnregisterClassW.restype = w.BOOL
_user32.CreateWindowExW.argtypes = [
    w.DWORD,
    w.LPCWSTR,
    w.LPCWSTR,
    w.DWORD,
    c.c_int,
    c.c_int,
    c.c_int,
    c.c_int,
    w.HWND,
    w.HANDLE,
    w.HANDLE,
    c.c_void_p,
]
_user32.CreateWindowExW.restype = w.HWND
_user32.DefWindowProcW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
_user32.DefWindowProcW.restype = c.c_ssize_t
_user32.PostMessageW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
_user32.PostMessageW.restype = w.BOOL
_user32.DestroyWindow.argtypes = [w.HWND]
_user32.DestroyWindow.restype = w.BOOL

# Keep the Python callback alive until the owner thread destroys its HWND.
_owners = {}


class MaxMessageTimerAdapter:
    """Schedule dispatcher ticks on Max's UI thread without Qt timers."""

    def __init__(self) -> None:
        self._tick: Optional[Callable[[], Optional[float]]] = None
        self._window = None
        self._owner_thread = None
        self._queued = False
        self._dispatching = False
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._class_name = f"DccMcpMaxMessageTimer{id(self):x}"
        self._callback = _WNDPROC(self._dispatch)
        self._module = _kernel32.GetModuleHandleW(None)

    def install(self, tick: Callable[[], Optional[float]]) -> None:
        # A worker may have requested stop just before the owner restarts,
        # without the owner having dispatched the teardown message yet.
        if self._window is not None and self._tick is None and threading.get_ident() == self._owner_thread:
            self._destroy_window(self._window)
        if self._window is not None:
            raise RuntimeError("The previous Max message window is still installed")

        window_class = _WindowClass()
        window_class.proc = self._callback
        window_class.instance = self._module
        window_class.class_name = self._class_name
        if not _user32.RegisterClassW(c.byref(window_class)):
            raise c.WinError(c.get_last_error())

        window = _user32.CreateWindowExW(
            0,
            self._class_name,
            self._class_name,
            0,
            0,
            0,
            0,
            0,
            _HWND_MESSAGE,
            None,
            self._module,
            None,
        )
        if not window:
            error = c.get_last_error()
            _user32.UnregisterClassW(self._class_name, self._module)
            raise c.WinError(error)

        self._window = window
        self._owner_thread = threading.get_ident()
        self._tick = tick
        self._stop = threading.Event()
        _owners[window] = self
        try:
            threading.Thread(target=self._poll, args=(self._stop,), name="max-message-pump", daemon=True).start()
        except Exception:
            self.uninstall()
            raise

    def _poll(self, stop: threading.Event) -> None:
        while not stop.wait(_POLL_SECONDS):
            with self._lock:
                if stop is not self._stop or stop.is_set():
                    return
                if self._post_locked() and self._tick is None:
                    # Retry an off-thread teardown if the queue was full.
                    stop.set()

    def _post_locked(self) -> bool:
        if self._window is not None and not self._queued:
            self._queued = bool(_user32.PostMessageW(self._window, _WM_PUMP, 0, 0))
        return self._queued

    def schedule_soon(self) -> None:
        with self._lock:
            if self._tick is not None:
                self._post_locked()

    def uninstall(self) -> None:
        with self._lock:
            self._tick = None
            window = self._window
            if window is not None and threading.get_ident() != self._owner_thread:
                # A pending wake now means teardown. Never block on the owner
                # thread, which may itself be waiting for this worker.
                if self._post_locked():
                    self._stop.set()
                return
            self._stop.set()
        if window is not None:
            self._destroy_window(window)

    def _destroy_window(self, hwnd: int) -> None:
        with self._lock:
            if self._window != hwnd:
                return
            self._stop.set()
            self._window = None
            self._queued = False
        if not _user32.DestroyWindow(hwnd):
            with self._lock:
                self._window = hwnd
            logger.warning("Could not destroy the Max message window: %s", c.get_last_error())
            return
        _user32.UnregisterClassW(self._class_name, self._module)
        _owners.pop(hwnd, None)

    def _dispatch(self, hwnd: int, message: int, wparam: int, lparam: int) -> int:
        if message != _WM_PUMP:
            return _user32.DefWindowProcW(hwnd, message, wparam, lparam)
        with self._lock:
            if self._window != hwnd:
                return 0
            self._queued = False
            tick = self._tick

        if tick is None:
            self._destroy_window(hwnd)
        elif not self._dispatching:
            self._dispatching = True
            try:
                tick()
            except Exception:
                logger.exception("The Max message window could not run a dispatcher tick")
            finally:
                self._dispatching = False
        return 0
