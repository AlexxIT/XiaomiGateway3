import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from homeassistant.components.light import LightEntityFeature
from homeassistant.exceptions import HomeAssistantError

from custom_components.xiaomi_gateway3 import XDevice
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
