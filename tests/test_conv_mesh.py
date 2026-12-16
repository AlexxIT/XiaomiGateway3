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
