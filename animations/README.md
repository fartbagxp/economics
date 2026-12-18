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

Only three terms get a color, because a scatter needs every pair of colors to
be distinguishable and four hues can't pass that check together. The three
used come from the dark column of the dataviz reference palette and were
validated with `--pairs all` against the `#15181c` surface. Red/aqua falls in
the colorblind warning band (ΔE 7.8), so the current term also has a larger
dot size, a traced path and direct labels.

## Files

- `data.py`: loads raw CSVs, flags recession windows from `USREC`, tags
  presidential terms
- `long_term_unemployment.py`: builds the story numbers and renders the animation
- `output/`: rendered MP4s and posters (git-ignored)
