# The Gateway Series

42 wallpapers (1920×1080) built from the head-in-planes drawing in the 1983 Army report
*Analysis and Assessment of Gateway Process* (CIA-RDP96-00788R001700210016-5, declassified 2003).
Each piece takes one idea from the report, uses the report's own wording for its labels, and carries a
quote with the printed page number it comes from. Every page of the report has at least one piece,
from the two-page cover memo to the bibliography.

A piece's number is its page: 06 quotes page 6, M1 and M2 the two pages of the cover memo. Pages with more
than one piece are lettered (06A, 06B, 06C), so in number order the series reads front to back like the report.

![contact sheet](contact-sheet.jpg)

Two styles run through the series:

- **Riso**: three misregistered inks (blue, pink, teal), halftone dots, paper grain, registration marks.
- **Neon**: dark grain, glowing split magenta/cyan line work, faint coloured planes.

No pure white anywhere; highlights stay in the koi teal / lavender range.

## The pieces

| Page | Title | Style | Built on |
|---|---|---|---|
| M1 | The Tasking | riso | the cover memo |
| M2 | Not the Last Word | neon | the cover memo |
| 01 | Standing Waves | riso | Exhibit 1, Figure B |
| 02 | The Cortex and the Homunculus | neon | Exhibit 1, all three figures |
| 03 | The Homunculus | riso | Exhibit 1, Figure A |
| 04 | Cathode Ray Tube | neon | brainwaves on a CRT |
| 05 | Beat Frequency | riso | the frequency following response |
| 06A | Earth Resonance | neon | 7–7.5 Hz, earth's ionospheric cavity |
| 06B | Brain Stimulation | neon | Exhibit 1, Figure C |
| 06C | Energy Entrainment | riso | the body as a coherent oscillator |
| 07 | Oscillating Energy Grids | riso | "solid matter … simply does not exist" |
| 08A | Hologram | neon | interference pattern |
| 08B | Cosmic Egg | riso | Exhibit 4, Figure B |
| 08C | The Part Encodes the Whole | riso | the head built from 1,759 copies of itself |
| 09 | Self Cognition | neon | knowing that you know |
| 10 | Consciousness Energy Grid | riso | Exhibit 2, the whole plate |
| 11 | Infinity | neon | the time-space dimension |
| 12 | Through the Looking Glass | riso | consciousness passing through time-space |
| 13 | Clicked Out | riso | Exhibit 3 in ink |
| 14A | Click-Out | riso | consciousness clicking out |
| 14B | Pendulum | riso | oscillation |
| 14C | The Absolute in Infinity | neon | Exhibit 3 |
| 15 | Our Galaxy | neon | Exhibit 5 |
| 16 | Quasar | riso | Exhibit 4, Figure A, the quasar photograph |
| 17 | Torus | riso | Exhibit 5 in ink |
| 18 | Throughout Time | neon | the universal hologram: past, present, future |
| 19A | Energy Balloon | neon | the energy balloon |
| 19B | Resonate Tuning | riso | the single humming tone |
| 20A | Riso | riso | the head, printed in three inks |
| 20B | Patterning | riso | a thought-hologram projected outward |
| 20C | Problem Solving | riso | the sudden, holistic answer |
| 21A | Color Breathing | neon | Focus 12 colour breathing |
| 21B | Remote Viewing | neon | the energy bar turned into a vortex |
| 22A | Focus Levels | riso | Focus 10 · 12 · 15 · 21 |
| 22B | The Wheel | riso | Focus 15, time as a huge wheel |
| 23A | Hemispheric Sync | neon | Exhibit 2, consciousness energy grid |
| 23B | REM Sleep | neon | REM sleep and the out-of-body state |
| 24 | Pseudoscopic | riso | holograms seen inside out |
| 25 | Page 25 | riso | Exhibit 4, Figure C (the torus), the page missing from most copies |
| 26 | Step by Step | neon | the motivational aspect |
| 27 | Multi-Focus | riso | three viewers, one target |
| 28 | Bibliography | riso | the report's nine sources |

The finished images are in [`wallpapers/`](wallpapers).

## Rendering

Needs Python 3 with Pillow and the JetBrainsMono Nerd Font (path set by `FONT` at the top of the script).

```sh
./make_figures.sh CIA-RDP96-00788R001700210016-5.pdf      # cuts the report's figures into ./figures
python3 the_gateway_series.py HEAD.jpg out/               # all 42
python3 the_gateway_series.py HEAD.jpg out/ 06b 25 m1     # just some
```

`HEAD.jpg` is a 1500 px scan of the Exhibit 2 head-in-planes drawing; the crop and plane coordinates at the
top of the script (`CX0…`, `FRONT`, `SIDE`, `FLAT`, `HEAD`) are fitted to that scan. `make_figures.sh` expects
the 29-page reading-room copy of the report and is only needed for the pieces that trace its exhibits.

## Cycling them as a wallpaper (Omarchy / Hyprland)

[`cycle/`](cycle) has what runs on my desktop:

- `gateway-series-cycle [next|prev]`: steps `omarchy theme bg set` through `gateway-series-*.jpg` in the
  backgrounds folder, in page order (M1, M2, then 01 to 28). Copy it to `~/.local/bin/`.
- `gateway-series-cycle.service` + `.timer`: advance every 20 minutes. Copy to `~/.config/systemd/user/`, then
  `systemctl --user enable --now gateway-series-cycle.timer`.
- `bindings.lua`: Super+Alt+W next, Super+Alt+Shift+W previous.

## Sources

- The report: *Analysis and Assessment of Gateway Process*, Lt. Col. Wayne M. McDonnell, US Army, June 1983.
  Most online copies skip page 25; the quote on piece 25 comes from a complete copy.
- Exhibits 1, 3, 4 and 5 in the report are reproduced from Itzhak Bentov, *Stalking the Wild Pendulum*
  (Exhibit 1 Figure A after Penfield and Rasmussen; Exhibit 4 Figure C after Jill Purce, *The Mystic Spiral*).
  They belong to their authors and aren't included here; `make_figures.sh` cuts them from the report.

## License

The code is MIT (see `LICENSE`).
