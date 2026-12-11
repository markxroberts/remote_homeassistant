"""YAML entity filter validation, including backwards compatibility."""
from __future__ import annotations

import pytest
import voluptuous as vol
from homeassistant.helpers import config_validation as cv

from custom_components.remote_homeassistant import INSTANCES_SCHEMA, _compile_entity_filter


def _validate(key, value):
    config = INSTANCES_SCHEMA({
        "host": "remote.example",
        "access_token": "test-token",
        key: {"entities": value},
    })
    return config[key]["entities"]


@pytest.mark.parametrize("key", ["include", "exclude"])
@pytest.mark.parametrize("value", [[], "sensor.TEMP", "sensor.TEMP, switch.PUMP", ["sensor.TEMP", "switch.PUMP"]])
def test_plain_entity_ids_keep_ha_validation(key, value):
    assert _validate(key, value) == cv.entity_ids(value)


@pytest.mark.parametrize("key", ["include", "exclude"])
@pytest.mark.parametrize("value", [None, "not_an_entity", ["sensor.invalid id"], "sensor.temp,invalid"])
def test_invalid_plain_entity_ids(key, value):
    with pytest.raises(vol.Invalid):
        _validate(key, value)


@pytest.mark.parametrize("key", ["include", "exclude"])
@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("sensor.*_BATTERY_PLUS", ["sensor.*_battery_plus"]),
        ("sensor.TEMP, sensor.*_BATTERY_PLUS", ["sensor.temp", "sensor.*_battery_plus"]),
        (["sensor.TEMP", "sensor.[AB]*", "switch.pum?", "*.*"], ["sensor.temp", "sensor.[ab]*", "switch.pum?", "*.*"]),
    ],
)
def test_entity_patterns(key, value, expected):
    assert _validate(key, value) == expected

def test_exact_ids_do_not_compile_a_pattern():
    exact, pattern = _compile_entity_filter(["sensor.temp", "switch.pump"])
    assert exact == {"sensor.temp", "switch.pump"}
    assert pattern is None


def test_globs_share_one_compiled_pattern():
    exact, pattern = _compile_entity_filter(["sensor.temp", "sensor.*_BATTERY_PLUS", "switch.pum?", "light.[ab]"])
    assert exact == {"sensor.temp"}
    assert pattern is not None
    for entity_id in ("sensor.desk_battery_plus", "switch.pump", "light.a", "light.b"):
        assert pattern.fullmatch(entity_id)
    for entity_id in ("sensor.temp", "sensor.desk_battery_plus_extra", "switch.pump_extra", "light.c"):
        assert not pattern.fullmatch(entity_id)
