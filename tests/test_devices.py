import re
import warnings
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from itertools import combinations

from custom_components.xiaomi_gateway3.core.devices import DEVICES

ATTR_PATTERN = re.compile(r"[a-z][a-z0-9]*(?:_[a-z0-9]+)*")
CHANNEL_PATTERN = re.compile(r"(.+)_([0-9]+)")


# Only attributes with well-defined semantics.
DOMAINS = {
    "temperature": {"sensor"},
    "humidity": {"sensor"},
    "illuminance": {"sensor"},
    "battery": {"sensor"},
    "battery_voltage": {"sensor"},
    "voltage": {"sensor"},
    "current": {"sensor"},
    "energy": {"sensor"},
    "motion": {"binary_sensor"},
    "occupancy": {"binary_sensor"},
    "contact": {"binary_sensor"},
    "water_leak": {"binary_sensor"},
    "smoke": {"binary_sensor"},
    "led": {"switch", "select", "binary_sensor", "light"},
    "backlight": {"switch", "select"},
    "wireless": {"switch", "select"},
    "fan": {"fan", "switch"},
    "light": {"light", "binary_sensor"},
    "power": {"sensor", "binary_sensor"},
    "pressure": {"sensor", "binary_sensor"},
    "sensitivity": {"number", "select", "sensor"},
    "motor": {"cover"},
    "switch": {"switch", "light"},
}


# Attributes that support numbered channels.
CHANNEL_ATTRS = {
    "channel",
    "switch",
    "light",
    "led",
    "backlight",
    "wireless",
    "switch_mode",
    "power_on_state",
    "power",
    "energy",
    "voltage",
    "current",
    "temperature",
    "humidity",
    "occupancy",
    "motion",
    "contact",
}


def iter_entities():
    for device in DEVICES:
        models = [
            str(model)
            for model, info in device.items()
            if isinstance(info, list) and model != "spec"
        ]

        for conv in device.get("spec", []):
            if conv.domain:
                yield models, conv


def split_attr(attr):
    match = CHANNEL_PATTERN.fullmatch(attr)

    if match and match[1] in CHANNEL_ATTRS:
        return match[1], match[2]

    return attr, None


def validate_entity(conv):
    attr = conv.attr
    domain = conv.domain
    base, channel = split_attr(attr)

    if not ATTR_PATTERN.fullmatch(attr):
        yield "Expected lowercase snake_case"
        return

    if channel is not None:
        if channel.startswith("0"):
            yield "Channel numbering must start at 1"

    if base in DOMAINS and domain not in DOMAINS[base]:
        expected = ", ".join(sorted(DOMAINS[base]))
        yield f"Expected domain: {expected}"


def test_entity_names():
    errors = defaultdict(set)
    checked = 0

    for models, conv in iter_entities():
        checked += 1

        for message in validate_entity(conv):
            key = (conv.attr, conv.domain, message)
            errors[key].update(models)

    assert checked, "No entities found"

    lines = []

    for (attr, domain, message), models in sorted(errors.items()):
        lines.append(
            f"{attr!r} ({domain}): {message}\n"
            f"  Models: {', '.join(sorted(models))}"
        )

    assert not errors, (
        f"\nFound {len(errors)} unique naming violations:\n\n"
        + "\n\n".join(lines)
    )


def normalize(attr):
    return re.sub(r"[^a-z0-9]", "", attr.lower())


def name_similarity(a, b):
    if normalize(a) == normalize(b):
        return "same normalized name"
    if sorted(a.split("_")) == sorted(b.split("_")):
        return "same words"
    if len(a) >= 5 and len(b) >= 5:
        if SequenceMatcher(None, a, b).ratio() >= 0.85:
            return "similar spelling"


def test_similar_entity_names():
    usage = defaultdict(Counter)
    for _, conv in iter_entities():
        base, _ = split_attr(conv.attr)
        usage[conv.domain][base] += 1

    lines = []
    for domain, counts in sorted(usage.items()):
        for a, b in combinations(sorted(counts), 2):
            reason = name_similarity(a, b)
            if reason:
                lines.append(
                    f"{domain}: {a!r} ({counts[a]}) / "
                    f"{b!r} ({counts[b]}): {reason}"
                )

    if lines:
        warnings.warn("Suspicious entity names:\n" + "\n".join(lines), stacklevel=1)
