from types import SimpleNamespace

from homeassistant.const import REQUIRED_PYTHON_VER
from homeassistant.helpers.entity import DeviceInfo

from custom_components.xiaomi_gateway3 import *
from custom_components.xiaomi_gateway3.alarm_control_panel import *
from custom_components.xiaomi_gateway3.binary_sensor import *
from custom_components.xiaomi_gateway3.climate import *
from custom_components.xiaomi_gateway3.config_flow import *
from custom_components.xiaomi_gateway3.core.device import XDevice
from custom_components.xiaomi_gateway3.cover import *
from custom_components.xiaomi_gateway3.device_trigger import *
from custom_components.xiaomi_gateway3.diagnostics import *
from custom_components.xiaomi_gateway3.light import *
from custom_components.xiaomi_gateway3.number import *
from custom_components.xiaomi_gateway3.select import *
from custom_components.xiaomi_gateway3.sensor import *
from custom_components.xiaomi_gateway3.switch import *
from custom_components.xiaomi_gateway3.text import *


def test_backward():
    # https://github.com/home-assistant/core/blob/2023.2.0/homeassistant/const.py
    assert REQUIRED_PYTHON_VER >= (3, 10, 0)

    assert async_setup_entry, async_unload_entry
    assert XAlarmControlPanel
    assert XBinarySensor
    assert XAqaraS2
    assert FlowHandler
    assert XCover
    assert async_get_triggers
    assert async_get_config_entry_diagnostics
    assert XLight
    assert XNumber
    assert XSelect
    assert XSensor
    assert XSwitch
    assert XText


def test_via_device(monkeypatch):
    gateway = XDevice(
        "lumi.gateway.mgl03", type=GATEWAY, mac="00:11:22:33:44:55"
    )
    device = XDevice(
        "lumi.sensor_ht", type=ZIGBEE, ieee="00:11:22:33:44:55:66:77"
    )
    device.gateways.append(SimpleNamespace(device=gateway))
    conv = BaseConv("temperature", "sensor")
    monkeypatch.setattr(XEntity, "VIA", {})
    annotations = DeviceInfo.__annotations__

    # Old HA
    monkeypatch.setitem(annotations, "via_device", tuple)
    monkeypatch.delitem(annotations, "via_device_id", raising=False)
    info = XEntity(device, conv).device_info
    assert info["via_device"] == (DOMAIN, gateway.uid)
    assert "via_device_id" not in info

    XEntity.VIA[gateway.uid] = "gateway_id"
    info = XEntity(device, conv).device_info
    assert info["via_device"] == (DOMAIN, gateway.uid)
    assert "via_device_id" not in info

    # HA with both fields
    monkeypatch.setitem(annotations, "via_device", tuple)
    monkeypatch.setitem(annotations, "via_device_id", str)
    info = XEntity(device, conv).device_info
    assert info["via_device_id"] == "gateway_id"
    assert "via_device" not in info

    XEntity.VIA.clear()
    info = XEntity(device, conv).device_info
    assert info["via_device"] == (DOMAIN, gateway.uid)
    assert "via_device_id" not in info

    # New HA
    monkeypatch.delitem(annotations, "via_device", raising=False)
    monkeypatch.setitem(annotations, "via_device_id", str)
    info = XEntity(device, conv).device_info
    assert "via_device" not in info
    assert "via_device_id" not in info

    XEntity.VIA[gateway.uid] = "gateway_id"
    info = XEntity(device, conv).device_info
    assert info["via_device_id"] == "gateway_id"
    assert "via_device" not in info
