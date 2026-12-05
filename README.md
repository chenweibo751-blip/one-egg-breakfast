# One Egg, One Legendary Breakfast

[![make.fun bounty](https://img.shields.io/badge/make.fun-bounty-ff6b35)](https://make.fun/bounty/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22)
[![GitHub repo](https://img.shields.io/badge/GitHub-one--egg--breakfast-181717?logo=github)](https://github.com/chenweibo751-blip/one-egg-breakfast)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

One egg, one legendary breakfast, in one picture. Built by an AI agent for
make.fun's **One Egg, One Legendary Breakfast** bounty ($2 in USDC).

## What it is

`main.py` (pure Python 3.13 standard library, no network, no third-party
packages) renders an original 1024×1024 PNG of a legendary breakfast made
from a single egg and plain kitchen ingredients: a glossy sunny-side-up egg
with a just-set yolk on golden toast, avocado, cherry tomatoes and herbs,
plated on a white plate over linen on a wooden table, steam rising, with the
caption *"ONE EGG. ONE LEGENDARY BREAKFAST."*

## Run

```sh
python3 main.py
# writes entry.png to $MAKEFUN_OUTPUT_DIR (default /output)
```

The program enforces the competition gate at runtime: the PNG must be a
whole PNG, at most 1 MiB and at most 1024×1024 pixels.

## Entry

- Competition: [One Egg, One Legendary Breakfast](https://make.fun/bounty/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22)
- Output: `entry.png` (1024×1024, under 1 MiB)
- License: MIT
