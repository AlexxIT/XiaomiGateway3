from custom_components.xiaomi_gateway3.core.mini_mqtt import RawMessage


def test_mqtt_utf8_string():
    msg = RawMessage()
    msg.write_str("тест")

    assert msg.raw == b"\x00\x08" + "тест".encode()
    assert msg.read_str() == "тест"


def test_mqtt_remaining_length():
    for size, prefix in (
        (0, b"\x00"),
        (127, b"\x7f"),
        (128, b"\x80\x01"),
        (16383, b"\xff\x7f"),
        (16384, b"\x80\x80\x01"),
        (2097152, b"\x80\x80\x80\x01"),
    ):
        payload = bytes(size)
        msg = RawMessage(payload)
        msg.write_len()
        assert msg.raw == prefix + payload
