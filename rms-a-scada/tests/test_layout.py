import layout

TAGS = {"201A", "211A", "301A", "301B", "302A", "302B", "303A", "303B", "504A", "504B", "511",
        "501A", "501B", "502A", "502B", "503A", "503B", "601A", "601B", "602A", "602B", "603A", "603B",
        "601R", "602R", "603R", "608A", "PAH 608", "PAHH 211A", "PAHH 211B", "700", "710",
        "761B-SS", "762B-SS", "Kazan-1", "Kazan-2", "Kazan-3", "Pompa-1", "Pompa-2", "Pompa-3",
        "FT-1", "FT-2", "FT-3", "USM"}


def by_tag(st):
    return {i.tag: i for i in st.instances}


def test_all_tags():
    assert {i.tag for i in layout.station().instances} == TAGS
    assert len(layout.station().instances) == 44


def test_symbol_types():
    t = by_tag(layout.station())
    exp = {"201A": "valve_actuated", "211A": "valve_actuated", "601R": "regulator", "761B-SS": "slam_shut",
           "762B-SS": "slam_shut", "608A": "psv", "PAH 608": "pressure_switch", "PAHH 211A": "pressure_switch",
           "PAHH 211B": "pressure_switch", "Kazan-1": "heater", "Pompa-1": "pump", "FT-1": "turbine_meter",
           "USM": "usm"}
    for n in (1, 2, 3):
        exp[f"50{n}A"] = exp[f"50{n}B"] = "valve_actuated"
        for k in (f"30{n}A", f"30{n}B", f"60{n}A", f"60{n}B"):
            exp[k] = "valve_manual"
        exp[f"60{n}R"] = "regulator"
    for k in ("504A", "504B", "511", "700", "710"):
        exp[k] = "valve_manual"
    for k, v in exp.items():
        assert t[k].sym == v, k


def test_pid_order():
    t = by_tag(layout.station())
    for n in (1, 2, 3):
        seq = ["201A", f"30{n}A", f"30{n}B", "504A", "USM", "504B", f"50{n}A", f"FT-{n}", f"50{n}B",
               f"60{n}A", f"60{n}R", f"60{n}B", "211A"]
        xs = [t[k].x for k in seq]
        assert xs == sorted(xs) and len(set(xs)) == len(xs), (n, list(zip(seq, xs)))
    assert t["504A"].x < t["511"].x < t["504B"].x
    assert t["511"].y != t["USM"].y


def test_statics_counts():
    st = layout.station()
    kinds = [s.kind for s in st.statics]
    assert kinds.count("filter") == 3
    assert kinds.count("exchanger") == 3
    assert kinds.count("pdt") == 3
    assert kinds.count("fan") == 0  # fans are drawn inside the heater sprite (review I-1)
    assert kinds.count("fuel_meter") == 1
    assert kinds.count("pt") == 10
    assert kinds.count("tt") == 10


def test_heating_loop():
    st = layout.station()
    hot = [p for p in st.pipes if p.kind == "hot"]
    cold = [p for p in st.pipes if p.kind == "cold"]
    assert hot and cold
    ends = lambda ps: [q for p in ps for q in p.points]
    for ex in (s for s in st.statics if s.kind == "exchanger"):
        near = lambda q: abs(q[0] - ex.x) + abs(q[1] - ex.y) <= 3.0
        assert any(near(q) for q in ends(hot)), ex
        assert any(near(q) for q in ends(cold)), ex


def test_parametric():
    tags = {i.tag for i in layout.station(n_meter_lines=2).instances}
    assert "FT-3" not in tags and "503A" not in tags and "503B" not in tags
    assert "FT-2" in tags


def test_fuel_branch_regulators():
    st = layout.station()
    regs = [s for s in st.statics if s.kind == "regulator"]
    for tag in ("761B-SS", "762B-SS"):
        ss = by_tag(st)[tag]
        assert any(r.y == ss.y and r.x < ss.x for r in regs), tag


def test_everything_on_a_skid():
    st = layout.station()
    for o in list(st.instances) + list(st.statics):
        assert any(x0 <= o.x <= x1 and y0 <= o.y <= y1 for x0, y0, x1, y1 in st.skids), o


def test_pt_tt_not_crowded():
    st = layout.station()
    tx = [s for s in st.statics if s.kind in ("pt", "tt")]
    for i, a in enumerate(tx):
        for b in tx[i + 1:]:
            if a.y == b.y:
                assert abs(a.x - b.x) >= 2.5, (a, b)


def test_check_rejects_unfit_layouts():
    import pytest
    layout.check(layout.station())
    layout.check(layout.station(2, 2, 2, 2))
    with pytest.raises(ValueError):
        layout.check(layout.station(4, 4, 4, 4))
