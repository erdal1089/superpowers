import iso
import style


def test_origin_axes():
    assert iso.P(1, 0)[0] > iso.P(0, 0)[0]
    assert iso.P(0, 1)[0] < iso.P(0, 0)[0]
    assert iso.P(0, 0, 1)[1] == iso.P(0, 0)[1] - iso.S


def test_scene_fits():
    # extreme world points of the default station (inlet end, outlet end, front skid corners, filter tops)
    for p in [(-8, 20, 3), (127.5, 20, 3), (-6, 66, 0), (101, 66, 0), (16, 6, 9), (4.5, 2, 0)]:
        X, Y = iso.P(*p)
        assert 0 <= X <= iso.W, p
        assert 0 <= Y <= iso.H, p


def test_axis_dir():
    assert iso.axis_dir("x") == (0.866, 0.5)
    assert iso.axis_dir("y") == (-0.866, 0.5)


def test_state_colors():
    assert style.COLOR == {"open": "#2F9E44", "transit": "#FAB005", "closed": "#E03131",
                           "fault": "#7048E8", "unknown": "#ADB5BD"}
    assert style.STATES == ("open", "transit", "closed", "fault", "unknown")


def test_defs_ids():
    d = style.defs()
    for s in style.STATES:
        assert f'id="g-state-{s}"' in d
    assert 'id="g-steel-v"' in d
