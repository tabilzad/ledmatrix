# SPDX-License-Identifier: CC-BY-4.0
# Enclosure for two P2.5 128x64 HUB75 LED panels (320 x 160 mm each)  --  PythonSCAD
#
# A "tub": walls, back plate and a screw post under each of the 24 brass inserts of
# the two panels. It is cut into four pieces that fit a Bambu Lab P1S (256 x 256 mm bed)
# and bolt back together.
# Inside: bosses for a Raspberry Pi Zero 2 W + Adafruit Triple LED Matrix Bonnet,
# zip-tie anchors and a strap point for a barrel-jack adapter.
# In front: a 1.016 mm (0.04 in) diffuser sheet held by a snap-on bezel (no glue).
# Two power holes: bottom centre, and low in the left wall seen from the front (for table
# use); a printed plug closes the one you do not use. Optional table shoes.
# Panel numbers come from led_panel_p25_128x64.py (same folder).
# Every run prints a report with the exact sizes, positions and hardware for the settings.
#
# Words: "seen from the FRONT" = looking at the LEDs. The model itself is drawn seen
# from the BACK (see the frame note at the end), so front-view left is model +X.
#
# ================================================================= BEFORE YOU PRINT
# Measure these on your own parts; the defaults are the numbers in brackets.
#   1. Insert pattern on one panel back (scan + calipers, centre to centre):
#      end inserts 297.4 apart along the panel and 85.1 across; the inserts along the long
#      edges 245.6 and 63.4 apart along the panel, and the two rows 136.8 apart. The inserts
#      at one end were inferred from a partial scan -- confirm that end matches the other.
#      Off by more than ~0.5 mm: edit INSERTS_EDGE / INSERTS_END in led_panel_p25_128x64.py.
#   2. Insert thread depth: thread an M3 screw in until it stops. It needs >= 4.5 mm, as
#      M3 x 8 + washer reaches 3.9 mm in. Shallower: use M3 x 6.
#   3. Panel depth (14.65): LED face -> the flat boss round an insert (that face rests on
#      the posts). 14.65 was measured to the frame back; if the bosses stand proud or sit
#      lower, set ENC_PANEL_DEPTH to the boss figure.
#   4. Diffuser sheet thickness, at several spots: set ENC_DIFFUSER_T to the THINNEST
#      reading (the report shows the range that is still clamped).
#   5. Which side the panels' data-INPUT connectors (JIN, arrow points away from it) are
#      on. Default: on the LEFT seen from the front, with both panels the same way up.
#      Other side: ENC_PI_SIDE=left -- the Pi moves from B2 to A1 (only those two pieces
#      change) and the report gives the new ribbon lengths.
#   6. Print the snap test (~9 g) in PETG and check the click (see step 6).
#   7. Print piece A1 first and measure the two posts along its top edge: 91.1 apart centre
#      to centre. If short (PETG shrinks ~0.2-0.6 %), scale the other parts (and reprint A1)
#      by 91.1 / measured, or use your slicer's XY shrinkage setting.
#   8. Pi -> bonnet gap with the bonnet plugged on (slim header ~7.5-9 mm): buy standoffs
#      of that height. The model keeps room for a 11 mm gap (ENC_PI_GAP).
#
# ================================================================= PRINT  (P1S, 0.4 nozzle)
#   Layer height 0.2 mm: Z features are snapped to whole 0.2 layers; other layer heights
#   spoil the snap fit and the bridge layers. 3 walls, 15 % gyroid, no supports anywhere.
#   Material: PETG for everything is best. The bezel MUST be PETG (its skirt flexes 1.1 %
#   across the layer lines). PLA is OK for the four pieces if the panels never run long at
#   full white (they get to ~45-50 C). ASA works too: heat-soak the chamber, brim, low fan.
#   Pieces print back plate down; a 5 mm brim helps the long wall ends (clean it off the
#   seam faces -- their bed edge has a small relief chamfer). Bezel corners print face
#   down (a textured PEI plate gives a matte front). Black bezel looks best.
#   Filament (Bambu Studio, PETG, 3 walls, 15 % gyroid): pieces 139 / 124 / 173 / 157 g
#   (A1 / A2 / B1 / B2, 3.5-5 h each), bezel 4 x 12 g, shoes 2 x 19 g, snap test 8 g, plug
#   1 g: ~0.7 kg and ~20 h in all -- one 1 kg spool, brims included.
#
#   stl/enclosure_1x2_...                       print   ~size on the bed
#     piece_A1 / A2  (top row seen from the back)  1 each  181 x 147 / 151 x 147 mm
#     piece_B1 / B2  (bottom row)                  1 each  181 x 184 / 151 x 184 mm
#     bezel_1 .. bezel_4                         1 each  166 x 166 L-corners, all identical
#     bezel_plate_all4                           or this: the 4 corners on one 188 mm plate
#     hole_plug                                  1       closes the unused power hole
#     snap_test                                  1       one box corner + one bezel corner
#     stand_shoe_print2                          2       optional, for table use
#   A1/B1 are on the RIGHT seen from the front (the labels inside read from the front).
#   manifest_1x2.txt lists the files with the settings and report they were made with.
#
# ================================================================= HARDWARE  (1x2)
#   Mechanical
#   24  M3 x 8 socket head ISO 4762 (2.5 mm hex) + 24 M3 washers ISO 7089 (7 x 0.5): panels
#   12  M3 x 12 socket head ISO 4762: seams
#   12  M3 heat-set inserts, short: M3 x 5.7 long, for a 4.0 mm hole (ENC_SEAM=nuts: M3 nuts)
#    4  M2.5 male-female standoffs, length = your Pi -> bonnet gap (BEFORE YOU PRINT 8),
#       plus 4 M2.5 x 5 screws for the bonnet. Spare: 2 M2.5 female-female standoffs of
#       the same length + 2 M2.5 x 10 countersunk screws (if a pilot strips, step 3)
#    2  wall screws for the keyholes: shank <= 4.5, head <= 8.5 wide and <= 3.5 tall
#       (e.g. 4 x 40 pan head) + wall plugs
#   10+ zip ties <= 4.8 wide
#    1  diffuser sheet 1.016 mm (0.04 in), cut 325.2 x 325.2 mm (+0 / -0.4); a 12 in
#       (305 mm) sheet is too small. The report gives the size for your settings.
#   Tools: 2.5 mm hex driver, ball end or magnetic, shaft >= 45 mm and <= 7.9 mm thick
#   (panel screws; a 1/4 in magnetic bit holder fits); a plain 2.5 mm L-key, 56 / 18 mm
#   arms (seams); soldering iron with an insert tip; calipers; a straightedge.
#   Electrical
#   5 V 10 A (50 W) supply with a 5.5 x 2.1 mm barrel plug: Adafruit's minimum for this
#     bonnet. Enough for normal content; big all-white areas can draw more, so cap
#     --led-brightness. For more than 10 A do NOT use a barrel jack: bring the supply's
#     own 16-18 AWG leads in through the 13 mm hole to a terminal block, tied to the anchor.
#   female barrel jack -> screw terminal adapter (e.g. Adafruit 368), strapped inside
#   18 AWG red/black wire, or the panels' own power cables (one cable feeds two panels)
#   Pi power: a micro-USB pigtail from the 5 V terminal, OR 5 V + GND wires to the
#     bonnet's 5 / G power pins (lower-left corner of the bonnet)
#   2 HUB75 16-pin ribbons, lengths from the report: by default >= 250 mm (port 1 -> top
#     panel) and >= 150 mm (port 2 -> bottom; 200 mm leaves slack for service).
#     ENC_PI_SIDE=left: 150 + 300 mm.
#   Pi Zero 2 W with a soldered 2x20 male header (or a Zero 2 WH), microSD >= 8 GB
#
# ================================================================= ASSEMBLY
#   1. Inserts: in each seam, one flange face carries diamond pegs and 4.0 mm holes: press
#      an M3 insert into every one of those holes from that face (iron ~230 C for PETG),
#      square, 0.2-0.3 mm below the face. The mouth is chamfered for the melt; scrape off
#      any lip, as the faces must meet flat.
#   2. Bolt the pieces with the box ON ITS BACK (back plate flat on the table, open front
#      up): pegs into pockets, M3 x 12 screws from the inside through the plain holes into
#      the inserts. Start all loosely; push each seam's outer wall faces flush (straightedge
#      or fingertip along the front rim, all four walls -- the bezel needs them flush), then
#      tighten the back-plate screws and then the front wall screws, snug only (~0.5 N m).
#      The L-key swings out through the open front: every screw leaves >= 75 deg of swing,
#      enough to re-grip a hex. Do this before anything else goes in.
#   3. Pi + bonnet (before the panels): Pi on the four bosses in the piece the report names
#      (B2 by default), 2x20 header the way the report says (down by default). M2.5
#      male-female standoffs go through the Pi's holes and cut their own thread in the
#      2.2 mm pilots. If a pilot strips: use a female-female standoff there and an M2.5 x 10
#      countersunk screw from outside (the pilots go through and are countersunk at the
#      back). Plug the bonnet on, 4 x M2.5 x 5 on top. Addr-E switch: start on pad 8 (most
#      64-row HUB75E panels); flip it to 4 if rows repeat or the picture is garbled.
#   4. Wiring, box on its back:
#      * Decide now: wall = bottom hole, table = side hole. Changing later means taking the
#        bottom panel out (see SERVICE).
#      * Barrel adapter: strapped to the two anchors near the power holes, jack towards the
#        hole you use, with a tie through each anchor.
#      * Each panel's 5 V lead -> adapter terminals; Pi power from there too.
#      * Bonnet port 1 -> TOP panel JIN, port 2 -> BOTTOM panel JIN.
#      * Supply cable through the hole you use, tied to the anchor next to it. Side hole:
#        push the barrel plug in, then angle it ~20 deg up towards the box centre, between
#        the two corner posts, into the jack.
#      * Close the other hole with the printed plug, from the INSIDE (flange inside).
#   5. Panels: take off any magnetic feet. Keep the cables off the post tops (lay them
#      between posts or tie them to the anchors). Fit the TOP panel first: plug its ribbon
#      and power in above the box, lay it in LED face up, the right way round (JIN side as
#      checked); then the bottom panel. Slide the two together at the middle seam and
#      centre them: about 1 mm gap at each wall (paper strips help). They rest on the posts.
#   6. Diffuser + bezel (the snap fit -- no glue, no screws, comes off again):
#      * Each L corner has a 5.25 mm face and a 12 mm skirt that wraps the outside of the
#        walls. A 0.6 mm ridge inside the skirt clicks into a 0.75 mm groove that runs
#        round the walls 10 mm behind the front edge (printed into the four pieces). The
#        groove has a 45 deg front flank, so the ridge pulls the bezel back and clamps the
#        sheet with ~0.1 mm of preload.
#      * The grooves stop 12 mm before each box corner and the ridges stop 0.15 mm short
#        of that: their square ends lock each corner in place along both walls.
#      * Peel the film, lay the sheet centred on the wall tops (it sits 0.95 mm in front of
#        the LEDs). Start each corner diagonally into its box corner, then press both legs
#        down towards the joints until they click. The four corners are identical.
#      * Off again: put a plastic pry tool into one of the pockets in the wall under each
#        joint, lift that leg out of the groove, then the other leg.
#      * Too stiff / too loose: change ENC_BZ_RIDGE (0.5 loose ... 0.75 tight; check the
#        report's sheet-thickness window afterwards) and reprint only the bezel corners --
#        the groove in the pieces never changes.
#   7. Screws: with the bezel on, turn the box face down on a towel (the sheet holds the
#      panels). Put a washer on each M3 x 8, lower both down a post bore on the driver and
#      drive it home, snug only (<= 0.3 N m into the panels' inserts); 24 in all. If one
#      will not start, nudge the box sideways a little.
#      Without a diffuser (ENC_DIFFUSER=0): in step 5 lay the panels face down on the towel
#      instead, cables plugged in, lower the box over them with the cables folded inside,
#      then screw.
#   Wall: two screws 236 mm apart, level, with a 2.6-3.9 mm gap under each screw head;
#   hang the box over the keyhole entries and let it drop 11 mm. Table: slip the bottom
#   edge into the two shoes, ~40 mm in from each side; it leans back 10 deg. Side hole.
#
# ================================================================= SERVICE
#   The Pi sits behind the panel the report names (bottom by default). To reach it: bezel
#   off, sheet out, box face down on a towel, undo that panel's 12 screws, lift the box a
#   few cm, unplug that panel's ribbon and power, set the panel aside face down, then lay
#   the box on its back. The microSD slides out towards the box centre (17 mm free).
#   Use Wi-Fi + SSH for updates and a read-only overlay filesystem (raspi-config ->
#   Performance -> Overlay FS), so the card rarely has to come out.
#
# ================================================================= SOFTWARE
#   hzeller rpi-rgb-led-matrix, 128 x 128 canvas:
#   --led-rows=64 --led-cols=128 --led-chain=1 --led-parallel=2 --led-gpio-mapping=regular
#   (+ --led-slowdown-gpio=1..4 if it flickers). Port 1 = top 64 rows.
#   Before the first run: dtparam=audio=off in /boot/firmware/config.txt, reboot (the
#   library will not run while the on-board sound module is loaded).
#   JIN on the other side after printing? Either
#   (a) turn BOTH panels 180 deg in the box, add --led-pixel-mapper=Rotate:180 and swap
#       the ports: the 250 mm ribbon on port 2 -> top panel, port 1 -> bottom panel with a
#       >= 200 mm ribbon; or
#   (b) leave the panels as they are and run two 400 mm ribbons across the box; or
#   (c) re-export with ENC_PI_SIDE=left and reprint A1 and B2.
#
# ================================================================= RENDER  (PythonSCAD)
#   pythonscad --trust-python led_enclosure_p25_2tile.py           GUI, exploded preview
#   ENC_PART=<part> pythonscad --trust-python -o out.stl led_enclosure_p25_2tile.py
#   (PowerShell: $env:ENC_PART='a1'; & "$env:LOCALAPPDATA\PythonSCAD\pythonscad.com"
#    --trust-python -o out.stl led_enclosure_p25_2tile.py)
#     a1 a2 b1 b2         one piece, print orientation
#     bz1 .. bz4 bzplate  bezel corner(s), print orientation
#     plug snaptest stand the small parts
#     export              every printed part -> ./stl/ (old files of this layout replaced)
#     combined            for viewing: ./assembled/enclosure_1x2_assembled .stl (all but the
#                         sheet), _no_panels.stl (pieces + Pi), .3mf (every part a coloured
#                         component of one assembly, parted 0.1 mm). Stood up as on the
#                         wall, front -> -Y.
#                         Slicers keep the layout; Bambu Studio may show the assembly in
#                         one colour (Windows 3D Viewer shows the colours).
#     all                 printed parts in a row (a look, not a plate)
#     assembled | pieces | section | standview | inplace:a1 | none | preview
#   ENC_UPRIGHT=1         assembly views stood up (+Y -> +Z), for --render pictures
#   Settings (env vars; the report shows the result, bad values stop with a message):
#   ENC_LAYOUT=1x2        columns x rows of panels (1x2 is the checked one)
#   ENC_PANEL_DEPTH=14.65 LED face -> insert boss face
#   ENC_CAVITY=40         free depth behind the panels (Pi stack + wiring)
#   ENC_LIP=1.0           LED face -> diffuser sheet. More = softer pixels, but more
#                         halo at the edges: try 1 / 2 / 3 mm spacers under a strip first
#   ENC_DIFFUSER=1|0      0: no sheet, no bezel, no groove
#   ENC_DIFFUSER_T=1.016  sheet thickness (BEFORE YOU PRINT 4)
#   ENC_BZ_RIDGE=0.6      snap ridge height (step 6); ENC_BZ_PRELOAD=0.10 sheet clamp
#   ENC_SEAM=inserts|nuts seam screw anchors
#   ENC_MAX_PIECE=245     longest piece side (<= 247, so pegs + brim still fit the bed)
#   ENC_SIDE_HOLE=left|right|none   side power hole, seen from the FRONT
#   ENC_PLUG_FIT=0.2      hole plug crush-rib interference
#   ENC_PI_SIDE=right|left|none     JIN side seen from the BACK (right = left from front)
#   ENC_PI_ROT=auto|180|0 Pi turn; auto takes the one with the shorter ribbons (by default
#                         180: port 1 faces the top panel, the microSD the box centre)
#   ENC_PI_POS=x,y        force the Pi centre (model frame); ENC_PI_GAP=11 header gap
#   ENC_STAND_TILT=10     table shoe lean-back angle
#
# ================================================================= MODEL FRAME (mm)
# Same as the panel file: seen from the BACK, +X right, +Y up, Z = 0 at the LED face,
# +Z towards the wall. Seams are worked out automatically: the fewest pieces <= the
# max size, clear of every post, and moved until each seam bolt can be turned.

from pythonscad import *
import os, sys, math, re, glob, struct, tempfile, zipfile, datetime
from xml.sax.saxutils import quoteattr

sys.dont_write_bytecode = True                   # no __pycache__ next to the sources
HERE = os.path.dirname(os.path.abspath(globals().get("__file__") or modelpath()))
sys.path.insert(0, HERE)
import led_panel_p25_128x64 as PNL


def fail(msg):
    raise SystemExit("led_enclosure: " + msg)


def env(name, default, choices=None):
    v = os.environ.get(name, default).strip().lower()
    if choices and v not in choices:
        fail("%s=%r -- use one of: %s" % (name, v, " | ".join(choices)))
    return v


def env_f(name, default, lo, hi):
    try:
        v = float(os.environ.get(name, default))
    except ValueError:
        fail("%s must be a number" % name)
    if not lo <= v <= hi:
        fail("%s=%g is outside %g ... %g" % (name, v, lo, hi))
    return v


PART = env("ENC_PART", "preview")
LAYOUT = env("ENC_LAYOUT", "1x2")
if not re.fullmatch(r"[1-4]x[1-4]", LAYOUT):
    fail("ENC_LAYOUT=%r -- use columns x rows, e.g. 1x2" % LAYOUT)

LAYER = 0.2             # print layer height; functional Z faces are snapped to whole layers

# ---------------------------------------------------------------- panel
PANEL_DEPTH = env_f("ENC_PANEL_DEPTH", PNL.DEPTH, 8, 30)   # LED face -> insert boss face (posts
#                       touch there); the 14.65 default was measured to the frame back

# ---------------------------------------------------------------- shell
FIT = 1.0               # panel edge -> wall, each side (absorbs ~0.6 % print shrink)
WALL = 3.0              # side walls
BACK_T = 2.4            # back plate
CAVITY = env_f("ENC_CAVITY", "40", 20, 80)  # panel back face -> back plate
LIP_SET = env_f("ENC_LIP", "1.0", 0.4, 6)   # LED face -> diffuser sheet (rounded to whole layers)
LEAD_IN = 0.4           # inner front edge, guides the panel in (leaves 1.2 mm under the sheet)
CORNER_R = 4.0          # outer vertical corners, plan view
WIN = 0.5               # bezel window edge this far outside the LED area (panel PCB edge)

# ---------------------------------------------------------------- diffuser + bezel
DIFFUSER = env("ENC_DIFFUSER", "1", ("0", "1")) == "1"
DIFF_T = env_f("ENC_DIFFUSER_T", "1.016", 0.3, 3.0)        # 0.04 in sheet
DIFF_OVER = 1.6         # sheet reaches this far onto the wall tops, each side
DIFF_CLR = 0.5          # bezel pocket clearance round the sheet, each side
BZ_SKIN = 1.6           # bezel face in front of the sheet (8 layers)
BZ_CLR = 0.15           # skirt -> outside of the wall
BZ_SKIRT_T = 1.6
BZ_SKIRT_L = 12.0       # skirt reaches this far back over the wall (long = gentle flex)
BZ_RIDGE = env_f("ENC_BZ_RIDGE", "0.6", 0.3, 1.0)          # snap ridge height inside the skirt
BZ_PRELOAD = env_f("ENC_BZ_PRELOAD", "0.10", 0.0, 0.3)     # ridge presses this far into the groove flank
BZ_RIDGE_FLAT = 0.3     # flat crest of the ridge (along Z)
BZ_RAMP = 1.5           # lead-in ramp length per mm of ridge height (34 deg)
BZ_GROOVE_D = 0.75      # groove depth into the wall
BZ_GROOVE_W = 1.2       # groove floor length behind its 45 deg front flank
BZ_RIDGE_END = 8.0      # ridges (and grooves) stop this far before the corner arcs ...
BZ_STOP_CLR = 0.15      # ... the groove 0.15 further: its square end holds the corner in place
BZ_ROOT = 0.4           # 45 deg fillet in the skirt / face corner (stress relief)
BZ_BACK_CH = 0.6        # 45 deg lead on the skirt's inner back edge (pry tool entry)
BZ_JOINT_GAP = 0.4      # gap between neighbouring bezel corners
BZ_JOINT_CH = 0.3       # 45 deg chamfer on the joint edges at the front
BZ_CHAMFER = 0.8        # front outer edge of the bezel
BZ_WIN_CH = 0.4         # front edge of the window
PRY_W, PRY_D = 8.0, 1.0  # pry pocket in the wall at each bezel joint
CHAMFER = 0.4 if DIFFUSER else 1.0   # outer front edge of the box walls

# ---------------------------------------------------------------- posts + panel screws
POST_D = 12.0
NOSE_D = 8.5            # contact face; the panel's insert bosses are 9.5 across
NOSE_H = 1.0            # ... and the rest of the post stays this far off the panel
BORE_D = 8.4            # screw head + 7 mm washer, which floats +-0.7 with the screw; 1.8 mm post wall
SEAT_T = 3.6            # under the washer, nose included (18 layers)
SCREW_CLEAR = 4.6       # +-0.8 mm float (panel position, scan, shrink); the washer still bears >= 0.5
WASHER_OD, WASHER_T = 7.0, 0.5       # ISO 7089 M3 washer under each panel screw
BRIDGE_LAYER = 0.4      # sacrificial bridge stages (2 x 0.2 mm layers each)
PANEL_SCREW_L = 8

# ---------------------------------------------------------------- post bracing
WEB_T = 2.4
WEB_GAP = 2.0           # webs stay this far behind the panel
WEB_REACH = 20.0        # a post this close to a wall is tied to the wall ...
WEB_PAIR = 30.0         # ... otherwise to a neighbour post this close

# ---------------------------------------------------------------- seams
BED = 256.0                                                 # P1S bed
MAX_PIECE = env_f("ENC_MAX_PIECE", "245", 120, BED - 9)     # + 3 mm pegs + 3 mm brim fit the bed
FL_T = 6.0              # flange thickness, each side of a seam
FL_W = 10.0             # flange reach in from the wall / back plate
FL_GAP = 1.0            # flanges start this far behind the panel
JOINT_D = 3.4           # M3 clearance in the - flange
JOINT_SCREW_L = 12
SEAM_FIX = env("ENC_SEAM", "inserts", ("inserts", "nuts"))
INSERT_D, INSERT_L = 4.0, 5.7        # M3 heat-set insert (short), pressed in from the seam face
INSERT_CH = 0.5                      # 45 deg mouth: takes the plastic the insert pushes up
NUT_AF, NUT_DEPTH = 5.5 + 0.1, 3.0   # ENC_SEAM=nuts: M3 nut press fit, 0.6 below the flange face
PEG_R = 3.5             # diamond alignment peg, half-diagonal (self-supporting both ways)
PEG_H = 3.0
PEG_FIT = 0.15          # per face; with 45 deg faces ~0.2 mm of play between pieces
PEG_LEAD = 0.5          # lead-in chamfer on the peg tip
SEAM_RELIEF = 0.5       # 45 deg chamfer on the bed edge of every seam face
CUT_CLEAR = POST_D / 2 + 2.0   # seam plane -> post centre, minimum
SEAM_AVOID = 15.0       # try to keep seams this far from the line where panels meet
KEY_SHORT, KEY_LONG = 18.0, 56.0     # ISO 2936 2.5 mm L-key arms
KEY_MIN_SWING = 75.0    # deg of free swing needed to turn a seam bolt (60 to re-grip a hex)

# ---------------------------------------------------------------- back plate
KEYHOLES = True
KH_HEAD_D = 9.0
KH_SHANK_W = 4.6
KH_SLOT_L = 11.0        # entry centre -> where the screw rests
KH_DEPTH = 5.0          # head channel
KH_ROOF = 2.0
KH_WALL = 3.0

VENT_BACK = True
VENT_W, VENT_L, VENT_PITCH, VENT_ROW_GAP = 4.0, 24.0, 10.0, 8.0
VENT_WALLS = True
WVENT_W, WVENT_PITCH = 3.5, 9.0

CABLE_HOLE = True
CABLE_HOLE_D = 13.0     # passes a 5.5 mm barrel plug with its moulded strain relief
CABLE_X = 0.0           # bottom wall, wanted position; moved off seams / webs if needed
SIDE_HOLE = env("ENC_SIDE_HOLE", "left", ("left", "right", "none"))   # seen from the FRONT
PLUG_FLANGE, PLUG_FL_T = 1.8, 1.2    # hole plug (fits from inside): flange
PLUG_GAP = 0.10         # plug body clearance in the hole ...
PLUG_FIT = env_f("ENC_PLUG_FIT", "0.2", 0.0, 0.5)          # ... crush ribs press in this far

TIE_W, TIE_L, TIE_H = 10.0, 6.0, 5.0         # zip-tie anchor block
TIE_TUNNEL_W, TIE_TUNNEL_H = 5.4, 2.2        # for ties up to 4.8 wide
ADAPTER_STRAP = True    # two anchors to strap a barrel-jack screw-terminal adapter
ADAPTER_L = 26.0        # anchor spacing
MOUNT_BOSSES = []       # [(x, y), ...] extra M3 heat-set bosses on the back plate
MB_D, MB_H, MB_HOLE = 8.0, 6.0, 4.0

LABELS = True
LABEL_SIZE = 9.0
LABEL_H = 0.6

# ---------------------------------------------------------------- Pi Zero 2 W + bonnet
# Adafruit Triple LED Matrix Bonnet (PID 6358): 64.5 x 30.7 mm, holes 58.2 x 23.1 -- the
# Pi Zero pattern. Numbers below are for PI_ROT = 0 (2x20 header towards +Y, microSD end
# towards +X, seen from the back); PI_ROT = 180 turns the whole stack round.
PI_SIDE = env("ENC_PI_SIDE", "right", ("right", "left", "none"))   # JIN side, seen from the BACK
PI_POS = os.environ.get("ENC_PI_POS", "").strip()            # "x,y" forces the centre
if PI_POS and not re.fullmatch(r"-?\d+(\.\d+)?,-?\d+(\.\d+)?", PI_POS):
    fail("ENC_PI_POS=%r -- use x,y in mm (model frame, seen from the back)" % PI_POS)
PI_ROT_SET = env("ENC_PI_ROT", "auto", ("auto", "0", "180"))   # auto: shorter ribbons win
PI_ROT = 0 if PI_ROT_SET == "0" else 180         # final value comes from plan_back()
PI_W, PI_H = 65.0, 30.7          # footprint: Pi Zero 65 x 30, bonnet 64.5 x 30.7
PI_HOLES = [(sx * 29.0, sy * 11.5) for sx in (-1, 1) for sy in (-1, 1)]
PI_BOSS_D, PI_BOSS_H = 6.0, 4.0  # clears the header pin tails under the Pi
PI_HOLE_D = 2.2                  # through the boss and back plate; M2.5 thread cuts its own way
PI_CSK_D = 5.0                   # countersink at the back: flat M2.5 screw if a pilot strips
PI_PCB_T, PI_BONNET_T = 1.0, 1.6
PI_HAT_GAP = env_f("ENC_PI_GAP", "11.0", 5, 20)   # Pi top -> bonnet underside: worst case (standard
#                                  8.5 mm socket); the bonnet's slim header gives ~7.5-9: measure it
PI_PLUG_H = 14.0                 # shroud + mated IDC plug + ribbon over the bonnet
PI_CLEAR = 2.0                   # plan clearance to posts, flanges, keep-outs
PI_SD_EXT, PI_SD_Y = 17.0, 1.9   # microSD: card (15) + fingers past the board end; card centre y
PI_USB_X, PI_USB_DEPTH = -21.5, 18.0         # Pi power micro-USB: x from centre, plug room
PI_PORT = {1: (-13.95, 14.05, -15.35, -6.25),  # bonnet HUB75 ports: x0, x1, y0, y1 from the centre
           2: (-32.55, -4.6, -2.75, 6.35),     # (Adafruit fab print, mirrored: seen from the back)
           3: (3.85, 31.9, -2.75, 6.35)}

# ---------------------------------------------------------------- table stand (two shoes)
STAND_TILT = env_f("ENC_STAND_TILT", "10", 0, 20)   # deg the display leans back
STAND_W = 18.0          # shoe width
STAND_LIFT = 12.0       # bottom wall -> table, for the bottom vents
STAND_TOE, STAND_HEEL = 25.0, 75.0     # base reaches ahead of the bezel / behind the back
STAND_LIP_F = 3.5       # front lip above the bezel's lower edge (stays below the LEDs)
STAND_LIP_B = 30.0      # back rest above the bottom wall
STAND_CLR = 0.4

FN = 48
EPS = 0.01

# ---------------------------------------------------------------- derived
COLS, ROWS = [int(v) for v in LAYOUT.split("x")]
PANEL_CENTRES = [((i - (COLS - 1) / 2) * PNL.PANEL_W, ((ROWS - 1) / 2 - j) * PNL.PANEL_H)
                 for j in range(ROWS) for i in range(COLS)]      # top row first
IX = COLS * PNL.PANEL_W / 2 + FIT            # inside half-sizes
IY = ROWS * PNL.PANEL_H / 2 + FIT
OX, OY = IX + WALL, IY + WALL                # outside half-sizes
WX, WY = COLS * PNL.PANEL_W / 2 + WIN, ROWS * PNL.PANEL_H / 2 + WIN   # bezel window
Z_PB = PANEL_DEPTH                           # panel back face = post contact face
LIP = LAYER * round((Z_PB + LIP_SET) / LAYER) - Z_PB      # LED face -> wall front edge
Z_FRONT = -LIP
Z_BI = Z_PB + LAYER * round(CAVITY / LAYER)  # back plate, inner face
Z_BO = Z_BI + BACK_T                         # back plate, outer face (on the bed)


def zq(z):
    """Nearest layer boundary of the pieces (they print with Z_BO on the bed)."""
    return Z_BO - LAYER * round((Z_BO - z) / LAYER)


Z_FL0 = Z_PB + FL_GAP                        # flanges start here
Z_SEAT = zq(Z_PB + SEAT_T)                   # washer / screw head sits here
BZ_POCKET = LAYER * max(1, math.floor(DIFF_T / LAYER + 1e-6))   # sheet pocket, whole layers
BZ_DELTA = DIFF_T - BZ_POCKET                # sheet stands this far out of the pocket
BZ_O = BZ_CLR + BZ_SKIRT_T                   # bezel overhang past the outside of the walls
Z_BZF = Z_FRONT - BZ_POCKET - BZ_SKIN        # bezel front face
Z_SKIRT_END = Z_FRONT + BZ_SKIRT_L
Z_GF = zq(Z_SKIRT_END - 1.6)                 # groove: 45 deg front flank meets the floor
Z_GB = Z_GF + BZ_GROOVE_W                    # groove back face
# ridge tip (front edge), as built: seated on a nominal sheet it presses BZ_PRELOAD into the flank
Z_RIDGE = Z_GF - BZ_GROOVE_D - BZ_CLR + BZ_RIDGE - BZ_PRELOAD + BZ_DELTA
SHEET_HX, SHEET_HY = IX + DIFF_OVER, IY + DIFF_OVER  # diffuser sheet half-sizes
RL_Y = OY - CORNER_R - BZ_RIDGE_END          # ridge half-length on the +-X walls (runs along Y)
RL_X = OX - CORNER_R - BZ_RIDGE_END          # ... on the +-Y walls (runs along X)

POSTS = [(cx + x, cy + y) for cx, cy in PANEL_CENTRES for x, y in PNL.INSERTS]
PANEL_SEAMS_X = [(i - COLS / 2) * PNL.PANEL_W for i in range(1, COLS)]
PANEL_SEAMS_Y = [(ROWS / 2 - j) * PNL.PANEL_H for j in range(1, ROWS)]
KEEPOUTS = []
for cx, cy in PANEL_CENTRES:
    for x0, x1, y0, y1, z0, z1 in PNL.keepout_boxes():
        KEEPOUTS.append((cx + x0, cx + x1, cy + y0, cy + y1, z0, PANEL_DEPTH + PNL.PLUG_CLEARANCE))

WARNINGS = []
BACK_OBST = []          # back-plate features (x0, x1, y0, y1, z0) for key_swing(), set after plan_back()


def fv(x):
    """Model x (seen from the back) as words seen from the FRONT."""
    if abs(x) < 0.5:
        return "centred"
    return "%.0f mm %s of centre" % (abs(x), "left" if x > 0 else "right")


# ---------------------------------------------------------------- helpers
def box(x0, x1, y0, y1, z0, z1):
    return cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def rrect(hx, hy, r):
    """2D rounded rectangle, centred, half-sizes hx, hy."""
    r = max(min(r, hx - EPS, hy - EPS), EPS)
    return offset(square([2 * (hx - r), 2 * (hy - r)], center=True), r=r, fn=FN)


def stadium(x0, y0, x1, y1, d):
    """2D slot of width d between two centre points."""
    return hull(circle(d=d, fn=FN).translate([x0, y0]), circle(d=d, fn=FN).translate([x1, y1]))


def diamond(r):
    return polygon([[r, 0], [0, r], [-r, 0], [0, -r]])


def xz_prism(shape2d, y0, y1):
    """Extrude a 2D shape drawn in (X, Z) along Y, from y0 to y1."""
    return linear_extrude(shape2d, height=y1 - y0).rotx(90).translate([0, y1, 0])


def ring_frustum(o0, o1, z0, z1):
    """Solid between rounded outlines offset o0 (at z0) and o1 (at z1) from the walls' outside."""
    def sl(o, z):
        return linear_extrude(rrect(OX + o, OY + o, max(CORNER_R + o, 0.5)), height=EPS).translate([0, 0, z])
    return hull(sl(o0, z0), sl(o1, z1))


def along(axis, solid_z):
    """Re-point a solid built along +Z so it runs along +X or +Y. A local +X vertex
    (e.g. of a fn=6 hex or a diamond) ends up pointing along -Z, i.e. up when printed."""
    return solid_z.roty(90) if axis == "x" else solid_z.rotz(90).rotx(-90)


def place(axis, solid, n, u, z):
    """Translate to normal coordinate n, along-seam coordinate u, height z."""
    return solid.translate([n, u, z] if axis == "x" else [u, n, z])


def rect_hits(a, b, m=0.0):
    """Plan rectangles (x0, x1, y0, y1) overlap, with margin m."""
    return a[0] - m < b[1] and b[0] - m < a[1] and a[2] - m < b[3] and b[2] - m < a[3]


def circ_rect_hits(cx, cy, r, rc):
    nx, ny = min(max(cx, rc[0]), rc[1]), min(max(cy, rc[2]), rc[3])
    return (nx - cx) ** 2 + (ny - cy) ** 2 < r * r


def longest_run(flags):
    """Longest circular run of True."""
    if all(flags):
        return len(flags)
    best = run = 0
    for f in flags + flags:
        run = run + 1 if f else 0
        best = max(best, run)
    return min(best, len(flags))


# ---------------------------------------------------------------- post bracing
def make_webs():
    webs, tied, h = [], set(), WEB_T / 2
    for k, (x, y) in enumerate(POSTS):
        dist, side = min((IY - y, "+y"), (y + IY, "-y"), (IX - x, "+x"), (x + IX, "-x"))
        if dist <= WEB_REACH:
            webs.append({"+y": (x - h, x + h, y, IY + EPS), "-y": (x - h, x + h, -IY - EPS, y),
                         "+x": (x, IX + EPS, y - h, y + h), "-x": (-IX - EPS, x, y - h, y + h)}[side])
            continue
        near = [(math.hypot(x2 - x, y2 - y), j) for j, (x2, y2) in enumerate(POSTS) if j != k]
        d, j = min(near)
        if d <= WEB_PAIR and (min(k, j), max(k, j)) not in tied:
            tied.add((min(k, j), max(k, j)))
            x2, y2 = POSTS[j]
            if abs(x2 - x) >= abs(y2 - y):
                webs.append((min(x, x2), max(x, x2), y - h, y + h))
            else:
                webs.append((x - h, x + h, min(y, y2), max(y, y2)))
    return webs


WEBS = make_webs()


# ---------------------------------------------------------------- seams
def choose_cuts(half, coords, seams):
    """Fewest pieces <= MAX_PIECE over [-half, half]; every cut >= CUT_CLEAR from the
    posts (coords), and if at all possible SEAM_AVOID from where two panels meet."""
    n0 = max(1, math.ceil(2 * half / MAX_PIECE - 1e-9))
    for n in range(n0, n0 + 4):
        cuts, prev, ok = [], -half, True
        for k in range(1, n):
            ideal = -half + k * 2 * half / n
            found = None
            for strict in (True, False):
                for i in range(0, 1600):
                    for c in ((ideal + i * 0.25, ideal - i * 0.25) if i else (ideal,)):
                        if c - prev > MAX_PIECE or c < prev + 2 * CUT_CLEAR:
                            continue
                        if all(abs(c - f) >= CUT_CLEAR for f in coords) and \
                                (not strict or all(abs(c - s) >= SEAM_AVOID for s in seams)):
                            found = c
                            break
                    if found is not None:
                        break
                if found is not None:
                    break
            if found is None:
                ok = False
                break
            cuts.append(round(found, 2))
            prev = found
        if ok and half - prev <= MAX_PIECE + 1e-6:
            return cuts
    fail("no seam layout keeps every piece <= ENC_MAX_PIECE = %g mm and clear of the posts" % MAX_PIECE)


CUTS_X = choose_cuts(OX, [x for x, _ in POSTS], PANEL_SEAMS_X)
CUTS_Y = choose_cuts(OY, [y for _, y in POSTS], PANEL_SEAMS_Y)


def flange_boxes(axis, c, side):
    """Plan/Z boxes of the flange on one side (-1 / +1) of the seam."""
    a0, a1 = (c - FL_T, c) if side < 0 else (c, c + FL_T)
    if axis == "x":
        return [(a0, a1, IY - FL_W, IY + EPS, Z_FL0, Z_BI + EPS),
                (a0, a1, -IY - EPS, -IY + FL_W, Z_FL0, Z_BI + EPS),
                (a0, a1, -IY, IY, Z_BI - FL_W, Z_BI + EPS)]
    return [(IX - FL_W, IX + EPS, a0, a1, Z_FL0, Z_BI + EPS),
            (-IX - EPS, -IX + FL_W, a0, a1, Z_FL0, Z_BI + EPS),
            (-IX, IX, a0, a1, Z_BI - FL_W, Z_BI + EPS)]


def all_flanges():
    return [b for a, cuts in (("x", CUTS_X), ("y", CUTS_Y)) for c in cuts
            for b in flange_boxes(a, c, -1) + flange_boxes(a, c, 1)]


def seam_clear(axis, c, u, reach, peg=False):
    """Is a bolt (through both flanges) or a peg (just round the seam face) at along-seam
    coordinate u clear of posts, webs and other seams?"""
    other = CUTS_Y if axis == "x" else CUTS_X
    if any(abs(u - c2) < FL_T + 5.0 for c2 in other):
        return False
    lo, hi = (c - PEG_H - 0.4 - 1.5, c + 0.5 + 1.5) if peg else (c - FL_T - reach, c + FL_T + reach)
    zone = (lo, hi, u - reach, u + reach) if axis == "x" else (u - reach, u + reach, lo, hi)
    for px, py in POSTS:
        if circ_rect_hits(px, py, POST_D / 2, zone):
            return False
    return not any(rect_hits(w, zone) for w in WEBS)


def key_swing(axis, c, u, z, kr=1.6, flanges=None):
    """Largest free swing (deg) of a 2.5 mm L-key in the head of a seam bolt at (u, z), with
    only the pieces in place, box on its back, front open (assembly step 2). Tries the short
    arm and the long arm in the socket; the key turns in the plane across the bolt."""
    n_h = c - FL_T - 3.0                     # top of the M3 socket head
    bx, by = (n_h, u) if axis == "x" else (u, n_h)
    posts = [(px, py) for px, py in POSTS if math.hypot(px - bx, py - by) < 100]
    webs = [w for w in WEBS if rect_hits(w, (bx - 100, bx + 100, by - 100, by + 100))]

    def pt(n, uu, zz):
        return (n, uu, zz) if axis == "x" else (uu, n, zz)

    flanges = ALL_FLANGES if flanges is None else flanges
    obst = [b for b in BACK_OBST if rect_hits(b[:4], (bx - 100, bx + 100, by - 100, by + 100))]

    def hit(p, r=kr):
        x, y, zz = p
        if zz > Z_BI - r:
            return True                      # back plate
        if zz > Z_FRONT and (abs(x) > IX - r or abs(y) > IY - r):
            return True                      # walls (the front is open in step 1)
        if zz > Z_PB - r:
            for px, py in posts:
                if (x - px) ** 2 + (y - py) ** 2 < (POST_D / 2 + r) ** 2:
                    return True
        if zz > Z_PB + WEB_GAP - r:
            for w in webs:
                if w[0] - r < x < w[1] + r and w[2] - r < y < w[3] + r:
                    return True
        for b in flanges:
            if b[0] - r < x < b[1] + r and b[2] - r < y < b[3] + r and b[4] - r < zz < b[5] + r:
                return True
        for b in obst:                       # anchors, keyhole blocks, bosses, labels
            if zz > b[4] - r and b[0] - r < x < b[1] + r and b[2] - r < y < b[3] + r:
                return True
        return False

    best = 0.0
    for arm, swing in ((KEY_SHORT, KEY_LONG), (KEY_LONG, KEY_SHORT)):
        if any(hit(pt(n_h - t, u, z)) for t in [2 + 2.0 * k for k in range(int((arm - 2) / 2) + 1)]):
            continue
        ne = n_h - arm
        free = []
        for k in range(72):
            a = math.radians(5 * k)
            ca, sa = math.cos(a), math.sin(a)
            free.append(not any(hit(pt(ne, u + t * ca, z + t * sa))
                                for t in [3 + 2.5 * m for m in range(int((swing - 3) / 2.5) + 1)]))
        run = longest_run(free)
        best = max(best, 360.0 if run == len(free) else max(0, run - 1) * 5.0)
    return best


def refine_cut(axis, k):
    """Slide a seam (from where choose_cuts put it) until the two bolts in its wall flanges
    near the front can be turned with an L-key (a post right behind a bolt head pins the key),
    and if possible clear of the wanted bottom power-hole position."""
    cuts = CUTS_X if axis == "x" else CUTS_Y
    edge = OX if axis == "x" else OY
    coords = [p[0] if axis == "x" else p[1] for p in POSTS]
    seams = PANEL_SEAMS_X if axis == "x" else PANEL_SEAMS_Y
    half = IY if axis == "x" else IX
    u_wall, z_lo = half - FL_W / 2, zq(Z_FL0 + 5.0)
    c0 = cuts[k]
    lo = cuts[k - 1] if k else -edge
    hi = cuts[k + 1] if k + 1 < len(cuts) else edge

    def turnable(c):
        cuts[k] = c
        fl = all_flanges()
        return all(key_swing(axis, c, s * u_wall, z_lo, 2.4, fl) >= KEY_MIN_SWING
                   for s in (-1, 1) if seam_clear(axis, c, s * u_wall, 4.0))
    for strict in (True, False):
        for i in range(0, 121):
            for c in ((c0 + i * 0.5, c0 - i * 0.5) if i else (c0,)):
                if c - lo > MAX_PIECE or hi - c > MAX_PIECE or min(c - lo, hi - c) < 2 * CUT_CLEAR:
                    continue
                if any(abs(c - f) < CUT_CLEAR for f in coords) or \
                        (strict and any(abs(c - p) < SEAM_AVOID for p in seams)) or \
                        (strict and axis == "x" and CABLE_HOLE and
                         abs(c - CABLE_X) < FL_T + CABLE_HOLE_D / 2 + 4):   # keep the bottom hole where wanted
                    continue
                if turnable(c):
                    cuts[k] = round(c, 2)
                    return
    cuts[k] = c0
    WARNINGS.append("seam %s=%.1f: no position lets an L-key turn its front wall bolts" % (axis, c0))


for _k in range(len(CUTS_X)):
    refine_cut("x", _k)
for _k in range(len(CUTS_Y)):
    refine_cut("y", _k)
SEAMS = [("x", c, k) for k, c in enumerate(CUTS_X)] + [("y", c, k) for k, c in enumerate(CUTS_Y)]
ALL_FLANGES = all_flanges()
XE = [-OX - 5] + CUTS_X + [OX + 5]           # piece cell edges
YE = [-OY - 5] + CUTS_Y + [OY + 5]
NPX, NPY = len(XE) - 1, len(YE) - 1


def piece_name(i, j):
    if NPY == 1:
        return "%d" % (i + 1)
    return "%s%d" % ("ABCDEFGH"[NPY - 1 - j], i + 1)   # row A at the top (+Y)


PIECES = [(i, j) for j in range(NPY - 1, -1, -1) for i in range(NPX)]


def seam_features(axis, c):
    """Bolts [(u, z)] and pegs [(u, z)] for one seam. Per seam half: a bolt in the wall
    flange near the front, two in the back-plate band; one wall peg, one back-plate peg.
    Every bolt has to be turnable with an ordinary 2.5 mm L-key."""
    half = IY if axis == "x" else IX
    u_wall = half - FL_W / 2
    z_lo, z_hi = zq(Z_FL0 + 5.0), zq(Z_BI - FL_W / 2)
    bolts, pegs = [], []
    for s in (-1, 1):
        if seam_clear(axis, c, s * u_wall, 4.0):
            bolts.append((s * u_wall, z_lo))
        for t in [0.5 - 0.05 * k for k in range(8)]:          # half way out, walking inwards
            u = s * half * t
            if seam_clear(axis, c, u, 4.0) and key_swing(axis, c, u, z_hi) >= KEY_MIN_SWING:
                bolts.append((u, z_hi))
                break
        for k in range(40):                                    # near the wall, walking inwards
            u = s * (half - 22.0 - 2.5 * k)
            if abs(u) < half * 0.5 + 15:
                break
            if seam_clear(axis, c, u, 4.0) and key_swing(axis, c, u, z_hi) >= KEY_MIN_SWING:
                bolts.append((u, z_hi))
                break
        if seam_clear(axis, c, s * u_wall, PEG_R + 1.5, peg=True) and \
                (z_hi - z_lo) / 2 >= PEG_R + PEG_FIT + INSERT_D / 2 + INSERT_CH + 1.0:
            pegs.append((s * u_wall, zq((z_lo + z_hi) / 2)))
        for u in (s * 50.0, s * 40.0, s * 60.0, s * 30.0, s * 70.0):
            if seam_clear(axis, c, u, PEG_R + 1.5, peg=True) and \
                    all(abs(u - bu) >= PEG_R + 7 for bu, bz in bolts if bz == z_hi):
                pegs.append((u, z_hi))
                break
    if len(bolts) < 6:
        WARNINGS.append("seam %s=%.1f has only %d bolts" % (axis, c, len(bolts)))
    if len(pegs) < 4:
        WARNINGS.append("seam %s=%.1f has only %d alignment pegs" % (axis, c, len(pegs)))
    return bolts, pegs


SEAM_FEATS = {(a, k): seam_features(a, c) for a, c, k in SEAMS}


# ---------------------------------------------------------------- bezel joints (needed by the body)
def bz_joints(half):
    n = max(1, math.ceil(2 * (half + BZ_O) / MAX_PIECE - 1e-9))
    return [round(-(half + BZ_O) + k * 2 * (half + BZ_O) / n, 2) for k in range(1, n)]


BZ_JX, BZ_JY = bz_joints(OX), bz_joints(OY)


# ---------------------------------------------------------------- back-plate layout
def clear_spot(x, y, hx, hy, items, m):
    r = (x - hx, x + hx, y - hy, y + hy)
    if abs(x) + hx > IX - 4 or abs(y) + hy > IY - 4:
        return False
    for it in items:
        if it[0] == "c" and circ_rect_hits(it[1], it[2], it[3] + m, r):
            return False
        if it[0] == "r" and rect_hits(it[1], r, m):
            return False
        if it[0] == "k" and rect_hits(it[1], r, 0.0):     # keep-out with its clearance built in
            return False
    return True


def clear_rect(r, items, m):
    return clear_spot((r[0] + r[1]) / 2, (r[2] + r[3]) / 2, (r[1] - r[0]) / 2, (r[3] - r[2]) / 2, items, m)


def base_keepaway():
    items = [("c", x, y, POST_D / 2) for x, y in POSTS] + [("r", w) for w in WEBS]
    for c in CUTS_X:
        items.append(("r", (c - FL_T, c + FL_T, -OY, OY)))
    for c in CUTS_Y:
        items.append(("r", (-OX, OX, c - FL_T, c + FL_T)))
    return items


def keyhole_rect(x, y):
    hw = KH_HEAD_D / 2 + KH_WALL
    return (x - hw, x + hw, y - KH_SLOT_L - hw, y + hw)


def pi_rect(r, cx, cy, rot=None):
    """A Pi-local rectangle (PI_ROT = 0 numbers) placed at the Pi centre."""
    if (PI_ROT if rot is None else rot) == 180:
        r = (-r[1], -r[0], -r[3], -r[2])
    return (cx + r[0], cx + r[1], cy + r[2], cy + r[3])


def pi_zones(cx, cy, rot=None):
    """Plan boxes the Pi + bonnet need: boards, microSD in / out, power plug."""
    loc = [(-PI_W / 2, PI_W / 2, -PI_H / 2, PI_H / 2),
           (PI_W / 2, PI_W / 2 + PI_SD_EXT, PI_SD_Y - 7, PI_SD_Y + 7),
           (PI_USB_X - 6, PI_USB_X + 6, -PI_H / 2 - PI_USB_DEPTH, -PI_H / 2)]
    return [pi_rect(r, cx, cy, rot) for r in loc]


def pi_port_centre(k, cx, cy, rot=None):
    r = pi_rect(PI_PORT[k], cx, cy, rot)
    return (r[0] + r[1]) / 2, (r[2] + r[3]) / 2


def jin_targets():
    """[(port, (x, y) of that panel's JIN)]: port 1 -> top panel, port 2 -> next ..."""
    idc = PNL.IDC_RIGHT if PI_SIDE == "right" else PNL.IDC_LEFT
    return [(k + 1, (cx + idc["x"], cy + idc["y"])) for k, (cx, cy) in enumerate(PANEL_CENTRES[:3])]


def bolt_heads():
    """Plan boxes of the seam screw heads, which stand proud of the - side flanges."""
    out = []
    for axis, c, k in SEAMS:
        for u, z in SEAM_FEATS[(axis, k)][0]:
            n0, n1 = c - FL_T - 4.0, c - FL_T
            out.append(("r", (n0, n1, u - 3.5, u + 3.5) if axis == "x" else (u - 3.5, u + 3.5, n0, n1)))
    return out


def bolt_paths():
    """Keep-outs along each back-plate seam bolt: room for the screw going in and for the
    L-key's socket arm (the wall bolts are far from the back plate)."""
    out = []
    for axis, c, k in SEAMS:
        for u, z in SEAM_FEATS[(axis, k)][0]:
            if z < Z_BI - 15:
                continue
            n0, n1 = c - FL_T - KEY_SHORT - 4.0, c - FL_T
            out.append(("k", (n0, n1, u - 3.5, u + 3.5) if axis == "x" else (u - 3.5, u + 3.5, n0, n1)))
    return out


def plan_back():
    items = base_keepaway() + bolt_paths() + [("c", x, y, MB_D / 2) for x, y in MOUNT_BOSSES]
    keyholes = []
    if KEYHOLES:
        ky = IY * 0.55 if ROWS == 1 else IY - 45.0
        for s in (-1, 1):
            for dx in [0.0] + [d * t for d in range(4, 120, 4) for t in (1, -1)]:
                x = s * (OX * 0.72 + dx)
                kr = keyhole_rect(x, ky)
                if clear_rect(kr, items, 4.0):
                    keyholes.append((x, ky))
                    items.append(("r", kr))
                    break
    cable = None
    if CABLE_HOLE:
        for dx in [0.0] + [d * t for d in range(2, 200, 2) for t in (1, -1)]:
            x = CABLE_X + dx
            if abs(x) > IX - 20:
                continue
            if any(abs(x - c) < FL_T + CABLE_HOLE_D / 2 + 4 for c in CUTS_X):
                continue
            if any(w[0] - 3 < x + CABLE_HOLE_D / 2 + PLUG_FLANGE and x - CABLE_HOLE_D / 2 - PLUG_FLANGE < w[1] + 3
                   and w[2] < -IY + 1 for w in WEBS):
                continue
            spot = next(((x, -IY + oy) for oy in (16, 13, 19, 22, 11)          # strain-relief anchor
                         if clear_spot(x, -IY + oy, TIE_L / 2, TIE_W / 2, items, 3.0)), None)
            if spot is None:
                continue
            cable, c_anchor = x, spot
            break
    anchors = []                                  # (x, y, tunnel axis)
    runs = []                                     # cable corridors kept free
    if cable is not None:
        ax, ay = c_anchor
        anchors.append((ax, ay, "x"))
        items.append(("r", (ax - TIE_L / 2, ax + TIE_L / 2, ay - TIE_W / 2, ay + TIE_W / 2)))
        runs.append(("r", (cable - 12, cable + 12, -IY, -IY + 30)))
    side = None                                   # (sign of x, y): hole low in a side wall
    if SIDE_HOLE in ("left", "right"):
        sx = 1 if SIDE_HOLE == "left" else -1     # front-left is +X (model is seen from the back)
        r = CABLE_HOLE_D / 2
        for dy in range(0, 120, 2):
            y = -IY + r + 9.5 + dy
            zr = (IX - 26, IX + 1, y - r - 3, y + r + 3) if sx > 0 else (-IX - 1, -IX + 26, y - r - 3, y + r + 3)
            if any(circ_rect_hits(px, py, POST_D / 2, zr) for px, py in POSTS) or \
                    any(rect_hits(w, zr) for w in WEBS) or \
                    any(abs(y - c) < FL_T + r + 4 for c in CUTS_Y):
                continue
            ax = sx * (IX - 16)
            if not clear_spot(ax, y, TIE_W / 2, TIE_L / 2, items, 3.0):
                continue
            side = (sx, y)
            anchors.append((ax, y, "y"))
            items.append(("r", (ax - TIE_W / 2, ax + TIE_W / 2, y - TIE_L / 2, y + TIE_L / 2)))
            ex = sx * IX
            runs.append(("r", (min(ex, ex - sx * 30), max(ex, ex - sx * 30), y - 12, y + 12)))
            break
    strap = None                                  # barrel-jack adapter strap, near the power holes
    if ADAPTER_STRAP and (cable is not None or side is not None):
        tx = (cable if cable is not None else 0.0) * 0.5 + (side[0] * IX * 0.5 if side else 0.0)
        ty = -IY + 30
        cands = sorted((math.hypot(x - tx, y - ty), x, y) for x in range(-int(IX), int(IX), 2)
                       for y in range(int(-IY + 10), int(-IY + 90), 2))
        for _, x, y in cands:
            r = (x - TIE_W / 2 - 4, x + ADAPTER_L + TIE_W / 2 + 4, y - 10, y + 10)
            if clear_rect(r, items + runs, 2.0):
                strap = (float(x), float(y))
                anchors += [(x, y, "y"), (x + ADAPTER_L, y, "y")]
                items.append(("r", r))
                break
    pi, pi_rot = None, PI_ROT                     # Pi + bonnet centre and turn
    if PI_SIDE in ("left", "right"):
        if PI_POS:
            pi = tuple(float(v) for v in PI_POS.split(","))
            obs = list(items) + runs + [("r", kb[:4]) for kb in KEEPOUTS] + bolt_heads()
            if not all(clear_rect(r, obs, PI_CLEAR) for r in pi_zones(pi[0], pi[1], pi_rot)):
                WARNINGS.append("ENC_PI_POS=%s: the Pi + bonnet leave the box or overlap a keyhole, "
                                "power hole, anchor, strap, connector keep-out or seam screw" % PI_POS)
        else:
            obs = list(items) + runs + [("r", kb[:4]) for kb in KEEPOUTS] + bolt_heads()
            targets = jin_targets()
            best = None
            for rot in ((180, 0) if PI_ROT_SET == "auto" else (PI_ROT,)):
                def cost(x, y):
                    return sum(math.hypot(pi_port_centre(k, x, y, rot)[0] - tx,
                                          pi_port_centre(k, x, y, rot)[1] - ty) for k, (tx, ty) in targets)
                cands = sorted((cost(x, y), x, y) for x in range(-int(IX), int(IX) + 1, 2)
                               for y in range(-int(IY), int(IY) + 1, 2))
                for c, x, y in cands:
                    if all(clear_rect(r, obs, PI_CLEAR) for r in pi_zones(x, y, rot)):
                        if best is None or c < best[0] - 1.0:
                            best = (c, (float(x), float(y)), rot)
                        break
            if best is not None:
                pi, pi_rot = best[1], best[2]
        if pi is None:
            WARNINGS.append("no room found for the Pi + bonnet")
    pi_items = []
    if pi is not None:
        pi_items = [("r", r) for r in pi_zones(pi[0], pi[1], pi_rot)]
        items += pi_items
    for i, j in PIECES:                           # two per piece, either side of centre
        cx = (max(XE[i], -IX) + min(XE[i + 1], IX)) / 2
        cy = (max(YE[j], -IY) + min(YE[j + 1], IY)) / 2
        hy = (min(YE[j + 1], IY) - max(YE[j], -IY)) / 2
        for y in (cy - 0.3 * hy, cy + 0.3 * hy):
            for dx in [0.0] + [d * t for d in range(3, 60, 3) for t in (1, -1)]:
                if clear_spot(cx + dx, y, TIE_W / 2, TIE_L / 2, items, 6.0):
                    anchors.append((cx + dx, y, "y"))
                    items.append(("r", (cx + dx - TIE_W / 2, cx + dx + TIE_W / 2, y - TIE_L / 2, y + TIE_L / 2)))
                    break
    labels = {}
    if LABELS:
        for i, j in PIECES:
            cx = (max(XE[i], -IX) + min(XE[i + 1], IX)) / 2
            cy = (max(YE[j], -IY) + min(YE[j + 1], IY)) / 2
            hx, hy = LABEL_SIZE * 1.3, LABEL_SIZE * 1.2
            for dx, dy in [(0, 0)] + [(a * t, b * t) for t in range(4, 80, 4)
                                      for a, b in ((0, 1), (0, -1), (1, 0), (-1, 0))]:
                if clear_spot(cx + dx, cy + dy, hx, hy, items, 3.0):
                    labels[(i, j)] = (cx + dx, cy + dy)
                    items.append(("r", (cx + dx - hx, cx + dx + hx, cy + dy - hy, cy + dy + hy)))
                    break
    if pi_items:                     # vents may run under the Pi (cooling), not into bosses
        items = [it for it in items if it not in pi_items]
        items += [("c", pi[0] + hx, pi[1] + hy, PI_BOSS_D / 2) for hx, hy in PI_HOLES]   # symmetric
    vents = []
    if VENT_BACK:
        field = IY - 8.0
        nrow = max(1, int((2 * field + VENT_ROW_GAP) // (VENT_L + VENT_ROW_GAP)))
        span = nrow * VENT_L + (nrow - 1) * VENT_ROW_GAP
        rows = [-span / 2 + VENT_L / 2 + r * (VENT_L + VENT_ROW_GAP) for r in range(nrow)]
        ncol = int((2 * IX - 16) // VENT_PITCH)
        cols = [(k - (ncol - 1) / 2) * VENT_PITCH for k in range(ncol)]
        for y in rows:
            for x in cols:
                if clear_spot(x, y, VENT_W / 2, VENT_L / 2, items, 3.0):
                    vents.append((x, y))
    return keyholes, cable, side, strap, anchors, labels, vents, pi, pi_rot


KEYHOLE_POS, CABLE_POS, SIDE_POS, STRAP_POS, ANCHORS, LABEL_POS, BACK_VENTS, PI_XY, PI_ROT = plan_back()
if KEYHOLES and len(KEYHOLE_POS) < 2:
    WARNINGS.append("only %d wall keyholes could be placed" % len(KEYHOLE_POS))
if CABLE_HOLE and CABLE_POS is None:
    WARNINGS.append("the bottom power hole could not be placed")
if SIDE_HOLE in ("left", "right") and SIDE_POS is None:
    WARNINGS.append("the side power hole could not be placed")


def back_obstacles():
    """Everything standing on the back plate that an L-key could hit."""
    out = []
    for x, y, ax in ANCHORS:
        hx, hy = (TIE_L / 2, TIE_W / 2) if ax == "x" else (TIE_W / 2, TIE_L / 2)
        out.append((x - hx, x + hx, y - hy, y + hy, Z_BI - TIE_H))
    for x, y in KEYHOLE_POS:
        out.append(keyhole_rect(x, y) + (Z_BI - KH_DEPTH - KH_ROOF,))
    if PI_XY is not None:
        for hx, hy in PI_HOLES:
            x, y = PI_XY[0] + hx, PI_XY[1] + hy
            out.append((x - PI_BOSS_D / 2, x + PI_BOSS_D / 2, y - PI_BOSS_D / 2, y + PI_BOSS_D / 2, Z_BI - PI_BOSS_H))
    for x, y in MOUNT_BOSSES:
        out.append((x - MB_D / 2, x + MB_D / 2, y - MB_D / 2, y + MB_D / 2, Z_BI - MB_H))
    for x, y in LABEL_POS.values():
        out.append((x - LABEL_SIZE * 1.3, x + LABEL_SIZE * 1.3, y - LABEL_SIZE * 1.2, y + LABEL_SIZE * 1.2,
                    Z_BI - LABEL_H))
    return out


BACK_OBST = back_obstacles()
SEAM_SWING = {(a, k, u, z): key_swing(a, c, u, z) for a, c, k in SEAMS for u, z in SEAM_FEATS[(a, k)][0]}


def wall_vent_xs(bottom):
    """X positions of the vent slots in the top (bottom=False) / bottom wall."""
    xs, n = [], int((2 * IX - 20) // WVENT_PITCH)
    for k in range(n):
        x = (k - (n - 1) / 2) * WVENT_PITCH
        if abs(x) > IX - 10:
            continue
        if any(abs(x - c) < FL_T + 4 for c in CUTS_X):
            continue
        wall_webs = [w for w in WEBS if (w[2] < -IY + 1 if bottom else w[3] > IY - 1)]
        if any(w[0] - 3 < x + WVENT_W / 2 and x - WVENT_W / 2 < w[1] + 3 for w in wall_webs):
            continue
        if bottom and CABLE_POS is not None and \
                abs(x - CABLE_POS) < CABLE_HOLE_D / 2 + PLUG_FLANGE + 5:
            continue
        xs.append(x)
    return xs


# ---------------------------------------------------------------- body
def shell():
    outer = hull(linear_extrude(rrect(OX - CHAMFER, OY - CHAMFER, CORNER_R - CHAMFER), height=EPS)
                 .translate([0, 0, Z_FRONT]),
                 linear_extrude(rrect(OX, OY, CORNER_R), height=Z_BO - Z_FRONT - CHAMFER)
                 .translate([0, 0, Z_FRONT + CHAMFER]))
    inner = box(-IX, IX, -IY, IY, Z_FRONT - 1, Z_BI)
    lead = hull(box(-IX - LEAD_IN, IX + LEAD_IN, -IY - LEAD_IN, IY + LEAD_IN, Z_FRONT - 1, Z_FRONT),
                box(-IX, IX, -IY, IY, Z_FRONT + LEAD_IN, Z_FRONT + LEAD_IN + EPS))
    return outer - inner - lead


def posts():
    out = []
    for x, y in POSTS:
        out.append(cylinder(d=POST_D, h=Z_BI - Z_PB - NOSE_H + EPS, fn=FN)
                   .translate([x, y, Z_PB + NOSE_H]))
        out.append(cylinder(d=NOSE_D, h=NOSE_H + EPS, fn=FN).translate([x, y, Z_PB]))
    for w in WEBS:
        out.append(box(w[0], w[1], w[2], w[3], Z_PB + WEB_GAP, Z_BI + EPS))
    return out


def post_bores():
    """Screw bore, open at the back; two bridge stages make the seat print clean."""
    out = []
    for x, y in POSTS:
        out.append(cylinder(d=BORE_D, h=Z_BO + 1 - Z_SEAT, fn=FN).translate([x, y, Z_SEAT]))
        out.append(box(x - BORE_D / 2, x + BORE_D / 2, y - SCREW_CLEAR / 2, y + SCREW_CLEAR / 2,
                       Z_SEAT - BRIDGE_LAYER, Z_SEAT + EPS))
        out.append(box(x - SCREW_CLEAR / 2, x + SCREW_CLEAR / 2, y - SCREW_CLEAR / 2,
                       y + SCREW_CLEAR / 2, Z_SEAT - 2 * BRIDGE_LAYER, Z_SEAT - BRIDGE_LAYER + EPS))
        out.append(cylinder(d=SCREW_CLEAR, h=SEAT_T + 2, fn=FN).translate([x, y, Z_PB - 1]))
    return out


def keyhole_parts():
    pos, cut = [], []
    for x, y in KEYHOLE_POS:
        kr = keyhole_rect(x, y)
        z0 = Z_BI - KH_DEPTH - KH_ROOF
        pos.append(linear_extrude(offset(square([kr[1] - kr[0] - 6, kr[3] - kr[2] - 6], center=True),
                                         r=3, fn=FN), height=Z_BI + EPS - z0)
                   .translate([(kr[0] + kr[1]) / 2, (kr[2] + kr[3]) / 2, z0]))
        ye = y - KH_SLOT_L
        cut.append(cylinder(d=KH_HEAD_D, h=Z_BO + 1 - (Z_BI - KH_DEPTH), fn=FN)
                   .translate([x, ye, Z_BI - KH_DEPTH]))
        cut.append(linear_extrude(stadium(x, ye, x, y, KH_SHANK_W), height=Z_BO + 1 - Z_BI + EPS)
                   .translate([0, 0, Z_BI - EPS]))
        cut.append(linear_extrude(stadium(x, ye, x, y, KH_HEAD_D), height=KH_DEPTH + EPS)
                   .translate([0, 0, Z_BI - KH_DEPTH]))
    return pos, cut


def anchor_parts():
    pos, cut = [], []
    for x, y, ax in ANCHORS:
        hx, hy = (TIE_L / 2, TIE_W / 2) if ax == "x" else (TIE_W / 2, TIE_L / 2)
        pos.append(box(x - hx, x + hx, y - hy, y + hy, Z_BI - TIE_H, Z_BI + EPS))
        tw = TIE_TUNNEL_W / 2
        if ax == "x":
            cut.append(box(x - hx - 1, x + hx + 1, y - tw, y + tw, Z_BI - TIE_TUNNEL_H, Z_BI + EPS))
        else:
            cut.append(box(x - tw, x + tw, y - hy - 1, y + hy + 1, Z_BI - TIE_TUNNEL_H, Z_BI + EPS))
    for x, y in MOUNT_BOSSES:
        pos.append(cylinder(d=MB_D, h=MB_H + EPS, fn=FN).translate([x, y, Z_BI - MB_H]))
        cut.append(cylinder(d=MB_HOLE, h=MB_H, fn=FN).translate([x, y, Z_BI - MB_H - 1]))
    return pos, cut


def label_parts():
    out = []
    for (i, j), (x, y) in LABEL_POS.items():
        try:
            t = text(piece_name(i, j), size=LABEL_SIZE, halign="center", valign="center")
        except Exception as ex:                  # no font: arrow only
            WARNINGS.append("label text skipped (%s)" % ex)
            t = None
        s = LABEL_SIZE
        arrow = polygon([[-s * 0.35, s * 0.55], [s * 0.35, s * 0.55], [0, s * 1.05]])
        shape = arrow if t is None else (t.translate([0, -s * 0.15]) | arrow)
        # mirrored, so it reads right when you look into the tub from the front
        out.append(linear_extrude(shape.mirror([1, 0, 0]), height=LABEL_H + EPS)
                   .translate([x, y, Z_BI - LABEL_H]))
    return out


def tear2d(r):
    """Round hole with a 45 deg roof; apex towards -Z (2D -y) = up in print."""
    k = r / math.sqrt(2)
    return circle(r=r, fn=FN) | polygon([[-k, -k], [k, -k], [0, -r * math.sqrt(2)]])


CABLE_ZC = zq(Z_BI - CABLE_HOLE_D / 2 - 3.0)    # power holes: centre height


def vent_cuts():
    out = []
    for x, y in BACK_VENTS:
        out.append(linear_extrude(stadium(x, y - (VENT_L - VENT_W) / 2, x, y + (VENT_L - VENT_W) / 2,
                                          VENT_W), height=BACK_T + 2).translate([0, 0, Z_BI - 1]))
    if VENT_WALLS:
        z0, z1 = Z_PB + 6.0 + WVENT_W / 2, Z_BI - 4.0 - WVENT_W / 2
        for bottom in (False, True):
            y0, y1 = (-OY - 1, -IY + 1) if bottom else (IY - 1, OY + 1)
            slots = [stadium(x, z0, x, z1, WVENT_W) for x in wall_vent_xs(bottom)]
            if slots:
                out.append(xz_prism(union(*slots), y0, y1))
    zc = CABLE_ZC
    if CABLE_POS is not None:                    # bottom wall, hole axis along Y
        out.append(xz_prism(tear2d(CABLE_HOLE_D / 2).translate([CABLE_POS, zc]), -OY - 1, -IY + 1))
    if SIDE_POS is not None:                     # side wall, hole axis along X
        sx, yc = SIDE_POS
        x0 = IX - 1 if sx > 0 else -OX - 1
        out.append(linear_extrude(tear2d(CABLE_HOLE_D / 2).translate([yc, zc]), height=WALL + 2)
                   .rotx(90).rotz(90).translate([x0, 0, 0]))     # 2D (u, v) -> (Y, Z)
    return out


def pi_parts():
    """Standoff bosses on the back plate (+) and their pilot holes (-), open at the back."""
    pos, cut = [], []
    if PI_XY is None:
        return pos, cut
    for hx, hy in PI_HOLES:
        x, y = PI_XY[0] + hx, PI_XY[1] + hy
        pos.append(cylinder(d=PI_BOSS_D, h=PI_BOSS_H + EPS, fn=FN).translate([x, y, Z_BI - PI_BOSS_H]))
        cut.append(cylinder(d=PI_HOLE_D, h=PI_BOSS_H + BACK_T + 2, fn=24)
                   .translate([x, y, Z_BI - PI_BOSS_H - 1]))
        cut.append(cylinder(d1=PI_HOLE_D, d2=PI_CSK_D, h=(PI_CSK_D - PI_HOLE_D) / 2 + EPS, fn=24)
                   .translate([x, y, Z_BO - (PI_CSK_D - PI_HOLE_D) / 2]))   # 90 deg countersink
    return pos, cut


def snap_cuts():
    """Groove round the outside of the walls: four straight lengths with a 45 deg front
    flank. They stop short of the corners, so each bezel corner is held in both directions.
    Plus a pry pocket under the skirt end at every bezel joint."""
    g = BZ_GROOVE_D

    def prof(o):
        return polygon([[o - g, Z_GF], [o - g, Z_GB], [o + 1, Z_GB], [o + 1, Z_GF - g - 1], [o, Z_GF - g]])
    gl_y, gl_x = RL_Y + BZ_STOP_CLR, RL_X + BZ_STOP_CLR
    gx = xz_prism(prof(OX), -gl_y, gl_y)                 # +X wall, runs along Y
    gy = xz_prism(prof(OY), -gl_x, gl_x).rotz(90)        # +Y wall, runs along X
    out = [gx, gx.mirror([1, 0, 0]), gy, gy.mirror([0, 1, 0])]
    z0, z1 = Z_SKIRT_END - 2.0, Z_SKIRT_END + 3.0

    def pry(o):
        return polygon([[o - PRY_D, z0], [o - PRY_D, z1], [o + 1, z1], [o + 1, z0 - PRY_D - 1]])
    for j in BZ_JY:                                      # joints on the side walls
        p = xz_prism(pry(OX), j - PRY_W / 2, j + PRY_W / 2)
        out += [p, p.mirror([1, 0, 0])]
    for j in BZ_JX:                                      # joints on the top / bottom walls
        p = xz_prism(pry(OY), -j - PRY_W / 2, -j + PRY_W / 2).rotz(90)
        out += [p, p.mirror([0, 1, 0])]
    return out


def body():
    kpos, kcut = keyhole_parts()
    apos, acut = anchor_parts()
    ppos, pcut = pi_parts()
    pos = [shell()] + posts() + kpos + apos + ppos + label_parts()
    cut = post_bores() + kcut + acut + pcut + vent_cuts()
    if DIFFUSER:
        cut += snap_cuts()
    return union(*pos), cut


BODY_POS, BODY_CUT = body()


# ---------------------------------------------------------------- pieces
def seam_cutters(axis, c, bolts):
    out = []
    for u, z in bolts:
        out.append(place(axis, along(axis, cylinder(d=JOINT_D, h=FL_T + 1, fn=24)), c - FL_T - 1, u, z))
        if SEAM_FIX == "inserts":       # heat-set insert, pressed in from the seam face
            out.append(place(axis, along(axis, cylinder(d=INSERT_D, h=FL_T + 1, fn=24)), c - EPS, u, z))
            mouth = cylinder(d1=INSERT_D + 2 * INSERT_CH, d2=INSERT_D, h=INSERT_CH + EPS, fn=24)
            out.append(place(axis, along(axis, mouth), c - EPS, u, z))   # room for the melt lip
        else:                           # nut trap, opening on the inside face of the + flange
            out.append(place(axis, along(axis, cylinder(d=JOINT_D, h=FL_T + 1, fn=24)), c - EPS, u, z))
            nut = along(axis, cylinder(d=NUT_AF / math.cos(math.radians(30)), h=NUT_DEPTH + 1, fn=6))
            out.append(place(axis, nut, c + FL_T - NUT_DEPTH, u, z))
    return out


def peg_solid(axis, c, u, z, grow, length, base):
    """Diamond peg (or pocket, grown by 'grow' per face) pointing from the seam face towards
    -n: tip at c - length, reaching back to c + base. Every face is 45 deg in print."""
    r = PEG_R + grow * math.sqrt(2)
    lead = min(PEG_LEAD, length / 2)
    body_z = hull(linear_extrude(diamond(r - lead), height=EPS),
                  linear_extrude(diamond(r), height=length + base - lead).translate([0, 0, lead]))
    return place(axis, along(axis, body_z), c - length, u, z)


def piece_pegs(i, j):
    """[(axis, side, u, z)] of the pegs (side +1) and pockets (side -1) of a piece."""
    x0, x1, y0, y1 = XE[i], XE[i + 1], YE[j], YE[j + 1]
    out = []
    for axis, c, k in SEAMS:
        lo, hi = (x0, x1) if axis == "x" else (y0, y1)
        ulo, uhi = (y0, y1) if axis == "x" else (x0, x1)
        side = -1 if abs(hi - c) < 1e-6 else (1 if abs(lo - c) < 1e-6 else 0)
        if side == 0:
            continue
        for u, z in SEAM_FEATS[(axis, k)][1]:
            if ulo <= u < uhi:
                out.append((axis, c, side, u, z))
    return out


def piece(i, j):
    x0, x1, y0, y1 = XE[i], XE[i + 1], YE[j], YE[j + 1]
    add, cuts, pegs = [BODY_POS], list(BODY_CUT), []
    for axis, c, k in SEAMS:
        lo, hi = (x0, x1) if axis == "x" else (y0, y1)
        side = -1 if abs(hi - c) < 1e-6 else (1 if abs(lo - c) < 1e-6 else 0)
        if side == 0:
            continue
        add += [box(*b) for b in flange_boxes(axis, c, side)]
        cuts += seam_cutters(axis, c, SEAM_FEATS[(axis, k)][0])
        relief = xz_prism(diamond(SEAM_RELIEF).translate([c, Z_BO]), -max(OX, OY) - 10, max(OX, OY) + 10)
        cuts.append(relief if axis == "x" else relief.rotz(90))   # bed edge: no elephant foot in the joint
    for axis, c, side, u, z in piece_pegs(i, j):
        if side > 0:      # peg sticks out of the + piece into the - piece
            pegs.append(peg_solid(axis, c, u, z, 0.0, PEG_H, 0.5))
        else:
            cuts.append(peg_solid(axis, c, u, z, PEG_FIT, PEG_H + 0.4, EPS))
    solid = intersection(union(*add), box(x0, x1, y0, y1, Z_FRONT - 1, Z_BO + 1))
    if pegs:
        solid = solid | union(*pegs)
    return difference(solid, *cuts)


def piece_extent(i, j):
    """Plan box of a piece in the model frame, pegs included."""
    x0, x1 = max(XE[i], -OX), min(XE[i + 1], OX)
    y0, y1 = max(YE[j], -OY), min(YE[j + 1], OY)
    for axis, c, side, u, z in piece_pegs(i, j):
        if side > 0:
            if axis == "x":
                x0 = min(x0, c - PEG_H)
            else:
                y0 = min(y0, c - PEG_H)
    return x0, x1, y0, y1


def piece_centre(i, j):
    return ((max(XE[i], -OX) + min(XE[i + 1], OX)) / 2,
            (max(YE[j], -OY) + min(YE[j + 1], OY)) / 2)


def printable(i, j):
    """Back plate on the bed, centred on the origin."""
    cx, cy = piece_centre(i, j)
    return piece(i, j).rotx(180).translate([-cx, cy, Z_BO])


def panels():
    return union(*[PNL.build_panel().translate([cx, cy, 0]) for cx, cy in PANEL_CENTRES])


# ---------------------------------------------------------------- bezel + diffuser
def ridge_x(o, half_len):
    """Snap ridge on the inside of the skirt of the +X side (skirt inner face at x = o):
    45 deg holding face at the front, flat crest, 34 deg lead-in ramp at the back."""
    R = BZ_RIDGE
    z_end = min(Z_RIDGE + BZ_RIDGE_FLAT + BZ_RAMP * R, Z_SKIRT_END - BZ_BACK_CH - 0.1)
    prof = polygon([[o + EPS, Z_RIDGE - R], [o - R, Z_RIDGE], [o - R, Z_RIDGE + BZ_RIDGE_FLAT],
                    [o + EPS, z_end]])
    return xz_prism(prof, -half_len, half_len)


def bezel_ring():
    """The whole bezel in the model frame, before it is cut into printable lengths."""
    ro = CORNER_R + BZ_O
    outer = rrect(OX + BZ_O, OY + BZ_O, ro)
    front = linear_extrude(outer - square([2 * WX, 2 * WY], center=True),
                           height=BZ_POCKET + BZ_SKIN).translate([0, 0, Z_BZF])
    pocket = box(-SHEET_HX - DIFF_CLR, SHEET_HX + DIFF_CLR, -SHEET_HY - DIFF_CLR, SHEET_HY + DIFF_CLR,
                 Z_FRONT - BZ_POCKET, Z_SKIRT_END + 1)   # also squares the skirt's inner corners
    si = rrect(OX + BZ_CLR, OY + BZ_CLR, CORNER_R + BZ_CLR)                # skirt inside
    skirt = linear_extrude(outer - si, height=BZ_SKIRT_L + EPS).translate([0, 0, Z_FRONT - EPS])
    root = difference(linear_extrude(si, height=BZ_ROOT).translate([0, 0, Z_FRONT]),
                      ring_frustum(BZ_CLR - BZ_ROOT, BZ_CLR, Z_FRONT - EPS, Z_FRONT + BZ_ROOT))
    rx = ridge_x(OX + BZ_CLR, RL_Y)
    ry = ridge_x(OY + BZ_CLR, RL_X).rotz(90)               # same profile along the +Y side
    ridges = [rx, rx.mirror([1, 0, 0]), ry, ry.mirror([0, 1, 0])]
    chamf = hull(linear_extrude(rrect(OX + BZ_O - BZ_CHAMFER, OY + BZ_O - BZ_CHAMFER, ro - BZ_CHAMFER),
                                height=EPS).translate([0, 0, Z_BZF]),
                 linear_extrude(outer, height=Z_SKIRT_END + 1 - Z_BZF - BZ_CHAMFER)
                 .translate([0, 0, Z_BZF + BZ_CHAMFER]))
    back_ch = ring_frustum(BZ_CLR, BZ_CLR + BZ_BACK_CH + 1, Z_SKIRT_END - BZ_BACK_CH, Z_SKIRT_END + 1)
    win_ch = hull(box(-WX - BZ_WIN_CH - 1, WX + BZ_WIN_CH + 1, -WY - BZ_WIN_CH - 1, WY + BZ_WIN_CH + 1,
                      Z_BZF - 1, Z_BZF - 1 + EPS),
                  box(-WX, WX, -WY, WY, Z_BZF + BZ_WIN_CH, Z_BZF + BZ_WIN_CH + EPS))
    jc = BZ_JOINT_GAP / 2 + BZ_JOINT_CH
    joints = [xz_prism(diamond(jc).translate([j, Z_BZF]), -OY - 10, OY + 10) for j in BZ_JX] + \
             [xz_prism(diamond(jc).translate([j, Z_BZF]), -OX - 10, OX + 10).rotz(90) for j in BZ_JY]
    return difference(intersection(union(front, skirt, root, *ridges), chamf),
                      pocket, back_ch, win_ch, *joints)


BZE_X = [-OX - 10] + BZ_JX + [OX + 10]
BZE_Y = [-OY - 10] + BZ_JY + [OY + 10]
BZ_CELLS = [(i, j) for j in range(len(BZE_Y) - 2, -1, -1) for i in range(len(BZE_X) - 1)
            if i in (0, len(BZE_X) - 2) or j in (0, len(BZE_Y) - 2)] if DIFFUSER else []
BZ_NAMES = {("bz%d" % (n + 1)): c for n, c in enumerate(BZ_CELLS)}
_BZ_RING = []


def bezel_piece(i, j):
    if not _BZ_RING:
        _BZ_RING.append(bezel_ring())
    g = BZ_JOINT_GAP / 2
    return intersection(_BZ_RING[0], box(BZE_X[i] + g, BZE_X[i + 1] - g, BZE_Y[j] + g, BZE_Y[j + 1] - g,
                                         Z_BZF - 1, Z_SKIRT_END + 1))


def bezel_extent(i, j):
    """Plan box (x0, x1, y0, y1) of one bezel piece."""
    e = OX + BZ_O, OY + BZ_O
    g = BZ_JOINT_GAP / 2
    return (max(BZE_X[i] + g, -e[0]), min(BZE_X[i + 1] - g, e[0]),
            max(BZE_Y[j] + g, -e[1]), min(BZE_Y[j + 1] - g, e[1]))


def printable_bezel(i, j):
    """Face down on the bed (the bezel front is its lowest Z already)."""
    x0, x1, y0, y1 = bezel_extent(i, j)
    return bezel_piece(i, j).translate([-(x0 + x1) / 2, -(y0 + y1) / 2, -Z_BZF])


BZ_NEST = 7.5            # bezel plate: the L corners nest this far apart


def bezel_plate():
    """All bezel corners on one plate, nested diagonally (square boxes, 4 corners only)."""
    e = OX + BZ_O
    out = []
    for k, (name, (i, j)) in enumerate(sorted(BZ_NAMES.items())):
        x0, x1, y0, y1 = bezel_extent(i, j)
        sx, sy = (1 if x0 + x1 > 0 else -1), (1 if y0 + y1 > 0 else -1)
        ang = {(-1, -1): 0, (1, -1): -90, (1, 1): 180, (-1, 1): 90}[(sx, sy)]
        out.append(bezel_piece(i, j).translate([0, 0, -Z_BZF]).rotz(ang)
                   .translate([e + k * BZ_NEST, e + k * BZ_NEST, 0]))
    span = (max(BZE_X[1], BZE_Y[1]) + e) + 3 * BZ_NEST
    return union(*out).translate([-span / 2, -span / 2, 0])


def sheet():
    return box(-SHEET_HX, SHEET_HX, -SHEET_HY, SHEET_HY, Z_FRONT - DIFF_T, Z_FRONT)


SNAP_L = 40.0            # snap test: wall and bezel this far along each side of a corner
SNAP_H = LAYER * math.ceil((Z_GB - Z_FRONT + 4.0) / LAYER)


def snap_test():
    """One box corner, 40 mm each way, with the real groove and corner stops, plus the
    matching bezel corner. Same profile, skirt, layer phase and print orientation as the
    real parts (the wall prints front up like the pieces, the bezel face down)."""
    x0, y0 = OX - SNAP_L, OY - SNAP_L
    zt = Z_FRONT + SNAP_H
    region = box(x0, OX + 1, y0, OY + 1, Z_FRONT - 1, zt)
    wall = difference(intersection(shell(), region), *snap_cuts())
    foot = union(box(x0, IX + EPS, IY - 10, IY + EPS, zt - 2, zt),
                 box(IX - 10, IX + EPS, y0, IY + EPS, zt - 2, zt))
    wall = wall | intersection(foot, region)
    strip = intersection(bezel_ring(), box(x0, OX + 5, y0, OY + 5, Z_BZF - 1, Z_SKIRT_END + 1))
    return union(wall.rotx(180).translate([-(OX - SNAP_L / 2), OY + 2 - 0, zt]),
                 strip.translate([-(OX - SNAP_L / 2), -(OY + BZ_O) - 3, -Z_BZF]))


def hole_plug():
    """Closes the power hole you do not use. Fits from INSIDE: flange on the inner wall
    face, body flush with the outside; four crush ribs hold it."""
    r = CABLE_HOLE_D / 2
    t = tear2d(r)
    ribs = [square([0.8, PLUG_FIT + PLUG_GAP + 0.6], center=True)
            .translate([0, r - 0.3 + (PLUG_FIT + PLUG_GAP + 0.6) / 2 - PLUG_GAP - 0.3]).rotz(a)
            for a in (60, -60, 120, -120)]               # on the round part, clear of the point
    body2 = offset(t, delta=-PLUG_GAP) | union(*ribs)
    return (linear_extrude(offset(t, r=PLUG_FLANGE, fn=FN), height=PLUG_FL_T) |
            linear_extrude(body2, height=PLUG_FL_T + WALL))


def stand_profile():
    """Side profile of one table shoe in (u, v): u towards the back, v up, table at v = 0.
    The box drops into it and leans back STAND_TILT; it rests on its own bottom wall."""
    th = math.radians(STAND_TILT)

    def w(z, y):
        return (z * math.cos(th) + y * math.sin(th), -z * math.sin(th) + y * math.cos(th))
    c = STAND_CLR
    yb = -OY - (BZ_O if DIFFUSER else 0.0)          # lowest outer edge at the front
    zf = (Z_BZF if DIFFUSER else Z_FRONT) - c
    zs = (Z_SKIRT_END + 1.0) if DIFFUSER else Z_FRONT + 1.0
    tf, tb, tfl, tbase = 3.0, 4.0, 3.0, 4.0
    model = [(zf - tf, yb - c - tfl), (Z_BO + c + tb, yb - c - tfl), (Z_BO + c + tb, -OY + STAND_LIP_B),
             (Z_BO + c, -OY + STAND_LIP_B), (Z_BO + c, -OY), (zs, -OY), (zs, yb - c), (zf, yb - c),
             (zf, yb + STAND_LIP_F), (zf - tf, yb + STAND_LIP_F)]
    pts = [w(*p) for p in model]
    v0 = w(Z_BO, -OY)[1] - STAND_LIFT
    pts = [(u, v - v0) for u, v in pts]
    pf, pb = pts[0], pts[1]
    u_toe, u_heel = min(p[0] for p in pts) - STAND_TOE, pb[0] + STAND_HEEL
    base = [(u_toe, 0), (u_heel, 0), (u_heel, tbase), pb, pf, (u_toe, tbase)]
    return union(polygon([list(p) for p in pts]), polygon([list(p) for p in base])), v0


STAND_X = OX - 40.0      # shoe centres, from the middle


def stand_shoe():
    """One shoe, lying on its side for printing (print two)."""
    return linear_extrude(stand_profile()[0], height=STAND_W)


def pi_model():
    """Pi Zero 2 W + bonnet with the three ribbon plugs in -- reference only, not printed."""
    if PI_XY is None:
        return None
    z0 = Z_BI - PI_BOSS_H                        # Pi underside
    z1 = z0 - PI_PCB_T                           # Pi component side
    z2 = z1 - PI_HAT_GAP                         # bonnet underside
    z3 = z2 - PI_BONNET_T                        # bonnet top
    parts = [box(-32.5, 32.5, -15.0, 15.0, z1, z0),
             box(-32.25, 32.25, -15.35, 15.35, z3, z2),
             box(-25.4, 25.4, 8.96, 14.04, z2, z1)]                  # 2x20 header stack
    for hx, hy in PI_HOLES:
        parts.append(cylinder(d=4.5, h=PI_HAT_GAP, fn=6).translate([hx, hy, z2]))
    for x0, x1, y0, y1 in PI_PORT.values():
        parts.append(box(x0, x1, y0, y1, z3 - PI_PLUG_H, z3 + EPS))
    return union(*parts).rotz(PI_ROT).translate([PI_XY[0], PI_XY[1], 0])


# ---------------------------------------------------------------- report
REPORT = []


def report():
    def line(k, v=""):
        REPORT.append("  %-32s %s" % (k, v))
    REPORT.append("led_enclosure_p25_2tile  layout %s (%d x %d panels)   [seen from the FRONT unless noted]"
                  % (LAYOUT, COLS, ROWS))
    line("LED area", "%.0f x %.0f mm, %d x %d px" % (COLS * PNL.PANEL_W, ROWS * PNL.PANEL_H,
                                                     COLS * 128, ROWS * 64))
    line("box outside", "%.1f x %.1f x %.1f mm deep" % (2 * OX, 2 * OY, Z_BO - Z_FRONT))
    if DIFFUSER:
        line("  over the bezel", "%.1f x %.1f x %.1f mm" % (2 * (OX + BZ_O), 2 * (OY + BZ_O), Z_BO - Z_BZF))
    line("panel depth / free cavity", "%.2f / %.1f mm (panel edge -> wall %.1f each side)"
         % (PANEL_DEPTH, Z_BI - Z_PB, FIT))
    line("LED face -> diffuser sheet" if DIFFUSER else "LED face -> wall front edge",
         "%.2f mm (ENC_LIP, whole layers)" % LIP)
    line("seams", "X %s / Y %s (model frame)" % (", ".join("%.2f" % c for c in CUTS_X) or "-",
                                                 ", ".join("%.2f" % c for c in CUTS_Y) or "-"))
    for i, j in PIECES:
        x0, x1, y0, y1 = piece_extent(i, j)
        npg = sum(1 for p in piece_pegs(i, j) if p[2] > 0)
        line("piece %s" % piece_name(i, j), "%.1f x %.1f x %.1f mm on the bed (%d pegs)"
             % (x1 - x0, y1 - y0, Z_BO - Z_FRONT, npg))
        if max(x1 - x0, y1 - y0) > BED - 6:
            WARNINGS.append("piece %s is %.0f mm long: more than the %.0f mm bed less a 3 mm brim"
                            % (piece_name(i, j), max(x1 - x0, y1 - y0), BED))
    if LAYOUT != "1x2":
        WARNINGS.append("layout %s: only 1x2 is fully checked (ribbon lengths assume one panel per "
                        "port; check the Pi position and the bezel corners by eye)" % LAYOUT)
    reach = Z_SEAT + WASHER_T - PANEL_SCREW_L
    line("panel screws", "%d x M3 x %d socket head + %d washers %g x %g; %.1f mm into each insert"
         % (len(POSTS), PANEL_SCREW_L, len(POSTS), WASHER_OD, WASHER_T, Z_PB - reach))
    if Z_PB - reach > PNL.INSERT_DEPTH:
        WARNINGS.append("M3 x %d reaches %.1f mm into inserts assumed %.1f deep"
                        % (PANEL_SCREW_L, Z_PB - reach, PNL.INSERT_DEPTH))
    nb = sum(len(SEAM_FEATS[(a, k)][0]) for a, _, k in SEAMS)
    fix = ("%d M3 heat-set inserts (M3 x %g long, %.1f mm hole)" % (nb, INSERT_L, INSERT_D)) \
        if SEAM_FIX == "inserts" else \
        ("%d M3 nuts (ISO 4032, not nyloc): press each into its pocket and hold it with a "
         "fingertip while the screw starts" % nb)
    line("seam screws", "%d x M3 x %d socket head + %s" % (nb, JOINT_SCREW_L, fix))
    if SEAM_SWING:
        sw = min(SEAM_SWING.values())
        line("  L-key swing, worst bolt", "%.0f deg (2.5 mm key, 56/18 mm arms, box on its back)" % sw)
        if sw < KEY_MIN_SWING:
            WARNINGS.append("a seam bolt has only %.0f deg of key swing (want >= %.0f)" % (sw, KEY_MIN_SWING))
    line("  alignment pegs", "%d diamond pegs" % sum(len(SEAM_FEATS[(a, k)][1]) for a, _, k in SEAMS))
    line("keyholes", "%d: wall screw shank <= %.1f, head <= %.1f wide and <= 3.5 tall"
         % (len(KEYHOLE_POS), KH_SHANK_W - 0.1, KH_HEAD_D - 0.5))
    if len(KEYHOLE_POS) == 2:
        (xa, ya), (xb, _) = KEYHOLE_POS
        line("  wall screws", "%.1f mm apart, %.1f mm below the top edge, centred"
             % (abs(xb - xa), OY - ya))
        line("  set each screw head", "%.1f-%.1f mm off the wall (head underside)"
             % (BACK_T + 0.2, BACK_T + KH_DEPTH - 3.5))
    line("driver for the panel screws", "shaft >= %.0f mm, <= %.1f mm thick"
         % (math.ceil((Z_BO - Z_SEAT + 5) / 5) * 5, BORE_D - 0.5))
    if CABLE_POS is not None:
        line("power hole, bottom", "%.0f mm, %s, piece %s" % (CABLE_HOLE_D, fv(CABLE_POS), piece_at(CABLE_POS, -OY)))
    else:
        line("power hole, bottom", "none")
    if SIDE_POS is not None:
        line("power hole, side", "%s wall, centre %.1f mm above the bottom"
             % ("left" if SIDE_POS[0] > 0 else "right", SIDE_POS[1] + OY))
    else:
        line("power hole, side", "none")
    if STRAP_POS is not None:
        line("barrel-adapter strap", "2 anchors %.0f mm apart near the power holes" % ADAPTER_L)
    line("zip-tie anchors / vents", "%d / %d back + %d wall"
         % (len(ANCHORS), len(BACK_VENTS), len(wall_vent_xs(False)) + len(wall_vent_xs(True))))
    if PI_XY is not None:
        px, py = PI_XY
        line("Pi + bonnet", "%s, %.0f mm %s centre, piece %s; 2x20 header %s"
             % (fv(px), abs(py), "below" if py < 0 else "above", piece_at(px, py),
                "down" if PI_ROT == 180 else "up"))
        line("  microSD", "slides out towards the %s, %.0f mm free"
             % ("centre" if (PI_ROT == 180) == (px > 0) else "side wall", PI_SD_EXT))
        line("  JIN side", "%s seen from the front (ENC_PI_SIDE=%s, seen from the back)"
             % ("left" if PI_SIDE == "right" else "right", PI_SIDE))
        for k, (tx, ty) in jin_targets():
            qx, qy = pi_port_centre(k, px, py)
            d = math.hypot(qx - tx, qy - ty)
            routed = abs(qx - tx) + abs(qy - ty) + 50          # along x and y, plus two folds
            std = [n for n in (150, 200, 250, 300, 400, 500) if n >= routed + 30] or [600]
            line("  port %d -> %s panel JIN" % (k, ["top", "2nd", "3rd"][k - 1]),
                 "%.0f mm apart, ~%.0f mm routed: ribbon %d mm or longer" % (d, routed, std[0]))
        gap = Z_BI - Z_PB - (PI_BOSS_H + PI_PCB_T + PI_HAT_GAP + PI_BONNET_T + PI_PLUG_H)
        line("  room over the ribbon plugs", "%.1f mm to the panel back (with a %.1f mm header gap)"
             % (gap, PI_HAT_GAP))
        if gap < 3:
            WARNINGS.append("Pi stack leaves %.1f mm to the panels -- raise ENC_CAVITY" % gap)
        for r in pi_zones(px, py):
            for x, y in POSTS:
                if circ_rect_hits(x, y, POST_D / 2, r):
                    WARNINGS.append("Pi hits the post at (%.1f, %.1f)" % (x, y))
            if any(rect_hits(w, r) for w in WEBS):
                WARNINGS.append("Pi hits a post web")
            for kb in KEEPOUTS:
                if rect_hits(kb[:4], r):
                    WARNINGS.append("Pi sits over a panel connector keep-out")
            for b in ALL_FLANGES:
                if rect_hits(b[:4], r):
                    WARNINGS.append("Pi hits a seam flange")
    if DIFFUSER:
        line("diffuser sheet", "%.1f x %.1f mm (+0 / -0.4), %.3f thick"
             % (2 * SHEET_HX, 2 * SHEET_HY, DIFF_T))
        line("bezel", "%d corners, %.2f mm face, %.1f mm skirt"
             % (len(BZ_CELLS), OX + BZ_O - WX, BZ_SKIRT_L))
        bite = BZ_RIDGE - BZ_CLR
        L = Z_RIDGE - Z_FRONT
        strain = 1.5 * BZ_SKIRT_T * bite / L ** 2 * 100
        line("  snap", "ridge %.2f, flexes %.2f to go on, presses %.2f into the groove (%.1f%% skirt strain:"
             " print the bezel in PETG)" % (BZ_RIDGE, bite, BZ_PRELOAD, strain))
        t_hi = DIFF_T + bite - BZ_PRELOAD - 0.2
        line("  sheet thickness that works", ("%.2f-%.2f mm (clamped, ridge >= 0.2 engaged); outside "
             "that set ENC_DIFFUSER_T" % (BZ_POCKET, t_hi)) if t_hi >= BZ_POCKET else "none (ridge too low)")
        if bite - BZ_PRELOAD < 0.25 - 1e-6:
            WARNINGS.append("snap: ridge %.2f leaves only %.2f mm of hold -- raise ENC_BZ_RIDGE"
                            % (BZ_RIDGE, bite - BZ_PRELOAD))
        if bite > BZ_GROOVE_D - 0.1:
            WARNINGS.append("snap: ridge %.2f is too tall for the %.2f groove (max %.2f)"
                            % (BZ_RIDGE, BZ_GROOVE_D, BZ_GROOVE_D - 0.1 + BZ_CLR))
        if strain > 1.6:
            WARNINGS.append("snap: %.1f%% skirt strain -- too stiff even for PETG; lower ENC_BZ_RIDGE" % strain)
        for name, (i, j) in BZ_NAMES.items():
            x0, x1, y0, y1 = bezel_extent(i, j)
            line("  %s" % name, "%.1f x %.1f x %.1f mm" % (x1 - x0, y1 - y0, Z_SKIRT_END - Z_BZF))
    line("table shoes (optional)", "2, centres %.0f mm in from each side, %.0f deg lean back"
         % (OX - STAND_X, STAND_TILT))
    if DIFFUSER and not 0.5 <= LIP <= 3.5:
        WARNINGS.append("LED -> sheet gap %.2f mm: outside 0.5-3.5 (edge pixels shaded / sheet on LEDs)" % LIP)
    # clashes with what the panel needs left empty
    for kb in KEEPOUTS:
        r = kb[:4]
        for x, y in POSTS:
            if circ_rect_hits(x, y, POST_D / 2, r):
                WARNINGS.append("post at (%.1f, %.1f) hits a connector keep-out" % (x, y))
        for w in WEBS:
            if rect_hits(w, r) and kb[5] > Z_PB + WEB_GAP:
                WARNINGS.append("web %s hits a connector keep-out" % (w,))
        for b in ALL_FLANGES:
            if rect_hits(b[:4], r) and b[4] < kb[5] and kb[4] < b[5]:
                WARNINGS.append("a seam flange hits a connector keep-out")
    if CAVITY < PNL.PLUG_CLEARANCE + 3:
        WARNINGS.append("CAVITY %.1f leaves no room for plugs (need >= %.0f)" % (CAVITY, PNL.PLUG_CLEARANCE + 3))
    for wmsg in sorted(set(WARNINGS)):
        REPORT.append("  !! " + wmsg)
    print("\n".join(REPORT))


def piece_at(x, y):
    for i, j in PIECES:
        if XE[i] <= x < XE[i + 1] and YE[j] <= y < YE[j + 1]:
            return piece_name(i, j)
    return "- (outside the box)"


report()

# ---------------------------------------------------------------- output
COLOURS = ["#4a6f96", "#c8862f", "#5f9a5f", "#9a5f8a", "#8a8a3a", "#3a8a8a"]
BEZEL_COLOUR, SHEET_COLOUR, PI_COLOUR, PANEL_COLOUR = "#1e1e1e", "#e8eef2", "#3c8d40", "#2b2b2b"
STAND_COLOUR = "#555555"


def assembly(explode, with_front=True, gap=0.0):
    """[(name, solid, colour)] for the assembly. explode spreads the pieces and pulls the
    panels, sheet and bezel out of the front; gap parts the pieces by that much."""
    def spread(x, y):
        return [explode * (x / max(OX, 1)) + math.copysign(gap / 2, x),
                explode * (y / max(OY, 1)) + math.copysign(gap / 2, y), 0]
    out = []
    for n, (i, j) in enumerate(PIECES):
        e = spread(*piece_centre(i, j))
        out.append(("Piece " + piece_name(i, j).upper(), piece(i, j).translate(e), COLOURS[n % len(COLOURS)]))
    pm = pi_model()
    if pm is not None:
        cell = [(i, j) for i, j in PIECES if XE[i] <= PI_XY[0] < XE[i + 1] and YE[j] <= PI_XY[1] < YE[j + 1]]
        e = spread(*piece_centre(*cell[0])) if cell else [0, 0, 0]
        out.append(("Pi Zero 2 W + bonnet (reference)", pm.translate(e), PI_COLOUR))
    if with_front:
        out.append(("LED panels", panels().translate([0, 0, -4 * explode]), PANEL_COLOUR))
        if DIFFUSER:
            out.append(("Diffuser sheet", sheet().translate([0, 0, -6 * explode]), SHEET_COLOUR))   # on the wall tops
            for name, (i, j) in BZ_NAMES.items():
                x0, x1, y0, y1 = bezel_extent(i, j)
                e = spread((x0 + x1) / 2, (y0 + y1) / 2)
                out.append(("Bezel " + name[2:],      # sits on the sheet, BZ_DELTA proud of its model place
                            bezel_piece(i, j).translate([e[0], e[1], -BZ_DELTA - 8 * explode]), BEZEL_COLOUR))
    return out


def scene_parts(explode, with_panels=True):
    """[(solid, colour)] for the assembly; explode spreads pieces and pulls panels out."""
    out = [(s, c) for _, s, c in assembly(explode, with_panels)]
    if os.environ.get("ENC_UPRIGHT") == "1":     # stood up (+Y -> +Z), for pictures
        out = [(s.rotx(90), c) for s, c in out]
    return out


def scene(explode, with_panels=True):
    return [s.color(c) for s, c in scene_parts(explode, with_panels)]


def on_display(s):
    """Stand the assembly up as it hangs: +Y up, LED face toward -Y, bottom on z=0."""
    return s.rotx(90).rotz(180).translate([0, -(Z_FRONT + Z_BO) / 2, OY + (BZ_O if DIFFUSER else 0)])


def stand_scene():
    """The assembly leaning back in its two shoes (world: +Y up, +Z back, table at y = 0)."""
    v0 = stand_profile()[1]
    out = [(s.rotx(STAND_TILT).translate([0, -v0, 0]), c) for _, s, c in assembly(0)]
    for sx in (-1, 1):
        shoe = stand_shoe().roty(90).mirror([0, 0, 1]).translate([sx * STAND_X - STAND_W / 2, 0, 0])
        out.append((shoe, STAND_COLOUR))
    return out


def read_stl(fn):
    """Triangles [(a, b, c)] from an ASCII or binary STL."""
    with open(fn, "rb") as f:
        data = f.read()
    if data[:5] == b"solid" and b"facet" in data[:1000]:
        vs = [tuple(float(t) for t in ln.split()[1:4])
              for ln in data.decode("ascii", "replace").splitlines()
              if ln.lstrip().startswith("vertex")]
        return [tuple(vs[k:k + 3]) for k in range(0, len(vs) - 2, 3)]
    n = struct.unpack_from("<I", data, 80)[0]
    tris = []
    for k in range(n):
        f = struct.unpack_from("<12f", data, 84 + 50 * k)
        tris.append((f[3:6], f[6:9], f[9:12]))
    return tris


def write_stl(fn, tris):
    """Binary STL. Pieces stay separate shells (parted 0.1 mm), so the seams survive."""
    with open(fn, "wb") as f:
        f.write(b"P2.5 2-tile LED enclosure, assembled view".ljust(80, b" "))
        f.write(struct.pack("<I", len(tris)))
        for a, b, c in tris:
            u = [b[k] - a[k] for k in range(3)]
            v = [c[k] - a[k] for k in range(3)]
            nx, ny, nz = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2],
                          u[0] * v[1] - u[1] * v[0])
            ln = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
            f.write(struct.pack("<12fH", nx / ln, ny / ln, nz / ln, *a, *b, *c, 0))


def write_3mf(fn, parts, title="assembly"):
    """3MF: one mesh object per (name, colour, triangles), coloured by base material, all
    held by ONE parent object made of components -- slicers then keep the layout instead of
    dropping every part onto the bed."""
    mats, objs, comps = [], [], []
    for k, (nm, col, tris) in enumerate(parts):
        index, verts, faces = {}, [], []
        for t in tris:
            ids = []
            for p in t:
                key = (round(p[0], 4), round(p[1], 4), round(p[2], 4))
                if key not in index:
                    index[key] = len(verts)
                    verts.append(key)
                ids.append(index[key])
            if len(set(ids)) == 3:
                faces.append(ids)
        oid = k + 2
        mats.append('<base name=%s displaycolor="%s"/>' % (quoteattr(nm), (col + "FF")[:9].upper()))
        objs.append('<object id="%d" type="model" name=%s pid="1" pindex="%d"><mesh><vertices>%s'
                    '</vertices><triangles>%s</triangles></mesh></object>' % (
                        oid, quoteattr(nm), k,
                        "".join('<vertex x="%.4f" y="%.4f" z="%.4f"/>' % v for v in verts),
                        "".join('<triangle v1="%d" v2="%d" v3="%d"/>' % tuple(f) for f in faces)))
        comps.append('<component objectid="%d"/>' % oid)
    pid = len(parts) + 2
    objs.append('<object id="%d" type="model" name=%s><components>%s</components></object>'
                % (pid, quoteattr(title), "".join(comps)))
    model = ('<?xml version="1.0" encoding="UTF-8"?>\n'
             '<model unit="millimeter" xml:lang="en-US" '
             'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><resources>'
             '<basematerials id="1">%s</basematerials>%s</resources><build><item objectid="%d"/>'
             '</build></model>' % ("".join(mats), "".join(objs), pid))

    def put(z, name, data):                     # fixed time stamp: same input, same file
        z.writestr(zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0)), data, zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(fn, "w", zipfile.ZIP_DEFLATED) as z:
        put(z, "[Content_Types].xml",
                   '<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.'
                   'openxmlformats.org/package/2006/content-types"><Default Extension="rels" '
                   'ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                   '<Default Extension="model" ContentType="application/vnd.ms-package.'
                   '3dmanufacturing-3dmodel+xml"/></Types>')
        put(z, "_rels/.rels",
                   '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.'
                   'openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/'
                   '3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/'
                   '2013/01/3dmodel"/></Relationships>')
        put(z, "3D/3dmodel.model", model)


by_name = {piece_name(i, j).lower(): (i, j) for i, j in PIECES}


def printed_parts():
    """[(file tag, solid in print orientation, footprint w, copies)] of everything to print."""
    out = []
    for i, j in PIECES:
        x0, x1, y0, y1 = piece_extent(i, j)
        out.append(("piece_" + piece_name(i, j), printable(i, j), x1 - x0, 1))
    for name, (i, j) in BZ_NAMES.items():
        x0, x1, y0, y1 = bezel_extent(i, j)
        out.append(("bezel_" + name[2:], printable_bezel(i, j), x1 - x0, 1))
    if len(BZ_NAMES) == 4 and abs(OX - OY) < 1e-6:
        out.append(("bezel_plate_all4", bezel_plate(), max(BZE_X[1], BZE_Y[1]) + OX + BZ_O + 3 * BZ_NEST, 0))
    if CABLE_POS is not None and SIDE_POS is not None:
        out.append(("hole_plug", hole_plug(), CABLE_HOLE_D + 2 * PLUG_FLANGE, 1))
    if DIFFUSER:
        out.append(("snap_test", snap_test(), SNAP_L + 5, 1))
    out.append(("stand_shoe_print2", stand_shoe(), 200.0, 2))
    return out


VALID_PARTS = sorted(list(by_name) + list(BZ_NAMES)) + (["bzplate", "snaptest"] if DIFFUSER else []) + \
    ["plug", "stand", "standview", "all", "export", "combined", "assembled",
     "pieces", "section", "inplace:<piece>", "none", "preview"]

if PART in by_name:
    show(printable(*by_name[PART]))

elif PART in BZ_NAMES:
    show(printable_bezel(*BZ_NAMES[PART]))

elif PART == "bzplate" and len(BZ_NAMES) == 4:
    show(bezel_plate())

elif PART == "snaptest" and DIFFUSER:
    show(snap_test())

elif PART == "plug":
    show(hole_plug())

elif PART == "stand":
    show(stand_shoe())

elif PART == "standview":               # the box in its table shoes, table at z = 0, front -> +Y
    show([s.rotx(90).color(c) for s, c in stand_scene()])

elif PART == "all":
    out, x = [], 0.0
    for _, s, w, _ in printed_parts():
        out.append(s.translate([x + w / 2, 0, 0]))
        x += w + 15
    show(union(*out))

elif PART == "export":
    outdir = os.path.join(HERE, "stl")
    os.makedirs(outdir, exist_ok=True)
    for old in glob.glob(os.path.join(outdir, "enclosure_%s_*.stl" % LAYOUT)):
        os.remove(old)                     # no stale parts from earlier settings
    names = []
    for tag, s, _, n in printed_parts():
        fn = os.path.join(outdir, "enclosure_%s_%s.stl" % (LAYOUT, tag))
        export(s, fn)
        names.append((os.path.basename(fn), n))
        print("  wrote", fn)
    with open(os.path.join(outdir, "manifest_%s.txt" % LAYOUT), "w") as f:
        f.write("Exported %s by led_enclosure_p25_2tile.py\n" % datetime.date.today().isoformat())
        f.write("Settings: %s\n\n" % (" ".join("%s=%s" % (k, v) for k, v in sorted(os.environ.items())
                                               if k.startswith("ENC_") and k != "ENC_PART") or "defaults"))
        for nm, n in names:
            f.write("  %-46s %s\n" % (nm, {0: "(alternative: all 4 bezel corners on one plate)",
                                           1: "print 1", 2: "print 2 (optional table stand)"}[n]))
        f.write("\n" + "\n".join(REPORT) + "\n")
    show(cube(0.01))                       # the parts are in ./stl; nothing big at -o

elif PART == "combined":               # whole assembly in one file, for viewing
    outdir = os.path.join(HERE, "assembled")
    os.makedirs(outdir, exist_ok=True)
    parts = assembly(0, gap=0.1)
    tmp = tempfile.mkdtemp()
    meshes = []
    for k, (nm, s, col) in enumerate(parts):
        fn = os.path.join(tmp, "part%d.stl" % k)
        export(on_display(s).translate([0, 0, 0.05]), fn)       # parting gap: keep z-min at 0
        meshes.append((nm, col + ("80" if nm == "Diffuser sheet" else ""), read_stl(fn)))
        os.remove(fn)
    os.rmdir(tmp)
    base = os.path.join(outdir, "enclosure_%s_assembled" % LAYOUT)
    inside = ("Piece", "Pi ")
    write_stl(base + ".stl", [t for nm, _, m in meshes if nm != "Diffuser sheet" for t in m])
    write_stl(base + "_no_panels.stl", [t for nm, _, m in meshes if nm.startswith(inside) for t in m])
    write_3mf(base + ".3mf", meshes, "P2.5 LED enclosure %s, assembled" % LAYOUT)
    for ext in (".stl", "_no_panels.stl", ".3mf"):
        print("  wrote", base + ext)
    show(cube(0.01))

elif PART == "assembled":
    show(scene(0))

elif PART == "pieces":                 # pieces + Pi, assembled position, no panels / bezel
    show(scene(0, with_panels=False))

elif PART.startswith("inplace:"):      # one piece in its assembled position
    nm = PART.split(":", 1)[1]
    if nm not in by_name:
        fail("ENC_PART=%s -- pieces are %s" % (PART, ", ".join(sorted(by_name))))
    show(piece(*by_name[nm]))

elif PART == "section":                # assembled, cut through a row of posts
    ys = POSTS[0][1]
    keep = box(-OX - 50, OX + 50, -OY - 50, ys, Z_FRONT - 50, Z_BO + 50)
    show([intersection(s, keep).color(c) for s, c in scene_parts(0)])

elif PART == "none":                   # for importing this file from another script
    pass

elif PART == "preview":                # exploded, panels pulled out front
    show(scene(25))

else:
    fail("ENC_PART=%r is not available here -- use one of: %s%s"
         % (PART, ", ".join(VALID_PARTS),
            " (bezel parts need ENC_DIFFUSER=1)" if PART.startswith(("bz", "snap")) and not DIFFUSER
            else ""))
