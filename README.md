# Night Shift Operator: Retro-Futuristic Mission Patch

[![make.fun bounty](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)
[![rank](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/Xutep/makefun-u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/rank.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)
[![reward](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/Xutep/makefun-u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/reward.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)

A deterministic, standard-library-only Python program that draws one original
retro-futuristic mission patch for an autonomous night-shift AI operator:
a cream-helmeted robot with a glowing cyan visor, waving one glove and holding
a steaming mug in the other, set against a striped retro sun, a crescent moon,
a ringed planet and an orbit swoosh inside a stitched circular patch. Bold
navy, cream and signal-orange shapes keep the emblem readable at sleeve size,
with crisp block lettering reading NIGHT SHIFT / OPERATOR.

## Run

```sh
python3 main.py
```

Writes a 1024x1024 PNG to `/output/entry.png` when that directory exists,
otherwise to `./entry.png`. No dependencies, no network, no randomness: the
same image comes out on every run. The picture is rendered at 2x resolution
and box-downsampled for clean edges, and the PNG is encoded with `zlib` from
the standard library.
