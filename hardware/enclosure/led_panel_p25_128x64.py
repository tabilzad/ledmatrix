# SPDX-License-Identifier: CC-BY-4.0
# Reference model: P2.5 128x64 HUB75 LED panel (320 x 160 mm, back marked "JPY128-64P2.5")
#                                                                   --  PythonSCAD
#
# Measured from a 300 dpi flatbed scan of the back
# (reference/panel_back_scan_300dpi.pdf).
#
# ----------------------------------------------------------------- coordinate system (mm)
#   - Origin = centre of the panel.
#   - Viewed from the BACK, with the arrows moulded into the back frame pointing UP:
#       +X to the right (along the 320 mm side), +Y up (160 mm side).
#   - Z = 0 is the LED (front) face; +Z points out of the back of the panel.
#   Mirror X when you look at it from the front.
#
# ----------------------------------------------------------------- how good are the numbers
#   MEASURED (+-0.3 mm): every X/Y below that is not marked otherwise. The scan was
#     corrected for a 0.20 deg scanner skew. Brass inserts come out mirror-symmetric
#     to +-0.15 mm, so the panel is taken to be symmetric about both axes.
#   INFERRED: the scan bed is only 291 mm long, so it misses ~6 mm of the -X end and
#     ~23 mm of the +X end. The +X end inserts and corner bosses are mirrored from the
#     -X end. Check them with a ruler before printing.
#   PERSPECTIVE: connectors sit on the PCB ~10 mm below the scanner glass and image ~3 %
#     small across the scan. Their sizes below are the standard part sizes.
#   MEASURED with calipers: DEPTH 14.65 (LED face -> back of frame), of which 12 is the
#     plastic frame and 2.65 the PCB + LED layer.
#   ASSUMED (measure and edit): every value still marked ASSUMED.
#
# ----------------------------------------------------------------- render
#   pythonscad --trust-python -o led_panel_p25_128x64.stl led_panel_p25_128x64.py
#   PANEL_PART=keepouts pythonscad --trust-python -o led_panel_p25_128x64_keepouts.stl led_panel_p25_128x64.py
#   PANEL_PART=both     ...   panel + keepouts (preview)
#
# The enclosure script imports this file for its numbers, so edit them here only.

from pythonscad import *
import os

# ---------------- outline ----------------
PANEL_W, PANEL_H = 320.0, 160.0      # LED face / PCB, nominal (128 x 64 px at 2.5 mm)
SHELL_W, SHELL_H = 318.2, 158.2      # plastic frame back face. H measured (158.2),
                                     # W ASSUMED: same 0.9 mm inset as the long sides
FRONT_SLAB = 2.65                    # MEASURED: PCB + LEDs (14.65 total - 12 frame)
DEPTH = 14.65                        # MEASURED: LED face -> back face of plastic frame

# ---------------- mounting: brass threaded inserts (12) ----------------
INSERTS_EDGE = [(sx * x, sy * 68.4) for x in (31.7, 122.8)
                for sx in (-1, 1) for sy in (-1, 1)]            # 8, along the long edges
INSERTS_END = [(sx * 148.7, sy * 42.55) for sx in (-1, 1) for sy in (-1, 1)]
                                     # 4, near the short ends. +X pair INFERRED (symmetry)
INSERTS = INSERTS_EDGE + INSERTS_END
INSERT_OD = 4.6                      # measured brass ring OD
INSERT_BOSS_D = 9.5                  # measured: flat plastic boss round each insert
INSERT_HOLE_D = 3.0                  # ASSUMED M3 (confirm with a screw)
INSERT_DEPTH = 6.0                   # ASSUMED usable thread depth

# ---------------- other back-face features (reference marks) ----------------
CORNER_BOSSES = [(sx * 141.0, sy * 71.7) for sx in (-1, 1) for sy in (-1, 1)]
CORNER_BOSS_D = 15.0                 # flat round pads with a 1.5 mm centre hole (+X INFERRED)
# Round dark features: PCB-to-frame screws / recesses, +-1 mm. Keep them accessible.
PCB_SCREWS = [(sx * x, 0.0) for x in (7.0, 50.0, 110.3) for sx in (-1, 1)] + \
             [(sx * 80.3, sy * 30.0) for sx in (-1, 1) for sy in (-1, 1)]
EDGE_RECESSES = [(sx * x, sy * 72.3) for x in (7.0, 80.3) for sx in (-1, 1) for sy in (-1, 1)]
PCB_SCREW_D = 6.0

# ---------------- connectors (on the PCB, inside frame windows) ----------------
# Both IDCs are 2x8 shrouded box headers, long axis along Y. One is the data input,
# the other the output; the scan cannot tell which (read the silkscreen: JIN / JOUT).
IDC_LEFT = dict(x=-123.6, y=0.0, w=8.9, h=27.9)
IDC_RIGHT = dict(x=123.6, y=0.0, w=8.9, h=27.9)
POWER = dict(x=21.5, y=9.3, w=8.0, h=15.8)       # VH3.96 4-pin, long axis along Y
CONNECTORS = (IDC_LEFT, IDC_RIGHT, POWER)

PLUG_CLEARANCE = 20.0   # free space needed behind the back face for plug + cable bend
KEEP_MARGIN = 3.0       # finger/plug margin around each connector footprint

FN = 48


def _box(x0, x1, y0, y1, z0, z1):
    return cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def _cbox(x, y, w, h, z0, z1):
    return _box(x - w / 2, x + w / 2, y - h / 2, y + h / 2, z0, z1)


def keepout_boxes():
    """(x0, x1, y0, y1, z0, z1) of every volume an enclosure must leave empty."""
    out = []
    for c in CONNECTORS:
        w, h = c["w"] + 2 * KEEP_MARGIN, c["h"] + 2 * KEEP_MARGIN
        out.append((c["x"] - w / 2, c["x"] + w / 2, c["y"] - h / 2, c["y"] + h / 2,
                    FRONT_SLAB, DEPTH + PLUG_CLEARANCE))
    return out


def build_panel():
    front = _cbox(0, 0, PANEL_W, PANEL_H, 0, FRONT_SLAB)
    shell = _cbox(0, 0, SHELL_W, SHELL_H, FRONT_SLAB - 0.01, DEPTH)
    panel = front | shell
    cuts = []
    for x, y in INSERTS:                          # threaded inserts
        cuts.append(cylinder(d=INSERT_HOLE_D, h=INSERT_DEPTH + 0.01, fn=FN)
                    .translate([x, y, DEPTH - INSERT_DEPTH]))
    # shallow 0.4 mm witness rings so bosses / screws are visible in CAD
    for pts, d in ((CORNER_BOSSES, CORNER_BOSS_D), (PCB_SCREWS, PCB_SCREW_D),
                   (EDGE_RECESSES, PCB_SCREW_D), (INSERTS, INSERT_BOSS_D)):
        for x, y in pts:
            ring = cylinder(d=d, h=0.41, fn=FN) - cylinder(d=d - 1.2, h=1, fn=FN).translate([0, 0, -0.3])
            cuts.append(ring.translate([x, y, DEPTH - 0.4]))
    # connector access pockets down to the PCB (the real frame has open windows here)
    for c in CONNECTORS:
        cuts.append(_cbox(c["x"], c["y"], c["w"] + 2 * KEEP_MARGIN, c["h"] + 2 * KEEP_MARGIN,
                          FRONT_SLAB, DEPTH + 1))
    return difference(panel, *cuts)


def build_keepouts():
    """Volumes an enclosure must leave empty: connector + mated plug + cable bend."""
    return union(*[_box(*b) for b in keepout_boxes()])


if __name__ == "__main__":
    part = os.environ.get("PANEL_PART", "panel").lower()
    print("P2.5 128x64 panel: %.1f x %.1f x %.1f mm, %d inserts"
          % (PANEL_W, PANEL_H, DEPTH, len(INSERTS)))
    if part == "keepouts":
        show(build_keepouts())
    elif part == "both":
        show([build_panel().color("#3a3a3a"), build_keepouts().color("#d04040", 0.5)])
    else:
        show(build_panel())
