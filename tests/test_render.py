from PIL import Image

from dashboard import fonts, specimen
from dashboard.display import Display


def test_every_bundled_font_loads_and_draws():
    assert "5x7" in fonts.available()
    for name in fonts.available():
        font = fonts.load(name)
        left, top, right, bottom = font.getbbox("Claude 82%")
        assert right - left > 0 and bottom - top > 0, name


def test_specimen_fills_canvas():
    img = specimen.render((128, 64))
    assert img.size == (128, 64)
    assert img.getbbox() is not None  # something was drawn


class FakeCanvas:
    def __init__(self):
        self.images = []

    def SetImage(self, image):
        self.images.append(image.tobytes())


class FakeMatrix:
    width, height, brightness = 128, 64, 50

    def __init__(self):
        self.canvas = FakeCanvas()
        self.swaps = 0

    def CreateFrameCanvas(self):
        return self.canvas

    def SwapOnVSync(self, canvas):
        self.swaps += 1
        return canvas


def test_display_skips_identical_frames():
    m = FakeMatrix()
    d = Display(m)
    frame = d.new_frame()
    assert d.show(frame) is True
    assert d.show(frame.copy()) is False
    frame.putpixel((0, 0), (255, 0, 0))
    assert d.show(frame) is True
    assert m.swaps == 2


def test_brightness_change_forces_repush():
    m = FakeMatrix()
    d = Display(m)
    frame = Image.new("RGB", (128, 64))
    d.show(frame)
    d.set_brightness(20)
    assert d.show(frame) is True              # same pixels, pushed again at the new brightness
    assert m.brightness == 20 and m.swaps == 2


def test_threaded_display_pushes_every_changed_frame_then_stops():
    m = FakeMatrix()
    d = Display(m, threaded=True)
    frames = [Image.new("RGB", (128, 64), (k, 0, 0)) for k in range(20)]
    for f in frames:
        assert d.show(f) is True
    d.close()
    assert m.swaps == 20
    assert m.canvas.images[-1] == frames[-1].tobytes()
