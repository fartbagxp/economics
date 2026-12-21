// The server loader drops NaN rows, so a <Line> would draw straight across a
// hole in the data — GS20's 1987–93 hiatus, Medicaid's 2013–17 gap, SNAP's
// distorted Jan–Feb 2019, or October 2025, when the shutdown cancelled BLS's
// household survey and CPI. This inserts a NaN point
// wherever consecutive points sit more than maxDays apart, which svelteplot
// treats as a line break. Only for monthly data: tooltips keep the
// unbroken series, and quarterly series would break at every point.
const DAY_MS = 864e5;

export function breakGaps(series, maxDays = 45) {
  const out = [];
  for (let i = 0; i < series.length; i++) {
    if (i > 0 && series[i].date - series[i - 1].date > maxDays * DAY_MS) {
      out.push({ date: new Date((series[i].date.getTime() + series[i - 1].date.getTime()) / 2), value: NaN });
    }
    out.push(series[i]);
  }
  return out;
}

// Points with a gap (or the end of the series) on both sides. A one-point line
// segment paints nothing, so these need a dot — otherwise the newest reading
// vanishes when the month before it is missing, as in November 2026, whose
// October has no YoY value because October 2025 CPI was never published.
export function isolatedPoints(series, maxDays = 45) {
  const far = (a, b) => !a || !b || b.date - a.date > maxDays * DAY_MS;
  return series.filter((d, i) => far(series[i - 1], d) && far(d, series[i + 1]));
}
