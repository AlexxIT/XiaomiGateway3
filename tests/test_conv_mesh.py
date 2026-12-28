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


def test_21607():
    device = XDevice(21607, did="123")
    assert device.decode([
        {"siid": 2, "piid": 3, "value": 0},
        {"siid": 2, "piid": 4, "value": False},
        {"siid": 2, "piid": 6, "value": 0},
        {"siid": 2, "piid": 7, "value": 16},
    ]) == {
        "fault": "No Faults", "anti_flicker": False,
        "wiring_method": "No Neutral", "chip_temperature": 16,
    }
    assert device.decode({"siid": 2, "piid": 6, "value": 1}) == {
        "wiring_method": "Neutral Wire"
    }
    assert device.decode({"siid": 2, "piid": 3, "value": 2}) == {"fault": "Overload"}
    assert device.decode({"siid": 2, "piid": 3, "value": 4}) == {}
    assert device.decode({"siid": 2, "piid": 7, "value": 101}) == {}
    assert device.encode({"anti_flicker": True}) == {
        "method": "set_properties",
        "params": [{"did": "123", "siid": 2, "piid": 4, "value": True}],
    }


def test_11724():
    device = XDevice(11724)

    for value, time in (
        (23591044, "23:59-10:44"),
        (8302200, "08:30-22:00"),
        (600, "00:00-06:00"),
        (0, "00:00-00:00"),
    ):
        p = device.decode(
            {"did": "123", "siid": 3, "piid": 16, "value": value}
        )
        assert p == {"night_light_time": time}

        p = device.encode({"night_light_time": time})
        assert p["params"] == [
            {"did": None, "siid": 3, "piid": 16, "value": value}
        ]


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
        "power_on_state": "On", "flex_switch": False, "night_light": False,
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


def test_30198():
    device = XDevice(30198)

    # Roller shade, not a pair of curtains.
    curtain = next(conv for conv in device.converters if conv.attr == "curtain")
    assert curtain.domain == "cover"
    assert curtain.entity == {"class": "shade"}

    # 2.p.1 motor-control: 1 Open, 2 Close, 3 Pause
    for action, value in (("open", 1), ("close", 2), ("stop", 3)):
        p = device.encode({"curtain": action})
        assert p["method"] == "set_properties"
        assert p["params"] == [{"did": None, "siid": 2, "piid": 1, "value": value}]

    # 2.p.2 status: 1 Opening, 2 Closing, 3 Stop
    assert device.decode({"siid": 2, "piid": 2, "value": 1}) == {"run_state": "opening"}
    assert device.decode({"siid": 2, "piid": 2, "value": 2}) == {"run_state": "closing"}
    assert device.decode({"siid": 2, "piid": 2, "value": 3}) == {"run_state": "stop"}
    assert device.decode({"siid": 2, "piid": 2, "value": 0}) == {}
    assert device.decode({"siid": 2, "piid": 2, "value": 4}) == {}

    # 2.p.3 target-position, 2.p.4 current-position (note: reversed vs DT98)
    for pos in (0, 1, 2, 3, 50, 99, 100):
        assert device.decode({"siid": 2, "piid": 4, "value": pos}) == {"position": pos}
    assert device.decode({"siid": 2, "piid": 3, "value": 60}) == {"target_position": 60}
    for pos in (0, 1, 50, 99, 100):
        p = device.encode({"position": pos})
        assert p["params"] == [{"did": None, "siid": 2, "piid": 3, "value": pos}]

    # 2.p.5 motor-reverse: 1 Forward, 2 Reverse
    assert device.decode({"siid": 2, "piid": 5, "value": 1}) == {"motor_reverse": False}
    assert device.decode({"siid": 2, "piid": 5, "value": 2}) == {"motor_reverse": True}
    assert device.decode({"siid": 2, "piid": 5, "value": 0}) == {}
    assert device.decode({"siid": 2, "piid": 5, "value": 3}) == {}
    assert device.encode({"motor_reverse": False})["params"] == [
        {"did": None, "siid": 2, "piid": 5, "value": 1}
    ]
    assert device.encode({"motor_reverse": True})["params"] == [
        {"did": None, "siid": 2, "piid": 5, "value": 2}
    ]

    # XCover listens for position and run_state
    assert device.encode_read({"position", "run_state"}) == {
        "method": "get_properties",
        "params": [
            {"did": None, "siid": 2, "piid": 2},
            {"did": None, "siid": 2, "piid": 4},
        ],
    }


def test_22777():
    device = XDevice(22777, did="123")
    for code, fault in enumerate(
        ("No Faults", "Over Temperature", "Overload", "Overload And Overheat")
    ):
        assert device.decode({"siid": 2, "piid": 3, "value": code}) == {"fault": fault}
    assert device.decode({"siid": 2, "piid": 3, "value": 4}) == {}
    assert device.decode({"siid": 5, "piid": 1, "code": -4004}) == {}

    for locked in (True, False):
        assert device.decode({"siid": 5, "piid": 1, "value": locked}) == {
            "child_lock": locked
        }
        assert device.encode({"child_lock": locked}) == {
            "method": "set_properties",
            "params": [{"did": "123", "siid": 5, "piid": 1, "value": locked}],
        }