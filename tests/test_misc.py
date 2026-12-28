import copy
from dataclasses import dataclass

from homeassistant.components.binary_sensor import BinarySensorDeviceClass

from custom_components.xiaomi_gateway3.core.converters.base import BaseConv
from custom_components.xiaomi_gateway3.core.devices import DEVICES


def test_dataclass():
    @dataclass
    class Base:
        attr: str
        domain: str = None

    @dataclass
    class First(Base):
        domain: str = "switch"

    item = First("plug")
    assert item.attr == "plug"
    assert item.domain == "switch"

    item = First("plug", "test")
    assert item.attr == "plug"
    assert item.domain == "test"


def test_enum():
    assert "battery" in iter(BinarySensorDeviceClass)
    assert "battery2" not in iter(BinarySensorDeviceClass)


def test_copy():
    conv1 = BaseConv("plug", "sensor")
    conv2 = copy.copy(conv1)
    conv2.domain = "light"
    assert conv1.domain != conv2.domain


def test_unique_models():
    models = set()
    for device in DEVICES:
        for model in device.keys():
            if model in ("default", "spec", "support", "ttl"):
                continue
            assert model not in models, model
            models.add(model)
