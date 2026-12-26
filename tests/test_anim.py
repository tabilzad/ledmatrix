import numpy as np
import pytest

from dashboard.anim import ANIMATIONS, Player, catalog
from dashboard.anim.base import hsv


@pytest.mark.parametrize("name", list(ANIMATIONS))
@pytest.mark.parametrize("size", [(128, 128), (128, 64)])
def test_animation_frames_are_rgb_and_move(name, size):
    anim = ANIMATIONS[name](*size, seed=3)
    frames = [anim.frame(k / 30) for k in range(1, 91)]     # 3 s at 30 fps
    for f in frames:
        assert f.shape == (size[1], size[0], 3) and f.dtype == np.uint8
    assert frames[-1].any(), "last frame is black"
    assert not np.array_equal(frames[-1], frames[-30]), "nothing moved in the last second"


def test_catalog_names_titles_and_credits():
    names = [a["name"] for a in catalog()]
    assert names == list(ANIMATIONS) and len(set(names)) == len(names)
    assert all(a["title"] for a in catalog())
    ported = [a for a in catalog() if "Patternflow" in a["credit"]]
    assert len(ported) == 6 and all("CC BY-SA 4.0" in a["credit"] for a in ported)


def test_hsv_primaries_and_wrap():
    rgb = hsv(np.array([0.0, 1 / 3, 2 / 3, 1.0, 0.5]), 1.0, 1.0)
    assert np.allclose(rgb, [[1, 0, 0], [0, 1, 0], [0, 0, 1], [1, 0, 0], [0, 1, 1]], atol=1e-5)
    assert np.allclose(hsv(0.3, 0.0, 0.4), [0.4, 0.4, 0.4])         # no saturation: grey
    assert hsv(np.zeros((2, 3)), 1.0, np.ones((1, 3))).shape == (2, 3, 3)   # broadcasting


def test_player_cycles_with_fades():
    p = Player((64, 32), fps=30, cycle_seconds=5, fade_seconds=0.5)
    first = p.current
    assert not p.render(0.0).any()                           # starts black, fades in
    for k in range(1, 50):
        p.render(k * 0.1)
    assert p.current == first
    p.render(5.0)
    p.render(5.1)
    assert p.current != first                                 # next one after cycle_seconds


def test_player_pin_next_prev():
    p = Player((64, 32))
    names = list(ANIMATIONS)
    p.pin(names[3])
    assert p.current == names[3] and p.pinned == names[3]
    assert p.step(1) == names[4] and p.current == names[4]
    assert p.step(-2) == names[2]
    p.render(0.0)
    p.render(100.0)
    assert p.current == names[2]                              # pinned: no cycling
    with pytest.raises(KeyError):
        p.pin("nope")
    p.pin(None)
    assert p.pinned is None


def test_player_paces_frames_and_compensates_pauses():
    p = Player((64, 32), fps=50, cycle_seconds=30)
    p.render(0.0)
    assert abs(p.due_in(0.0) - 0.02) < 1e-9
    for k in range(1, 50):
        p.render(k * 0.02)
    assert 45 < p.fps <= 51
    started = p.started
    p.render(60.0)                                            # resumed after a minute away
    assert p.started > started + 50                           # the pause doesn't count


def test_player_drops_a_broken_animation():
    p = Player((64, 32))
    bad = p.current
    p.drop_current()
    assert bad not in p.order and p.current != bad
