# Animations

Stand-alone animated charts rendered to MP4 from the parent repo's `data/raw/`
CSVs. This is its own uv project, separate from the root collector and the
SvelteKit `viz/` app. It only reads data and never collects any. Refresh the
inputs from the repo root first (`uv run python main.py --source fred`).

Needs `ffmpeg` on `PATH`. Inter is used if it is installed; otherwise the
bundled DejaVu Sans is used.

## Long-term unemployment vs. the unemployment rate

```sh
cd animations
uv run python long_term_unemployment.py              # output/long_term_unemployment.mp4 + .png poster
uv run python long_term_unemployment.py --frame 22   # one PNG at t=22s, for layout checks
uv run python long_term_unemployment.py --fps 15     # quicker draft render
uv run python long_term_unemployment.py --theme light  # other color scheme (see Colors)
```

Renders at 1280×720 and 30 fps, about 27 s long. The full render takes about 5 minutes.

Each dot is one month since 1948. The x-axis is the unemployment rate
(`UNRATE`) and the y-axis is the share of the unemployed who have been out of
work 27+ weeks (`LNS13025703`). Months inside an NBER recession (`USREC`), and
the 24 months after each trough, are left out so expansions are compared with
expansions.

Timeline:

1. The history builds year by year with a large year counter. Months before
   2017 are grey context. Trump's first term, Biden and Trump's second term
   each get their own color.
2. The dashed prior-high line fades in. It marks the highest share seen at
   unemployment ≤ 4.5% before the current term.
3. The view zooms into the ≤ 4.5% corner, and earlier dots recede.
4. The current term's monthly path is traced, followed by an arrow from its
   first month to the latest one, the two labels and a caption.

Every number on screen is computed from the CSVs, including the title, the
prior high, the endpoints, the excluded-month count and the missing months.
The "a record for unemployment this low" wording is only used when the latest
month really is above the prior high at ≤ 4.5% unemployment and outside a
recession window.

**Leaving out recessions changes the result.** Without the 24-month
post-recession window, Oct 2021 to Feb 2022 show 31–32.5% long-term shares at
3.9–4.5% unemployment, which is higher than the latest reading.

### Colors

`--theme` picks the color scheme. Output files for any theme other than `dark`
get a `_<theme>` suffix, e.g. `output/long_term_unemployment_light.mp4`.

| Theme | Surface | Trump (1st) / Biden / Trump (2nd) | Worst-pair CVD ΔE |
|---|---|---|---|
| `dark` (default) | `#15181c` | violet / aqua / red | 7.8 (red–aqua) |
| `light` | `#ffffff` | violet / aqua `#009b7d` / red | 10.1 |
| `dark-warm` | `#15181c` | blue / aqua / orange | 12.8 |
| `spotlight` | `#15181c` | grey (2017 to 2024) / orange | 14.7 |

Only three terms get a color, because a scatter needs every pair of colors to
be distinguishable and four hues can't pass that check together. The term
colors come from the dataviz reference palette and were validated with
`validate_palette.js --pairs all` against each theme's surface. In `light`, the
aqua is stepped down from the palette's `#00b894` so it clears 3:1 contrast on
white. `dark-warm` uses the palette's first three slots, the only trio that
passes the all-pairs check outside the colorblind warning band. `spotlight`
greys out the earlier terms and merges them into one legend entry, leaving the
current term as the only color. In every theme the current term also has a
larger dot, a traced path and direct labels, so it doesn't rely on color alone.

## Files

- `data.py`: loads raw CSVs, flags recession windows from `USREC`, tags
  presidential terms
- `long_term_unemployment.py`: builds the story numbers and renders the animation
- `output/`: rendered MP4s and posters (git-ignored)
