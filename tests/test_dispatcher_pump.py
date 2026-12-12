"""Exercise the real Core controller without any DCC or network listeners."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import pytest
from dcc_mcp_core import ManualHostTimerAdapter

from dcc_mcp_3dsmax.dispatcher import pump
from dcc_mcp_3dsmax.dispatcher.ui import MaxUiDispatcher


class _UnavailableTimer(ManualHostTimerAdapter):
    def schedule_soon(self):
        raise RuntimeError("initial wakeup failed")


@pytest.fixture
def interactive(monkeypatch):
    monkeypatch.setattr(pump, "_dispatcher_instance", None)
    monkeypatch.setattr(pump, "_pump_instance", None)
    monkeypatch.setattr(pump, "_is_standalone_environment", lambda: False)
    monkeypatch.setattr(pump, "_pump_degradation_context", dict)
    monkeypatch.setattr(pump, "_build_adapters", lambda: [ManualHostTimerAdapter()])
    yield
    pump.reset_dispatcher()


def test_repeated_install_keeps_the_working_fallback_and_reconnects_after_stop(monkeypatch):
    broken = _UnavailableTimer()
    working = ManualHostTimerAdapter()
    monkeypatch.setattr(pump, "_build_adapters", lambda: [broken, working])
    dispatcher = MaxUiDispatcher()
    timer = pump.MaxUiPump(dispatcher)
    try:
        assert timer.install()
        assert timer.install()
        assert broken.install_count == broken.uninstall_count == 1
        assert timer.controller.timer_adapter is working
        assert working.install_count == 1
        timer.uninstall()
        timer.uninstall()
        assert working.uninstall_count == 1
        assert timer.install()
        before = working.scheduled_count
        dispatcher.poke_host_pump()
        assert working.scheduled_count == before + 1
    finally:
        timer.uninstall()
        dispatcher.shutdown()


def test_reset_stops_the_singleton_and_restart_replaces_a_shutdown_queue(interactive):
    dispatcher, timer = pump.create_dispatcher()
    assert timer.install()
    assert pump.create_pumped_dispatcher() == (dispatcher, timer)
    pump.reset_dispatcher()
    assert not timer.is_installed
    assert dispatcher.is_shutdown
    assert not timer.install()
    assert pump.get_dispatcher() == (None, None)
    second, second_timer = pump.create_dispatcher()
    assert second_timer.install()
    second.shutdown()
    fresh, fresh_timer = pump.create_dispatcher()
    assert fresh is not second and fresh_timer is not second_timer
    assert not second_timer.is_installed
    assert not fresh.is_shutdown


def test_worker_cannot_install_a_timer_for_the_owner_queue():
    dispatcher = MaxUiDispatcher()
    timer = ManualHostTimerAdapter()
    ui_pump = pump.MaxUiPump(dispatcher, timer_adapter=timer)
    try:
        with ThreadPoolExecutor(max_workers=1) as worker:
            assert not worker.submit(ui_pump.install).result(timeout=1)
        assert timer.install_count == 0
        assert ui_pump.install()
    finally:
        dispatcher.shutdown()
    assert timer.uninstall_count == 1


def test_two_wrappers_cannot_start_two_timers_for_one_dispatcher():
    dispatcher = MaxUiDispatcher()
    first = pump.MaxUiPump(dispatcher, timer_adapter=ManualHostTimerAdapter())
    second = pump.MaxUiPump(dispatcher, timer_adapter=ManualHostTimerAdapter())
    try:
        assert first.install()
        assert not second.install()
        assert second.controller.timer_adapter.install_count == 0
        first.uninstall()
        assert second.install()
    finally:
        first.uninstall()
        second.uninstall()
        dispatcher.shutdown()


def test_explicit_bridge_also_waits_for_its_ui_queue():
    from dcc_mcp_core import HostExecutionBridge

    from dcc_mcp_3dsmax.server import MaxMcpServer

    dispatcher = MaxUiDispatcher()
    bridge = HostExecutionBridge(dispatcher=dispatcher, host_dispatcher=dispatcher.host_dispatcher)
    server = MaxMcpServer(execution_bridge=bridge, port=0, gateway_port=0, job_storage_path="")
    try:
        assert not server.readiness_report()["dcc"]
        assert not server.readiness_report()["main_thread_executor"]
        dispatcher.drain_queue(8)
        assert server.readiness.is_ready()
    finally:
        server.stop()


def test_missing_interactive_pump_stays_unready_until_an_actual_tick(interactive, monkeypatch):
    from dcc_mcp_3dsmax.server import MaxMcpServer

    class MissingTimer(ManualHostTimerAdapter):
        def install(self, tick):
            raise RuntimeError("no timer available")

    timer = MissingTimer()
    monkeypatch.setattr(pump, "_build_adapters", lambda: [timer])
    server = MaxMcpServer(port=0, gateway_port=0, job_storage_path="")
    try:
        dispatcher, ui_pump = pump.get_dispatcher()
        assert server._max_dispatcher is dispatcher
        assert not ui_pump.is_installed
        assert not server.readiness_report()["dcc"]
        assert not server.readiness_report()["main_thread_executor"]
        assert not server.readiness.is_ready()
        dispatcher.drain_queue(8)
        assert server.readiness_report()["dcc"]
        assert server.readiness_report()["main_thread_executor"]
    finally:
        server.stop()
