from custom_components.xiaomi_gateway3 import XDevice


def test_es1():
    device = XDevice(10441)

    # p = device.decode({"siid": 3, "eiid": 1, "arguments": [{"piid": 1, "value": 1}]})
    # assert p == {"approach_away": True, "action": "approach"}

    p = device.decode({"siid": 3, "piid": 2, "value": 5})
    assert p == {"induction_range": "0+0.8_1.5+2.3_3.0_3.8_4.5_5.3_6"}

    p = device.encode({"induction_range": "0+0.8+1.5+2.3+3.0_3.8_4.5_5.3_6"})
    assert p["params"] == [{"did": None, "piid": 2, "siid": 3, "value": 15}]


def test_11724():
    device = XDevice(11724)

    p = device.decode({"did": "123", "siid": 3, "piid": 16, "value": 23591044})
    assert p == {"night_light_time": "23:59-10:44"}

    p = device.encode({"night_light_time": "23:59-10:44"})
    assert p["params"] == [{"did": None, "siid": 3, "piid": 16, "value": 23591044}]


def test_25417_gradient_times():
    device = XDevice(25417, did="123")
    assert device.decode([
        {"siid": 2, "piid": 10, "value": 0.0},
        {"siid": 2, "piid": 11, "value": 10.0},
    ]) == {"light_on_gradient_time": 0, "light_off_gradient_time": 10}
    assert device.decode({"siid": 2, "piid": 10, "value": 11}) == {}
    assert device.decode({"siid": 2, "piid": 11, "code": -4004}) == {}
    for attr, piid in (("light_on_gradient_time", 10), ("light_off_gradient_time", 11)):
        assert device.encode({attr: 3.0}) == {
            "method": "set_properties",
            "params": [{"did": "123", "siid": 2, "piid": piid, "value": 3.0}],
        }


def test_25417_night_color_temp():
    device = XDevice(25417, did="123")
    for kelvin in (2700, 6500):
        assert device.decode({"siid": 3, "piid": 11, "value": kelvin}) == {
            "night_mode_color_temp": kelvin
        }
    assert device.decode({"siid": 3, "piid": 11, "value": 2699}) == {}
    assert device.decode({"siid": 3, "piid": 11, "value": 6501}) == {}
    assert device.encode({"night_mode_color_temp": 2800}) == {
        "method": "set_properties",
        "params": [{"did": "123", "siid": 3, "piid": 11, "value": 2800}],
    }


def test_17573():
    device = XDevice(17573)

    p = device.decode({"did": "123", "siid": 2, "piid": 1, "value": True})
    assert p == {"light": True}

    p = device.decode({"did": "123", "siid": 2, "piid": 4, "value": 16711680})
    assert p == {"rgb_color": (255, 0, 0)}

    p = device.decode({"did": "123", "siid": 2, "piid": 4, "value": 65280})
    assert p == {"rgb_color": (0, 255, 0)}

    p = device.decode({"did": "123", "siid": 2, "piid": 4, "value": 255})
    assert p == {"rgb_color": (0, 0, 255)}

    p = device.encode({"rgb_color": (255, 255, 0)})
    assert p["params"] == [{"did": None, "piid": 4, "siid": 2, "value": 16776960}]


def test_3129():
    device = XDevice(3129, did=123)

    p = device.encode({"identify": True})
    assert p == {
        "method": "action",
        "params": {"aiid": 1, "did": 123, "in": [], "siid": 4},
    }
