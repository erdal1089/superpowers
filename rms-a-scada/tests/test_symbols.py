import re
import xml.dom.minidom as md

import style
import symbols

EXPECTED = {
    "valve_actuated": style.STATES,
    "valve_manual": style.STATES,
    "regulator": style.STATES,
    "slam_shut": ("open", "closed", "unknown"),
    "psv": ("open", "closed", "unknown"),
    "pressure_switch": ("open", "closed", "unknown"),
    "heater": ("open", "running_1", "running_2", "running_3", "closed", "fault", "unknown"),
    "pump": ("open", "running_1", "running_2", "running_3", "closed", "fault", "unknown"),
    "turbine_meter": ("open", "fault", "unknown"),
    "usm": ("open", "fault", "unknown"),
    "fuel_meter": ("open", "fault", "unknown"),
    "pressure_tx": style.STATES,
    "temperature_tx": style.STATES,
    "flow_control_valve": style.STATES,
    "three_way_valve": style.STATES,
    "rotary_meter": ("open", "fault", "unknown"),
    "proportional_valve": style.STATES,
    "orifice_meter": ("open", "fault", "unknown"),
    "regulator_monitor": style.STATES,
}


def each():
    for sym, states in symbols.SYMBOLS.items():
        for axis in ("x", "y"):
            for st in states:
                yield sym, axis, st


def test_registry():
    assert symbols.SYMBOLS == EXPECTED


def test_state_color_used():
    for sym, axis, st in each():
        colour = "open" if st.startswith("running") else st   # a running boiler keeps the open (green) shell
        assert f"g-state-{colour}" in symbols.draw(sym, st, axis), (sym, axis, st)
    for sym in symbols.SYMBOLS:
        assert "g-state-" not in symbols.draw(sym, None, "x"), sym


def test_actuator_follows_state():
    # user decision: actuated valve's actuator takes the state colour, not fixed blue
    for st in style.STATES:
        assert style.ACTUATOR.lower() not in symbols.draw("valve_actuated", st).lower()


def test_regulator_diaphragm_blue():
    for st in EXPECTED["regulator"]:
        assert "g-act" in symbols.draw("regulator", st)


def test_badge_only_fault():
    for sym, axis, st in each():
        has = 'data-part="badge"' in symbols.draw(sym, st, axis)
        assert has == (st == "fault"), (sym, axis, st)


def test_badge_inside_box():
    for sym, axis, st in each():
        if st != "fault":
            continue
        s = symbols.draw(sym, st, axis)
        m = re.search(r'data-part="badge"><circle cx="([-\d.]+)" cy="([-\d.]+)"', s)
        cx, cy = float(m.group(1)), float(m.group(2))
        l, t, w, h = symbols.local_box(sym, axis)
        assert l <= cx - 7 and cx + 7 <= l + w and t <= cy - 7 and cy + 7 <= t + h, (sym, axis)


def test_box_stable():
    for sym in symbols.SYMBOLS:
        for axis in ("x", "y"):
            b = symbols.local_box(sym, axis)
            assert b == symbols.local_box(sym, axis)
            assert all(isinstance(v, int) for v in b) and b[2] > 0 and b[3] > 0


def test_no_text_and_wellformed():
    for sym, axis, st in list(each()) + [(s, "x", None) for s in symbols.SYMBOLS]:
        s = symbols.draw(sym, st, axis)
        assert "<text" not in s
        md.parseString(f'<svg xmlns="http://www.w3.org/2000/svg">{style.defs()}{s}</svg>')


def test_y_axis_differs():
    for sym in symbols.SYMBOLS:
        if sym in ("pressure_tx", "temperature_tx"):
            continue  # vertical instruments look the same on either pipe axis
        assert symbols.draw(sym, "open", "y") != symbols.draw(sym, "open", "x"), sym


def test_heater_more_compact():
    l, t, w, h = symbols.local_box("heater", "y")
    assert w * h < 0.75 * 118 * 135, (w, h)


def test_transmitter_neutral_is_rosemount_blue():
    assert "g-rosemount" in symbols.draw("pressure_tx", None)
    assert "g-rosemount" not in symbols.draw("pressure_tx", "open")


HEATER_BOXES = {7.6: (-35, -64, 77, 89), 8.5: (-40, -71, 87, 99), 9.4: (-43, -79, 94, 110)}


def test_heater_running_frames_keep_the_sprite_size():
    """User decision: the running animation must not change the boiler sprite's size or position."""
    import iso
    try:
        for scale, box in HEATER_BOXES.items():
            iso.set_scene(scale, *iso.DEFAULT[1:])
            for axis in ("x", "y"):
                assert symbols.local_box("heater", axis) == box, (scale, axis)
    finally:
        iso.reset()


def test_heater_running_frames_animate():
    for axis in ("x", "y"):
        frames = [symbols.draw("heater", f"running_{n}", axis) for n in (1, 2, 3)]
        assert len(set(frames)) == 3, "each frame differs"
        assert all('data-part="flame"' in f and 'data-part="heat"' in f for f in frames)
        for st in ("open", "closed", "fault", "unknown"):
            s = symbols.draw("heater", st, axis)
            assert 'data-part="flame"' not in s and 'data-part="heat"' not in s, st


PUMP_BOXES = {7.6: {"x": (-29, -29, 52, 48), "y": (-16, -29, 52, 48)},
              8.5: {"x": (-34, -32, 59, 53), "y": (-18, -32, 59, 53)},
              9.4: {"x": (-37, -35, 64, 58), "y": (-19, -35, 64, 58)}}


def test_pump_running_frames_keep_the_sprite_size():
    import iso
    try:
        for scale, boxes in PUMP_BOXES.items():
            iso.set_scene(scale, *iso.DEFAULT[1:])
            for axis, box in boxes.items():
                assert symbols.local_box("pump", axis) == box, (scale, axis)
    finally:
        iso.reset()


def test_pump_running_frames_turn_the_impeller():
    for axis in ("x", "y"):
        frames = [symbols.draw("pump", f"running_{n}", axis) for n in (1, 2, 3)]
        assert len(set(frames)) == 3 and all('data-part="impeller"' in f for f in frames)
        for st in ("open", "closed", "fault", "unknown"):
            assert 'data-part="impeller"' not in symbols.draw("pump", st, axis), st


def test_control_valves_have_electric_actuator_with_handwheel():
    """User decision: FCV and OV (proportional) valves are drawn with an electric actuator and a side hand-wheel,
    not the blue spring-diaphragm that made them look like regulators."""
    for sym in ("flow_control_valve", "proportional_valve"):
        for axis in ("x", "y"):
            s = symbols.draw(sym, "open", axis)
            assert 'data-part="handwheel"' in s, (sym, axis)
            assert "g-act" not in s, (sym, axis)
