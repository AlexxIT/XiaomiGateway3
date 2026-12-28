from homeassistant.components.climate import HVACMode
from homeassistant.const import MAJOR_VERSION, MINOR_VERSION, UnitOfTemperature

from custom_components.xiaomi_gateway3.climate import XAqaraE1, XAqaraS2, XScdvbHAVC


def test_climate_temperature():
    prefix = "_attr_native_" if (MAJOR_VERSION, MINOR_VERSION) >= (2026, 11) else "_attr_"
    current = prefix + "current_temperature"
    target = prefix + "target_temperature"
    unit = prefix + "temperature_unit"

    for cls in (XAqaraS2, XAqaraE1, XScdvbHAVC):
        entity = cls.__new__(cls)
        assert getattr(entity, unit) == UnitOfTemperature.CELSIUS

        entity.set_state({"current_temp": 21.5, "target_temp": 23})
        assert getattr(entity, current) == 21.5
        assert getattr(entity, target) == 23

        entity.set_state({"current_temp": 22})
        assert getattr(entity, current) == 22
        assert getattr(entity, target) == 23

        entity.set_state({"target_temp": 24.5})
        assert getattr(entity, current) == 22
        assert getattr(entity, target) == 24.5

        other = "_attr_" if prefix == "_attr_native_" else "_attr_native_"
        assert other + "current_temperature" not in vars(entity)
        assert other + "target_temperature" not in vars(entity)


def test_climate_temperature_off():
    prefix = "_attr_native_" if (MAJOR_VERSION, MINOR_VERSION) >= (2026, 11) else "_attr_"
    target = prefix + "target_temperature"

    entity = XAqaraS2.__new__(XAqaraS2)
    assert getattr(entity, target) == 0
    entity.set_state({"power": False, "hvac_mode": HVACMode.HEAT, "target_temp": 0})
    assert entity.hvac_mode == HVACMode.OFF
    assert getattr(entity, target) == 0
    entity.set_state({"target_temp": 23})
    assert entity.hvac_mode == HVACMode.OFF
    assert getattr(entity, target) == 23

    for cls, mode in ((XAqaraE1, "mode"), (XScdvbHAVC, "hvac_mode")):
        entity = cls.__new__(cls)
        entity.set_state({"climate": False, mode: HVACMode.HEAT, "target_temp": 23})
        assert entity.hvac_mode == HVACMode.OFF
        assert getattr(entity, target) == 23
        entity.set_state({"target_temp": 24})
        assert entity.hvac_mode == HVACMode.OFF
        assert getattr(entity, target) == 24
