import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from homeassistant.components.light import LightEntityFeature
from homeassistant.exceptions import HomeAssistantError

from custom_components.xiaomi_gateway3 import XDevice
from custom_components.xiaomi_gateway3.core.gate.base import XGateway
from custom_components.xiaomi_gateway3.light import XLight, XLightGroup


def make_light(model, group=False):
    if group:
        device = XDevice(model, type="group", did="group.1234567890123456789")
    else:
        device = XDevice(model, type="mesh", did="123", mac="00:00:00:00:00:01")
    device.gateways.append(SimpleNamespace(device=SimpleNamespace(uid="gateway")))
    conv = next(c for c in device.converters if c.domain == "light")
    return (XLightGroup if group else XLight)(device, conv)


def test_25417_effects():
    light = make_light(25417)
    device = light.device
    assert light.supported_features & LightEntityFeature.EFFECT
    assert light.effect_list == [
        "None", "TV", "Reading", "Computer", "Hospitality",
        "Entertainment", "Lighting", "Night light", "Warmth",
    ]
    report = device.decode({"siid": 2, "piid": 7, "value": 4})
    assert report["mode"] == "Hospitality"  # keep the existing select
    light.on_device_update(dict(report, light=True))
    assert light.effect == "Hospitality"
    device.write = Mock()
    asyncio.run(light.async_turn_on(effect="TV"))
    assert device.encode(device.write.call_args.args[0])["params"] == [
        {"did": device.did, "siid": 2, "piid": 7, "value": 1}
    ]
    params = device.encode_read({c.attr for c in device.converters})["params"]
    assert sum(p["piid"] == 7 for p in params) == 1


def test_68286_effects():
    light = make_light(68286, group=True)
    device = light.device
    assert not light.effect_list
    light.forward_child_update({"mode": "Reading", "light": True})
    assert not light.effect_list
    light.wait_update = True
    light.on_device_update(device.decode({"siid": 2, "piid": 6, "value": 3}))
    assert not light.wait_update
    assert light.supported_features & LightEntityFeature.EFFECT
    assert light.effect_list == ["TV", "Hospitality", "Night", "Computer"]
    assert light.effect == "TV"
    device.write = Mock()
    light.wait_update_with_timeout = AsyncMock()
    with pytest.raises(HomeAssistantError):
        asyncio.run(light.async_turn_on(effect="Reading"))
    device.write.assert_not_called()
    asyncio.run(light.async_turn_on(effect="Computer"))
    assert device.encode(device.write.call_args.args[0])["params"] == [
        {"did": device.did, "siid": 2, "piid": 6, "value": 6}
    ]


def test_group_spec_versions(monkeypatch):
    did = "group.1234567890123456789"
    for version in (1, 2, 3):
        spec = f"urn:miot-spec-v2:device:light:0000A001:mijia-group3:{version}:0000C802"
        monkeypatch.setitem(XDevice.restore, did, {"spec_type": spec})
        light = make_light(68286, group=True)
        light.async_get_last_extra_data = AsyncMock(return_value=None)
        asyncio.run(light.async_added_to_hass())
        assert bool(light.effect_list) == (version == 3)

    for model in (1047, 1054):
        light = make_light(model, group=True)
        assert not light.effect_list
        assert light.device.decode({"siid": 2, "piid": 6, "value": 3}) == {}


def test_group_late_spec():
    light = make_light(68286, group=True)
    assert not light.effect_list
    spec = "urn:miot-spec-v2:device:light:0000A001:mijia-group3:3:0000C802"
    light.on_device_update({"spec_type": spec})
    assert light.effect_list == ["TV", "Hospitality", "Night", "Computer"]
    assert light.effect is None


def make_group(monkeypatch, models=(25417, 25417)):
    group = make_light(68286, group=True)
    lamps = [
        XDevice(model, type="mesh", did=str(i), mac=f"00:00:00:00:00:0{i}")
        for i, model in enumerate(models, 1)
    ]
    gw = SimpleNamespace(available=True, send=AsyncMock(), debug=Mock())
    for lamp in lamps:
        lamp.gateways.append(gw)
        lamp.available = True
        monkeypatch.setitem(XGateway.devices, lamp.did, lamp)
    group.device.extra["childs"] = [lamp.did for lamp in lamps]
    group.device.write = Mock()
    group.async_get_last_extra_data = AsyncMock(return_value=None)
    asyncio.run(group.async_added_to_hass())
    spec = "urn:miot-spec-v2:device:light:0000A001:mijia-group3:3:0000C802"
    group.on_device_update({"spec_type": spec})
    monkeypatch.setattr(asyncio, "sleep", AsyncMock())
    return group, lamps, gw


@pytest.mark.parametrize(
    "effect, code", [("Night", 7), ("TV", 1), ("Hospitality", 4), ("Computer", 3)]
)
def test_group_member_scenes(monkeypatch, effect, code):
    group, lamps, gw = make_group(monkeypatch)

    async def send(lamp, command):
        assert command["method"] == "set_properties"
        assert command["params"] == [
            {"did": lamp.did, "siid": 2, "piid": 1, "value": True},
            {"did": lamp.did, "siid": 2, "piid": 7, "value": code},
        ]
        for item in command["params"]:
            lamp.on_report(item, gw, 1)

    gw.send.side_effect = send
    asyncio.run(group.async_turn_on(effect=effect))
    assert [call.args[0] for call in gw.send.await_args_list] == lamps
    group.device.write.assert_not_called()
    assert group.is_on and group.effect == effect
    lamps[0].on_report({"siid": 2, "piid": 7, "value": 0}, gw, 2)
    assert group.effect is None
    asyncio.run(group.async_will_remove_from_hass())
    assert all(not lamp.listeners for lamp in lamps)


def test_group_needs_new_reports_from_all_lamps(monkeypatch):
    group, lamps, gw = make_group(monkeypatch)
    on = {"siid": 2, "piid": 1, "value": True}
    mode = {"siid": 2, "piid": 7, "value": 7}
    lamps[0].on_report([on, mode], gw, 1)  # stale mode from a previous command

    async def send(lamp, command):
        if command["method"] == "set_properties":
            lamp.on_report(on, gw, 2)
            if lamp is lamps[1]:
                lamp.on_report(mode, gw, 3)
        elif lamp is lamps[0]:
            lamp.on_report({"siid": 2, "piid": 2, "value": 1}, gw, 4)

    gw.send.side_effect = send
    with pytest.raises(HomeAssistantError, match="confirm"):
        asyncio.run(group.async_turn_on(effect="Night"))
    assert group.effect is None
    assert gw.send.await_count == 3
    group.device.write.assert_not_called()


def test_group_readback_and_power(monkeypatch):
    group, lamps, gw = make_group(monkeypatch)

    async def send(lamp, command):
        if command["method"] == "get_properties":
            assert {p["piid"] for p in command["params"]} == {1, 7}
            lamp.on_report(
                [{"siid": 2, "piid": 7, "value": 7}, {"siid": 2, "piid": 1, "value": True}],
                gw, 1,
            )

    gw.send.side_effect = send
    asyncio.run(group.async_turn_on(effect="Night"))
    assert gw.send.await_count == 4 and group.effect == "Night"
    lamps[1].on_report({"siid": 2, "piid": 1, "value": False}, gw, 2)
    assert group.effect is None
    group.wait_update_with_timeout = AsyncMock()
    asyncio.run(group.async_turn_on(brightness=128))
    assert group.device.write.call_args.args[0]["brightness"] == 128
    asyncio.run(group.async_turn_off())
    group.device.write.assert_called_with({"light": False})
    assert gw.send.await_count == 4


@pytest.mark.parametrize("failure", ["offline", "changed", "unsupported"])
def test_group_member_preflight(monkeypatch, failure):
    group, lamps, gw = make_group(monkeypatch)
    if failure == "offline":
        lamps[1].available = False
    elif failure == "changed":
        group.device.extra["childs"].append("999")
    else:
        group.on_device_update({"spec_type": "urn:miot-spec-v2:device:light:0000A001:mijia-group3:2:0000C802"})
    with pytest.raises(HomeAssistantError):
        asyncio.run(group.async_turn_on(effect="Night"))
    group.device.write.assert_not_called()
    gw.send.assert_not_called()


def test_mixed_group_uses_group_command(monkeypatch):
    group, _, gw = make_group(monkeypatch, (25417, 7082))
    group.wait_update_with_timeout = AsyncMock()
    asyncio.run(group.async_turn_on(effect="Night"))
    group.device.write.assert_called_once_with({"light": True, "group_effect": "Night"})
    gw.send.assert_not_called()
