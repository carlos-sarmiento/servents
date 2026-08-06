"""Regression test for Home Assistant 2026.8 dropping `hass` from
`ThresholdSensor.__init__`.

home-assistant/core#177596 (merged 2026-07-30, shipped in HA 2026.8.0)
removed the `hass` parameter from `ThresholdSensor.__init__` entirely and
made every remaining parameter keyword-only. That change is *not* listed in
HA's official breaking-changes documentation (the core team treats this
constructor as internal API), so it only surfaces as a `TypeError` at entity
creation once a user upgrades.

`ServEntThresholdBinarySensor.__init__` (`custom_components/servents/binary_sensor.py`)
passed `hass=hass` to `ThresholdSensor.__init__` unconditionally, which
raises `TypeError: ThresholdSensor.__init__() got an unexpected keyword
argument 'hass'` on HA 2026.8+.

## Why this file exists separately from `TestServEntThresholdBinarySensor`
in `tests/test_platform_entities.py`

That existing class already builds the real, unpatched
`ServEntThresholdBinarySensor` and therefore already exercises the real
`ThresholdSensor.__init__` -- against whatever `homeassistant` is actually
locked (`uv.lock` currently pins `homeassistant==2025.11.2`, which still
accepts `hass`, so those tests pass today regardless of this bug/fix).

This file adds `TestSimulatedHa2026_8Signature` below, which patches only
the *parent* `ThresholdSensor.__init__` with a stand-in that mirrors the
real, already-released 2026.8.0 signature byte-for-byte (verified by
`pip install homeassistant==2026.8.0` and `inspect.signature(...)` -- see PR
description for the exact commands/output). The real,
unmodified `ServEntThresholdBinarySensor.__init__` (including this fix's
`inspect.signature` guard) is exercised unpatched, so the test is
deterministic regardless of which `homeassistant` version happens to be
locked at test time, while still proving the actual guard logic -- not a
reimplementation of it -- makes the right call in both directions.

I deliberately did not bump the `homeassistant` lock in this PR to prove
this against a live 2026.8.0 install inside the repo's own test run --
that's outside the minimal-diff scope of this fix. I did, separately,
install real `homeassistant==2026.8.0` in a throwaway venv and construct the
real `ServEntThresholdBinarySensor` end-to-end against the real
`ThresholdSensor` from that install; see the PR description for that
transcript.
"""

from __future__ import annotations

import inspect

from custom_components.servents.binary_sensor import (
    ServEntThresholdBinarySensor,
    ThresholdSensor,
)
from tests.conftest import make_definition


def _make_config(**extra):
    defaults = {"entity_id": "sensor.source", "lower": 1.0, "upper": 10.0, "hysteresis": 0.5}
    return make_definition("threshold", "th1", **(defaults | extra))


class _Real2026_8ThresholdSensorInit:
    """Stand-in whose call signature is the real, released
    `ThresholdSensor.__init__` on HA 2026.8.0 -- keyword-only, no `hass`,
    `device` added -- verified via:

        pip install homeassistant==2026.8.0
        python -c "import inspect; from homeassistant.components.threshold.binary_sensor \\
            import ThresholdSensor; print(inspect.signature(ThresholdSensor.__init__))"
        # (self, *, entity_id, name, lower, upper, hysteresis, device_class,
        #  unique_id, device=None) -> None
    """

    def __call__(
        self,
        self_,
        *,
        entity_id,
        name,
        lower,
        upper,
        hysteresis,
        device_class,
        unique_id,
        device=None,
    ):
        # Record every argument the real 2026.8.0 signature accepts, so this
        # stand-in genuinely exercises the full call, not just `entity_id`
        # and `unique_id`.
        self_.entity_id_seen = entity_id
        self_.unique_id_seen = unique_id
        self_.name_seen = name
        self_.lower_seen = lower
        self_.upper_seen = upper
        self_.hysteresis_seen = hysteresis
        self_.device_class_seen = device_class
        self_.device_seen = device
        self_.hass_was_passed = False


class _Pre2026_8ThresholdSensorInit:
    """Stand-in mirroring the real pre-2026.8 signature (`hass` required,
    e.g. HA 2026.7.4 / 2025.11.2), for the backward-compatibility check.
    """

    def __call__(
        self,
        self_,
        hass,
        *,
        entity_id,
        name,
        lower,
        upper,
        hysteresis,
        device_class,
        unique_id,
    ):
        self_.entity_id_seen = entity_id
        self_.unique_id_seen = unique_id
        self_.name_seen = name
        self_.lower_seen = lower
        self_.upper_seen = upper
        self_.hysteresis_seen = hysteresis
        self_.device_class_seen = device_class
        self_.hass_was_passed = True
        self_.hass_seen = hass


class TestSimulatedHa2026_8Signature:
    def test_construction_succeeds_against_real_2026_8_signature(self, monkeypatch):
        """Without the fix, this raises the exact production TypeError:
        `ThresholdSensor.__init__() got an unexpected keyword argument 'hass'`.
        """
        monkeypatch.setattr(ThresholdSensor, "__init__", _Real2026_8ThresholdSensorInit())

        ent = ServEntThresholdBinarySensor(object(), _make_config())

        assert ent.entity_id_seen == "sensor.source"
        assert ent.hass_was_passed is False

    def test_hass_still_forwarded_against_pre_2026_8_signature(self, monkeypatch):
        """Backward compatibility: on a signature that still requires `hass`
        (any HA before 2026.8), it must still be forwarded.
        """
        monkeypatch.setattr(ThresholdSensor, "__init__", _Pre2026_8ThresholdSensorInit())

        hass_marker = object()
        ent = ServEntThresholdBinarySensor(hass_marker, _make_config())

        assert ent.hass_was_passed is True
        assert ent.hass_seen is hass_marker


def test_current_locked_ha_marks_which_side_of_the_break_is_active():
    """Sanity-check / documentation: which side of the 2026.8 break the
    currently locked `homeassistant` (see uv.lock) is on. This does not
    itself validate the fix against 2026.8+ (see class docstring above for
    why, and the PR description for the separate real-venv validation).
    """
    accepts_hass = "hass" in inspect.signature(ThresholdSensor.__init__).parameters
    # As of this PR, uv.lock pins homeassistant==2025.11.2, which predates
    # the break and still accepts hass. If this assertion ever flips, the
    # TestSimulatedHa2026_8Signature tests above become directly redundant
    # with TestServEntThresholdBinarySensor in test_platform_entities.py
    # (both would then exercise the real 2026.8+ signature for real).
    assert accepts_hass is True
