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


def test_22819():
    device = XDevice(22819, did="123")
    assert device.decode([
        {"siid": 2, "piid": 1, "value": True},
        {"siid": 2, "piid": 2, "value": 100},
        {"siid": 2, "piid": 3, "value": 5000},
        {"siid": 2, "piid": 7, "value": 0},
        {"siid": 2, "piid": 9, "value": 1},
        {"siid": 2, "piid": 12, "value": False},
        {"siid": 2, "piid": 13, "value": False},
    ]) == {
        "light": True, "brightness": 255, "color_temp": 200, "effect": "None",
        "power_on_state": "On", "flex_switch": False, "night_light_switch": False,
    }
    assert device.decode({"siid": 2, "piid": 7, "value": 6}) == {}
    for code, effect in ((4, "Day"), (7, "Warmth"), (23, "Rhythm")):
        assert device.decode({"siid": 2, "piid": 7, "value": code}) == {"effect": effect}
        assert device.encode({"effect": effect}) == {
            "method": "set_properties",
            "params": [{"did": "123", "siid": 2, "piid": 7, "value": code}],
        }
    assert device.encode({"brightness": 128, "color_temp": 250})["params"] == [
        {"did": "123", "siid": 2, "piid": 2, "value": 50},
        {"did": "123", "siid": 2, "piid": 3, "value": 4000},
    ]


def test_22819_settings():
    device = XDevice(22819, did="123")
    assert device.decode([
        {"siid": 5, "piid": 21, "value": 100},
        {"siid": 6, "piid": 7, "value": False},
    ]) == {"very_dark_brightness": 100, "remote_control": False}
    assert device.decode({"siid": 5, "piid": 21, "value": 0}) == {}
    assert device.decode({"siid": 5, "piid": 21, "value": 101}) == {}
    # Remote pairing is a separate property.
    assert device.decode({"siid": 6, "piid": 1, "value": True}) == {}
    assert device.encode({"very_dark_brightness": 1, "remote_control": True}) == {
        "method": "set_properties",
        "params": [
            {"did": "123", "siid": 5, "piid": 21, "value": 1},
            {"did": "123", "siid": 6, "piid": 7, "value": True},
        ],
    }


def test_3129():
    device = XDevice(3129, did=123)

    p = device.encode({"identify": True})
    assert p == {
        "method": "action",
        "params": {"aiid": 1, "did": 123, "in": [], "siid": 4},
    }
