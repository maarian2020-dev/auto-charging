from datetime import datetime

from autocharging.controller import Controller
from autocharging.remote import RemoteStore
from autocharging.rules import Rule, parse_time


def night_rule():
    return Rule("noche", mode="ready_by", start=parse_time("22:00"), end=parse_time("07:30"),
                ready_by=parse_time("07:30"), hold_low=90, hold_high=95, target=100)


def make(cfg, plug, hour, minute, device="dr_charger"):
    clock = lambda: datetime(2026, 11, 3, hour, minute)
    return Controller(cfg, plug, RemoteStore(), rules=[night_rule()], clock=clock,
                      logical_device=device)


def test_holds_near_full_during_the_night(cfg, plug):
    c = make(cfg, plug, 3, 0)
    want, _ = c.decide(92, "remoto", False, False, 0, night_rule())
    assert want is None
    want, _ = c.decide(88, "remoto", False, False, 0, night_rule())
    assert want is True
    want, _ = c.decide(96, "remoto", True, False, 10, night_rule())
    assert want is False


def test_delays_final_top_up_until_needed(cfg, plug):
    early = make(cfg, plug, 6, 30)
    assert early.decide(92, "remoto", False, False, 0, night_rule())[0] is None
    late = make(cfg, plug, 7, 0)
    want, reason = late.decide(92, "remoto", False, False, 0, night_rule())
    assert want is True and "07:30" in reason


def test_stops_at_target_and_does_not_flap(cfg, plug):
    c = make(cfg, plug, 7, 20)
    assert c.decide(100, "remoto", True, False, 30, night_rule())[0] is False
    assert c.decide(99, "remoto", False, False, 0, night_rule())[0] is None
    assert c.decide(97, "remoto", False, False, 0, night_rule())[0] is True


def test_target_100_allowed_for_dr_charger(cfg, plug):
    c = make(cfg, plug, 7, 20, device="dr_charger")
    assert c.decide(95, "remoto", True, False, 30, night_rule())[0] is None


def test_laptop_cannot_exceed_absolute_safety_limit(cfg, plug):
    c = make(cfg, plug, 7, 20, device="laptop")
    want, reason = c.decide(95, "remoto", True, False, 30, night_rule())
    assert want is False
    assert "90%" in reason


def test_final_top_up_is_latched(cfg, plug):
    now = {"t": datetime(2026, 11, 3, 7, 0)}
    c = Controller(cfg, plug, RemoteStore(), rules=[night_rule()],
                   clock=lambda: now["t"], logical_device="dr_charger")
    assert c.decide(92, "remoto", False, False, 0, night_rule())[0] is True
    now["t"] = datetime(2026, 11, 3, 7, 12)
    assert c.decide(97, "remoto", True, False, 12, night_rule())[0] is None


def test_target_100_allowed_for_nico_charger(cfg, plug):
    c = make(cfg, plug, 7, 20, device="nico_charger")
    assert c.decide(95, "remoto", True, False, 30, night_rule())[0] is None

def test_laptop_does_not_run_ready_by_topup(cfg, plug):
    c = make(cfg, plug, 7, 20, device="laptop")
    want, _ = c.decide(92, "remoto", False, False, 0, night_rule())
    assert want is None
