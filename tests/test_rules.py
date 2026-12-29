from datetime import datetime

import pytest

from autocharging.rules import Rule, active_rule, default_rule, load_rules, parse_time

TUE_0400 = datetime(2026, 11, 3, 4, 0)   # martes
MON_2300 = datetime(2026, 11, 2, 23, 0)  # lunes


def test_overnight_window_uses_start_day():
    rule = Rule("noche", start=parse_time("22:00"), end=parse_time("07:30"), days=frozenset({0}))  # solo lunes
    assert rule.matches(MON_2300)
    assert rule.matches(TUE_0400)                        # madrugada del martes = noche del lunes
    assert not rule.matches(datetime(2026, 11, 3, 23, 0))  # martes por la noche: no


def test_first_matching_rule_wins_and_default(cfg):
    night = Rule("noche", start=parse_time("22:00"), end=parse_time("07:30"))
    day = Rule("dia", start=parse_time("07:30"), end=parse_time("22:00"))
    assert active_rule([night, day], datetime(2026, 11, 3, 12, 0), default_rule(cfg)).name == "dia"
    assert active_rule([], datetime(2026, 11, 3, 12, 0), default_rule(cfg)).name == "por-defecto"


def test_deadline_rolls_to_next_day():
    rule = Rule("n", mode="ready_by", ready_by=parse_time("07:30"))
    assert rule.deadline(datetime(2026, 11, 3, 4, 0)) == datetime(2026, 11, 3, 7, 30)
    assert rule.deadline(datetime(2026, 11, 3, 23, 0)) == datetime(2026, 11, 4, 7, 30)


def test_load_example_file(tmp_path):
    rules = load_rules("rules.example.toml")
    assert [r.name for r in rules] == ["dr_noche", "dr_dia", "nico_noche", "nico_dia", "laptop_todo_el_dia"]
    assert rules[0].mode == "ready_by" and rules[0].hold_low == 90


def test_invalid_rules_are_rejected(tmp_path):
    bad = tmp_path / "r.toml"
    bad.write_text('[[rule]]\nmode = "ready_by"\n')            # falta ready_by
    with pytest.raises(ValueError):
        load_rules(bad)
    bad.write_text('[[rule]]\nlow = 90\nhigh = 50\n')           # umbrales invertidos
    with pytest.raises(ValueError):
        load_rules(bad)
    bad.write_text('[[rule]]\nlwo = 10\n')                      # errata en la clave
    with pytest.raises(ValueError):
        load_rules(bad)

def test_rules_are_isolated_by_device(cfg):
    now = datetime(2026, 11, 3, 23, 0)
    default = default_rule(cfg)

    dr = Rule("noche-dr", device="dr_charger")
    nico = Rule("noche-nico", device="nico_charger")
    laptop = Rule("dia-laptop", device="laptop")

    rules = [dr, nico, laptop]

    assert active_rule(rules, now, default, "dr_charger").name == "noche-dr"
    assert active_rule(rules, now, default, "nico_charger").name == "noche-nico"
    assert active_rule(rules, now, default, "laptop").name == "dia-laptop"
    assert active_rule(rules, now, default, "otro").name == "por-defecto"


def test_unassigned_rules_are_not_inherited_in_multi_device_mode(cfg):
    now = datetime(2026, 11, 3, 23, 0)
    default = default_rule(cfg)

    global_rule = Rule("global")
    dr_rule = Rule("noche-dr", device="dr_charger")

    rules = [global_rule, dr_rule]

    assert active_rule(rules, now, default, "dr_charger").name == "noche-dr"
    assert active_rule(rules, now, default, "nico_charger").name == "por-defecto"
    assert active_rule(rules, now, default).name == "global"


def test_load_rule_with_device(tmp_path):
    path = tmp_path / "devices.toml"
    path.write_text(
        '[[rule]]\nname = "noche-dr"\ndevice = "DR_CHARGER"\n'
        'mode = "ready_by"\nready_by = "06:00"\n'
        'hold_low = 90\nhold_high = 95\ntarget = 100\n',
        encoding="utf-8",
    )

    rules = load_rules(path)

    assert len(rules) == 1
    assert rules[0].device == "dr_charger"
    assert rules[0].ready_by == parse_time("06:00")

def test_device_identifier_is_normalized():
    rule = Rule("noche", device="  DR_CHARGER  ")
    assert rule.device.strip().lower() == "dr_charger"


def test_empty_device_identifier_is_rejected():
    with pytest.raises(ValueError, match="device"):
        Rule("invalida", device="   ").validate()
