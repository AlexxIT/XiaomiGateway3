from types import SimpleNamespace

from custom_components.xiaomi_gateway3.core.device import XDevice
from custom_components.xiaomi_gateway3.core.gate.base import XGateway
from custom_components.xiaomi_gateway3.hass import hass_utils


def test_remove_device_from_multiple_gateways(monkeypatch):
    registry = SimpleNamespace(async_get_device=lambda identifiers: None)
    monkeypatch.setattr(hass_utils.device_registry, "async_get", lambda hass: registry)

    device = XDevice("lumi.sensor_ht", type="zigbee", ieee="00:11:22:33:44:55:66:77")
    device.gateways.extend(XGateway(host) for host in ("192.0.2.1", "192.0.2.2"))

    hass_utils.remove_device(None, device)
    assert not device.gateways
