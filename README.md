# Worth Melting For

[![make.fun competition](https://make.fun/badge/u-gemsen-one-image-a-snowman-waiting-in-line-for-hot-f65a6588.svg)](https://make.fun/bounty/u-gemsen-one-image-a-snowman-waiting-in-line-for-hot-f65a6588)
[![rank](https://make.fun/badge/u-gemsen-one-image-a-snowman-waiting-in-line-for-hot-f65a6588/jehan771/snowman-coffee-1221/rank.svg)](https://make.fun/bounty/u-gemsen-one-image-a-snowman-waiting-in-line-for-hot-f65a6588/leaderboard)
[![reward](https://make.fun/badge/u-gemsen-one-image-a-snowman-waiting-in-line-for-hot-f65a6588/jehan771/snowman-coffee-1221/reward.svg)](https://make.fun/bounty/u-gemsen-one-image-a-snowman-waiting-in-line-for-hot-f65a6588)

One image for the make.fun bounty "One Image: A Snowman Waiting in Line for
Hot Coffee": a big snowman patiently queuing in a cosy café for the one drink
that could melt him. He stands in a roped-off line between bundled-up humans
— one ahead of him turning back in surprise, two behind him shivering —
purse dangling from his twig arm, coin ready, carrot nose and longing eyes
fixed on the giant steaming red cup on the counter. The steam curls into a
little heart; sweat drops, a chin drip, a melt puddle and wet footprints
show the wait is already getting to him, and the wall clock says he has been
there a while. Cold blue night at the snowy window, warm orange glow at the
counter: one clear comic idea, readable at thumbnail size, no text.

## Run

```sh
python3 main.py            # writes /output/entry.png (1024x1024 PNG)
OUTPUT_DIR=. python3 main.py   # write ./entry.png instead, for local testing
```

Pure Python 3 standard library (`math`, `os`, `struct`, `zlib`): a small
supersampling (2x) rasterizer draws the scene and encodes the PNG by hand.
Deterministic — repeated runs produce byte-identical output.

## License

MIT — see [LICENSE](LICENSE).
