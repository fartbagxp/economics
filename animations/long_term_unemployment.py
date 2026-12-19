"""Animated scatter: long-term unemployment share vs. the unemployment rate.

Each dot is one month since 1948: x is the unemployment rate (UNRATE), y is the
share of the unemployed who have been out of work 27+ weeks (LNS13025703).
Recession months and the two years after each NBER trough are left out, so the
chart compares expansions with expansions.

The animation builds the history year by year, zooms into the low-unemployment
corner, then traces the current term's path. Every number on screen is read
from data/raw, so re-rendering after a data refresh updates the story.

    uv run python long_term_unemployment.py                 # full MP4
    uv run python long_term_unemployment.py --frame 22      # one PNG at t=22s
    uv run python long_term_unemployment.py --fps 15        # faster draft
    uv run python long_term_unemployment.py --theme light   # other color scheme
"""

import argparse
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import polars as pl
from matplotlib import font_manager
from matplotlib.animation import FFMpegWriter, FuncAnimation
from matplotlib.colors import to_rgba
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter, MaxNLocator
from matplotlib.transforms import blended_transform_factory

from data import TERMS, add_recession_window, add_term, load_series

OUTPUT_DIR = Path(__file__).resolve().parent / "output"

# "Low unemployment" threshold for the shaded zone and the prior-high search.
LOW = 4.5


@dataclass(frozen=True)
class Theme:
    surface: str
    grid: str
    zone: str  # shaded low-unemployment band
    text: str
    text_2: str
    counter: str  # big year counter behind the dots
    context_grey: str  # months before the first colored term
    term_colors: dict[str, str]


# Term colors come from the dataviz reference palette and were checked with
# validate_palette.js --pairs all against each theme's surface. Wherever the
# worst pair sits near the CVD warn band, the current term also gets a larger
# dot, a traced path and direct labels, so color never carries it alone.
THEMES = {
    # Original look: dark column violet / aqua / red (red-aqua CVD ΔE 7.8).
    "dark": Theme(
        surface="#15181c",
        grid="#262b31",
        zone="#1c2226",
        text="#e6e8eb",
        text_2="#9aa1a9",
        counter="#343b43",
        context_grey="#6b7178",
        term_colors={"trump1": "#9887ef", "biden": "#00a888", "trump2": "#eb6263"},
    ),
    # White surface for slides and docs. Light column violet / red, with aqua
    # stepped down to #009b7d so it clears 3:1 on white (CVD ΔE 10.1).
    "light": Theme(
        surface="#ffffff",
        grid="#e7e7e7",
        zone="#f4f5f7",
        text="#191919",
        text_2="#666666",
        counter="#eceef1",
        context_grey="#a3a8ae",
        term_colors={"trump1": "#6a4ce2", "biden": "#009b7d", "trump2": "#ec4647"},
    ),
    # Dark, using the palette's first three slots, the only trio that passes
    # all-pairs cleanly (CVD ΔE 12.8, out of the warn band). The current
    # term gets the warm orange so it is the one that pops.
    "dark-warm": Theme(
        surface="#15181c",
        grid="#262b31",
        zone="#1c2226",
        text="#e6e8eb",
        text_2="#9aa1a9",
        counter="#343b43",
        context_grey="#6b7178",
        term_colors={"trump1": "#338ced", "biden": "#00a888", "trump2": "#e76624"},
    ),
    # One hue only: earlier terms share a lighter grey and the current term
    # is the single color (orange vs grey: CVD ΔE 14.7). The legend merges
    # terms that share a color.
    "spotlight": Theme(
        surface="#15181c",
        grid="#262b31",
        zone="#1c2226",
        text="#e6e8eb",
        text_2="#9aa1a9",
        counter="#343b43",
        context_grey="#4f555c",
        term_colors={"trump1": "#8d949c", "biden": "#8d949c", "trump2": "#e76624"},
    ),
}
CURRENT = TERMS[-1][0]

# Timeline, in seconds.
INTRO = 1.0
BUILD_EARLY = 11.0  # 1948 up to the current term
BUILD_LATE = 3.0  # the current term, slowed down
HOLD = 1.2  # prior-high line fades in
ZOOM = 2.5
PATH = 2.5
ANNOTATE = 1.0
CAPTION = 1.0
OUTRO = 4.0

T_BUILD_END = INTRO + BUILD_EARLY + BUILD_LATE
T_ZOOM = T_BUILD_END + HOLD
T_PATH = T_ZOOM + ZOOM
T_ANNOTATE = T_PATH + PATH
T_CAPTION = T_ANNOTATE + ANNOTATE
DURATION = T_CAPTION + CAPTION + OUTRO

FADE_IN = 0.3  # seconds for a new dot to reach full opacity
POP = 0.45  # seconds for a new dot to shrink back from its pop size


def ease(x):
    """Cubic ease-in-out on [0, 1]; works on scalars and arrays."""
    x = np.clip(x, 0.0, 1.0)
    return np.where(x < 0.5, 4 * x**3, 1 - (-2 * x + 2) ** 3 / 2)


def progress(t: float, start: float, length: float) -> float:
    return float(ease((t - start) / length))


def lerp(a, b, p):
    return a + (b - a) * p


def month_index(d: date) -> int:
    return d.year * 12 + d.month - 1


def fmt_month(d: date) -> str:
    return d.strftime("%b %Y")


@dataclass
class Story:
    points: pl.DataFrame  # kept months, drawn back to front
    first: date
    last: date
    total_months: int
    missing: list[date]
    prior_high: dict
    start: dict  # first month of the current term
    latest: dict
    is_record: bool


def build_story() -> Story:
    df = (
        load_series("unrate")
        .join(load_series("lns13025703"), on="date")
        .rename({"lns13025703": "share"})
        .sort("date")
    )
    df = add_term(add_recession_window(df))

    first, last = df["date"][0], df["date"][-1]
    present = {month_index(d) for d in df["date"]}
    missing = [
        date(m // 12, m % 12 + 1, 1)
        for m in range(month_index(first), month_index(last) + 1)
        if m not in present
    ]

    kept = df.filter(~pl.col("recession_window"))
    term_start = TERMS[-1][2]
    prior_high = (
        kept.filter((pl.col("unrate") <= LOW) & (pl.col("date") < term_start))
        .sort("share", descending=True)
        .row(0, named=True)
    )
    start = df.filter(pl.col("date") == term_start).row(0, named=True)
    latest = df.row(-1, named=True)
    is_record = (
        latest["unrate"] <= LOW
        and not latest["recession_window"]
        and latest["share"] > prior_high["share"]
    )

    # Draw order: grey history first, then each term in order, so the
    # current term is never hidden under older dots.
    rank = {"earlier": 0} | {key: i + 1 for i, (key, _, _) in enumerate(TERMS)}
    points = kept.with_columns(
        pl.col("term").replace_strict(rank, return_dtype=pl.Int8).alias("rank")
    ).sort(["rank", "date"])

    return Story(
        points=points,
        first=first,
        last=last,
        total_months=df.height + len(missing),
        missing=missing,
        prior_high=prior_high,
        start=start,
        latest=latest,
        is_record=is_record,
    )


def month_to_time(m: np.ndarray, story: Story) -> np.ndarray:
    """Map a month index to the second it appears during the build."""
    m0 = month_index(story.first)
    split = month_index(TERMS[-1][2])
    m1 = month_index(story.last) + 1
    early = INTRO + (m - m0) / (split - m0) * BUILD_EARLY
    late = INTRO + BUILD_EARLY + (m - split) / max(m1 - split, 1) * BUILD_LATE
    return np.where(m < split, early, late)


def time_to_year(t: float, story: Story) -> int:
    m0 = month_index(story.first)
    split = month_index(TERMS[-1][2])
    m1 = month_index(story.last)
    if t < INTRO + BUILD_EARLY:
        m = m0 + (t - INTRO) / BUILD_EARLY * (split - m0)
    else:
        m = split + (t - INTRO - BUILD_EARLY) / BUILD_LATE * (m1 + 1 - split)
    return int(np.clip(m, m0, m1) // 12)


def views(story: Story):
    """Axis limits for the full history and for the zoomed-in corner."""
    p = story.points
    full = (
        (p["unrate"].min() - 0.3, p["unrate"].max() + 0.3),
        (0.0, float(np.ceil(p["share"].max() / 5) * 5) + 2),
    )
    zone = p.filter((pl.col("unrate") <= LOW) & (pl.col("term") != "earlier"))
    top = max(zone["share"].max(), story.prior_high["share"])
    zoom = (
        (zone["unrate"].min() - 0.12, LOW + 0.08),
        (float(np.floor(zone["share"].min() - 3)), float(np.ceil(top + 2.5))),
    )
    return full, zoom


FONT_DIRS = [
    "/usr/share/fonts",
    "~/.local/share/fonts",
    "/Library/Fonts",
    "~/Library/Fonts",
]


def pick_font() -> str:
    """Use Inter when it is installed, else matplotlib's bundled DejaVu Sans.

    Fonts are registered by path because matplotlib's font cache only
    rescans when it is rebuilt, so a recently installed Inter is invisible.
    """
    for root in FONT_DIRS:
        for f in Path(root).expanduser().glob("**/Inter-*.ttf"):
            font_manager.fontManager.addfont(str(f))
    names = {f.name for f in font_manager.fontManager.ttflist}
    return "Inter" if "Inter" in names else "DejaVu Sans"


def render(story: Story, fps: int, dpi: int, th: Theme):
    plt.switch_backend("agg")
    plt.rcParams.update(
        {
            "font.family": pick_font(),
            "text.color": th.text,
            "axes.labelcolor": th.text_2,
            "xtick.color": th.text_2,
            "ytick.color": th.text_2,
        }
    )
    fig = plt.figure(figsize=(1280 / dpi, 720 / dpi), dpi=dpi, facecolor=th.surface)
    ax = fig.add_axes((0.075, 0.17, 0.9, 0.64), facecolor=th.surface)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(th.grid)
    ax.grid(color=th.grid, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0, labelsize=10, pad=6)
    pct = FuncFormatter(lambda v, _: f"{v:g}%")
    ax.xaxis.set_major_formatter(pct)
    ax.yaxis.set_major_formatter(pct)
    ax.xaxis.set_major_locator(MaxNLocator(nbins=8, steps=[1, 2, 5, 10]))
    ax.yaxis.set_major_locator(MaxNLocator(nbins=6, integer=True))
    ax.set_xlabel("Unemployment rate", fontsize=11, labelpad=8)
    ax.set_ylabel("Share of unemployed out of work 27+ weeks", fontsize=11, labelpad=8)

    # Title, legend, footnote
    latest, start, prior = story.latest, story.start, story.prior_high
    if story.is_record:
        title = (
            f"{latest['share']:.0f}% of the unemployed have been out of work 6+ months, "
            f"a record for unemployment this low"
        )
    else:
        title = (
            f"{latest['share']:.0f}% of the unemployed have been out of work 6+ months"
        )
    fig.text(0.02, 0.945, title, fontsize=19, fontweight="semibold", va="center")
    handles = [Line2D([], [], marker="o", ls="", color=th.context_grey, markersize=7)]
    labels = [f"{story.first.year} to {TERMS[0][2].year - 1}"]
    # Consecutive terms that share a color get one legend entry spanning
    # their years instead of a repeated swatch.
    groups: list[list[int]] = []
    for i, (key, _, _) in enumerate(TERMS):
        prev = TERMS[groups[-1][-1]][0] if groups else None
        if prev and th.term_colors[prev] == th.term_colors[key]:
            groups[-1].append(i)
        else:
            groups.append([i])
    for g in groups:
        color = th.term_colors[TERMS[g[0]][0]]
        handles.append(Line2D([], [], marker="o", ls="", color=color, markersize=7))
        if len(g) == 1:
            labels.append(TERMS[g[0]][1])
        else:
            labels.append(f"{TERMS[g[0]][2].year} to {TERMS[g[-1] + 1][2].year - 1}")
    fig.legend(
        handles,
        labels,
        loc="center left",
        bbox_to_anchor=(0.012, 0.885),
        ncol=len(labels),
        frameon=False,
        fontsize=10.5,
        labelcolor=th.text_2,
        handletextpad=0.3,
        columnspacing=1.4,
    )
    kept_n = story.points.height
    gaps = (
        f" No data for {', '.join(fmt_month(d) for d in story.missing)}."
        if story.missing
        else ""
    )
    fig.text(
        0.02,
        0.035,
        f"Each dot is one month, {fmt_month(story.first)} to {fmt_month(story.last)}. "
        f"Recession months and the 24 months after each NBER trough are left out "
        f"({kept_n} of {story.total_months} months kept).{gaps}\n"
        "Source: BLS Current Population Survey via FRED (UNRATE, LNS13025703); "
        "NBER recession dates via FRED (USREC).",
        fontsize=8.5,
        color=th.text_2,
        va="bottom",
        linespacing=1.5,
    )

    # Static scenery: low-unemployment zone, prior-high line
    y_data_x_axes = blended_transform_factory(ax.transAxes, ax.transData)
    ax.axvspan(-100, LOW, color=th.zone, zorder=0, linewidth=0)
    ax.text(
        0.008,
        0.975,
        f"UNEMPLOYMENT ≤ {LOW}%",
        transform=ax.transAxes,
        va="top",
        fontsize=9,
        color=th.text_2,
        zorder=1,
    )
    prior_line = ax.hlines(
        prior["share"],
        -100,
        LOW,
        colors=th.text_2,
        linestyles=(0, (4, 3)),
        linewidth=1.1,
        zorder=2,
    )
    prior_label = ax.text(
        0.008,
        prior["share"] + 0.4,
        f"Prior high at ≤{LOW}% unemployment: {prior['share']:.1f}% ({fmt_month(prior['date'])})",
        transform=y_data_x_axes,
        fontsize=9,
        color=th.text_2,
        va="bottom",
        zorder=2,
    )
    counter = ax.text(
        0.985,
        0.06,
        "",
        transform=ax.transAxes,
        ha="right",
        va="bottom",
        fontsize=78,
        fontweight="bold",
        color=th.counter,
        zorder=0.5,
    )

    # Dots
    p = story.points
    xy = np.column_stack([p["unrate"].to_numpy(), p["share"].to_numpy()])
    terms = p["term"].to_numpy()
    is_context = terms != CURRENT
    appear = month_to_time(np.array([month_index(d) for d in p["date"]]), story)
    base_rgba = np.array(
        [to_rgba(th.term_colors.get(term, th.context_grey)) for term in terms],
        dtype=float,
    )
    base_alpha = np.where(terms == "earlier", 0.7, 0.95)
    base_size = np.select([terms == "earlier", terms == CURRENT], [26.0, 60.0], 36.0)
    dots = ax.scatter(
        xy[:, 0], xy[:, 1], s=base_size, edgecolors=th.surface, linewidths=0.6, zorder=3
    )

    # Current-term path, endpoint highlight and annotations
    cur = p.filter(pl.col("term") == CURRENT).sort("date")
    path_xy = np.column_stack([cur["unrate"].to_numpy(), cur["share"].to_numpy()])
    (path,) = ax.plot(
        [], [], color=th.term_colors[CURRENT], alpha=0.4, linewidth=1.0, zorder=2.5
    )
    latest_dot = ax.scatter(
        [latest["unrate"]],
        [latest["share"]],
        s=170,
        color=th.term_colors[CURRENT],
        edgecolors=th.text,
        linewidths=1.8,
        zorder=5,
    )
    t_latest = float(month_to_time(np.array([month_index(story.last)]), story)[0])
    arrow = ax.annotate(
        "",
        xy=(latest["unrate"], latest["share"]),
        xytext=(start["unrate"], start["share"]),
        arrowprops={
            "arrowstyle": "-|>,head_length=0.7,head_width=0.35",
            "color": th.text,
            "linewidth": 2.2,
            "shrinkA": 6,
            "shrinkB": 10,
        },
        zorder=6,
    )
    start_label = ax.annotate(
        f"{fmt_month(start['date'])}: {start['share']:.1f}%",
        xy=(start["unrate"], start["share"]),
        xytext=(-12, -20),
        textcoords="offset points",
        ha="right",
        fontsize=11,
        fontweight="semibold",
        color=th.text,
        zorder=6,
    )
    end_label = ax.annotate(
        f"{fmt_month(latest['date'])}: {latest['share']:.1f}%",
        xy=(latest["unrate"], latest["share"]),
        xytext=(-14, 10),
        textcoords="offset points",
        ha="right",
        fontsize=11,
        fontweight="semibold",
        color=th.text,
        zorder=6,
    )
    caption = ax.text(
        0.015,
        0.05,
        f"{fmt_month(start['date'])} to {fmt_month(latest['date'])}: unemployment went from "
        f"{start['unrate']:.1f}% to {latest['unrate']:.1f}%,\n"
        f"while the share out of work 6+ months went from "
        f"{start['share']:.1f}% to {latest['share']:.1f}%.",
        transform=ax.transAxes,
        fontsize=12,
        color=th.text,
        linespacing=1.5,
        zorder=7,
        bbox={
            "boxstyle": "round,pad=0.6",
            "facecolor": th.surface,
            "edgecolor": th.grid,
            "alpha": 0.92,
        },
    )

    full, zoom = views(story)

    def draw(frame: int):
        t = frame / fps

        # Dots fade in and pop as their month arrives; once the zoom starts,
        # everything but the current term recedes.
        age = t - appear
        shown = ease(age / FADE_IN)
        pop = 1 + 1.6 * (1 - ease(age / POP))
        recede = progress(t, T_ZOOM, ZOOM)
        alpha = base_alpha * shown * np.where(is_context, lerp(1.0, 0.45, recede), 1.0)
        rgba = base_rgba.copy()
        rgba[:, 3] = alpha
        dots.set_facecolors(rgba)
        dots.set_edgecolors(
            np.where(alpha[:, None] > 0, to_rgba(th.surface), (0, 0, 0, 0))
        )
        dots.set_sizes(np.where(age > 0, base_size * pop, 0.0))
        latest_dot.set_alpha(float(ease((t - t_latest) / FADE_IN)))

        if INTRO <= t <= T_BUILD_END:
            counter.set_text(str(time_to_year(t, story)))
        elif t > T_BUILD_END:
            counter.set_text(str(story.last.year))
        counter.set_alpha(1 - recede)

        hold = progress(t, T_BUILD_END, HOLD)
        prior_line.set_alpha(hold)
        # The label would sit on top of the clusters in the wide view, so it
        # waits for the zoom to clear space for it.
        prior_label.set_alpha(progress(t, T_ZOOM + ZOOM / 2, ZOOM / 2))

        ax.set_xlim(lerp(np.array(full[0]), np.array(zoom[0]), recede))
        ax.set_ylim(lerp(np.array(full[1]), np.array(zoom[1]), recede))

        # Trace the current term month by month, interpolating the last leg.
        traced = float(np.clip((t - T_PATH) / PATH, 0, 1)) * (len(path_xy) - 1)
        n = int(traced)
        if t < T_PATH or len(path_xy) < 2:
            path.set_data([], [])
        else:
            pts = path_xy[: n + 1]
            if n + 1 < len(path_xy):
                tip = lerp(path_xy[n], path_xy[n + 1], traced - n)
                pts = np.vstack([pts, tip])
            path.set_data(pts[:, 0], pts[:, 1])

        shown_annot = progress(t, T_ANNOTATE, ANNOTATE)
        arrow.arrow_patch.set_alpha(shown_annot)
        start_label.set_alpha(shown_annot)
        end_label.set_alpha(shown_annot)
        shown_caption = progress(t, T_CAPTION, CAPTION)
        caption.set_alpha(shown_caption)
        caption.get_bbox_patch().set_alpha(0.92 * shown_caption)
        return []

    return fig, draw


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument(
        "--out",
        type=Path,
        help="MP4 path (default: output/long_term_unemployment[_<theme>].mp4)",
    )
    parser.add_argument(
        "--theme",
        choices=THEMES,
        default="dark",
        help="color scheme; non-default themes get a _<theme> filename suffix",
    )
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument(
        "--dpi", type=int, default=100, help="1280x720 either way; sets text scale"
    )
    parser.add_argument(
        "--frame",
        type=float,
        help="Render one PNG at this many seconds instead of the MP4",
    )
    args = parser.parse_args()

    if args.out is None:
        suffix = "" if args.theme == "dark" else f"_{args.theme.replace('-', '_')}"
        args.out = OUTPUT_DIR / f"long_term_unemployment{suffix}.mp4"
    th = THEMES[args.theme]

    story = build_story()
    fig, draw = render(story, args.fps, args.dpi, th)
    args.out.parent.mkdir(parents=True, exist_ok=True)

    if args.frame is not None:
        draw(round(args.frame * args.fps))
        png = args.out.with_name(f"{args.out.stem}_t{args.frame:g}.png")
        fig.savefig(png, facecolor=th.surface)
        print(f"🖼️  {png}")
        return

    frames = int(np.ceil(DURATION * args.fps)) + 1
    anim = FuncAnimation(fig, draw, frames=frames, blit=False)
    writer = FFMpegWriter(
        fps=args.fps,
        codec="libx264",
        extra_args=["-pix_fmt", "yuv420p", "-crf", "18", "-preset", "slow"],
    )
    anim.save(args.out, writer=writer, savefig_kwargs={"facecolor": th.surface})
    # A still of the final frame doubles as the video's thumbnail/poster.
    draw(frames - 1)
    poster = args.out.with_suffix(".png")
    fig.savefig(poster, facecolor=th.surface)
    print(f"🎬 {args.out} ({DURATION:.1f}s, {frames} frames)\n🖼️  {poster}")


if __name__ == "__main__":
    main()
