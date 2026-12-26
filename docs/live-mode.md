# Live mode: Resolume Arena on the panel

Live mode shows video streamed to the Pi, e.g. a VJ set from Resolume Arena. Resolume's output goes
over NDI to a small relay running in Docker on another machine (a home server, a NAS, the PC
itself), which does the heavy work and sends compact JPEG frames to the Pi.

```
Resolume Arena ──NDI (wired LAN)──▶ relay container ──UDP, JPEG frames (Wi-Fi)──▶ Pi
 (a PC)          640x640, 60 fps    scale to 128x128, encode     reassemble, decode, show
```

- **The relay** ([`relay/`](../relay/README.md)) receives the NDI stream, crops and scales it to
  128x128 (averaging pixels, so detail blends instead of aliasing) and encodes JPEG at quality 95
  with full-resolution colour. Frames over the bandwidth cap step down 5 quality points at a time.
  Unchanged frames are skipped, and the relay sends an end message when the source stops.
- **The Pi** only reassembles ~10-25 KB frames and decodes them (1.5-3 ms each), about a quarter
  of one core. A frame missing any datagram is dropped and the next one shown: on Wi-Fi a late
  frame is worth less than the next.

## Why not Art-Net straight from Resolume

Measured with the PC wired and the Pi on 2.4 GHz Wi-Fi: a 128x128 frame is ~97 DMX universes,
i.e. ~100 small packets per frame, and 13-22 % of them were lost in every run, so most frames had
holes. Resolume's DMX output also tops out near 40 fps and needs the panel mapped as fixtures. The
relay sends 10-20 datagrams per frame instead. Spout is local to one PC, so it can't reach a
container on another machine; NDI can.

## 1. Run the relay

See [`relay/README.md`](../relay/README.md): Docker Compose, `docker run`, or the Unraid UI. It
needs host networking and two addresses: the Pi (`LEDMATRIX_HOST`) and the Resolume PC
(`NDI_EXTRA_IPS`).

## 2. Arena: send the whole composition

Tested with Arena 7.29.

1. **Composition > Settings**
   - **Size**: a square such as `1080 x 1080` (type a custom size if it isn't listed). The panel is
     square; a 16:9 composition gets its middle cropped (`FIT=cover`) or black bars (`contain`).
   - **FrameRate**: `60`. The default, auto, follows the monitor; on a 120/144 Hz monitor Arena
     renders frames the relay only drops.
   - **Bit Depth**: 8-bit. 16-bit doubles the work and the relay converts to 8-bit anyway.
2. **Output menu > NDI** on. Arena then sends its main output, at composition size, as
   `PC-NAME (Arena - Composition)`.
   - Resolume's manual gives the composition NDI output the same **Pixel Format** and **Delay**
     settings as NDI screens. If you find them: 8-bit YUV without alpha (the panel has no
     transparency; transparent areas show black either way), Delay 0 ms.
3. Open the relay's status page: source connected, 640x640, ~60 fps.

A running stream takes over the panel (unless `ledmatrix live auto off`: then only in live mode).
When Arena closes or NDI is turned off, the panel goes back to its previous mode within ~3 s; when
Arena comes back, the relay reconnects within ~10 s.

## Arena: send only part of the composition (Advanced Output)

For a 16:9 composition (projector, screen) of which the panel shows a chosen square. Resolume's
Advanced Output pages are written for version 6; the labels below are from Arena 7.29's built-in
help, but not every click path was confirmed.

1. **Output > Advanced**.
2. **Add Screen** (+), double-click it and rename it `LED`.
3. Choose **NDI** as the screen's output (the manual says right-click the screen for the output
   dropdown).
4. Set the screen's width and height to `128 x 128`. Each NDI screen is its own NDI source at the
   size you set.
5. **Input Selection** tab: move and resize the slice over the part of the composition to show, in
   composition pixels (the middle square of 1920x1080 is 1080x1080 at x = 420).
6. **Output Transformation** tab: make the slice fill the whole 128x128 screen (right-click the
   slice for presets).
7. On the relay:
   - `NDI_SOURCE=LED`. The source should be named `PC-NAME (Arena - LED)` (check the relay's log: it
     lists the sources it sees). Keep the name specific: `Arena` also matches the composition
     output if that is still on.
   - `NDI_BANDWIDTH=highest`. A 128x128 stream is tiny anyway, and NDI's low-bandwidth preview of a
     source that small might be smaller still.

## Content that works on 128x128

- Each panel pixel is ~8x8 composition pixels (1080 composition). Lines thinner than ~8 px and small
  text blur away: bold shapes, thick strokes, text at least ~100 px tall.
- Black is LEDs off. Dark backgrounds with saturated colours look best and draw the least power;
  pastels and greys look washed out.
- Dim on the Pi, not in Arena: keep Arena's master at 100 % and use `ledmatrix brightness`.
  Dimming in Arena throws away levels before the JPEG.
- Grainy, noisy clips need the most bandwidth; those are the frames that drop to quality 90.
- Arena's preview monitors don't show what the panel gets; the relay's status page shows the exact
  128x128 frames.

## The Pi side

The dashboard listens on UDP 47338 on all interfaces (`live` in `config/dashboard.yaml`).
`live.allow` limits who may stream, e.g. to the relay host's address. `ledmatrix` shows the
stream's sender, frame rate, KB per frame and incomplete frames.

Wi-Fi power save must be off (`pi-setup.sh` does it): with it on, the radio dozes between beacons
and pings spiked to 234 ms, which shows as stutter.

## Network notes

- Arena's NDI ports (5960-5961) must be reachable from the relay: allow Arena through the PC's
  firewall.
- NDI can't be told which network adapter to use. Keep the PC on one network (wired is best), or
  NDI may go out over the wrong one.
- A full 1080p60 NDI stream is ~150 Mbit/s; the relay pulls the low-bandwidth preview stream
  (`NDI_BANDWIDTH=lowest`), much less.
- Without mDNS in the container, the relay finds Arena by asking the PC directly (`NDI_EXTRA_IPS`).
  Give the PC a fixed address (DHCP reservation).

## Measured

Relay in Docker, PC wired (2.5 GbE), Pi on 2.4 GHz Wi-Fi at -38 dBm:

- Arena's NDI preview received at 640x640, 60 fps; ~56-60 fps on the panel, 0 % incomplete frames;
  relay at 18 % of one core and 47 MB of RAM.
- Busy content (animations streamed through the relay): 51-53 fps, 18-25 KB per frame at quality
  90-95, 0 % incomplete in most runs. At ~11 Mbit/s, one run in four lost 15 % of frames, hence the
  12 Mbit/s default cap.
- The Pi's dashboard process at 90-110 % CPU, including the ~75 % refresh thread on its own core.

## Sending your own frames

The wire format is small and documented in [`ledwire/__init__.py`](../ledwire/__init__.py): each
frame is a JPEG (or raw RGB) split into UDP datagrams of at most 1400 bytes, each with a 16-byte
header (`"LM"`, version, codec, width, height, frame number, chunk index, chunk count). Any program
can drive the panel with it; this example needs only Pillow and the repo's `ledwire` module:

```python
import io, socket, time
from PIL import Image
import ledwire

img = Image.new("RGB", (128, 128), (255, 0, 80))
buf = io.BytesIO()
img.save(buf, "JPEG", quality=95)
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
for frame in range(1, 600):
    for datagram in ledwire.split(buf.getvalue(), ledwire.JPEG, 128, 128, frame):
        sock.sendto(datagram, ("192.168.1.50", ledwire.DEFAULT_PORT))
    time.sleep(1 / 30)
sock.sendto(ledwire.end_of_stream(frame), ("192.168.1.50", ledwire.DEFAULT_PORT))
```

The relay's `SOURCE=test` sends a moving test pattern the same way.

NDI® is a registered trademark of Vizrt NDI AB. The relay image includes the NDI runtime from the
`ndi-python` wheel, under the NDI SDK licence (`libndi_licenses.txt` in the wheel).
