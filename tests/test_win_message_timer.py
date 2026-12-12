"""Exercise owner-thread dispatch and teardown without launching a 3ds Max UI."""

from __future__ import annotations

import ctypes
import sys
import threading
import time
from ctypes import wintypes

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Win32 message queue")


def test_max_2022_uses_message_timer_and_other_releases_keep_qt(monkeypatch):
    from dcc_mcp_3dsmax.dispatcher import pump
    from dcc_mcp_3dsmax.dispatcher.win_message_timer import MaxMessageTimerAdapter

    monkeypatch.setattr(pump, "get_3dsmax_version_string", lambda: "2022")
    assert isinstance(pump._build_adapters()[0], MaxMessageTimerAdapter)
    monkeypatch.setattr(pump, "get_3dsmax_version_string", lambda: "2024")
    assert isinstance(pump._build_adapters()[0], pump.QtHostTimerAdapter)


def _drain_until(hwnd, done):
    """Dispatch only this fixture's private messages, never desktop input."""
    from dcc_mcp_3dsmax.dispatcher.win_message_timer import _WM_PUMP

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.PeekMessageW.argtypes = [
        ctypes.POINTER(wintypes.MSG),
        wintypes.HWND,
        wintypes.UINT,
        wintypes.UINT,
        wintypes.UINT,
    ]
    user32.PeekMessageW.restype = wintypes.BOOL
    user32.DispatchMessageW.argtypes = [ctypes.POINTER(wintypes.MSG)]
    user32.DispatchMessageW.restype = ctypes.c_ssize_t
    deadline = time.monotonic() + 3.0
    message = wintypes.MSG()
    while not done() and time.monotonic() < deadline:
        if user32.PeekMessageW(ctypes.byref(message), hwnd, _WM_PUMP, _WM_PUMP, 1):
            user32.DispatchMessageW(ctypes.byref(message))
        else:
            time.sleep(0.005)
    assert done()


def _on_worker(func):
    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(max_workers=1) as pool:
        pool.submit(func).result(timeout=1)


def test_worker_wakeup_and_stop_are_delivered_on_owner_thread():
    from dcc_mcp_3dsmax.dispatcher.win_message_timer import MaxMessageTimerAdapter, _owners

    owner = threading.get_ident()
    ticks = []
    adapter = MaxMessageTimerAdapter()
    adapter.install(lambda: ticks.append(threading.get_ident()))
    hwnd = adapter._window

    try:
        _on_worker(adapter.schedule_soon)
        _drain_until(hwnd, lambda: len(ticks) >= 3)
        assert set(ticks) == {owner}
        count = len(ticks)
        adapter.schedule_soon()
        _on_worker(adapter.uninstall)
        assert hwnd in _owners
        _drain_until(hwnd, lambda: hwnd not in _owners)
        assert len(ticks) == count
        assert adapter._window is None
    finally:
        adapter.uninstall()


def test_reinstall_before_queued_teardown_retires_the_old_window():
    from dcc_mcp_3dsmax.dispatcher.win_message_timer import MaxMessageTimerAdapter, _owners

    adapter = MaxMessageTimerAdapter()
    calls = []
    try:
        adapter.install(lambda: calls.append("stale"))
        old = adapter._window
        _on_worker(adapter.uninstall)
        adapter.install(lambda: calls.append("current"))
        assert old not in _owners
        for _ in range(10):
            adapter.schedule_soon()
        _drain_until(adapter._window, lambda: bool(calls))
        assert calls == ["current"]
    finally:
        adapter.uninstall()
    assert adapter not in _owners.values()


def test_bursts_are_coalesced_and_nested_dispatch_never_reenters_a_tick(monkeypatch):
    from dcc_mcp_3dsmax.dispatcher import win_message_timer as native

    adapter = native.MaxMessageTimerAdapter()
    post = native._user32.PostMessageW
    messages = []
    calls = []

    def record_post(*args):
        messages.append(args[1])
        return post(*args)

    def tick():
        calls.append("enter")
        if len(calls) == 1:
            adapter.schedule_soon()
            _drain_until(adapter._window, lambda: not adapter._queued)
        calls.append("leave")

    monkeypatch.setattr(native, "_POLL_SECONDS", 60)
    monkeypatch.setattr(native._user32, "PostMessageW", record_post)
    adapter.install(tick)
    try:
        for _ in range(10):
            adapter.schedule_soon()
        assert messages == [native._WM_PUMP]
        _drain_until(adapter._window, lambda: bool(calls))
        assert calls == ["enter", "leave"]
        assert not adapter._queued
    finally:
        adapter.uninstall()


def test_worker_teardown_retries_a_full_message_queue(monkeypatch):
    from dcc_mcp_3dsmax.dispatcher import win_message_timer as native

    adapter = native.MaxMessageTimerAdapter()
    calls = []
    try:
        with monkeypatch.context() as patch:
            patch.setattr(native._user32, "PostMessageW", lambda *_: False)
            adapter.install(lambda: calls.append("unexpected"))
            hwnd = adapter._window
            _on_worker(adapter.uninstall)
        _drain_until(hwnd, lambda: hwnd not in native._owners)
        assert not calls
    finally:
        adapter.uninstall()


def test_window_creation_failure_releases_the_registered_class(monkeypatch):
    from dcc_mcp_3dsmax.dispatcher import win_message_timer as native

    adapter = native.MaxMessageTimerAdapter()
    with monkeypatch.context() as patch:
        patch.setattr(native._user32, "CreateWindowExW", lambda *_: None)
        with pytest.raises(OSError):
            adapter.install(lambda: None)
    assert adapter not in native._owners.values()
    try:
        adapter.install(lambda: None)
        assert adapter._window in native._owners
    finally:
        adapter.uninstall()


def test_real_messages_drain_both_queues_and_prove_readiness(monkeypatch):
    from dcc_mcp_3dsmax.dispatcher import pump
    from dcc_mcp_3dsmax.dispatcher.win_message_timer import _owners
    from dcc_mcp_3dsmax.server import MaxMcpServer

    monkeypatch.setattr(pump, "get_3dsmax_version_string", lambda: "2022")
    dispatcher = pump.MaxUiDispatcher()
    ui_pump = pump.MaxUiPump(dispatcher)
    server = MaxMcpServer(dispatcher=dispatcher, port=0, gateway_port=0, job_storage_path="")
    owner = threading.get_ident()
    calls = []
    try:
        assert not server.readiness_report()["dcc"]
        assert ui_pump.install()
        timer = ui_pump.controller.timer_adapter
        hwnd = timer._window
        assert ui_pump.install()
        assert timer._window == hwnd
        _on_worker(lambda: dispatcher.host_dispatcher.post(lambda: calls.append(threading.get_ident())))
        assert not server.readiness_report()["main_thread_executor"]
        _drain_until(hwnd, lambda: server.readiness.is_ready() and bool(calls))
        assert calls == [owner]
        assert server.readiness_report()["dcc"] and server.readiness_report()["main_thread_executor"]
        server.stop()
        assert hwnd not in _owners
        assert not ui_pump.is_installed
    finally:
        ui_pump.uninstall()
        server.stop()
