import asyncio
import math
import time
from functools import cached_property, partial

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_COLOR_MODE,
    ATTR_EFFECT,
    ATTR_HS_COLOR,
    ATTR_RGB_COLOR,
    ATTR_TRANSITION,
    ColorMode,
    LightEntity,
    LightEntityFeature,
)
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.restore_state import RestoreEntity

from .core.gate.base import XGateway
from .hass.entity import XEntity


# noinspection PyUnusedLocal
async def async_setup_entry(hass, entry, async_add_entities) -> None:
    XEntity.ADD[entry.entry_id + "light"] = async_add_entities


ATTR_COLOR_TEMP = "color_temp"
ATTR_COLOR_TEMP_KELVIN = "color_temp_kelvin"
GROUP_EFFECT = "group_effect"
LINP_MODES = {
    "TV": "TV", "Hospitality": "Hospitality",
    "Night": "Night light", "Computer": "Computer",
}


def color_temp(value: int | None) -> int | None:
    if value is None:
        return None
    if value == 0:
        return 0
    return math.floor(1000000 / value)


class XLight(XEntity, LightEntity, RestoreEntity):
    effect_attr: str = ATTR_EFFECT
    _attr_color_temp_kelvin: int | None = None
    _attr_max_color_temp_kelvin: int | None = 6500
    _attr_min_color_temp_kelvin: int | None = 2700

    def on_init(self):
        only_mode = ColorMode.ONOFF
        modes = set()

        for conv in self.device.converters:
            if conv.attr == ATTR_BRIGHTNESS:
                self.listen_attrs.add(conv.attr)
                only_mode = ColorMode.BRIGHTNESS
            elif conv.attr == ATTR_COLOR_TEMP:
                self.listen_attrs.add(conv.attr)
                modes.add(ColorMode.COLOR_TEMP)
                if hasattr(conv, "minm") and hasattr(conv, "maxm"):
                    self._attr_max_color_temp_kelvin = color_temp(conv.minm)
                    self._attr_min_color_temp_kelvin = color_temp(conv.maxm)
                elif hasattr(conv, "mink") and hasattr(conv, "maxk"):
                    self._attr_max_color_temp_kelvin = conv.maxk
                    self._attr_min_color_temp_kelvin = conv.mink
            elif conv.attr == ATTR_HS_COLOR:
                self.listen_attrs.add(conv.attr)
                modes.add(ColorMode.HS)
            elif conv.attr == ATTR_RGB_COLOR:
                self.listen_attrs.add(conv.attr)
                modes.add(ColorMode.RGB)
            elif conv.attr == ATTR_COLOR_MODE:
                self.listen_attrs.add(conv.attr)
            elif conv.attr == self.effect_attr and hasattr(conv, "map"):
                self.listen_attrs.add(conv.attr)
                self._attr_supported_features |= LightEntityFeature.EFFECT
                self._attr_effect_list = list(conv.map.values())

        if modes:
            self._attr_color_mode = next(iter(modes))
            self._attr_supported_color_modes = modes
        else:
            self._attr_color_mode = only_mode
            self._attr_supported_color_modes = {only_mode}

    def set_state(self, data: dict):
        if self.attr in data:
            self._attr_is_on = bool(data[self.attr])
        if ATTR_BRIGHTNESS in data:
            self._attr_brightness = data[ATTR_BRIGHTNESS]
        if ATTR_COLOR_TEMP in data:
            self._attr_color_temp_kelvin = color_temp(data[ATTR_COLOR_TEMP])
            self._attr_color_mode = ColorMode.COLOR_TEMP
        if ATTR_HS_COLOR in data:
            self._attr_hs_color = data[ATTR_HS_COLOR]
            self._attr_color_mode = ColorMode.HS
        if ATTR_RGB_COLOR in data:
            self._attr_rgb_color = data[ATTR_RGB_COLOR]
            self._attr_color_mode = ColorMode.RGB
        if ATTR_COLOR_MODE in data:
            self._attr_color_mode = ColorMode(data[ATTR_COLOR_MODE])
        if self.effect_attr in data:
            self._attr_effect = data[self.effect_attr]

    def get_state(self) -> dict:
        return {
            self.attr: self._attr_is_on,
            ATTR_BRIGHTNESS: self._attr_brightness,
            ATTR_COLOR_TEMP: color_temp(self._attr_color_temp_kelvin),
        }

    def _turn_on_data(self, kwargs: dict) -> dict:
        # https://github.com/AlexxIT/XiaomiGateway3/issues/1459
        if not self._attr_is_on or not kwargs:
            kwargs[self.attr] = True
        if ATTR_EFFECT in kwargs and self.effect_attr != ATTR_EFFECT:
            if kwargs[ATTR_EFFECT] not in (self._attr_effect_list or ()):
                raise HomeAssistantError(f"Unsupported effect: {kwargs[ATTR_EFFECT]}")
            kwargs[self.effect_attr] = kwargs.pop(ATTR_EFFECT)
        if ATTR_COLOR_TEMP_KELVIN in kwargs:
            kwargs[ATTR_COLOR_TEMP] = color_temp(kwargs.pop(ATTR_COLOR_TEMP_KELVIN))
        return kwargs

    async def async_turn_on(self, **kwargs):
        self.device.write(self._turn_on_data(kwargs))

    async def async_turn_off(self, **kwargs):
        self.device.write({self.attr: False})


class XZigbeeLight(XLight):
    def on_init(self):
        super().on_init()

        for conv in self.device.converters:
            if conv.attr == ATTR_TRANSITION:
                self._attr_supported_features |= LightEntityFeature.TRANSITION

    @cached_property
    def default_transition(self) -> float | None:
        return self.device.extra.get("default_transition")

    async def async_turn_on(self, transition: int = None, **kwargs):
        if self.default_transition is not None and transition is None:
            transition = self.default_transition

        if transition is not None:
            # important to sort args in right order, transition should be first
            kwargs = {ATTR_TRANSITION: transition} | kwargs

        if ATTR_COLOR_TEMP_KELVIN in kwargs:
            kwargs[ATTR_COLOR_TEMP] = color_temp(kwargs.pop(ATTR_COLOR_TEMP_KELVIN))

        self.device.write(kwargs if kwargs else {self.attr: True})

        # fix Philips Hue with polling
        if self._attr_should_poll and (not kwargs or transition):
            await asyncio.sleep(transition or 1)

    async def async_turn_off(self, transition: int = None, **kwargs):
        if self.default_transition is not None and transition is None:
            transition = self.default_transition

        if transition is not None:
            kwargs.setdefault(ATTR_BRIGHTNESS, 0)
            kwargs = {ATTR_TRANSITION: transition} | kwargs

        self.device.write(kwargs if kwargs else {self.attr: False})

        # fix Philips Hue with polling
        if self._attr_should_poll and (not kwargs or transition):
            await asyncio.sleep(transition or 1)


class XLightGroup(XLight):
    wait_update: bool = False

    def on_init(self):
        super().on_init()
        self._member_states = {}
        self._child_listeners = {}
        if self.effect_attr == GROUP_EFFECT:
            # Only group3 v3 has scenes. A local mode report also proves support.
            self._group_effects = self._attr_effect_list
            self.listen_attrs.add("spec_type")
            self._attr_effect_list = None
            self._attr_supported_features &= ~LightEntityFeature.EFFECT

    def set_state(self, data: dict):
        if self.effect_attr == GROUP_EFFECT:
            if GROUP_EFFECT in data:
                self.wait_update = False
            if GROUP_EFFECT in data or ":mijia-group3:3:" in data.get("spec_type", ""):
                self._attr_effect_list = self._group_effects
                self._attr_supported_features |= LightEntityFeature.EFFECT
            elif "spec_type" in data:
                self._attr_effect_list = None
                self._attr_effect = None
                self._attr_supported_features &= ~LightEntityFeature.EFFECT
        super().set_state(data)
        if self._member_states and self._attr_effect_list:
            # A group property alone cannot confirm what happened on each lamp.
            self._attr_effect = next(
                (effect for effect, mode in LINP_MODES.items() if self._confirmed(mode)),
                None,
            )

    def _confirmed(self, mode: str) -> bool:
        return bool(self._member_states) and all(
            lamp.available and state.get(self.attr) and state.get("mode") == mode
            for lamp, state in self._member_states.items()
        )

    def childs(self):
        return [
            XGateway.devices[did]
            for did in self.device.extra.get("childs") or []
            if did in XGateway.devices
        ]

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        if self.effect_attr == GROUP_EFFECT:
            if spec := self.device.restore.get(self.device.cloud_did, {}).get("spec_type"):
                self.set_state({"spec_type": spec})
        children = self.childs()
        linp = (
            self.effect_attr == GROUP_EFFECT
            and len(children) == len(self.device.extra.get("childs") or [])
            and all(child.model == 25417 for child in children)
        )
        for child in dict.fromkeys(children):
            listener = self.forward_child_update
            if linp:
                state = self._member_states[child] = dict(child.params)
                listener = partial(listener, state=state)
            self._child_listeners[child] = listener
            child.add_listener(listener)

    async def async_will_remove_from_hass(self) -> None:
        await super().async_will_remove_from_hass()
        for child, listener in self._child_listeners.items():
            child.remove_listener(listener)
        self._child_listeners.clear()
        self._member_states.clear()

    def forward_child_update(self, data: dict, state: dict | None = None):
        if state is not None:
            if data.get("available") is False:
                state.clear()
            state.update(data)
            if self._attr_effect_list and ("mode" in data or "available" in data):
                # Trigger a group state update even for mode-only reports.
                data = {**data, GROUP_EFFECT: None}
        self.wait_update = False
        self.on_device_update(data)

    async def wait_update_with_timeout(self, delay: float):
        # thread safe wait logic, because `forward_child_update` and `async_turn_on`
        # can be called from different threads and we can't use asyncio.Event here
        wait_unil = time.time() + delay
        while self.wait_update:
            await asyncio.sleep(0.5)
            if time.time() > wait_unil:
                break

    async def async_turn_on(self, **kwargs):
        if self._member_states and ATTR_EFFECT in kwargs:
            await self._apply_member_scene(self._turn_on_data(kwargs))
            return
        self.wait_update = True
        await super().async_turn_on(**kwargs)
        await self.wait_update_with_timeout(10.0)

    async def _apply_member_scene(self, data: dict):
        # group3 mode 5 is Night, but on a 25417 lamp it is Entertainment.
        effect = data.pop(GROUP_EFFECT)
        mode = LINP_MODES[effect]
        members = self._member_states
        if (
            len(self.device.extra.get("childs") or []) != len(members)
            or set(self.childs()) != members.keys()
            or any(not lamp.available or not lamp.send_gateway for lamp in members)
        ):
            raise HomeAssistantError("Light group members unavailable or changed")

        # Require fresh power and mode reports, including lamps already in this mode.
        for state in members.values():
            state.clear()
        self.on_device_update({GROUP_EFFECT: None})
        command = {self.attr: True, **data, "mode": mode}
        await asyncio.gather(*(lamp.write(command) for lamp in members))
        # A lamp already in the requested mode may only report the power change.
        for step in range(20):
            if self._confirmed(mode):
                return
            if step == 5:
                reads = [
                    lamp.read({self.attr, "mode"})
                    for lamp, state in members.items()
                    if not state.get(self.attr) or state.get("mode") != mode
                ]
                await asyncio.gather(*(read for read in reads if read is not None))
            await asyncio.sleep(0.25)
        if not self._confirmed(mode):
            raise HomeAssistantError(f"Not all lights confirmed scene: {effect}")

    async def async_turn_off(self, **kwargs):
        self.wait_update = True
        await super().async_turn_off(**kwargs)
        await self.wait_update_with_timeout(10.0)


XEntity.NEW["light"] = XLight
XEntity.NEW["light.type.zigbee"] = XZigbeeLight
XEntity.NEW["light.type.group"] = XLightGroup
