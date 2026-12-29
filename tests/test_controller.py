import time

from autocharging.controller import Controller
from autocharging.remote import RemoteStore


def test_hysteresis_with_remote_battery(cfg, plug):
    store = RemoteStore()
    c = Controller(cfg, plug, store)
    for pct in (50, 18):
        store.put("movil", pct)
        c.step()
    assert plug.on is True            # 18% <= 20% -> enciende
    store.put("movil", 50)
    c.step()
    assert plug.on is True            # entre umbrales: no cambia
    store.put("movil", 81)
    c.step()
    assert plug.on is False           # >= 80% -> apaga


def test_abs_max_safety(cfg, plug):
    store = RemoteStore()
    c = Controller(cfg, plug, store)
    plug.on = True
    store.put("movil", 95)
    c.step()
    assert plug.on is False


def test_power_taper_detects_full_charge(cfg, plug):
    c = Controller(cfg, plug, RemoteStore())   # sin dato remoto -> estimado
    plug.on = True
    c.on_since = time.time() - 600
    for watts in (60, 60, 40, 10, 3, 3, 3):
        plug.watts = watts
        c.step()
    assert plug.on is False
    assert c.est.pct == 100.0


def test_max_charge_time(cfg, plug):
    store = RemoteStore()
    c = Controller(cfg, plug, store)
    plug.on = True
    store.put("movil", 50)
    c.on_since = time.time() - (cfg.max_charge_min + 1) * 60
    c.step()
    assert plug.on is False


def test_stale_remote_falls_back_to_estimate(cfg, plug):
    c = Controller(cfg, plug, RemoteStore())
    pct, origin = c._percent()
    assert origin == "estimado"

def test_step_uses_only_rules_for_logical_device(cfg, plug):
    from datetime import datetime
    from autocharging.rules import Rule

    store = RemoteStore()
    store.put("movil", 18)
    rules = [
        Rule("dr", low=25, high=80, device="dr_charger"),
        Rule("nico", low=10, high=80, device="nico_charger"),
    ]
    clock = lambda: datetime(2026, 11, 3, 12, 0)

    dr = Controller(cfg, plug, store, rules=rules, clock=clock,
                    logical_device="dr_charger")
    dr.step()
    assert plug.on is True

    plug.on = False
    nico = Controller(cfg, plug, store, rules=rules, clock=clock,
                      logical_device="nico_charger")
    nico.step()
    assert plug.on is False


def test_next_sleep_uses_logical_device_rule(cfg, plug):
    from datetime import datetime
    from autocharging.rules import Rule

    rules = [
        Rule("dr", low=25, high=80, device="dr_charger"),
        Rule("nico", low=10, high=80, device="nico_charger"),
    ]
    clock = lambda: datetime(2026, 11, 3, 12, 0)

    store_dr = RemoteStore()
    store_dr.put(cfg.target, 23)
    dr = Controller(cfg, plug, store_dr, rules=rules, clock=clock,
                    logical_device="dr_charger")

    store_nico = RemoteStore()
    store_nico.put(cfg.target, 23)
    nico = Controller(cfg, plug, store_nico, rules=rules, clock=clock,
                      logical_device="nico_charger")

    assert dr.next_sleep() == 20
    assert nico.next_sleep() == cfg.poll


def test_android_without_remote_data_does_not_use_estimate(cfg, plug):
    c = Controller(cfg, plug, RemoteStore(), logical_device="dr_charger")
    c.est.pct = 15.0

    pct, origin = c._percent()

    assert pct == 15.0
    assert origin == "sin_dato"


def test_android_stale_remote_does_not_turn_plug_on(cfg, plug):
    store = RemoteStore()
    store.put(cfg.target, 15.0)
    timestamp, percent, plugged = store._data[cfg.target]
    store._data[cfg.target] = (timestamp - cfg.remote_max_age - 1, percent, plugged)

    c = Controller(cfg, plug, store, logical_device="dr_charger")
    c.est.pct = 15.0

    pct, origin = c._percent()
    assert pct == 15.0
    assert origin == "sin_dato"

    c.step()

    assert plug.on is False
    assert c.last_pct[1] == "sin_dato"


def test_legacy_controller_keeps_estimated_fallback(cfg, plug):
    c = Controller(cfg, plug, RemoteStore())

    pct, origin = c._percent()

    assert origin == "estimado"

def test_android_without_battery_data_preserves_plug_state(cfg, plug):
    c = Controller(cfg, plug, RemoteStore(), logical_device="dr_charger")
    c.est.pct = 99.0
    plug.on = True

    c.step()

    assert plug.on is True
    assert c.last_pct[1] == "sin_dato"



def test_electrical_protection_shuts_down_after_five_low_power_reads(cfg, plug):
    c = Controller(cfg, plug, RemoteStore())
    plug.on = True

    for _ in range(4):
        plug.watts = 1.5
        c.step()
        assert plug.on is True

    plug.watts = 1.5
    c.step()

    assert plug.on is False
    assert c.low_power_count == 5


def test_electrical_protection_resets_at_two_watts(cfg, plug):
    c = Controller(cfg, plug, RemoteStore())
    plug.on = True

    for _ in range(4):
        plug.watts = 1.0
        c.step()

    assert c.low_power_count == 4

    plug.watts = 2.0
    c.step()
    assert c.low_power_count == 0
    assert plug.on is True

    for _ in range(4):
        plug.watts = 1.0
        c.step()

    assert c.low_power_count == 4
    assert plug.on is True


def test_invalid_power_readings_do_not_corrupt_estimator(cfg, plug):
    import math

    c = Controller(cfg, plug, RemoteStore())
    plug.on = True
    initial_pct = c.est.pct

    invalid_readings = (
        float("nan"),
        float("inf"),
        float("-inf"),
        -1.0,
        True,
        "no-num?rico",
        None,
    )

    for reading in invalid_readings:
        plug.watts = reading
        c.step()

        assert math.isfinite(c.est.pct)
        assert c.est.pct == initial_pct
        assert c.low_power_count == 0
        assert c.max_power == 0.0
        assert plug.on is True



def test_electrical_counter_is_independent_from_taper_counter(cfg, plug):
    c = Controller(cfg, plug, RemoteStore())
    plug.on = True
    c.low_count = 2

    for _ in range(4):
        plug.watts = 1.0
        c.step()
        assert plug.on is True

    assert c.low_power_count == 4
    assert c.low_count == 0


def test_electrical_shutdown_retries_if_plug_rejects_command(cfg, plug):
    c = Controller(cfg, plug, RemoteStore())
    plug.on = True

    for _ in range(4):
        plug.watts = 1.0
        c.step()

    original_set_state = plug.set_state
    attempts = []

    def fail_first_off(on):
        attempts.append(on)
        if not on:
            return False
        return original_set_state(on)

    plug.set_state = fail_first_off
    plug.watts = 1.0
    c.step()

    assert plug.on is True
    assert c.low_power_count == 5
    assert attempts == [False]

    plug.set_state = original_set_state
    c.step()

    assert plug.on is False
    assert c.low_power_count == 5
def test_android_electrical_protection_works_without_battery_data(cfg, plug):
    c = Controller(cfg, plug, RemoteStore(), logical_device="dr_charger")
    plug.on = True

    for _ in range(4):
        plug.watts = 1.0
        c.step()
        assert plug.on is True
        assert c.last_pct[1] == "sin_dato"

    plug.watts = 1.0
    c.step()

    assert plug.on is False
    assert c.low_power_count == 5
    assert c.last_pct[1] == "sin_dato"
