from custom_components.xiaomi_gateway3 import XDevice


def test_outlet_working_time():
    for model, piid, limit in ((3083, 2, 30), (4896, 4, 1440)):
        device = XDevice(model, did="123")
        assert device.encode_read({"working_time"}) == {
            "method": "get_properties",
            "params": [{"did": "123", "siid": 2, "piid": piid}],
        }
        for minutes in (0, 10, limit):
            assert device.decode({"siid": 2, "piid": piid, "value": minutes}) == {
                "working_time": minutes
            }
        for minutes in (-1, limit + 1):
            assert device.decode({"siid": 2, "piid": piid, "value": minutes}) == {}
        assert device.decode({"siid": 2, "piid": piid, "code": -4004}) == {}

    assert XDevice(4896).decode({"siid": 2, "piid": 2, "value": 1}) == {"mode": 1}


def test_3083_full_power_off():
    device = XDevice(3083, did="123")
    assert device.decode({"siid": 8, "piid": 1, "value": False}) == {
        "full_power_off": False
    }
    assert device.encode({"full_power_off": True}) == {
        "method": "set_properties",
        "params": [{"did": "123", "siid": 8, "piid": 1, "value": True}],
    }


def test_4896_settings():
    device = XDevice(4896, did="123")
    assert device.decode([
        {"siid": 4, "piid": 1, "value": 300},
        {"siid": 4, "piid": 2, "value": 0},
        {"siid": 4, "piid": 3, "value": False},
        {"siid": 6, "piid": 1, "value": True},
        {"siid": 6, "piid": 2, "value": True},
    ]) == {
        "countdown_time": 300, "countdown_remaining": 0,
        "countdown_enabled": False, "led": True, "buzzer": True,
    }
    assert device.decode({"siid": 4, "piid": 1, "value": 0}) == {}
    assert device.decode({"siid": 4, "piid": 2, "value": 86401}) == {}
    assert device.encode_read({"countdown_remaining"}) == {
        "method": "get_properties",
        "params": [{"did": "123", "siid": 4, "piid": 2}],
    }
    for attr, siid, piid, value in (
        ("countdown_time", 4, 1, 86400),
        ("countdown_enabled", 4, 3, True),
        ("led", 6, 1, False),
        ("buzzer", 6, 2, False),
    ):
        assert device.encode({attr: value}) == {
            "method": "set_properties",
            "params": [{"did": "123", "siid": siid, "piid": piid, "value": value}],
        }


def test_es1():
    device = XDevice(10441)

    assert device.decode({"siid": 3, "piid": 5, "value": 0}) == {"occupancy_delay": 0}
    assert device.decode({"siid": 3, "piid": 5, "value": 60001}) == {}
    assert device.decode({"siid": 3, "piid": 8, "value": 4}) == {}
    assert device.decode({"siid": 3, "piid": 32, "value": 2}) == {}
    other = XDevice(17160)
    for attr, piid, raw, value in (
        ("occupancy_delay", 5, 60000, 60000),
        ("sensitivity", 8, 0, "Low"),
        ("sensitivity", 8, 1, "Middle"),
        ("sensitivity", 8, 2, "High"),
        ("sensitivity", 8, 3, "User-defined"),
        ("approach_event", 32, 0, True),
        ("approach_event", 32, 1, False),
    ):
        prop = {"siid": 3, "piid": piid, "value": raw}
        assert device.decode(prop) == {attr: value}
        assert device.encode({attr: value}) == {
            "method": "set_properties",
            "params": [{"did": None, **prop}],
        }
        assert other.decode(prop) == {}
        assert other.encode({attr: value}) == {}

    assert other.decode({"siid": 2, "piid": 1, "value": 1}) == {"occupancy": True}


def test_es1_induction_range():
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


def test_3129():
    device = XDevice(3129, did=123)

    p = device.encode({"identify": True})
    assert p == {
        "method": "action",
        "params": {"aiid": 1, "did": 123, "in": [], "siid": 4},
    }
