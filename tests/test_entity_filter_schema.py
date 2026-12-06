"""YAML entity filter validation, including backwards compatibility."""
from __future__ import annotations

import pytest
import voluptuous as vol
from homeassistant.helpers import config_validation as cv

from custom_components.remote_homeassistant import INSTANCES_SCHEMA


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
