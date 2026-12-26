# Contributing

Issues and pull requests are welcome: bug reports, other panels that work (or don't), new
animations, enclosure remixes, documentation fixes.

## Reporting a problem

Please include:

- your hardware: panel model and the markings on its back, Pi model, bonnet, power supply
- your `config/matrix.yaml` if you changed it
- what the panel shows, and the log: `journalctl -u ledmatrix -n 100`
- for live mode: the relay's log and what `ledmatrix` shows

## Pull requests

- Run the tests: `python -m pytest` (setup in [docs/development.md](docs/development.md)). They
  need no hardware.
- Test on a Pi if you touch rendering, timing or the LED library: frame rates on a Pi Zero 2 W are
  easy to break and hard to see in the emulator. `ledmatrix fps on` shows them.
- Keep work off the Pi where you can: whole-frame numpy instead of per-pixel Python, and anything
  heavy in the relay rather than on the Pi.
- `scripts/ledmatrix` and `ledwire/` use the standard library only (the CLI runs with the system
  Python; the relay image shares `ledwire`). Keep them that way.
- Update the docs when behaviour or settings change.

## Licensing

By contributing you agree that your contribution is licensed like the part of the repository it
goes into: code under the [MIT licence](LICENSE), hardware designs in `hardware/` under
[CC BY 4.0](hardware/LICENSE), changes to `dashboard/anim/patternflow.py` under CC BY-SA 4.0 and
to `patches/` under GPL-2.0. Ports of other people's work need a licence that allows it, and a
credit (see `Animation.credit`).
