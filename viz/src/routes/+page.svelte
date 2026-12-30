<script>
  import { onMount } from 'svelte';
  import { Plot, Line, RuleX, RuleY, AreaY, HTMLTooltip, Frame } from 'svelteplot';
  import GapLine from './GapLine.svelte';
  import LazyChart from './LazyChart.svelte';
  import RecessionHover from './RecessionHover.svelte';
  import { breakGaps } from './gaps.js';

  let { data } = $props();

  let theme = $state('light');

  onMount(() => {
    theme = document.documentElement.getAttribute('data-theme') || 'light';
  });

  function toggleTheme() {
    theme = theme === 'dark' ? 'light' : 'dark';
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem('theme', theme);
  }

  function parse(rows) {
    return rows.map((d) => ({ date: new Date(d.date + 'T12:00:00'), value: d.value }));
  }

  // x-axis domain matching a series' own date range, so charts whose data
  // starts later than the recession markers don't show a leading blank gap
  function dataDomain(series) {
    return series.length ? [series[0].date, series[series.length - 1].date] : undefined;
  }

  // Merges named series into a flat array (for HTMLTooltip data) and a date→values Map
  function multiLine(named) {
    const entries = Object.entries(named);
    const all = entries.flatMap(([, arr]) => arr);
    const m = new Map();
    for (const [key, arr] of entries) {
      for (const d of arr) {
        if (!m.has(d.date.getTime())) m.set(d.date.getTime(), { date: d.date });
        m.get(d.date.getTime())[key] = d.value;
      }
    }
    return { all, byDate: m };
  }

  const cutoff = new Date('1994-01-01');
  const midDate = new Date((cutoff.getTime() + new Date().getTime()) / 2);

  const unrate       = $derived(parse(data.series.unrate).filter((d) => d.date >= cutoff));
  const u6rate       = $derived(parse(data.series.u6rate).filter((d) => d.date >= cutoff));
  const ltunempPct   = $derived(parse(data.series.lns13025703).filter((d) => d.date >= cutoff));
  const ltunempCount = $derived(parse(data.series.uemp27ov).filter((d) => d.date >= cutoff));
  const payrollChg    = $derived(parse(data.series.ces0000000001_chg).filter((d) => d.date >= cutoff));
  const payrollChg3mo = $derived(parse(data.series.ces0000000001_chg_3mo).filter((d) => d.date >= cutoff));
  const payrollML = $derived(multiLine({ change: payrollChg, avg3mo: payrollChg3mo }));
  const civpart      = $derived(parse(data.series.civpart).filter((d) => d.date >= cutoff));
  const lfprMen      = $derived(parse(data.series.lns11300001).filter((d) => d.date >= cutoff));
  const lfprWomen    = $derived(parse(data.series.lns11300002).filter((d) => d.date >= cutoff));
  const lfprLtHs     = $derived(parse(data.series.lns11327659));
  const lfprHsOnly   = $derived(parse(data.series.lns11327660));
  const lfprSomeCol  = $derived(parse(data.series.lns11327689));
  const lfprBachPlus = $derived(parse(data.series.lns11327662));

  // Merged dataset so HTMLTooltip fires near any of the 4 education lines
  const eduAllPoints = $derived([
    ...lfprLtHs.map((d) => ({ ...d, cat: 'ltHs' })),
    ...lfprHsOnly.map((d) => ({ ...d, cat: 'hsOnly' })),
    ...lfprSomeCol.map((d) => ({ ...d, cat: 'someCol' })),
    ...lfprBachPlus.map((d) => ({ ...d, cat: 'bachPlus' })),
  ]);

  // Date-keyed lookup for all 4 values so the tooltip can show them together
  const eduByDate = $derived(
    (() => {
      const m = new Map();
      for (const d of lfprBachPlus) m.set(d.date.getTime(), { bachPlus: d.value });
      for (const d of lfprSomeCol) { const e = m.get(d.date.getTime()); if (e) e.someCol = d.value; }
      for (const d of lfprHsOnly)  { const e = m.get(d.date.getTime()); if (e) e.hsOnly  = d.value; }
      for (const d of lfprLtHs)    { const e = m.get(d.date.getTime()); if (e) e.ltHs    = d.value; }
      return m;
    })()
  );
  // JOLTS worker flows, each a percent of total employment. Quits stand in for
  // job switching: most people who quit are moving to another job.
  const hiresRate    = $derived(parse(data.series.jtshir));
  const quitsRate    = $derived(parse(data.series.jtsqur));
  const layoffsRate  = $derived(parse(data.series.jtsldr));
  const joltsML      = $derived(multiLine({ hires: hiresRate, quits: quitsRate, layoffs: layoffsRate }));
  // The same flows as counts: FRED reports thousands, charted in millions
  const toMillions   = (rows) => parse(rows).map((d) => ({ ...d, value: d.value / 1e3 }));
  const hiresCount   = $derived(toMillions(data.series.jtshil));
  const quitsCount   = $derived(toMillions(data.series.jtsqul));
  const layoffsCount = $derived(toMillions(data.series.jtsldl));
  const joltsCountML = $derived(multiLine({ hires: hiresCount, quits: quitsCount, layoffs: layoffsCount }));
  const joltsDomain  = $derived(dataDomain(hiresRate));
  const joltsMid     = $derived(new Date((joltsDomain[0].getTime() + joltsDomain[1].getTime()) / 2));
  const icsa         = $derived(parse(data.series.icsa).filter((d) => d.date >= cutoff));
  const cpiaucsl     = $derived(parse(data.series.cpiaucsl).filter((d) => d.date >= cutoff));
  const cpi_mom      = $derived(parse(data.series.cpiaucsl_mom).filter((d) => d.date >= cutoff));
  const cpi_yoy      = $derived(parse(data.series.cpiaucsl_yoy).filter((d) => d.date >= cutoff));
  const core_cpi_mom = $derived(parse(data.series.cpilfesl_mom).filter((d) => d.date >= cutoff));
  const core_cpi_yoy = $derived(parse(data.series.cpilfesl_yoy).filter((d) => d.date >= cutoff));
  const pce_mom      = $derived(parse(data.series.pcepi_mom).filter((d) => d.date >= cutoff));
  const pce_yoy      = $derived(parse(data.series.pcepi_yoy).filter((d) => d.date >= cutoff));
  const core_pce_mom = $derived(parse(data.series.pcepilfe_mom).filter((d) => d.date >= cutoff));
  const core_pce_yoy = $derived(parse(data.series.pcepilfe_yoy).filter((d) => d.date >= cutoff));
  const ppi_mom      = $derived(parse(data.series.ppifid_mom).filter((d) => d.date >= cutoff));
  const ppi_yoy      = $derived(parse(data.series.ppifid_yoy).filter((d) => d.date >= cutoff));
  const core_ppi_mom = $derived(parse(data.series.ppifes_mom).filter((d) => d.date >= cutoff));
  const core_ppi_yoy = $derived(parse(data.series.ppifes_yoy).filter((d) => d.date >= cutoff));
  const gdp = $derived(parse(data.series.gdp).filter((d) => d.date >= cutoff));
  const umcsent = $derived(parse(data.series.umcsent).filter((d) => d.date >= cutoff));

  const pi            = $derived(parse(data.series.pi).filter((d) => d.date >= cutoff));
  const w875rx1_yoy   = $derived(parse(data.series.w875rx1_yoy).filter((d) => d.date >= cutoff));
  const dspi          = $derived(parse(data.series.dspi).filter((d) => d.date >= cutoff));
  const pce      = $derived(parse(data.series.pce).filter((d) => d.date >= cutoff));
  // Nominal YoY growth of spending (PCE) vs. income (PI). Spending above income
  // means households are funding consumption by saving less or borrowing more.
  const pceYoy   = $derived(parse(data.series.pce_yoy).filter((d) => d.date >= cutoff));
  const piYoy    = $derived(parse(data.series.pi_yoy).filter((d) => d.date >= cutoff));
  const dspiYoy  = $derived(parse(data.series.dspi_yoy).filter((d) => d.date >= cutoff));
  const spendIncML = $derived(multiLine({ spending: pceYoy, income: piYoy, disposable: dspiYoy }));
  const psave    = $derived(parse(data.series.psave).filter((d) => d.date >= cutoff));
  const psavert  = $derived(parse(data.series.psavert).filter((d) => d.date >= cutoff));
  const mich     = $derived(parse(data.series.mich).filter((d) => d.date >= cutoff));
  const t5yie    = $derived(parse(data.series.t5yie).filter((d) => d.date >= cutoff));
  const t10yie   = $derived(parse(data.series.t10yie).filter((d) => d.date >= cutoff));

  // Wage growth vs. inflation — populated after running: python main.py --source fred
  const wageYoy     = $derived(parse(data.series.ces0500000003_yoy).filter((d) => d.date >= cutoff));
  const wageHasData = $derived(wageYoy.length > 0);
  const wageVsInflML = $derived(multiLine({ wage: wageYoy, cpi: cpi_yoy, mich }));
  const wageMid = $derived(wageHasData ? new Date((wageYoy[0].date.getTime() + wageYoy[wageYoy.length - 1].date.getTime()) / 2) : midDate);

  // Real wage growth — BLS Real Earnings (CPI-U deflated), populated by: python main.py --source bls.
  // Above zero, pay is outrunning prices; below zero, it is losing ground.
  const realHourlyYoy = $derived(parse(data.series.ces0500000013_yoy));
  const realWeeklyYoy = $derived(parse(data.series.ces0500000012_yoy));
  const realWageHasData = $derived(realHourlyYoy.length > 0);
  const realWageML = $derived(multiLine({ hourly: realHourlyYoy, weekly: realWeeklyYoy }));
  const realWageMid = $derived(realWageHasData ? new Date((realHourlyYoy[0].date.getTime() + realHourlyYoy[realHourlyYoy.length - 1].date.getTime()) / 2) : midDate);
  // Split hourly into gain/loss bands so the shading flips color at zero
  const realHourlyGain = $derived(breakGaps(realHourlyYoy).map((d) => ({ date: d.date, lo: 0, hi: Math.max(d.value, 0) })));
  const realHourlyLoss = $derived(breakGaps(realHourlyYoy).map((d) => ({ date: d.date, lo: Math.min(d.value, 0), hi: 0 })));
  const realHourlyLatest = $derived(realWageHasData ? realHourlyYoy[realHourlyYoy.length - 1] : null);
  const realWeeklyLatest = $derived(realWeeklyYoy.length ? realWeeklyYoy[realWeeklyYoy.length - 1] : null);

  // FRED debt series (millions → trillions)
  const mortgage    = $derived(parse(data.series.hhmsdodns).filter((d) => d.date >= cutoff).map((d) => ({ ...d, value: d.value / 1e6 })));
  const creditCards = $derived(parse(data.series.revolsl).filter((d) => d.date >= cutoff).map((d) => ({ ...d, value: d.value / 1e6 })));
  const studentLoans = $derived(parse(data.series.sloas).filter((d) => d.date >= cutoff).map((d) => ({ ...d, value: d.value / 1e6 })));
  const autoLoans   = $derived(parse(data.series.mvloas).filter((d) => d.date >= cutoff).map((d) => ({ ...d, value: d.value / 1e6 })));
  const nonrevsl    = $derived(parse(data.series.nonrevsl).filter((d) => d.date >= cutoff).map((d) => ({ ...d, value: d.value / 1e6 })));
  const debtML = $derived(multiLine({ mortgage, creditCards, studentLoans, autoLoans }));

  // NY Fed / Equifax series (millions → trillions) — populated after running: python main.py --source nyfed
  const nyfedCutoff = new Date('1999-01-01');
  const nyfedMortgage    = $derived(parse(data.series.nyfed_mortgage).filter((d) => d.date >= nyfedCutoff).map((d) => ({ ...d, value: d.value / 1e6 })));
  const nyfedHeloc       = $derived(parse(data.series.nyfed_he_revolving).filter((d) => d.date >= nyfedCutoff).map((d) => ({ ...d, value: d.value / 1e6 })));
  const nyfedAuto        = $derived(parse(data.series.nyfed_auto).filter((d) => d.date >= nyfedCutoff).map((d) => ({ ...d, value: d.value / 1e6 })));
  const nyfedCreditCard  = $derived(parse(data.series.nyfed_credit_card).filter((d) => d.date >= nyfedCutoff).map((d) => ({ ...d, value: d.value / 1e6 })));
  const nyfedStudent     = $derived(parse(data.series.nyfed_student).filter((d) => d.date >= nyfedCutoff).map((d) => ({ ...d, value: d.value / 1e6 })));
  const nyfedOther       = $derived(parse(data.series.nyfed_other).filter((d) => d.date >= nyfedCutoff).map((d) => ({ ...d, value: d.value / 1e6 })));
  const nyfedTotal       = $derived(parse(data.series.nyfed_total).filter((d) => d.date >= nyfedCutoff).map((d) => ({ ...d, value: d.value / 1e6 })));
  const nyfedHasData     = $derived(nyfedMortgage.length > 0);
  const nyfedML = $derived(multiLine({ mortgage: nyfedMortgage, heloc: nyfedHeloc, auto: nyfedAuto, creditCard: nyfedCreditCard, student: nyfedStudent, other: nyfedOther }));
  const nyfedMidDate = $derived(nyfedHasData ? new Date((nyfedCutoff.getTime() + new Date().getTime()) / 2) : midDate);
  const nyfedDomain = $derived(dataDomain(nyfedMortgage));

  // NY Fed 90+ day delinquency rates (percent of balance, Q1 2003–present)
  const dqMortgage   = $derived(parse(data.series.nyfed_delinq_mortgage));
  const dqHeloc      = $derived(parse(data.series.nyfed_delinq_he_revolving));
  const dqAuto       = $derived(parse(data.series.nyfed_delinq_auto));
  const dqCreditCard = $derived(parse(data.series.nyfed_delinq_credit_card));
  const dqStudent    = $derived(parse(data.series.nyfed_delinq_student));
  const dqOther      = $derived(parse(data.series.nyfed_delinq_other));
  const dqHasData    = $derived(dqCreditCard.length > 0);
  const dqML = $derived(multiLine({ mortgage: dqMortgage, heloc: dqHeloc, auto: dqAuto, creditCard: dqCreditCard, student: dqStudent, other: dqOther }));
  const dqMid = $derived(dqHasData ? new Date((dqCreditCard[0].date.getTime() + dqCreditCard[dqCreditCard.length - 1].date.getTime()) / 2) : midDate);
  const dqDomain = $derived(dataDomain(dqCreditCard));

  const incomeML  = $derived(multiLine({ income: pi, disposable: dspi }));
  const inflExpML = $derived(multiLine({ mich: mich, b5y: t5yie, b10y: t10yie }));

  // Interest rates
  const ratesCutoff = new Date('1977-02-01');
  const gs2       = $derived(parse(data.series.gs2).filter((d) => d.date >= ratesCutoff));
  const gs10      = $derived(parse(data.series.gs10).filter((d) => d.date >= ratesCutoff));
  const gs20      = $derived(parse(data.series.gs20).filter((d) => d.date >= ratesCutoff));
  const gs30      = $derived(parse(data.series.gs30).filter((d) => d.date >= ratesCutoff));
  const fedfunds  = $derived(parse(data.series.fedfunds).filter((d) => d.date >= ratesCutoff));
  const ratesML   = $derived(multiLine({ fedfunds, gs2, gs10, gs20, gs30 }));
  const ratesMid  = $derived(new Date((ratesCutoff.getTime() + new Date().getTime()) / 2));
  const targetBand = $derived((() => {
    const lowerMap = new Map(parse(data.series.dfedtarl).map((d) => [d.date.getTime(), d.value]));
    return parse(data.series.dfedtaru).map((d) => ({
      date: d.date,
      upper: d.value,
      lower: lowerMap.get(d.date.getTime()) ?? d.value,
    }));
  })());

  // Energy
  const oilCutoff = new Date('2000-01-01');
  const brentSpot     = $derived(parse(data.series.dcoilbrenteu).filter((d) => d.date >= oilCutoff));
  const brentFutures  = $derived(parse(data.series.brent_futures_curve));
  const hasFutures    = $derived(brentFutures.length > 0);
  const oilMidDate    = $derived(new Date((oilCutoff.getTime() + (hasFutures ? brentFutures[brentFutures.length - 1].date.getTime() : new Date().getTime())) / 2));
  const today         = new Date();
  const brentML       = $derived(hasFutures ? multiLine({ spot: brentSpot, futures: brentFutures }) : multiLine({ spot: brentSpot }));

  // Supply chain — populated after running: python main.py --source gscpi
  const gscpi        = $derived(parse(data.series.gscpi));
  const gscpiHasData = $derived(gscpi.length > 0);
  const gscpiMid     = $derived(gscpiHasData ? new Date((gscpi[0].date.getTime() + gscpi[gscpi.length - 1].date.getTime()) / 2) : midDate);

  // Regional Fed manufacturing surveys (ISM PMI proxies) — populated after running: python main.py --source fred
  const philly    = $derived(parse(data.series.gacdfsa066msfrbphi));
  const empire    = $derived(parse(data.series.gacdisa066msfrbny));
  const dallas    = $derived(parse(data.series.bactsamfrbdal));
  const manufHasData = $derived(philly.length > 0);
  const manufML   = $derived(multiLine({ philly, empire, dallas }));
  const manufMid  = $derived(manufHasData ? new Date((philly[0].date.getTime() + philly[philly.length - 1].date.getTime()) / 2) : midDate);

  // Social program enrollment (millions) — populated after running:
  // python main.py --source snap / --source medicare / --source medicaid
  const snapPersons      = $derived(parse(data.series.snap_persons).map((d) => ({ ...d, value: d.value / 1e6 })));
  const medicareEnrolled = $derived(parse(data.series.medicare_total_enrollment).map((d) => ({ ...d, value: d.value / 1e6 })));
  const medicaidEnrolled = $derived(parse(data.series.medicaid_chip_enrollment).map((d) => ({ ...d, value: d.value / 1e6 })));
  const snapHasData     = $derived(snapPersons.length > 0);
  const medicareHasData = $derived(medicareEnrolled.length > 0);
  const medicaidHasData = $derived(medicaidEnrolled.length > 0);
  const snapMid     = $derived(snapHasData ? new Date((snapPersons[0].date.getTime() + snapPersons[snapPersons.length - 1].date.getTime()) / 2) : midDate);
  const medicareMid = $derived(medicareHasData ? new Date((medicareEnrolled[0].date.getTime() + medicareEnrolled[medicareEnrolled.length - 1].date.getTime()) / 2) : midDate);
  const medicaidMid = $derived(medicaidHasData ? new Date((medicaidEnrolled[0].date.getTime() + medicaidEnrolled[medicaidEnrolled.length - 1].date.getTime()) / 2) : midDate);
  const medicareDomain = $derived(dataDomain(medicareEnrolled));
  const medicaidDomain = $derived(dataDomain(medicaidEnrolled));

  // Consumer spending by age of reference person (BLS Consumer Expenditure
  // Survey, annual, current dollars) — populated after running: python main.py --source ce
  const ceAll   = $derived(parse(data.series.ce_totalexp_all));
  const ceLt25  = $derived(parse(data.series.ce_totalexp_lt25));
  const ce2534  = $derived(parse(data.series.ce_totalexp_25_34));
  const ce3544  = $derived(parse(data.series.ce_totalexp_35_44));
  const ce4554  = $derived(parse(data.series.ce_totalexp_45_54));
  const ce5564  = $derived(parse(data.series.ce_totalexp_55_64));
  const ce65up  = $derived(parse(data.series.ce_totalexp_65up));
  const ceHasData = $derived(ceAll.length > 0);
  const ceML = $derived(multiLine({ lt25: ceLt25, a2534: ce2534, a3544: ce3544, a4554: ce4554, a5564: ce5564, a65up: ce65up, all: ceAll }));
  const ceMid = $derived(ceHasData ? new Date((ceAll[0].date.getTime() + ceAll[ceAll.length - 1].date.getTime()) / 2) : midDate);
  const ceDomain = $derived(dataDomain(ceAll));

  const medianIncome    = $derived(parse(data.series.mehoinusa672n ?? []));
  const povertyRate     = $derived(parse(data.series.census_poverty_rate ?? []));
  const incomeHasData   = $derived(medianIncome.length > 0);
  const povertyHasData  = $derived(povertyRate.length > 0);
  const medianIncomeMid = $derived(incomeHasData ? new Date((medianIncome[0].date.getTime() + medianIncome[medianIncome.length - 1].date.getTime()) / 2) : midDate);
  const povertyRateMid  = $derived(povertyHasData ? new Date((povertyRate[0].date.getTime() + povertyRate[povertyRate.length - 1].date.getTime()) / 2) : midDate);
  // FRED units read e.g. "2025 C-CPI-U Dollars"; the base year moves each September
  const incomeDollarYear = $derived(data.metadata.mehoinusa672n?.units?.match(/^\d{4}/)?.[0] ?? '');

  // Mortgage rates (Freddie Mac PMMS, weekly; stored sparse — monthly before the last 5 years)
  const mort30 = $derived(parse(data.series.mortgage30us).filter((d) => d.date >= ratesCutoff));
  const mort15 = $derived(parse(data.series.mortgage15us).filter((d) => d.date >= ratesCutoff));
  const mortML = $derived(multiLine({ m30: mort30, m15: mort15 }));

  // Retail gasoline & diesel prices (EIA via FRED, weekly; stored sparse — monthly before the last 5 years)
  const gasoline = $derived(parse(data.series.gasregw));
  const diesel   = $derived(parse(data.series.gasdesw));
  const fuelML   = $derived(multiLine({ gas: gasoline, diesel }));
  const fuelMid  = $derived(new Date(((gasoline[0]?.date.getTime() ?? midDate.getTime()) + new Date().getTime()) / 2));

  const cpiYoyML  = $derived(multiLine({ headline: cpi_yoy,     core: core_cpi_yoy }));
  const pceYoyML  = $derived(multiLine({ headline: pce_yoy,     core: core_pce_yoy }));
  const ppiYoyML  = $derived(multiLine({ headline: ppi_yoy,     core: core_ppi_yoy }));
  const coreYoyML = $derived(multiLine({ cpi: core_cpi_yoy, pce: core_pce_yoy, ppi: core_ppi_yoy }));
  const cpiMomML  = $derived(multiLine({ headline: cpi_mom,     core: core_cpi_mom }));
  const pceMomML  = $derived(multiLine({ headline: pce_mom,     core: core_pce_mom }));
  const ppiMomML  = $derived(multiLine({ headline: ppi_mom,     core: core_ppi_mom }));
  const coreMomML = $derived(multiLine({ cpi: core_cpi_mom, pce: core_pce_mom, ppi: core_ppi_mom }));

  const recessions = [
    { start: new Date('1990-07-01'), end: new Date('1991-03-01'), label: 'Early-1990s recession' },
    { start: new Date('2001-03-01'), end: new Date('2001-11-01'), label: 'Dot-com recession' },
    { start: new Date('2007-12-01'), end: new Date('2009-06-01'), label: 'Great Recession' },
    { start: new Date('2020-02-01'), end: new Date('2020-04-01'), label: 'COVID-19 recession' }
  ].filter((r) => r.end >= cutoff);

  // Recession start/end dates as flat list, for drawing two boundary lines per
  // recession instead of a filled band (a filled rect reads as a solid block
  // in dark mode where it overlaps gridlines/rules)
  const recessionLines = recessions.flatMap((r) => [r.start, r.end]);

  // Household net worth by wealth percentile (Fed Distributional Financial
  // Accounts) against total public debt. Source levels are millions of dollars;
  // both are charted in trillions on a single axis — sharing one scale is the
  // point of the comparison, so this is deliberately not a two-axis chart.
  const wealthRows = $derived(
    (data.wealth ?? []).map((d) => {
      const bottom50 = d.bottom_50pct / 1e6;
      const mid40    = d.pct_50_90 / 1e6;
      const next9    = d.pct_90_99 / 1e6;
      const top01    = d.top_0_1pct / 1e6;
      const next09   = d.pct_99_99_9 / 1e6;
      const top1     = top01 + next09;
      // cumulative band edges, stacked from the baseline up: poorest at the bottom
      const e1 = bottom50;
      const e2 = e1 + mid40;
      const e3 = e2 + next9;
      const e4 = e3 + top1;
      return {
        date: new Date(d.date + 'T12:00:00'),
        bottom50, mid40, next9, top1, top01, next99: next09 + next9,
        base: 0, e1, e2, e3, e4, total: e4,
      };
    })
  );
  const wealthHasData = $derived(wealthRows.length > 0);
  const wealthDomain  = $derived(dataDomain(wealthRows));
  const wealthStart   = $derived(wealthHasData ? wealthRows[0].date : cutoff);
  const wealthByDate  = $derived(new Map(wealthRows.map((d) => [d.date.getTime(), d])));

  // Share of total household net worth, regrouped the way the Fed and press
  // usually quote it: top 0.1%, next 9.9% (90th–99.9th), next 40%, bottom 50%.
  // Shares rather than levels, because the levels chart is dominated by overall
  // asset-price growth and hides the shift between groups.
  const wealthShareGroups = [
    { key: 'top01',    label: 'Top 0.1%',   color: 'var(--wealth-4)' },
    { key: 'next99',   label: 'Next 9.9%',  color: 'var(--wealth-3)' },
    { key: 'mid40',    label: 'Next 40%',   color: 'var(--wealth-2)' },
    { key: 'bottom50', label: 'Bottom 50%', color: 'var(--wealth-1)' },
  ];
  const wealthShareRows = $derived(
    wealthRows.map((d) => ({
      date: d.date,
      ...Object.fromEntries(wealthShareGroups.map((g) => [g.key, (d[g.key] / d.total) * 100])),
    }))
  );
  const wealthShareSeries = $derived(
    wealthShareGroups.map((g) => ({
      ...g,
      points: wealthShareRows.map((d) => ({ date: d.date, value: d[g.key] })),
    }))
  );
  const wealthShareByDate    = $derived(new Map(wealthShareRows.map((d) => [d.date.getTime(), d])));
  const wealthShareTipPoints = $derived(wealthShareSeries.flatMap((s) => s.points));
  const wealthShareFirst     = $derived(wealthShareRows[0]);
  const wealthShareLast      = $derived(wealthShareRows[wealthShareRows.length - 1]);

  // Quarterly total public debt, trimmed to the wealth window. FRED dates each
  // quarter at its first day and stores the end-of-quarter level — the same
  // convention as the DFA levels, so the two line up quarter for quarter.
  const nationalDebt = $derived(
    parse(data.series.gfdebtn)
      .map((d) => ({ ...d, value: d.value / 1e6 }))
      .filter((d) => d.date >= wealthStart)
  );
  const debtByDate = $derived(new Map(nationalDebt.map((d) => [d.date.getTime(), d.value])));

  // HTMLTooltip matches the nearest point within 25px, so a ladder of points per
  // quarter keeps the full height of the stack hoverable, not just its edges
  const wealthTipPoints = $derived(
    wealthRows
      .flatMap((d) => Array.from({ length: 12 }, (_, i) => ({ date: d.date, value: (d.total * i) / 11 })))
      .concat(nationalDebt)
  );

  // Consumers entering bankruptcy each quarter, stacked by age band (NY Fed
  // Consumer Credit Panel). Bands are an ordered ladder, so they get one hue
  // stepped light-to-dark rather than six unrelated colors.
  //
  // The total line is the panel's own national figure, NOT the sum of the bands:
  // filers with an unknown birth year are absent from the bands, which leaves
  // them summing up to ~13% short in the early 2000s (~0.2% today). The visible
  // gap between the stack top and the total line is that residual. The two come
  // from separately computed sheets, so the gap is not strictly one-signed —
  // 2024:Q3 has the bands 1.4% above the total.
  const bankruptcyRows = $derived(
    (data.bankruptcyByAge ?? []).map((d) => {
      const b1 = d.age_18_29 / 1e3;
      const b2 = d.age_30_39 / 1e3;
      const b3 = d.age_40_49 / 1e3;
      const b4 = d.age_50_59 / 1e3;
      const b5 = d.age_60_69 / 1e3;
      const b6 = d.age_70up / 1e3;
      // cumulative band edges, stacked from the baseline up: youngest at the bottom
      const e1 = b1;
      const e2 = e1 + b2;
      const e3 = e2 + b3;
      const e4 = e3 + b4;
      const e5 = e4 + b5;
      const e6 = e5 + b6;
      return {
        date: new Date(d.date + 'T12:00:00'),
        b1, b2, b3, b4, b5, b6,
        base: 0, e1, e2, e3, e4, e5, e6, banded: e6,
      };
    })
  );
  const bankruptcyHasData = $derived(bankruptcyRows.length > 0);
  const bankruptcyDomain  = $derived(dataDomain(bankruptcyRows));
  const bankruptcyStart   = $derived(bankruptcyHasData ? bankruptcyRows[0].date : cutoff);
  const bankruptcyByDate  = $derived(new Map(bankruptcyRows.map((d) => [d.date.getTime(), d])));
  const bankruptcyTotal = $derived(
    parse(data.series.nyfed_bankruptcy_total)
      .map((d) => ({ ...d, value: d.value / 1e3 }))
      .filter((d) => d.date >= bankruptcyStart)
  );
  const bankruptcyTotalByDate = $derived(new Map(bankruptcyTotal.map((d) => [d.date.getTime(), d.value])));
  // A ladder of points per quarter keeps the whole stack height hoverable,
  // matching the wealth chart's tooltip behaviour
  const bankruptcyTipPoints = $derived(
    bankruptcyRows
      .flatMap((d) => Array.from({ length: 12 }, (_, i) => ({ date: d.date, value: (d.banded * i) / 11 })))
      .concat(bankruptcyTotal)
  );
  // The 2005 spike is nearly twice any other quarter, so it lands flush against
  // the frame on an auto domain — a little headroom keeps its apex readable
  const bankruptcyMax = $derived(
    Math.max(0, ...bankruptcyRows.map((d) => d.banded), ...bankruptcyTotal.map((d) => d.value))
  );
  // BAPCPA took effect 2005-10-17; filings spiked ahead of it, then collapsed
  const bapcpa = { start: new Date('2005-07-01'), end: new Date('2005-10-01'), label: 'BAPCPA filing rush' };

  // The shared recession list is trimmed to the 1994 cutoff most charts use;
  // this one starts in 1989, so it carries the early-1990s recession as well.
  const early90sRecession = { start: new Date('1990-07-01'), end: new Date('1991-03-01'), label: 'Early-1990s recession' };
  const wealthRecessions = [early90sRecession, ...recessions];
  const wealthRecessionLines = wealthRecessions.flatMap((r) => [r.start, r.end]);
  const treasuryLatest = $derived(data.treasuryDebtLatest);

  // Point-in-time markers surfaced in tooltips only — no extra ink on the charts
  const events = [
    { month: '2008-09', label: 'Lehman Brothers collapse' },
    { month: '2011-08', label: 'S&P downgrades U.S. credit rating' },
    { month: '2015-12', label: 'Fed liftoff from zero rates' },
    { month: '2022-03', label: 'Fed tightening cycle begins' },
    { month: '2023-03', label: 'SVB / regional-bank stress' },
  ];

  // Oil-specific shaded band — only surfaced on the Brent crude chart, since this
  // is a supply-side/geopolitical event rather than a broad macroeconomic one
  const oilBands = [
    { start: new Date('2026-04-01'), end: new Date('2026-05-01'), label: 'Strait of Hormuz shutdown' },
  ];

  // Student-loan-specific band — only surfaced on the delinquency chart. Federal
  // student loan payments resumed Oct 2023 after the pandemic pause, but a 12-month
  // "on-ramp" kept missed payments off credit reports. Once that ended in late 2024,
  // servicers resumed reporting delinquencies, so the rate jumps from ~0.5% (Q4 2024)
  // to ~7.7% (Q1 2025) — a reporting-resumption spike, not a sudden change in borrower behavior
  const studentLoanBands = [
    { start: new Date('2025-01-01'), end: new Date('2025-03-01'), label: 'On-ramp ends — student loan delinquencies resume credit reporting' },
  ];

  // Recession band / event annotations for the hovered date, shown inside the
  // existing line tooltips so no second hover layer is needed
  function annotationsFor(date, extraBands = []) {
    const notes = [];
    for (const r of [...recessions, ...extraBands]) {
      if (date >= r.start && date <= r.end) notes.push(`${r.label} (${fmt(r.start)} – ${fmt(r.end)})`);
    }
    const ym = `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}`;
    for (const e of events) {
      if (e.month === ym) notes.push(e.label);
    }
    return notes;
  }

  function tipTransform(datum) {
    if (!datum) return 'translate(8px, -50%)';
    return datum.date > midDate
      ? 'translate(calc(-100% - 8px), -50%)'
      : 'translate(8px, -50%)';
  }

  function fmt(d) {
    if (!d) return '';
    const date = d instanceof Date ? d : new Date(d);
    return date.toLocaleDateString('en-US', { year: 'numeric', month: 'short' });
  }

  function fredUrl(id) {
    return `https://fred.stlouisfed.org/series/${id.toUpperCase()}`;
  }

  function blsUrl(id) {
    return `https://data.bls.gov/timeseries/${id.toUpperCase()}`;
  }

</script>

<svelte:head>
  <title>US Economic Dashboard</title>
</svelte:head>

<main>
  <div class="page-header">
    <div>
      <h1>US Economic Dashboard</h1>
      <p class="subtitle">US economic data from FRED, BLS, NY Fed, USDA, and CMS</p>
    </div>
    <button
      class="theme-toggle"
      onclick={toggleTheme}
      aria-label="Toggle dark mode"
      title="Toggle dark mode">
      {#if theme === 'dark'}
        <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <circle cx="12" cy="12" r="4" />
          <path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41" />
        </svg>
      {:else}
        <svg viewBox="0 0 24 24" width="18" height="18" fill="currentColor" aria-hidden="true">
          <path d="M20.354 15.354A9 9 0 0 1 8.646 3.646 9.003 9.003 0 1 0 20.354 15.354Z" />
        </svg>
      {/if}
    </button>
  </div>

  <!-- ── Labor Market ─────────────────────────────────────────── -->
  <h3 class="section-label">Labor Market</h3>
  <section class="grid">

    <!-- Unemployment Rate (U-3) -->
    <div class="card" id="unrate">
      <h2>Unemployment Rate (U-3) <a class="anchor-link" href="#unrate">#</a></h2>
      <p class="meta">Monthly · Seasonally Adjusted · Percent · Official measure</p>
      <LazyChart height={220}>
      <Plot height={220} marginLeft={44} marginRight={10} x={{ type: 'time' }} y={{ label: '%', grid: true }}>
        <Frame />
        <RuleY data={[0]} />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <GapLine data={unrate} x="date" y="value" stroke="#1a6faf" strokeWidth={1.5} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={unrate} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                <div class="tip" style:transform={tipTransform(datum)}>
                  <span class="tip-label">Unemployment Rate (U-3)</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  <span class="tip-val">{datum.value.toFixed(1)}%</span>
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">Source: <a href={fredUrl('unrate')} target="_blank" rel="noopener">FRED / UNRATE</a></p>
    </div>

    <!-- U-6 Unemployment -->
    <div class="card" id="u6rate">
      <h2>U-6 Unemployment Rate <a class="anchor-link" href="#u6rate">#</a></h2>
      <p class="meta">Monthly · Seasonally Adjusted · Percent · Broadest measure</p>
      <LazyChart height={220}>
      <Plot height={220} marginLeft={44} marginRight={10} x={{ type: 'time' }} y={{ label: '%', grid: true }}>
        <Frame />
        <RuleY data={[0]} />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <GapLine data={u6rate} x="date" y="value" stroke="#6a4c93" strokeWidth={1.5} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={u6rate} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                <div class="tip" style:transform={tipTransform(datum)}>
                  <span class="tip-label">U-6 Unemployment</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  <span class="tip-val">{datum.value.toFixed(1)}%</span>
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">Source: <a href={fredUrl('u6rate')} target="_blank" rel="noopener">FRED / U6RATE</a></p>
    </div>

    <!-- Long-term Unemployed — % of total -->
    <div class="card" id="ltunemp-pct">
      <h2>Long-Term Unemployed (27+ Weeks) <a class="anchor-link" href="#ltunemp-pct">#</a></h2>
      <p class="meta">Monthly · Seasonally Adjusted · % of Total Unemployed</p>
      <LazyChart height={220}>
      <Plot height={220} marginLeft={44} marginRight={10} x={{ type: 'time' }} y={{ label: '%', grid: true }}>
        <Frame />
        <RuleY data={[0]} />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <GapLine data={ltunempPct} x="date" y="value" stroke="#d62828" strokeWidth={1.5} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={ltunempPct} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                <div class="tip" style:transform={tipTransform(datum)}>
                  <span class="tip-label">Long-Term Unemployed</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  <span class="tip-val">{datum.value.toFixed(1)}%</span>
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">Source: <a href={fredUrl('lns13025703')} target="_blank" rel="noopener">FRED / LNS13025703</a></p>
    </div>

    <!-- Long-term Unemployed — count -->
    <div class="card" id="ltunemp-count">
      <h2>Long-Term Unemployed — Count <a class="anchor-link" href="#ltunemp-count">#</a></h2>
      <p class="meta">Monthly · Seasonally Adjusted · Thousands of Persons</p>
      <LazyChart height={220}>
      <Plot height={220} marginLeft={54} marginRight={10} x={{ type: 'time' }} y={{ label: 'Thousands', grid: true }}>
        <Frame />
        <RuleY data={[0]} />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <GapLine data={ltunempCount} x="date" y="value" stroke="#e07a5f" strokeWidth={1.5} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={ltunempCount} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                <div class="tip" style:transform={tipTransform(datum)}>
                  <span class="tip-label">Long-Term Unemployed</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  <span class="tip-val">{datum.value.toLocaleString('en-US', { maximumFractionDigits: 0 })}K</span>
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">Source: <a href={fredUrl('uemp27ov')} target="_blank" rel="noopener">FRED / UEMP27OV</a></p>
    </div>

    <!-- Total Nonfarm Payrolls — Monthly Change -->
    <div class="card wide" id="payrolls">
      <h2>Total Nonfarm Payrolls — Monthly Change <a class="anchor-link" href="#payrolls">#</a></h2>
      <p class="meta">
        Monthly · Seasonally Adjusted · Thousands of Jobs · Y-axis uses a symlog scale so the
        April 2020 COVID outlier (-20,469K) doesn't flatten normal month-to-month variation ·
        <span class="legend-swatch" style="background:#a8dadc"></span> Monthly Change &nbsp;
        <span class="legend-swatch" style="background:#457b9d"></span> 3-Month Average
      </p>
      <LazyChart height={220}>
      <Plot height={220} marginLeft={54} marginRight={10} x={{ type: 'time' }} y={{ label: 'Thousands', grid: true, type: 'symlog' }}>
        <Frame />
        <RuleY data={[0]} />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <Line data={payrollChg} x="date" y="value" stroke="#a8dadc" strokeWidth={1.5} />
        <Line data={payrollChg3mo} x="date" y="value" stroke="#457b9d" strokeWidth={2} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={payrollML.all} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                {const v = $derived(payrollML.byDate.get(datum.date.getTime()))}
                <div class="tip" style:transform={tipTransform(datum)}>
                  <span class="tip-label">Nonfarm Payrolls — Change</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  {#if v}
                    <span class="tip-edu-row"><span><span style="color:#a8dadc">●</span> Monthly</span><b>{v.change?.toLocaleString('en-US', { maximumFractionDigits: 0 })}K</b></span>
                    <span class="tip-edu-row"><span><span style="color:#457b9d">●</span> 3-Mo Avg</span><b>{v.avg3mo?.toLocaleString('en-US', { maximumFractionDigits: 0 })}K</b></span>
                  {/if}
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">Source: <a href={blsUrl('ces0000000001')} target="_blank" rel="noopener">BLS / CES0000000001</a></p>
    </div>

    <!-- Labor Force Participation -->
    <div class="card wide" id="civpart">
      <h2>Labor Force Participation Rate <a class="anchor-link" href="#civpart">#</a></h2>
      <p class="meta">Monthly · Seasonally Adjusted · Percent</p>
      <LazyChart height={220}>
      <Plot height={220} marginLeft={44} marginRight={10} x={{ type: 'time' }} y={{ label: '%', grid: true }}>
        <Frame />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <GapLine data={civpart} x="date" y="value" stroke="#457b9d" strokeWidth={1.5} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={civpart} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                <div class="tip" style:transform={tipTransform(datum)}>
                  <span class="tip-label">Labor Force Participation</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  <span class="tip-val">{datum.value.toFixed(1)}%</span>
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">Source: <a href={fredUrl('civpart')} target="_blank" rel="noopener">FRED / CIVPART</a></p>
    </div>

    <!-- LFPR Men -->
    <div class="card" id="lfpr-men">
      <h2>Labor Force Participation — Men <a class="anchor-link" href="#lfpr-men">#</a></h2>
      <p class="meta">Monthly · Seasonally Adjusted · Percent</p>
      <LazyChart height={220}>
      <Plot height={220} marginLeft={44} marginRight={10} x={{ type: 'time' }} y={{ label: '%', grid: true }}>
        <Frame />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <GapLine data={lfprMen} x="date" y="value" stroke="#1a6faf" strokeWidth={1.5} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={lfprMen} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                <div class="tip" style:transform={tipTransform(datum)}>
                  <span class="tip-label">LFPR Men</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  <span class="tip-val">{datum.value.toFixed(1)}%</span>
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">Source: <a href={fredUrl('lns11300001')} target="_blank" rel="noopener">FRED / LNS11300001</a></p>
    </div>

    <!-- LFPR Women -->
    <div class="card" id="lfpr-women">
      <h2>Labor Force Participation — Women <a class="anchor-link" href="#lfpr-women">#</a></h2>
      <p class="meta">Monthly · Seasonally Adjusted · Percent</p>
      <LazyChart height={220}>
      <Plot height={220} marginLeft={44} marginRight={10} x={{ type: 'time' }} y={{ label: '%', grid: true }}>
        <Frame />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <GapLine data={lfprWomen} x="date" y="value" stroke="#e76f51" strokeWidth={1.5} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={lfprWomen} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                <div class="tip" style:transform={tipTransform(datum)}>
                  <span class="tip-label">LFPR Women</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  <span class="tip-val">{datum.value.toFixed(1)}%</span>
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">Source: <a href={fredUrl('lns11300002')} target="_blank" rel="noopener">FRED / LNS11300002</a></p>
    </div>

    <!-- LFPR by Educational Attainment -->
    <div class="card wide" id="lfpr-edu">
      <h2>Labor Force Participation by Educational Attainment (25+) <a class="anchor-link" href="#lfpr-edu">#</a></h2>
      <p class="meta">
        Monthly · Seasonally Adjusted · Percent · Data from Jan 1992 ·
        <span class="legend-swatch" style="background:#bc4749"></span> Less than HS &nbsp;
        <span class="legend-swatch" style="background:#f4a261"></span> HS grad, no college &nbsp;
        <span class="legend-swatch" style="background:#457b9d"></span> Some college / Associate &nbsp;
        <span class="legend-swatch" style="background:#2a9d8f"></span> Bachelor's and higher
      </p>
      <LazyChart height={300}>
      <Plot height={300} marginLeft={44} marginRight={10} x={{ type: 'time' }} y={{ label: '%', grid: true }}>
        <Frame />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <GapLine data={lfprLtHs}     x="date" y="value" stroke="#bc4749" strokeWidth={1.5} />
        <GapLine data={lfprHsOnly}   x="date" y="value" stroke="#f4a261" strokeWidth={1.5} />
        <GapLine data={lfprSomeCol}  x="date" y="value" stroke="#457b9d" strokeWidth={1.5} />
        <GapLine data={lfprBachPlus} x="date" y="value" stroke="#2a9d8f" strokeWidth={1.5} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={eduAllPoints} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                {const edu = $derived(eduByDate.get(datum.date.getTime()))}
                <div class="tip" style:transform={tipTransform(datum)}>
                  <span class="tip-label">LFPR by Education (25+)</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  {#if edu}
                    <span class="tip-edu-row"><span><span style="color:#2a9d8f">●</span> Bach+</span><b>{edu.bachPlus?.toFixed(1)}%</b></span>
                    <span class="tip-edu-row"><span><span style="color:#457b9d">●</span> Some col</span><b>{edu.someCol?.toFixed(1)}%</b></span>
                    <span class="tip-edu-row"><span><span style="color:#f4a261">●</span> HS only</span><b>{edu.hsOnly?.toFixed(1)}%</b></span>
                    <span class="tip-edu-row"><span><span style="color:#bc4749">●</span> &lt; HS</span><b>{edu.ltHs?.toFixed(1)}%</b></span>
                  {/if}
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">Source: FRED — <a href={fredUrl('lns11327659')} target="_blank" rel="noopener">LNS11327659</a> · <a href={fredUrl('lns11327660')} target="_blank" rel="noopener">LNS11327660</a> · <a href={fredUrl('lns11327689')} target="_blank" rel="noopener">LNS11327689</a> · <a href={fredUrl('lns11327662')} target="_blank" rel="noopener">LNS11327662</a></p>
    </div>

    <!-- Hires, Quits, Layoffs (JOLTS) -->
    <div class="card wide" id="jolts">
      <h2>Hiring, Quits &amp; Layoffs <a class="anchor-link" href="#jolts">#</a></h2>
      <p class="meta">
        Monthly · Seasonally Adjusted · Percent of Total Employment ·
        <span class="legend-swatch" style="background:#1a6faf"></span> Hires &nbsp;
        <span class="legend-swatch" style="background:#2a9d8f"></span> Quits (job switching) &nbsp;
        <span class="legend-swatch" style="background:#bc4749"></span> Layoffs &amp; discharges
      </p>
      <LazyChart height={300}>
      <Plot height={300} marginLeft={44} marginRight={10} x={{ type: 'time', domain: joltsDomain }} y={{ label: '%', grid: true }}>
        <Frame />
        <RuleY data={[0]} />
        <RuleX data={recessionLines.filter((d) => d >= joltsDomain[0])} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <GapLine data={hiresRate}   x="date" y="value" stroke="#1a6faf" strokeWidth={1.5} />
        <GapLine data={quitsRate}   x="date" y="value" stroke="#2a9d8f" strokeWidth={1.5} />
        <GapLine data={layoffsRate} x="date" y="value" stroke="#bc4749" strokeWidth={1.5} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={joltsML.all} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                {const v = $derived(joltsML.byDate.get(datum.date.getTime()))}
                <div class="tip" style:transform={datum.date > joltsMid ? 'translate(calc(-100% - 8px), -50%)' : 'translate(8px, -50%)'}>
                  <span class="tip-label">Hiring, Quits &amp; Layoffs</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  {#if v}
                    {#if v.hires != null}<span class="tip-edu-row"><span><span style="color:#1a6faf">●</span> Hires</span><b>{v.hires.toFixed(1)}%</b></span>{/if}
                    {#if v.quits != null}<span class="tip-edu-row"><span><span style="color:#2a9d8f">●</span> Quits</span><b>{v.quits.toFixed(1)}%</b></span>{/if}
                    {#if v.layoffs != null}<span class="tip-edu-row"><span><span style="color:#bc4749">●</span> Layoffs</span><b>{v.layoffs.toFixed(1)}%</b></span>{/if}
                  {/if}
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">
        Source: BLS Job Openings and Labor Turnover Survey via FRED — <a href={fredUrl('jtshir')} target="_blank" rel="noopener">JTSHIR</a> · <a href={fredUrl('jtsqur')} target="_blank" rel="noopener">JTSQUR</a> · <a href={fredUrl('jtsldr')} target="_blank" rel="noopener">JTSLDR</a>
        &nbsp;· Quits are voluntary departures, a common proxy for job switching; they also include people who leave without a new job.
      </p>
    </div>

    <!-- Hires, Quits, Layoffs (JOLTS) — counts -->
    <div class="card wide" id="jolts-count">
      <h2>Hiring, Quits &amp; Layoffs — Count <a class="anchor-link" href="#jolts-count">#</a></h2>
      <p class="meta">
        Monthly · Seasonally Adjusted · Millions of People per Month ·
        <span class="legend-swatch" style="background:#1a6faf"></span> Hires &nbsp;
        <span class="legend-swatch" style="background:#2a9d8f"></span> Quits (job switching) &nbsp;
        <span class="legend-swatch" style="background:#bc4749"></span> Layoffs &amp; discharges
      </p>
      <LazyChart height={300}>
      <Plot height={300} marginLeft={44} marginRight={10} x={{ type: 'time', domain: joltsDomain }} y={{ label: 'M', grid: true }}>
        <Frame />
        <RuleY data={[0]} />
        <RuleX data={recessionLines.filter((d) => d >= joltsDomain[0])} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <GapLine data={hiresCount}   x="date" y="value" stroke="#1a6faf" strokeWidth={1.5} />
        <GapLine data={quitsCount}   x="date" y="value" stroke="#2a9d8f" strokeWidth={1.5} />
        <GapLine data={layoffsCount} x="date" y="value" stroke="#bc4749" strokeWidth={1.5} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={joltsCountML.all} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                {const v = $derived(joltsCountML.byDate.get(datum.date.getTime()))}
                <div class="tip" style:transform={datum.date > joltsMid ? 'translate(calc(-100% - 8px), -50%)' : 'translate(8px, -50%)'}>
                  <span class="tip-label">Hiring, Quits &amp; Layoffs</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  {#if v}
                    {#if v.hires != null}<span class="tip-edu-row"><span><span style="color:#1a6faf">●</span> Hires</span><b>{v.hires.toFixed(2)}M</b></span>{/if}
                    {#if v.quits != null}<span class="tip-edu-row"><span><span style="color:#2a9d8f">●</span> Quits</span><b>{v.quits.toFixed(2)}M</b></span>{/if}
                    {#if v.layoffs != null}<span class="tip-edu-row"><span><span style="color:#bc4749">●</span> Layoffs</span><b>{v.layoffs.toFixed(2)}M</b></span>{/if}
                  {/if}
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">
        Source: BLS Job Openings and Labor Turnover Survey via FRED — <a href={fredUrl('jtshil')} target="_blank" rel="noopener">JTSHIL</a> · <a href={fredUrl('jtsqul')} target="_blank" rel="noopener">JTSQUL</a> · <a href={fredUrl('jtsldl')} target="_blank" rel="noopener">JTSLDL</a>
        &nbsp;· Quits are voluntary departures, a common proxy for job switching; they also include people who leave without a new job.
      </p>
    </div>

    <!-- Initial Jobless Claims -->
    <div class="card wide" id="icsa">
      <h2>Initial Jobless Claims <a class="anchor-link" href="#icsa">#</a></h2>
      <p class="meta">Weekly · Seasonally Adjusted · Number of Claims</p>
      <LazyChart height={300}>
      <Plot height={300} marginLeft={64} marginRight={10} x={{ type: 'time' }} y={{ label: 'Claims', grid: true }}>
        <Frame />
        <RuleY data={[0]} />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <Line data={icsa} x="date" y="value" stroke="#bc4749" strokeWidth={1.5} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={icsa} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                <div class="tip" style:transform={tipTransform(datum)}>
                  <span class="tip-label">Initial Claims</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  <span class="tip-val">{datum.value.toLocaleString('en-US', { maximumFractionDigits: 0 })}</span>
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">Source: <a href={fredUrl('icsa')} target="_blank" rel="noopener">FRED / ICSA</a></p>
    </div>

  </section>

  <!-- ── Prices & Output ───────────────────────────────────────── -->
  <h3 class="section-label">Prices &amp; Output</h3>
  <section class="grid">

    <!-- CPI -->
    <div class="card" id="cpi">
      <h2>Consumer Price Index (CPI) <a class="anchor-link" href="#cpi">#</a></h2>
      <p class="meta">Monthly · Seasonally Adjusted · Index 1982–84=100</p>
      <LazyChart height={220}>
      <Plot height={220} marginLeft={44} marginRight={10} x={{ type: 'time' }} y={{ label: 'Index', grid: true }}>
        <Frame />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <GapLine data={cpiaucsl} x="date" y="value" stroke="#e76f51" strokeWidth={1.5} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={cpiaucsl} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                <div class="tip" style:transform={tipTransform(datum)}>
                  <span class="tip-label">CPI</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  <span class="tip-val">{datum.value.toFixed(2)}</span>
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">Source: <a href={fredUrl('cpiaucsl')} target="_blank" rel="noopener">FRED / CPIAUCSL</a></p>
    </div>

    <!-- Consumer Sentiment -->
    <div class="card" id="umcsent">
      <h2>Consumer Sentiment (U. Michigan) <a class="anchor-link" href="#umcsent">#</a></h2>
      <p class="meta">Monthly · Not Seasonally Adjusted · Index 1966:Q1=100</p>
      <LazyChart height={220}>
      <Plot height={220} marginLeft={44} marginRight={10} x={{ type: 'time' }} y={{ label: 'Index', grid: true }}>
        <Frame />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <Line data={umcsent} x="date" y="value" stroke="#f4a261" strokeWidth={1.5} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={umcsent} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                <div class="tip" style:transform={tipTransform(datum)}>
                  <span class="tip-label">Consumer Sentiment</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  <span class="tip-val">{datum.value.toFixed(1)}</span>
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">Source: <a href={fredUrl('umcsent')} target="_blank" rel="noopener">FRED / UMCSENT</a></p>
    </div>

    <!-- GDP — full width -->
    <div class="card wide" id="gdp">
      <h2>Gross Domestic Product <a class="anchor-link" href="#gdp">#</a></h2>
      <p class="meta">Quarterly · SAAR · Billions of Dollars</p>
      <LazyChart height={200}>
      <Plot height={200} marginLeft={56} marginRight={10} x={{ type: 'time' }} y={{ label: '$B', grid: true }}>
        <Frame />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <Line data={gdp} x="date" y="value" stroke="#2a9d8f" strokeWidth={1.5} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={gdp} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                <div class="tip" style:transform={tipTransform(datum)}>
                  <span class="tip-label">GDP</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  <span class="tip-val">${datum.value.toLocaleString('en-US', { maximumFractionDigits: 0 })}B</span>
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">Source: <a href={fredUrl('gdp')} target="_blank" rel="noopener">FRED / GDP</a></p>
    </div>

  </section>

  <!-- ── Inflation ────────────────────────────────────────────── -->
  <h3 class="section-label">Inflation</h3>

  <p class="sub-label">Year-over-Year Change (%)</p>
  <section class="grid">

    <div class="card" id="cpi-yoy">
      <h2>CPI — Year-over-Year <a class="anchor-link" href="#cpi-yoy">#</a></h2>
      <p class="meta">
        Monthly · SA ·
        <span class="legend-swatch" style="background:#e63946"></span> Headline &nbsp;
        <span class="legend-swatch dashed" style="border-color:#ff9f43"></span> Core (ex. Food &amp; Energy)
      </p>
      <LazyChart height={220}>
      <Plot height={220} marginLeft={44} marginRight={10} x={{ type: 'time' }} y={{ label: '%', grid: true }}>
        <Frame />
        <RuleY data={[0]} />
        <RuleY data={[2]} stroke="var(--rule-color)" strokeDasharray="4,3" />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <GapLine data={core_cpi_yoy} x="date" y="value" stroke="#ff9f43" strokeWidth={1.5} strokeDasharray="5,3" />
        <GapLine data={cpi_yoy} x="date" y="value" stroke="#e63946" strokeWidth={1.5} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={cpiYoyML.all} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                {const v = $derived(cpiYoyML.byDate.get(datum.date.getTime()))}
                <div class="tip" style:transform={tipTransform(datum)}>
                  <span class="tip-label">CPI YoY</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  {#if v}
                    <span class="tip-edu-row"><span><span style="color:#e63946">●</span> Headline</span><b>{v.headline?.toFixed(2)}%</b></span>
                    <span class="tip-edu-row"><span><span style="color:#ff9f43">●</span> Core</span><b>{v.core?.toFixed(2)}%</b></span>
                  {/if}
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">Source: FRED — <a href={fredUrl('cpiaucsl')} target="_blank" rel="noopener">CPIAUCSL</a> · <a href={fredUrl('cpilfesl')} target="_blank" rel="noopener">CPILFESL</a></p>
    </div>

    <div class="card" id="pce-yoy">
      <h2>PCE — Year-over-Year <a class="anchor-link" href="#pce-yoy">#</a></h2>
      <p class="meta">
        Monthly · SA ·
        <span class="legend-swatch" style="background:#2a9d8f"></span> Headline &nbsp;
        <span class="legend-swatch dashed" style="border-color:#52b788"></span> Core — Fed's preferred
      </p>
      <LazyChart height={220}>
      <Plot height={220} marginLeft={44} marginRight={10} x={{ type: 'time' }} y={{ label: '%', grid: true }}>
        <Frame />
        <RuleY data={[0]} />
        <RuleY data={[2]} stroke="var(--rule-color)" strokeDasharray="4,3" />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <Line data={core_pce_yoy} x="date" y="value" stroke="#52b788" strokeWidth={1.5} strokeDasharray="5,3" />
        <Line data={pce_yoy} x="date" y="value" stroke="#2a9d8f" strokeWidth={1.5} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={pceYoyML.all} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                {const v = $derived(pceYoyML.byDate.get(datum.date.getTime()))}
                <div class="tip" style:transform={tipTransform(datum)}>
                  <span class="tip-label">PCE YoY</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  {#if v}
                    <span class="tip-edu-row"><span><span style="color:#2a9d8f">●</span> Headline</span><b>{v.headline?.toFixed(2)}%</b></span>
                    <span class="tip-edu-row"><span><span style="color:#52b788">●</span> Core</span><b>{v.core?.toFixed(2)}%</b></span>
                  {/if}
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">Source: FRED — <a href={fredUrl('pcepi')} target="_blank" rel="noopener">PCEPI</a> · <a href={fredUrl('pcepilfe')} target="_blank" rel="noopener">PCEPILFE</a></p>
    </div>

    <div class="card wide" id="ppi-yoy">
      <h2>PPI Final Demand — Year-over-Year <a class="anchor-link" href="#ppi-yoy">#</a></h2>
      <p class="meta">
        Monthly · SA · Data from Nov 2009 ·
        <span class="legend-swatch" style="background:#457b9d"></span> Headline &nbsp;
        <span class="legend-swatch dashed" style="border-color:#74b3ce"></span> Core (ex. Foods &amp; Energy)
      </p>
      <LazyChart height={200}>
      <Plot height={200} marginLeft={44} marginRight={10} x={{ type: 'time' }} y={{ label: '%', grid: true }}>
        <Frame />
        <RuleY data={[0]} />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <Line data={core_ppi_yoy} x="date" y="value" stroke="#74b3ce" strokeWidth={1.5} strokeDasharray="5,3" />
        <Line data={ppi_yoy} x="date" y="value" stroke="#457b9d" strokeWidth={1.5} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={ppiYoyML.all} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                {const v = $derived(ppiYoyML.byDate.get(datum.date.getTime()))}
                <div class="tip" style:transform={tipTransform(datum)}>
                  <span class="tip-label">PPI YoY</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  {#if v}
                    <span class="tip-edu-row"><span><span style="color:#457b9d">●</span> Headline</span><b>{v.headline?.toFixed(2)}%</b></span>
                    <span class="tip-edu-row"><span><span style="color:#74b3ce">●</span> Core</span><b>{v.core?.toFixed(2)}%</b></span>
                  {/if}
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">Source: FRED — <a href={fredUrl('ppifid')} target="_blank" rel="noopener">PPIFID</a> · <a href={fredUrl('ppifes')} target="_blank" rel="noopener">PPIFES</a></p>
    </div>

    <div class="card wide" id="core-yoy">
      <h2>Core Inflation Comparison — Year-over-Year <a class="anchor-link" href="#core-yoy">#</a></h2>
      <p class="meta">
        Monthly · SA · Ex. Food &amp; Energy ·
        <span class="legend-swatch" style="background:#ff9f43"></span> Core CPI &nbsp;
        <span class="legend-swatch" style="background:#52b788"></span> Core PCE (Fed's preferred) &nbsp;
        <span class="legend-swatch" style="background:#74b3ce"></span> Core PPI
      </p>
      <LazyChart height={200}>
      <Plot height={200} marginLeft={44} marginRight={10} x={{ type: 'time' }} y={{ label: '%', grid: true }}>
        <Frame />
        <RuleY data={[0]} />
        <RuleY data={[2]} stroke="var(--rule-color)" strokeDasharray="4,3" />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <GapLine data={core_cpi_yoy} x="date" y="value" stroke="#ff9f43" strokeWidth={1.5} />
        <Line data={core_pce_yoy} x="date" y="value" stroke="#52b788" strokeWidth={1.5} />
        <Line data={core_ppi_yoy} x="date" y="value" stroke="#74b3ce" strokeWidth={1.5} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={coreYoyML.all} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                {const v = $derived(coreYoyML.byDate.get(datum.date.getTime()))}
                <div class="tip" style:transform={tipTransform(datum)}>
                  <span class="tip-label">Core Inflation YoY</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  {#if v}
                    <span class="tip-edu-row"><span><span style="color:#ff9f43">●</span> Core CPI</span><b>{v.cpi?.toFixed(2)}%</b></span>
                    <span class="tip-edu-row"><span><span style="color:#52b788">●</span> Core PCE</span><b>{v.pce?.toFixed(2)}%</b></span>
                    <span class="tip-edu-row"><span><span style="color:#74b3ce">●</span> Core PPI</span><b>{v.ppi?.toFixed(2)}%</b></span>
                  {/if}
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">Source: FRED — <a href={fredUrl('cpilfesl')} target="_blank" rel="noopener">CPILFESL</a> · <a href={fredUrl('pcepilfe')} target="_blank" rel="noopener">PCEPILFE</a> · <a href={fredUrl('ppifes')} target="_blank" rel="noopener">PPIFES</a></p>
    </div>

  </section>

  <p class="sub-label">Month-over-Month Change (%)</p>
  <section class="grid">

    <div class="card" id="cpi-mom">
      <h2>CPI — Month-over-Month <a class="anchor-link" href="#cpi-mom">#</a></h2>
      <p class="meta">
        Monthly · SA ·
        <span class="legend-swatch" style="background:#e63946"></span> Headline &nbsp;
        <span class="legend-swatch dashed" style="border-color:#ff9f43"></span> Core (ex. Food &amp; Energy)
      </p>
      <LazyChart height={220}>
      <Plot height={220} marginLeft={44} marginRight={10} x={{ type: 'time' }} y={{ label: '%', grid: true }}>
        <Frame />
        <RuleY data={[0]} />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <GapLine data={core_cpi_mom} x="date" y="value" stroke="#ff9f43" strokeWidth={1.5} strokeDasharray="5,3" />
        <GapLine data={cpi_mom} x="date" y="value" stroke="#e63946" strokeWidth={1.5} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={cpiMomML.all} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                {const v = $derived(cpiMomML.byDate.get(datum.date.getTime()))}
                <div class="tip" style:transform={tipTransform(datum)}>
                  <span class="tip-label">CPI MoM</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  {#if v}
                    <span class="tip-edu-row"><span><span style="color:#e63946">●</span> Headline</span><b>{v.headline?.toFixed(2)}%</b></span>
                    <span class="tip-edu-row"><span><span style="color:#ff9f43">●</span> Core</span><b>{v.core?.toFixed(2)}%</b></span>
                  {/if}
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">Source: FRED — <a href={fredUrl('cpiaucsl')} target="_blank" rel="noopener">CPIAUCSL</a> · <a href={fredUrl('cpilfesl')} target="_blank" rel="noopener">CPILFESL</a></p>
    </div>

    <div class="card" id="pce-mom">
      <h2>PCE — Month-over-Month <a class="anchor-link" href="#pce-mom">#</a></h2>
      <p class="meta">
        Monthly · SA ·
        <span class="legend-swatch" style="background:#2a9d8f"></span> Headline &nbsp;
        <span class="legend-swatch dashed" style="border-color:#52b788"></span> Core — Fed's preferred
      </p>
      <LazyChart height={220}>
      <Plot height={220} marginLeft={44} marginRight={10} x={{ type: 'time' }} y={{ label: '%', grid: true }}>
        <Frame />
        <RuleY data={[0]} />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <Line data={core_pce_mom} x="date" y="value" stroke="#52b788" strokeWidth={1.5} strokeDasharray="5,3" />
        <Line data={pce_mom} x="date" y="value" stroke="#2a9d8f" strokeWidth={1.5} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={pceMomML.all} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                {const v = $derived(pceMomML.byDate.get(datum.date.getTime()))}
                <div class="tip" style:transform={tipTransform(datum)}>
                  <span class="tip-label">PCE MoM</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  {#if v}
                    <span class="tip-edu-row"><span><span style="color:#2a9d8f">●</span> Headline</span><b>{v.headline?.toFixed(2)}%</b></span>
                    <span class="tip-edu-row"><span><span style="color:#52b788">●</span> Core</span><b>{v.core?.toFixed(2)}%</b></span>
                  {/if}
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">Source: FRED — <a href={fredUrl('pcepi')} target="_blank" rel="noopener">PCEPI</a> · <a href={fredUrl('pcepilfe')} target="_blank" rel="noopener">PCEPILFE</a></p>
    </div>

    <div class="card wide" id="ppi-mom">
      <h2>PPI Final Demand — Month-over-Month <a class="anchor-link" href="#ppi-mom">#</a></h2>
      <p class="meta">
        Monthly · SA · Data from Nov 2009 ·
        <span class="legend-swatch" style="background:#457b9d"></span> Headline &nbsp;
        <span class="legend-swatch dashed" style="border-color:#74b3ce"></span> Core (ex. Foods &amp; Energy)
      </p>
      <LazyChart height={200}>
      <Plot height={200} marginLeft={44} marginRight={10} x={{ type: 'time' }} y={{ label: '%', grid: true }}>
        <Frame />
        <RuleY data={[0]} />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <Line data={core_ppi_mom} x="date" y="value" stroke="#74b3ce" strokeWidth={1.5} strokeDasharray="5,3" />
        <Line data={ppi_mom} x="date" y="value" stroke="#457b9d" strokeWidth={1.5} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={ppiMomML.all} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                {const v = $derived(ppiMomML.byDate.get(datum.date.getTime()))}
                <div class="tip" style:transform={tipTransform(datum)}>
                  <span class="tip-label">PPI MoM</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  {#if v}
                    <span class="tip-edu-row"><span><span style="color:#457b9d">●</span> Headline</span><b>{v.headline?.toFixed(2)}%</b></span>
                    <span class="tip-edu-row"><span><span style="color:#74b3ce">●</span> Core</span><b>{v.core?.toFixed(2)}%</b></span>
                  {/if}
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">Source: FRED — <a href={fredUrl('ppifid')} target="_blank" rel="noopener">PPIFID</a> · <a href={fredUrl('ppifes')} target="_blank" rel="noopener">PPIFES</a></p>
    </div>

    <div class="card wide" id="core-mom">
      <h2>Core Inflation Comparison — Month-over-Month <a class="anchor-link" href="#core-mom">#</a></h2>
      <p class="meta">
        Monthly · SA · Ex. Food &amp; Energy ·
        <span class="legend-swatch" style="background:#ff9f43"></span> Core CPI &nbsp;
        <span class="legend-swatch" style="background:#52b788"></span> Core PCE (Fed's preferred) &nbsp;
        <span class="legend-swatch" style="background:#74b3ce"></span> Core PPI
      </p>
      <LazyChart height={200}>
      <Plot height={200} marginLeft={44} marginRight={10} x={{ type: 'time' }} y={{ label: '%', grid: true }}>
        <Frame />
        <RuleY data={[0]} />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <GapLine data={core_cpi_mom} x="date" y="value" stroke="#ff9f43" strokeWidth={1.5} />
        <Line data={core_pce_mom} x="date" y="value" stroke="#52b788" strokeWidth={1.5} />
        <Line data={core_ppi_mom} x="date" y="value" stroke="#74b3ce" strokeWidth={1.5} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={coreMomML.all} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                {const v = $derived(coreMomML.byDate.get(datum.date.getTime()))}
                <div class="tip" style:transform={tipTransform(datum)}>
                  <span class="tip-label">Core Inflation MoM</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  {#if v}
                    <span class="tip-edu-row"><span><span style="color:#ff9f43">●</span> Core CPI</span><b>{v.cpi?.toFixed(2)}%</b></span>
                    <span class="tip-edu-row"><span><span style="color:#52b788">●</span> Core PCE</span><b>{v.pce?.toFixed(2)}%</b></span>
                    <span class="tip-edu-row"><span><span style="color:#74b3ce">●</span> Core PPI</span><b>{v.ppi?.toFixed(2)}%</b></span>
                  {/if}
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">Source: FRED — <a href={fredUrl('cpilfesl')} target="_blank" rel="noopener">CPILFESL</a> · <a href={fredUrl('pcepilfe')} target="_blank" rel="noopener">PCEPILFE</a> · <a href={fredUrl('ppifes')} target="_blank" rel="noopener">PPIFES</a></p>
    </div>

  </section>

  <!-- ── Consumer Spending & Income ───────────────────────────── -->
  <h3 class="section-label">Consumer Spending &amp; Income</h3>
  <section class="grid">

    <!-- Personal Income vs Disposable Income -->
    <div class="card wide" id="income">
      <h2>Personal Income &amp; Disposable Personal Income <a class="anchor-link" href="#income">#</a></h2>
      <p class="meta">
        Monthly · SAAR · Billions of Dollars ·
        <span class="legend-swatch" style="background:#1a6faf"></span> Personal Income &nbsp;
        <span class="legend-swatch dashed" style="border-color:#f4a261"></span> Disposable Personal Income
      </p>
      <LazyChart height={220}>
      <Plot height={220} marginLeft={64} marginRight={10} x={{ type: 'time' }} y={{ label: '$B', grid: true }}>
        <Frame />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <Line data={dspi} x="date" y="value" stroke="#f4a261" strokeWidth={1.5} strokeDasharray="5,3" />
        <Line data={pi} x="date" y="value" stroke="#1a6faf" strokeWidth={1.5} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={incomeML.all} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                {const v = $derived(incomeML.byDate.get(datum.date.getTime()))}
                <div class="tip" style:transform={tipTransform(datum)}>
                  <span class="tip-label">Income</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  {#if v}
                    <span class="tip-edu-row"><span><span style="color:#1a6faf">●</span> Personal Income</span><b>${v.income?.toLocaleString('en-US', { maximumFractionDigits: 0 })}B</b></span>
                    <span class="tip-edu-row"><span><span style="color:#f4a261">●</span> Disposable</span><b>${v.disposable?.toLocaleString('en-US', { maximumFractionDigits: 0 })}B</b></span>
                  {/if}
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">Source: FRED — <a href={fredUrl('pi')} target="_blank" rel="noopener">PI</a> · <a href={fredUrl('dspi')} target="_blank" rel="noopener">DSPI</a></p>
    </div>

    <!-- Real Personal Income ex. Transfers YoY -->
    <div class="card wide" id="real-pi">
      <h2>Real Personal Income Excl. Transfer Receipts, YoY Change <a class="anchor-link" href="#real-pi">#</a></h2>
      <p class="meta">Monthly · Inflation-Adjusted · Excludes govt transfers (Social Security, unemployment, etc.)</p>
      <LazyChart height={220}>
      <Plot height={220} marginLeft={44} marginRight={10} x={{ type: 'time' }} y={{ label: '%', grid: true }}>
        <Frame />
        <RuleY data={[0]} />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <Line data={w875rx1_yoy} x="date" y="value" stroke="#1a6faf" strokeWidth={1.5} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={w875rx1_yoy} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                <div class="tip" style:transform={tipTransform(datum)}>
                  <span class="tip-label">Real PI ex. Transfers</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  <span class="tip-val">{datum.value.toFixed(2)}%</span>
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">Source: <a href={fredUrl('w875rx1')} target="_blank" rel="noopener">FRED / W875RX1</a></p>
    </div>

    <!-- Personal Consumption Expenditures -->
    <div class="card wide" id="pce-level">
      <h2>Personal Consumption Expenditures <a class="anchor-link" href="#pce-level">#</a></h2>
      <p class="meta">Monthly · SAAR · Billions of Dollars</p>
      <LazyChart height={220}>
      <Plot height={220} marginLeft={64} marginRight={10} x={{ type: 'time' }} y={{ label: '$B', grid: true }}>
        <Frame />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <Line data={pce} x="date" y="value" stroke="#2a9d8f" strokeWidth={1.5} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={pce} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                <div class="tip" style:transform={tipTransform(datum)}>
                  <span class="tip-label">PCE</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  <span class="tip-val">${datum.value.toLocaleString('en-US', { maximumFractionDigits: 0 })}B</span>
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">Source: <a href={fredUrl('pce')} target="_blank" rel="noopener">FRED / PCE</a></p>
    </div>

    <!-- Personal Spending vs Personal Income, YoY -->
    <div class="card wide" id="spending-vs-income">
      <h2>Personal Spending vs. Personal Income, YoY Change <a class="anchor-link" href="#spending-vs-income">#</a></h2>
      <p class="meta">
        Monthly · Nominal · % change from a year earlier ·
        <span class="legend-swatch" style="background:#2a9d8f"></span> Spending (PCE) &nbsp;
        <span class="legend-swatch dashed" style="border-color:#1a6faf"></span> Personal Income &nbsp;
        <span class="legend-swatch dashed" style="border-color:#f4a261"></span> Disposable Income
      </p>
      <LazyChart height={220}>
      <Plot height={220} marginLeft={44} marginRight={10} x={{ type: 'time' }} y={{ label: '%', grid: true }}>
        <Frame />
        <RuleY data={[0]} />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <GapLine data={piYoy} x="date" y="value" stroke="#1a6faf" strokeWidth={1.5} strokeDasharray="5,3" />
        <GapLine data={dspiYoy} x="date" y="value" stroke="#f4a261" strokeWidth={1.5} strokeDasharray="2,2" />
        <GapLine data={pceYoy} x="date" y="value" stroke="#2a9d8f" strokeWidth={1.5} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={spendIncML.all} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                {const v = $derived(spendIncML.byDate.get(datum.date.getTime()))}
                <div class="tip" style:transform={tipTransform(datum)}>
                  <span class="tip-label">Spending vs. Income</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  {#if v}
                    <span class="tip-edu-row"><span><span style="color:#2a9d8f">●</span> Spending</span><b>{v.spending?.toFixed(1)}%</b></span>
                    <span class="tip-edu-row"><span><span style="color:#1a6faf">●</span> Income</span><b>{v.income?.toFixed(1)}%</b></span>
                    <span class="tip-edu-row"><span><span style="color:#f4a261">●</span> Disposable</span><b>{v.disposable?.toFixed(1)}%</b></span>
                    {#if v.spending != null && v.income != null}
                      <span class="tip-edu-row"><span>Gap vs. income</span><b>{v.spending - v.income >= 0 ? '+' : ''}{(v.spending - v.income).toFixed(1)} pts</b></span>
                    {/if}
                    {#if v.spending != null && v.disposable != null}
                      <span class="tip-edu-row"><span>Gap vs. disposable</span><b>{v.spending - v.disposable >= 0 ? '+' : ''}{(v.spending - v.disposable).toFixed(1)} pts</b></span>
                    {/if}
                  {/if}
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">Source: FRED — <a href={fredUrl('pce')} target="_blank" rel="noopener">PCE</a> · <a href={fredUrl('pi')} target="_blank" rel="noopener">PI</a> · <a href={fredUrl('dspi')} target="_blank" rel="noopener">DSPI</a></p>
    </div>

    <!-- Personal Savings Level -->
    <div class="card" id="psave">
      <h2>Personal Saving <a class="anchor-link" href="#psave">#</a></h2>
      <p class="meta">Quarterly · SAAR · Billions of Dollars</p>
      <LazyChart height={220}>
      <Plot height={220} marginLeft={64} marginRight={10} x={{ type: 'time' }} y={{ label: '$B', grid: true }}>
        <Frame />
        <RuleY data={[0]} />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <Line data={psave} x="date" y="value" stroke="#457b9d" strokeWidth={1.5} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={psave} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                <div class="tip" style:transform={tipTransform(datum)}>
                  <span class="tip-label">Personal Saving</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  <span class="tip-val">${datum.value.toLocaleString('en-US', { maximumFractionDigits: 0 })}B</span>
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">Source: <a href={fredUrl('psave')} target="_blank" rel="noopener">FRED / PSAVE</a></p>
    </div>

    <!-- Personal Savings Rate -->
    <div class="card" id="psavert">
      <h2>Personal Saving Rate <a class="anchor-link" href="#psavert">#</a></h2>
      <p class="meta">Monthly · Seasonally Adjusted · Percent of Disposable Income</p>
      <LazyChart height={220}>
      <Plot height={220} marginLeft={44} marginRight={10} x={{ type: 'time' }} y={{ label: '%', grid: true }}>
        <Frame />
        <RuleY data={[0]} />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <Line data={psavert} x="date" y="value" stroke="#6a4c93" strokeWidth={1.5} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={psavert} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                <div class="tip" style:transform={tipTransform(datum)}>
                  <span class="tip-label">Personal Saving Rate</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  <span class="tip-val">{datum.value.toFixed(1)}%</span>
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">Source: <a href={fredUrl('psavert')} target="_blank" rel="noopener">FRED / PSAVERT</a></p>
    </div>

  </section>

  <!-- ── Consumer Spending by Age ─────────────────────────────── -->
  {#if ceHasData}
  <h3 class="section-label">Consumer Spending by Age</h3>
  <section class="grid">
    <div class="card wide" id="spending-by-age">
      <h2>Average Annual Spending by Age of Reference Person <a class="anchor-link" href="#spending-by-age">#</a></h2>
      <p class="meta">
        Annual · Not Seasonally Adjusted · Current Dollars · 1984–present &nbsp;·&nbsp;
        <span class="legend-swatch" style="background:#1a6faf"></span> Under 25 &nbsp;
        <span class="legend-swatch" style="background:#2a9d8f"></span> 25–34 &nbsp;
        <span class="legend-swatch" style="background:#f4a261"></span> 35–44 &nbsp;
        <span class="legend-swatch" style="background:#e63946"></span> 45–54 &nbsp;
        <span class="legend-swatch" style="background:#bc4749"></span> 55–64 &nbsp;
        <span class="legend-swatch" style="background:#6d597a"></span> 65+ &nbsp;
        <span class="legend-swatch" style="background:#9aa0a6"></span> All consumer units
      </p>
      <LazyChart height={340}>
      <Plot height={340} marginLeft={60} marginRight={10} x={{ type: 'time', domain: ceDomain }} y={{ label: '$', grid: true }}>
        <Frame />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <Line data={ceAll}  x="date" y="value" stroke="#9aa0a6" strokeWidth={2} strokeDasharray="5,3" />
        <Line data={ceLt25} x="date" y="value" stroke="#1a6faf" strokeWidth={1.5} />
        <Line data={ce2534} x="date" y="value" stroke="#2a9d8f" strokeWidth={1.5} />
        <Line data={ce3544} x="date" y="value" stroke="#f4a261" strokeWidth={1.5} />
        <Line data={ce4554} x="date" y="value" stroke="#e63946" strokeWidth={1.5} />
        <Line data={ce5564} x="date" y="value" stroke="#bc4749" strokeWidth={1.5} />
        <Line data={ce65up} x="date" y="value" stroke="#6d597a" strokeWidth={1.5} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={ceML.all} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                {const v = $derived(ceML.byDate.get(datum.date.getTime()))}
                <div class="tip" style:transform={datum.date > ceMid ? 'translate(calc(-100% - 8px), -50%)' : 'translate(8px, -50%)'}>
                  <span class="tip-label">Avg. Annual Spending</span>
                  <span class="tip-date">{datum.date.getFullYear()}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  {#if v}
                    {#if v.lt25  != null}<span class="tip-edu-row"><span><span style="color:#1a6faf">●</span> Under 25</span><b>${v.lt25.toLocaleString()}</b></span>{/if}
                    {#if v.a2534 != null}<span class="tip-edu-row"><span><span style="color:#2a9d8f">●</span> 25–34</span><b>${v.a2534.toLocaleString()}</b></span>{/if}
                    {#if v.a3544 != null}<span class="tip-edu-row"><span><span style="color:#f4a261">●</span> 35–44</span><b>${v.a3544.toLocaleString()}</b></span>{/if}
                    {#if v.a4554 != null}<span class="tip-edu-row"><span><span style="color:#e63946">●</span> 45–54</span><b>${v.a4554.toLocaleString()}</b></span>{/if}
                    {#if v.a5564 != null}<span class="tip-edu-row"><span><span style="color:#bc4749">●</span> 55–64</span><b>${v.a5564.toLocaleString()}</b></span>{/if}
                    {#if v.a65up != null}<span class="tip-edu-row"><span><span style="color:#6d597a">●</span> 65+</span><b>${v.a65up.toLocaleString()}</b></span>{/if}
                    {#if v.all   != null}<span class="tip-edu-row"><span><span style="color:#9aa0a6">●</span> All units</span><b>${v.all.toLocaleString()}</b></span>{/if}
                  {/if}
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">
        Source: <a href="https://www.bls.gov/cex/tables.htm" target="_blank" rel="noopener">BLS Consumer Expenditure Surveys</a>
        — total average annual expenditures per consumer unit by age of the reference person (CE table 1300).
        Not inflation-adjusted; the combined 65+ band starts in 1988.
      </p>
    </div>
  </section>
  {/if}

  <!-- ── Income & Poverty ─────────────────────────────────────── -->
  {#if incomeHasData || povertyHasData}
  <h3 class="section-label">Income &amp; Poverty</h3>
  <section class="grid">
    {#if incomeHasData}
    <!-- Real median household income -->
    <div class="card" id="median-income">
      <h2>Real Median Household Income <a class="anchor-link" href="#median-income">#</a></h2>
      <p class="meta">Annual · Inflation-Adjusted{incomeDollarYear ? ` · ${incomeDollarYear} Dollars` : ''}</p>
      <LazyChart height={240}>
      <Plot height={240} marginLeft={60} marginRight={10} x={{ type: 'time', domain: dataDomain(medianIncome) }} y={{ label: '$', grid: true }}>
        <Frame />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <Line data={medianIncome} x="date" y="value" stroke="#1a6faf" strokeWidth={1.5} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={medianIncome} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                <div class="tip" style:transform={datum.date > medianIncomeMid ? 'translate(calc(-100% - 8px), -50%)' : 'translate(8px, -50%)'}>
                  <span class="tip-label">Real Median Household Income</span>
                  <span class="tip-date">{datum.date.getFullYear()}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  <span class="tip-val">${datum.value.toLocaleString('en-US', { maximumFractionDigits: 0 })}</span>
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">
        Source: <a href={fredUrl('mehoinusa672n')} target="_blank" rel="noopener">FRED / MEHOINUSA672N</a>
        (Census CPS ASEC). Census restates the full history in the latest year's dollars each September.
      </p>
    </div>
    {/if}

    {#if povertyHasData}
    <!-- Official poverty rate -->
    <div class="card" id="poverty-rate">
      <h2>Official Poverty Rate <a class="anchor-link" href="#poverty-rate">#</a></h2>
      <p class="meta">Annual · Percent of All People</p>
      <LazyChart height={240}>
      <Plot height={240} marginLeft={44} marginRight={10} x={{ type: 'time', domain: dataDomain(povertyRate) }} y={{ label: '%', grid: true }}>
        <Frame />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <Line data={povertyRate} x="date" y="value" stroke="#bc4749" strokeWidth={1.5} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={povertyRate} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                <div class="tip" style:transform={datum.date > povertyRateMid ? 'translate(calc(-100% - 8px), -50%)' : 'translate(8px, -50%)'}>
                  <span class="tip-label">Official Poverty Rate</span>
                  <span class="tip-date">{datum.date.getFullYear()}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  <span class="tip-val">{datum.value.toFixed(1)}%</span>
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">
        Source: <a href="https://www.census.gov/data/tables/time-series/demo/income-poverty/historical-poverty-people.html" target="_blank" rel="noopener">Census Historical Poverty Tables, Table 2</a>
        (CPS ASEC). 2013 and 2017 use the newer of two published estimates.
      </p>
    </div>
    {/if}
  </section>
  {/if}

  <!-- ── Household Debt ───────────────────────────────────────── -->
  <h3 class="section-label">Household Debt</h3>
  <section class="grid">

    <!-- NY Fed / Equifax: full breakdown incl. HELOC + Other (medical) -->
    {#if nyfedHasData}
    <div class="card wide" id="debt-nyfed">
      <h2>Household Debt by Category — NY Fed / Equifax <a class="anchor-link" href="#debt-nyfed">#</a></h2>
      <p class="meta">
        Quarterly · Not Seasonally Adjusted · Trillions of Dollars · Q1 2003–present ·
        <span class="legend-swatch" style="background:#1a6faf"></span> Mortgage &nbsp;
        <span class="legend-swatch" style="background:#457b9d"></span> HELOC &nbsp;
        <span class="legend-swatch" style="background:#e63946"></span> Credit Card &nbsp;
        <span class="legend-swatch" style="background:#f4a261"></span> Student Loan &nbsp;
        <span class="legend-swatch" style="background:#2a9d8f"></span> Auto Loan &nbsp;
        <span class="legend-swatch" style="background:#bc4749"></span> Other (incl. medical)
      </p>
      <LazyChart height={340}>
      <Plot height={340} marginLeft={54} marginRight={10} x={{ type: 'time', domain: nyfedDomain }} y={{ label: '$T', grid: true }}>
        <Frame />
        <RuleY data={[0]} />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <Line data={nyfedOther}      x="date" y="value" stroke="#bc4749" strokeWidth={1.5} />
        <Line data={nyfedHeloc}      x="date" y="value" stroke="#457b9d" strokeWidth={1.5} />
        <Line data={nyfedCreditCard} x="date" y="value" stroke="#e63946" strokeWidth={1.5} />
        <Line data={nyfedStudent}    x="date" y="value" stroke="#f4a261" strokeWidth={1.5} />
        <Line data={nyfedAuto}       x="date" y="value" stroke="#2a9d8f" strokeWidth={1.5} />
        <Line data={nyfedMortgage}   x="date" y="value" stroke="#1a6faf" strokeWidth={2} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={nyfedML.all} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                {const v = $derived(nyfedML.byDate.get(datum.date.getTime()))}
                <div class="tip" style:transform={tipTransform(datum)}>
                  <span class="tip-label">Household Debt (NY Fed)</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  {#if v}
                    {#if v.mortgage   != null}<span class="tip-edu-row"><span><span style="color:#1a6faf">●</span> Mortgage</span><b>${v.mortgage.toFixed(2)}T</b></span>{/if}
                    {#if v.auto       != null}<span class="tip-edu-row"><span><span style="color:#2a9d8f">●</span> Auto</span><b>${v.auto.toFixed(2)}T</b></span>{/if}
                    {#if v.student    != null}<span class="tip-edu-row"><span><span style="color:#f4a261">●</span> Student</span><b>${v.student.toFixed(2)}T</b></span>{/if}
                    {#if v.creditCard != null}<span class="tip-edu-row"><span><span style="color:#e63946">●</span> Credit Card</span><b>${v.creditCard.toFixed(2)}T</b></span>{/if}
                    {#if v.heloc      != null}<span class="tip-edu-row"><span><span style="color:#457b9d">●</span> HELOC</span><b>${v.heloc.toFixed(2)}T</b></span>{/if}
                    {#if v.other      != null}<span class="tip-edu-row"><span><span style="color:#bc4749">●</span> Other</span><b>${v.other.toFixed(2)}T</b></span>{/if}
                  {/if}
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">
        Source: <a href="https://www.newyorkfed.org/microeconomics/hhdc" target="_blank" rel="noopener">NY Fed Household Debt &amp; Credit Report</a>
        (NY Fed Consumer Credit Panel / Equifax) ·
        "Other" includes medical debt, personal loans, and retail financing
      </p>
    </div>

    <!-- NY Fed: Total household debt -->
    <div class="card wide" id="debt-total">
      <h2>Total Household Debt — NY Fed / Equifax <a class="anchor-link" href="#debt-total">#</a></h2>
      <p class="meta">Quarterly · Not Seasonally Adjusted · Trillions of Dollars · Q1 2003–present</p>
      <LazyChart height={220}>
      <Plot height={220} marginLeft={54} marginRight={10} x={{ type: 'time', domain: nyfedDomain }} y={{ label: '$T', grid: true }}>
        <Frame />
        <RuleY data={[0]} />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <Line data={nyfedTotal} x="date" y="value" stroke="currentColor" strokeWidth={2} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={nyfedTotal} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                <div class="tip" style:transform={tipTransform(datum)}>
                  <span class="tip-label">Total Household Debt</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  <span class="tip-val">${datum.value.toFixed(2)}T</span>
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">
        Source: <a href="https://www.newyorkfed.org/microeconomics/hhdc" target="_blank" rel="noopener">NY Fed / Equifax Consumer Credit Panel</a>
      </p>
    </div>

    <!-- NY Fed: 90+ day delinquency rates by loan type -->
    {#if dqHasData}
    <div class="card wide" id="delinquency">
      <h2>90+ Day Delinquency by Loan Type — NY Fed / Equifax <a class="anchor-link" href="#delinquency">#</a></h2>
      <p class="meta">
        Quarterly · Not Seasonally Adjusted · Percent of Balance · Q1 2003–present ·
        <span class="legend-swatch" style="background:#e63946"></span> Credit Card &nbsp;
        <span class="legend-swatch" style="background:#f4a261"></span> Student Loan &nbsp;
        <span class="legend-swatch" style="background:#2a9d8f"></span> Auto Loan &nbsp;
        <span class="legend-swatch" style="background:#1a6faf"></span> Mortgage &nbsp;
        <span class="legend-swatch dashed" style="border-color:#457b9d"></span> HELOC &nbsp;
        <span class="legend-swatch" style="background:#bc4749"></span> Other (incl. medical)
      </p>
      <LazyChart height={340}>
      <Plot height={340} marginLeft={44} marginRight={10} x={{ type: 'time', domain: dqDomain }} y={{ label: '% of balance', grid: true }}>
        <Frame />
        <RuleY data={[0]} />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <RuleX data={studentLoanBands.flatMap((b) => [b.start, b.end])} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <Line data={dqHeloc}      x="date" y="value" stroke="#457b9d" strokeWidth={1.5} strokeDasharray="5,3" />
        <Line data={dqOther}      x="date" y="value" stroke="#bc4749" strokeWidth={1.5} />
        <Line data={dqMortgage}   x="date" y="value" stroke="#1a6faf" strokeWidth={1.5} />
        <Line data={dqAuto}       x="date" y="value" stroke="#2a9d8f" strokeWidth={1.5} />
        <Line data={dqStudent}    x="date" y="value" stroke="#f4a261" strokeWidth={1.5} />
        <Line data={dqCreditCard} x="date" y="value" stroke="#e63946" strokeWidth={2} />
        {#snippet overlay()}<RecessionHover bands={[...recessions, ...studentLoanBands]} />
          <HTMLTooltip data={dqML.all} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                {const v = $derived(dqML.byDate.get(datum.date.getTime()))}
                <div class="tip" style:transform={datum.date > dqMid ? 'translate(calc(-100% - 8px), -50%)' : 'translate(8px, -50%)'}>
                  <span class="tip-label">90+ Day Delinquency</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date, studentLoanBands) as note}<span class="tip-note">{note}</span>{/each}
                  {#if v}
                    {#if v.creditCard != null}<span class="tip-edu-row"><span><span style="color:#e63946">●</span> Credit Card</span><b>{v.creditCard.toFixed(2)}%</b></span>{/if}
                    {#if v.student    != null}<span class="tip-edu-row"><span><span style="color:#f4a261">●</span> Student</span><b>{v.student.toFixed(2)}%</b></span>{/if}
                    {#if v.auto       != null}<span class="tip-edu-row"><span><span style="color:#2a9d8f">●</span> Auto</span><b>{v.auto.toFixed(2)}%</b></span>{/if}
                    {#if v.mortgage   != null}<span class="tip-edu-row"><span><span style="color:#1a6faf">●</span> Mortgage</span><b>{v.mortgage.toFixed(2)}%</b></span>{/if}
                    {#if v.heloc      != null}<span class="tip-edu-row"><span><span style="color:#457b9d">●</span> HELOC</span><b>{v.heloc.toFixed(2)}%</b></span>{/if}
                    {#if v.other      != null}<span class="tip-edu-row"><span><span style="color:#bc4749">●</span> Other</span><b>{v.other.toFixed(2)}%</b></span>{/if}
                  {/if}
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">
        Source: <a href="https://www.newyorkfed.org/microeconomics/hhdc" target="_blank" rel="noopener">NY Fed Household Debt &amp; Credit Report</a>
        (NY Fed Consumer Credit Panel / Equifax) ·
        Student-loan delinquency reporting was paused 2020–2024 under pandemic forbearance, so that series is artificially near zero for those years
      </p>
    </div>
    {/if}

    {#if bankruptcyHasData}
    <!-- New bankruptcies stacked by age band, with the panel's own national
         total drawn over the stack -->
    <div class="card wide" id="bankruptcy-by-age">
      <h2>New Bankruptcies by Age — NY Fed / Equifax <a class="anchor-link" href="#bankruptcy-by-age">#</a></h2>
      <p class="meta">
        Quarterly · Not Seasonally Adjusted · Thousands of Consumers · Q1 2000–present ·
        <span class="legend-swatch" style="background:var(--age-6)"></span> 70+ &nbsp;
        <span class="legend-swatch" style="background:var(--age-5)"></span> 60–69 &nbsp;
        <span class="legend-swatch" style="background:var(--age-4)"></span> 50–59 &nbsp;
        <span class="legend-swatch" style="background:var(--age-3)"></span> 40–49 &nbsp;
        <span class="legend-swatch" style="background:var(--age-2)"></span> 30–39 &nbsp;
        <span class="legend-swatch" style="background:var(--age-1)"></span> 18–29 &nbsp;
        <span class="legend-swatch" style="background:var(--bankruptcy-total-line)"></span> National total
      </p>
      <LazyChart height={400}>
      <Plot height={400} marginLeft={50} marginRight={24} x={{ type: 'time', domain: bankruptcyDomain }} y={{ label: 'thousands', grid: true, domain: [0, bankruptcyMax * 1.06] }}>
        <Frame />
        <RuleY data={[0]} />
        <AreaY data={bankruptcyRows} x="date" y1="base" y2="e1" fill="var(--age-1)" stroke="var(--card-bg)" strokeWidth={1.5} />
        <AreaY data={bankruptcyRows} x="date" y1="e1"   y2="e2" fill="var(--age-2)" stroke="var(--card-bg)" strokeWidth={1.5} />
        <AreaY data={bankruptcyRows} x="date" y1="e2"   y2="e3" fill="var(--age-3)" stroke="var(--card-bg)" strokeWidth={1.5} />
        <AreaY data={bankruptcyRows} x="date" y1="e3"   y2="e4" fill="var(--age-4)" stroke="var(--card-bg)" strokeWidth={1.5} />
        <AreaY data={bankruptcyRows} x="date" y1="e4"   y2="e5" fill="var(--age-5)" stroke="var(--card-bg)" strokeWidth={1.5} />
        <AreaY data={bankruptcyRows} x="date" y1="e5"   y2="e6" fill="var(--age-6)" stroke="var(--card-bg)" strokeWidth={1.5} />
        <RuleX data={[bapcpa.start, bapcpa.end, ...recessionLines]} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <Line data={bankruptcyTotal} x="date" y="value" stroke="var(--bankruptcy-total-line)" strokeWidth={2.5} />
        {#snippet overlay()}<RecessionHover bands={[bapcpa, ...recessions]} />
          <HTMLTooltip data={bankruptcyTipPoints} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                {const b = $derived(bankruptcyByDate.get(datum.date.getTime()))}
                {const total = $derived(bankruptcyTotalByDate.get(datum.date.getTime()))}
                <div class="tip" style:transform={tipTransform(datum)}>
                  <span class="tip-label">New Bankruptcies by Age</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date, [bapcpa]) as note}<span class="tip-note">{note}</span>{/each}
                  {#if b}
                    <span class="tip-edu-row"><span><span style="color:var(--age-6)">●</span> 70+</span><b>{b.b6.toFixed(1)}k</b></span>
                    <span class="tip-edu-row"><span><span style="color:var(--age-5)">●</span> 60–69</span><b>{b.b5.toFixed(1)}k</b></span>
                    <span class="tip-edu-row"><span><span style="color:var(--age-4)">●</span> 50–59</span><b>{b.b4.toFixed(1)}k</b></span>
                    <span class="tip-edu-row"><span><span style="color:var(--age-3)">●</span> 40–49</span><b>{b.b3.toFixed(1)}k</b></span>
                    <span class="tip-edu-row"><span><span style="color:var(--age-2)">●</span> 30–39</span><b>{b.b2.toFixed(1)}k</b></span>
                    <span class="tip-edu-row"><span><span style="color:var(--age-1)">●</span> 18–29</span><b>{b.b1.toFixed(1)}k</b></span>
                  {/if}
                  {#if total != null}
                    <span class="tip-edu-row"><span><span style="color:var(--bankruptcy-total-line)">●</span> National total</span><b>{total.toFixed(1)}k</b></span>
                  {/if}
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">
        Source: <a href="https://www.newyorkfed.org/microeconomics/hhdc" target="_blank" rel="noopener">NY Fed Household Debt &amp; Credit Report</a>
        (NY Fed Consumer Credit Panel / Equifax) ·
        The national total sits above the stacked bands in most quarters because filers with an unknown birth year are counted in the total but fall in no age band —
        about 6–13% of filings in the early 2000s, under 0.5% today ·
        The 2005 spike is the filing rush ahead of BAPCPA, which tightened eligibility that October
      </p>
    </div>
    {/if}
    {:else}
    <!-- Fallback: FRED-sourced combined debt chart shown until NY Fed data is collected -->
    <div class="card wide" id="debt-fred">
      <h2>Household Debt by Category — FRED <a class="anchor-link" href="#debt-fred">#</a></h2>
      <p class="meta">
        Quarterly / Monthly · Not Seasonally Adjusted · Trillions of Dollars ·
        <span class="legend-swatch" style="background:#1a6faf"></span> Mortgage &nbsp;
        <span class="legend-swatch" style="background:#e63946"></span> Credit Cards &nbsp;
        <span class="legend-swatch" style="background:#f4a261"></span> Student Loans (through Q4 2024) &nbsp;
        <span class="legend-swatch" style="background:#2a9d8f"></span> Auto Loans (through Q4 2024)
      </p>
      <LazyChart height={320}>
      <Plot height={320} marginLeft={54} marginRight={10} x={{ type: 'time' }} y={{ label: '$T', grid: true }}>
        <Frame />
        <RuleY data={[0]} />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <Line data={autoLoans}    x="date" y="value" stroke="#2a9d8f" strokeWidth={1.5} />
        <Line data={studentLoans} x="date" y="value" stroke="#f4a261" strokeWidth={1.5} />
        <Line data={creditCards}  x="date" y="value" stroke="#e63946" strokeWidth={1.5} />
        <Line data={mortgage}     x="date" y="value" stroke="#1a6faf" strokeWidth={2} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={debtML.all} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                {const v = $derived(debtML.byDate.get(datum.date.getTime()))}
                <div class="tip" style:transform={tipTransform(datum)}>
                  <span class="tip-label">Household Debt (FRED)</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  {#if v}
                    {#if v.mortgage     != null}<span class="tip-edu-row"><span><span style="color:#1a6faf">●</span> Mortgage</span><b>${v.mortgage.toFixed(2)}T</b></span>{/if}
                    {#if v.creditCards  != null}<span class="tip-edu-row"><span><span style="color:#e63946">●</span> Credit Cards</span><b>${v.creditCards.toFixed(2)}T</b></span>{/if}
                    {#if v.studentLoans != null}<span class="tip-edu-row"><span><span style="color:#f4a261">●</span> Student Loans</span><b>${v.studentLoans.toFixed(2)}T</b></span>{/if}
                    {#if v.autoLoans    != null}<span class="tip-edu-row"><span><span style="color:#2a9d8f">●</span> Auto Loans</span><b>${v.autoLoans.toFixed(2)}T</b></span>{/if}
                  {/if}
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">
        Source: FRED —
        <a href={fredUrl('hhmsdodns')} target="_blank" rel="noopener">HHMSDODNS</a> ·
        <a href={fredUrl('revolsl')} target="_blank" rel="noopener">REVOLSL</a> ·
        <a href={fredUrl('sloas')} target="_blank" rel="noopener">SLOAS</a> ·
        <a href={fredUrl('mvloas')} target="_blank" rel="noopener">MVLOAS</a>
        · Run <code>python main.py --source nyfed</code> to upgrade to the NY Fed / Equifax chart with HELOC and medical debt
      </p>
    </div>
    {/if}

    <!-- Nonrevolving consumer credit (auto + student combined, current) -->
    <div class="card" id="nonrevsl">
      <h2>Nonrevolving Consumer Credit <a class="anchor-link" href="#nonrevsl">#</a></h2>
      <p class="meta">Monthly · Seasonally Adjusted · Trillions of Dollars · Auto + Student combined · FRED G.19</p>
      <LazyChart height={220}>
      <Plot height={220} marginLeft={54} marginRight={10} x={{ type: 'time' }} y={{ label: '$T', grid: true }}>
        <Frame />
        <RuleY data={[0]} />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <Line data={nonrevsl} x="date" y="value" stroke="#6a4c93" strokeWidth={1.5} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={nonrevsl} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                <div class="tip" style:transform={tipTransform(datum)}>
                  <span class="tip-label">Nonrevolving Credit</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  <span class="tip-val">${datum.value.toFixed(2)}T</span>
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">Source: <a href={fredUrl('nonrevsl')} target="_blank" rel="noopener">FRED / NONREVSL</a></p>
    </div>

    <!-- Revolving consumer credit (credit cards) -->
    <div class="card" id="revolsl">
      <h2>Revolving Consumer Credit (Credit Cards) <a class="anchor-link" href="#revolsl">#</a></h2>
      <p class="meta">Monthly · Seasonally Adjusted · Trillions of Dollars · FRED G.19</p>
      <LazyChart height={220}>
      <Plot height={220} marginLeft={54} marginRight={10} x={{ type: 'time' }} y={{ label: '$T', grid: true }}>
        <Frame />
        <RuleY data={[0]} />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <Line data={creditCards} x="date" y="value" stroke="#e63946" strokeWidth={1.5} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={creditCards} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                <div class="tip" style:transform={tipTransform(datum)}>
                  <span class="tip-label">Credit Card Debt</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  <span class="tip-val">${datum.value.toFixed(2)}T</span>
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">Source: <a href={fredUrl('revolsl')} target="_blank" rel="noopener">FRED / REVOLSL</a></p>
    </div>

  </section>

  <!-- ── Wealth & Debt ───────────────────────────────────────── -->
  {#if wealthHasData}
  <h3 class="section-label">Wealth &amp; Debt</h3>
  <section class="grid">

    <!-- Household net worth stacked by wealth percentile, with total public
         debt drawn on the same dollar scale -->
    <div class="card wide" id="wealth-vs-debt">
      <h2>US Household Wealth vs. National Debt <a class="anchor-link" href="#wealth-vs-debt">#</a></h2>
      <p class="meta">
        Quarterly · Not Seasonally Adjusted · Trillions of Dollars · Q3 1989–present ·
        <span class="legend-swatch" style="background:var(--wealth-4)"></span> Top 1% &nbsp;
        <span class="legend-swatch" style="background:var(--wealth-3)"></span> 90th–99th &nbsp;
        <span class="legend-swatch" style="background:var(--wealth-2)"></span> 50th–90th &nbsp;
        <span class="legend-swatch" style="background:var(--wealth-1)"></span> Bottom 50% &nbsp;
        <span class="legend-swatch" style="background:var(--debt-line)"></span> National debt
      </p>
      <LazyChart height={400}>
      <Plot height={400} marginLeft={58} marginRight={24} x={{ type: 'time', domain: wealthDomain }} y={{ label: '$T', grid: true }}>
        <Frame />
        <RuleY data={[0]} />
        <AreaY data={wealthRows} x="date" y1="base" y2="e1" fill="var(--wealth-1)" stroke="var(--card-bg)" strokeWidth={1.5} />
        <AreaY data={wealthRows} x="date" y1="e1"   y2="e2" fill="var(--wealth-2)" stroke="var(--card-bg)" strokeWidth={1.5} />
        <AreaY data={wealthRows} x="date" y1="e2"   y2="e3" fill="var(--wealth-3)" stroke="var(--card-bg)" strokeWidth={1.5} />
        <AreaY data={wealthRows} x="date" y1="e3"   y2="e4" fill="var(--wealth-4)" stroke="var(--card-bg)" strokeWidth={1.5} />
        <RuleX data={wealthRecessionLines} stroke="var(--rule-color)" strokeOpacity={0.55} />
        <Line data={nationalDebt} x="date" y="value" stroke="var(--debt-line)" strokeWidth={2.5} />
        {#snippet overlay()}<RecessionHover bands={wealthRecessions} />
          <HTMLTooltip data={wealthTipPoints} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                {const w = $derived(wealthByDate.get(datum.date.getTime()))}
                {const debt = $derived(debtByDate.get(datum.date.getTime()))}
                <div class="tip" style:transform={tipTransform(datum)}>
                  <span class="tip-label">Household Wealth vs. National Debt</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date, [early90sRecession]) as note}<span class="tip-note">{note}</span>{/each}
                  {#if w}
                    <span class="tip-edu-row"><span><span style="color:var(--wealth-4)">●</span> Top 1%</span><b>${w.top1.toFixed(1)}T</b></span>
                    <span class="tip-edu-row"><span><span style="color:var(--wealth-3)">●</span> 90th–99th</span><b>${w.next9.toFixed(1)}T</b></span>
                    <span class="tip-edu-row"><span><span style="color:var(--wealth-2)">●</span> 50th–90th</span><b>${w.mid40.toFixed(1)}T</b></span>
                    <span class="tip-edu-row"><span><span style="color:var(--wealth-1)">●</span> Bottom 50%</span><b>${w.bottom50.toFixed(1)}T</b></span>
                    <span class="tip-edu-row"><span>Total net worth</span><b>${w.total.toFixed(1)}T</b></span>
                  {/if}
                  {#if debt != null}
                    <span class="tip-edu-row"><span><span style="color:var(--debt-line)">●</span> National debt</span><b>${debt.toFixed(1)}T</b></span>
                  {/if}
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">
        Sources: <a href="https://www.federalreserve.gov/releases/z1/dataviz/dfa/" target="_blank" rel="noopener">Federal Reserve Distributional Financial Accounts</a>
        (net worth by wealth percentile; "Top 1%" combines the DFA's top 0.1% and next 0.9% groups) ·
        <a href={fredUrl('gfdebtn')} target="_blank" rel="noopener">FRED / GFDEBTN</a> (total public debt, quarter-end)
        {#if treasuryLatest}· Latest daily debt reading ${(treasuryLatest.value / 1e12).toFixed(2)}T on {treasuryLatest.date}
        (<a href="https://fiscaldata.treasury.gov/datasets/debt-to-the-penny/" target="_blank" rel="noopener">Treasury Debt to the Penny</a>){/if}
      </p>
    </div>

    <!-- Share of household net worth by wealth group — the top 0.1% / next 9.9%
         / next 40% / bottom 50% split. Lines rather than a 100% stack so the
         top group's trend reads off a common baseline. -->
    <div class="card wide" id="wealth-share">
      <h2>Share of US Household Wealth <a class="anchor-link" href="#wealth-share">#</a></h2>
      <p class="meta">
        Quarterly · Not Seasonally Adjusted · Percent of Total Net Worth · Q3 1989–present ·
        {#each wealthShareGroups as g}<span class="legend-swatch" style="background:{g.color}"></span> {g.label} &nbsp;{/each}
      </p>
      <LazyChart height={320}>
      <Plot height={320} marginLeft={44} marginRight={24} x={{ type: 'time', domain: wealthDomain }} y={{ label: '%', grid: true, domain: [0, 60] }}>
        <Frame />
        <RuleY data={[0]} />
        <RuleX data={wealthRecessionLines} stroke="var(--rule-color)" strokeOpacity={0.55} />
        {#each wealthShareSeries as s}
          <Line data={s.points} x="date" y="value" stroke={s.color} strokeWidth={2} />
        {/each}
        {#snippet overlay()}<RecessionHover bands={wealthRecessions} />
          <HTMLTooltip data={wealthShareTipPoints} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                {const w = $derived(wealthShareByDate.get(datum.date.getTime()))}
                <div class="tip" style:transform={tipTransform(datum)}>
                  <span class="tip-label">Share of Household Wealth</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date, [early90sRecession]) as note}<span class="tip-note">{note}</span>{/each}
                  {#if w}
                    {#each wealthShareGroups as g}
                      <span class="tip-edu-row"><span><span style="color:{g.color}">●</span> {g.label}</span><b>{w[g.key].toFixed(1)}%</b></span>
                    {/each}
                  {/if}
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      {#if wealthShareFirst && wealthShareLast}
        <p class="source">
          Since {fmt(wealthShareFirst.date)}:
          {#each wealthShareGroups as g, i}{g.label} {wealthShareFirst[g.key].toFixed(1)}% → {wealthShareLast[g.key].toFixed(1)}%{i < wealthShareGroups.length - 1 ? ' · ' : ''}{/each}
        </p>
      {/if}
      <p class="source">
        Source: <a href="https://www.federalreserve.gov/releases/z1/dataviz/dfa/" target="_blank" rel="noopener">Federal Reserve Distributional Financial Accounts</a>
        (net worth by wealth percentile; "Next 9.9%" combines the DFA's next 0.9% and next 9% groups, i.e. the 90th–99.9th percentiles)
      </p>
    </div>

  </section>
  {/if}

  <!-- ── Energy ──────────────────────────────────────────────── -->
  <h3 class="section-label">Energy</h3>
  <section class="grid">
    <!-- Brent Crude Oil: historical + futures curve -->
    <div class="card wide" id="brent">
      <h2>Brent Crude Oil Price{hasFutures ? ' & Futures Curve' : ''} <a class="anchor-link" href="#brent">#</a></h2>
      <p class="meta">
        Daily · Not Seasonally Adjusted · USD per Barrel · ICE Brent
        {#if hasFutures}
           &nbsp;·&nbsp; <span class="legend-swatch" style="background:#c77b00"></span> Spot (historical) &nbsp;
           <span class="legend-swatch dashed" style="border-color:#e8a000"></span> Futures curve
        {/if}
      </p>
      <LazyChart height={300}>
      <Plot height={300} marginLeft={54} marginRight={10} x={{ type: 'time' }} y={{ label: 'USD/bbl', grid: true }}>
        <Frame />
        <RuleY data={[0]} />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <RuleX data={oilBands.flatMap((b) => [b.start, b.end])} stroke="var(--band-fill)" strokeOpacity={0.5} />
        {#if hasFutures}
          <!-- vertical rule marking today -->
          <RuleY data={[]} />
        {/if}
        <Line data={brentSpot} x="date" y="value" stroke="#c77b00" strokeWidth={1.5} />
        {#if hasFutures}
          <Line data={brentFutures} x="date" y="value" stroke="#e8a000" strokeWidth={1.5} strokeDasharray="5,3" />
        {/if}
        {#snippet overlay()}<RecessionHover bands={[...recessions, ...oilBands]} />
          <HTMLTooltip data={brentML.all} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                {const v = $derived(brentML.byDate.get(datum.date.getTime()))}
                <div class="tip" style:transform={datum.date > oilMidDate ? 'translate(calc(-100% - 8px), -50%)' : 'translate(8px, -50%)'}>
                  <span class="tip-label">Brent Crude Oil</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date, oilBands) as note}<span class="tip-note">{note}</span>{/each}
                  {#if hasFutures && v}
                    {#if v.spot    != null}<span class="tip-edu-row"><span><span style="color:#c77b00">●</span> Spot</span><b>${v.spot.toFixed(2)}/bbl</b></span>{/if}
                    {#if v.futures != null}<span class="tip-edu-row"><span><span style="color:#e8a000">●</span> Futures</span><b>${v.futures.toFixed(2)}/bbl</b></span>{/if}
                  {:else}
                    <span class="tip-val">${datum.value.toFixed(2)}/bbl</span>
                  {/if}
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">
        Source: <a href={fredUrl('dcoilbrenteu')} target="_blank" rel="noopener">FRED / DCOILBRENTEU</a> (EIA, daily spot)
        {#if hasFutures}
          &nbsp;· Futures: WTI term structure (CL*.NYM) + live Brent-WTI spread
        {:else}
          &nbsp;· Run <code>python main.py --source oil</code> to add the current futures curve
        {/if}
      </p>
    </div>

    <!-- Gasoline & Diesel Retail Prices -->
    <div class="card wide" id="fuel-prices">
      <h2>Gasoline &amp; Diesel Retail Prices <a class="anchor-link" href="#fuel-prices">#</a></h2>
      <p class="meta">
        Weekly · Not Seasonally Adjusted · EIA &nbsp;·&nbsp;
        <span class="legend-swatch" style="background:#457b9d"></span> Regular Gasoline &nbsp;
        <span class="legend-swatch" style="background:#f4a261"></span> Diesel
      </p>
      <LazyChart height={280}>
      <Plot height={280} marginLeft={44} marginRight={10} x={{ type: 'time' }} y={{ label: '$/gallon', grid: true }}>
        <Frame />
        <RuleY data={[0]} />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <RuleX data={oilBands.flatMap((b) => [b.start, b.end])} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <Line data={gasoline} x="date" y="value" stroke="#457b9d" strokeWidth={1.5} />
        <Line data={diesel} x="date" y="value" stroke="#f4a261" strokeWidth={1.5} />
        {#snippet overlay()}<RecessionHover bands={[...recessions, ...oilBands]} />
          <HTMLTooltip data={fuelML.all} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                {const v = $derived(fuelML.byDate.get(datum.date.getTime()))}
                <div class="tip" style:transform={datum.date > fuelMid ? 'translate(calc(-100% - 8px), -50%)' : 'translate(8px, -50%)'}>
                  <span class="tip-label">Fuel Prices</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date, oilBands) as note}<span class="tip-note">{note}</span>{/each}
                  {#if v}
                    {#if v.gas != null}<span class="tip-edu-row"><span><span style="color:#457b9d">●</span> Regular Gasoline</span><b>${v.gas?.toFixed(2)}</b></span>{/if}
                    {#if v.diesel != null}<span class="tip-edu-row"><span><span style="color:#f4a261">●</span> Diesel</span><b>${v.diesel?.toFixed(2)}</b></span>{/if}
                  {/if}
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">Source: FRED — <a href={fredUrl('gasregw')} target="_blank" rel="noopener">GASREGW</a> · <a href={fredUrl('gasdesw')} target="_blank" rel="noopener">GASDESW</a> (EIA)</p>
    </div>

  </section>

  <!-- ── Supply Chain ─────────────────────────────────────────── -->
  {#if gscpiHasData}
  <h3 class="section-label">Supply Chain</h3>
  <section class="grid">
    <!-- NY Fed Global Supply Chain Pressure Index -->
    <div class="card wide" id="gscpi">
      <h2>Global Supply Chain Pressure Index (GSCPI) <a class="anchor-link" href="#gscpi">#</a></h2>
      <p class="meta">Monthly · Standard Deviations from Historical Average · 0 = normal pressure</p>
      <LazyChart height={280}>
      <Plot height={280} marginLeft={44} marginRight={10} x={{ type: 'time' }} y={{ label: 'σ from avg', grid: true }}>
        <Frame />
        <RuleY data={[0]} />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <Line data={gscpi} x="date" y="value" stroke="#457b9d" strokeWidth={1.5} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={gscpi} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                <div class="tip" style:transform={datum.date > gscpiMid ? 'translate(calc(-100% - 8px), -50%)' : 'translate(8px, -50%)'}>
                  <span class="tip-label">Supply Chain Pressure</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  <span class="tip-val">{datum.value > 0 ? '+' : ''}{datum.value.toFixed(2)}σ</span>
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">Source: <a href="https://www.newyorkfed.org/research/policy/gscpi" target="_blank" rel="noopener">NY Fed / Global Supply Chain Pressure Index</a></p>
    </div>

  </section>
  {/if}

  <!-- ── Manufacturing ────────────────────────────────────────── -->
  {#if manufHasData}
  <h3 class="section-label">Manufacturing</h3>
  <section class="grid">
    <!-- Regional Fed Manufacturing Surveys (ISM PMI proxies) -->
    <div class="card wide" id="manufacturing">
      <h2>Regional Fed Manufacturing Surveys <a class="anchor-link" href="#manufacturing">#</a></h2>
      <p class="meta">
        Monthly · Seasonally Adjusted Diffusion Index · Above 0 = expansion, below 0 = contraction &nbsp;·&nbsp;
        <span class="legend-swatch" style="background:#e63946"></span> Philadelphia Fed &nbsp;
        <span class="legend-swatch" style="background:#457b9d"></span> Empire State (NY Fed) &nbsp;
        <span class="legend-swatch" style="background:#2a9d8f"></span> Dallas Fed
      </p>
      <LazyChart height={280}>
      <Plot height={280} marginLeft={44} marginRight={10} x={{ type: 'time' }} y={{ label: 'Index', grid: true }}>
        <Frame />
        <RuleY data={[0]} />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <Line data={philly} x="date" y="value" stroke="#e63946" strokeWidth={1.5} />
        <Line data={empire} x="date" y="value" stroke="#457b9d" strokeWidth={1.5} />
        <Line data={dallas} x="date" y="value" stroke="#2a9d8f" strokeWidth={1.5} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={manufML.all} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                {const v = $derived(manufML.byDate.get(datum.date.getTime()))}
                <div class="tip" style:transform={datum.date > manufMid ? 'translate(calc(-100% - 8px), -50%)' : 'translate(8px, -50%)'}>
                  <span class="tip-label">Manufacturing Surveys</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  {#if v}
                    {#if v.philly != null}<span class="tip-edu-row"><span><span style="color:#e63946">●</span> Philadelphia</span><b>{v.philly?.toFixed(1)}</b></span>{/if}
                    {#if v.empire != null}<span class="tip-edu-row"><span><span style="color:#457b9d">●</span> Empire State</span><b>{v.empire?.toFixed(1)}</b></span>{/if}
                    {#if v.dallas != null}<span class="tip-edu-row"><span><span style="color:#2a9d8f">●</span> Dallas</span><b>{v.dallas?.toFixed(1)}</b></span>{/if}
                  {/if}
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">
        Source: FRED — <a href={fredUrl('gacdfsa066msfrbphi')} target="_blank" rel="noopener">GACDFSA066MSFRBPHI</a> ·
        <a href={fredUrl('gacdisa066msfrbny')} target="_blank" rel="noopener">GACDISA066MSFRBNY</a> ·
        <a href={fredUrl('bactsamfrbdal')} target="_blank" rel="noopener">BACTSAMFRBDAL</a>
        &nbsp;· Free proxies for the ISM Manufacturing PMI, which FRED stopped redistributing in 2016
      </p>
    </div>

  </section>
  {/if}

  <!-- ── Social Programs ──────────────────────────────────────── -->
  {#if snapHasData || medicareHasData || medicaidHasData}
  <h3 class="section-label">Social Programs</h3>
  <section class="grid">
    {#if snapHasData}
    <!-- SNAP participation -->
    <div class="card wide" id="snap">
      <h2>SNAP Participants <a class="anchor-link" href="#snap">#</a></h2>
      <p class="meta">Monthly · Millions of Persons</p>
      <LazyChart height={280}>
      <Plot height={280} marginLeft={44} marginRight={10} x={{ type: 'time' }} y={{ label: 'Millions', grid: true }}>
        <Frame />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <GapLine data={snapPersons} x="date" y="value" stroke="#2a9d8f" strokeWidth={1.5} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={snapPersons} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                <div class="tip" style:transform={datum.date > snapMid ? 'translate(calc(-100% - 8px), -50%)' : 'translate(8px, -50%)'}>
                  <span class="tip-label">SNAP Participants</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  <span class="tip-val">{datum.value.toFixed(1)}M</span>
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">Source: <a href="https://www.fna.usda.gov/pd/supplemental-nutrition-assistance-program-snap" target="_blank" rel="noopener">USDA Food and Nutrition Service</a></p>
    </div>
    {/if}

    {#if medicareHasData}
    <!-- Medicare enrollment -->
    <div class="card wide" id="medicare">
      <h2>Medicare Enrollment <a class="anchor-link" href="#medicare">#</a></h2>
      <p class="meta">Monthly · Millions of Beneficiaries</p>
      <LazyChart height={280}>
      <Plot height={280} marginLeft={44} marginRight={10} x={{ type: 'time', domain: medicareDomain }} y={{ label: 'Millions', grid: true }}>
        <Frame />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <Line data={medicareEnrolled} x="date" y="value" stroke="#e76f51" strokeWidth={1.5} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={medicareEnrolled} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                <div class="tip" style:transform={datum.date > medicareMid ? 'translate(calc(-100% - 8px), -50%)' : 'translate(8px, -50%)'}>
                  <span class="tip-label">Medicare Enrollment</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  <span class="tip-val">{datum.value.toFixed(1)}M</span>
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">Source: <a href="https://data.cms.gov/summary-statistics-on-beneficiary-enrollment/medicare-and-medicaid-reports/medicare-monthly-enrollment" target="_blank" rel="noopener">CMS Medicare Monthly Enrollment</a></p>
    </div>
    {/if}

    {#if medicaidHasData}
    <!-- Medicaid & CHIP enrollment -->
    <div class="card wide" id="medicaid">
      <h2>Medicaid &amp; CHIP Enrollment <a class="anchor-link" href="#medicaid">#</a></h2>
      <p class="meta">Monthly · Millions of Enrollees · Gap 2013–2017 in source data</p>
      <LazyChart height={280}>
      <Plot height={280} marginLeft={44} marginRight={10} x={{ type: 'time', domain: medicaidDomain }} y={{ label: 'Millions', grid: true }}>
        <Frame />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <GapLine data={medicaidEnrolled} x="date" y="value" stroke="#6d597a" strokeWidth={1.5} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={medicaidEnrolled} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                <div class="tip" style:transform={datum.date > medicaidMid ? 'translate(calc(-100% - 8px), -50%)' : 'translate(8px, -50%)'}>
                  <span class="tip-label">Medicaid &amp; CHIP Enrollment</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  <span class="tip-val">{datum.value.toFixed(1)}M</span>
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">Source: <a href="https://www.medicaid.gov/medicaid/national-medicaid-chip-program-information/medicaid-chip-enrollment-data" target="_blank" rel="noopener">CMS Performance Indicator Dataset</a></p>
    </div>
    {/if}

  </section>
  {/if}

  <!-- ── Wage Growth vs. Inflation ────────────────────────────── -->
  {#if wageHasData}
  <h3 class="section-label">Wage Growth vs. Inflation</h3>
  <section class="grid">
    <!-- Wage Growth vs. Inflation -->
    <div class="card wide" id="wages-vs-inflation">
      <h2>Wage Growth vs. Inflation <span class="badge badge-actual">actual</span> <a class="anchor-link" href="#wages-vs-inflation">#</a></h2>
      <p class="meta">
        Monthly · Year-over-Year % Change · realized wages and prices, with 1-year expectations shown for reference &nbsp;·&nbsp;
        <span class="legend-swatch" style="background:#2a9d8f"></span> Wage Growth (Avg. Hourly Earnings) &nbsp;
        <span class="legend-swatch" style="background:#e63946"></span> CPI Inflation (actual) &nbsp;
        <span class="legend-swatch dashed" style="border-color:#f4a261"></span> 1-Year Inflation Expectation (forecast)
      </p>
      <LazyChart height={280}>
      <Plot height={280} marginLeft={44} marginRight={10} x={{ type: 'time' }} y={{ label: '%', grid: true }}>
        <Frame />
        <RuleY data={[0]} />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <Line data={mich} x="date" y="value" stroke="#f4a261" strokeWidth={1.5} strokeDasharray="5,3" />
        <GapLine data={cpi_yoy} x="date" y="value" stroke="#e63946" strokeWidth={1.5} />
        <Line data={wageYoy} x="date" y="value" stroke="#2a9d8f" strokeWidth={1.5} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={wageVsInflML.all} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                {const v = $derived(wageVsInflML.byDate.get(datum.date.getTime()))}
                <div class="tip" style:transform={datum.date > wageMid ? 'translate(calc(-100% - 8px), -50%)' : 'translate(8px, -50%)'}>
                  <span class="tip-label">Wages vs. Inflation</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  {#if v}
                    {#if v.wage != null}<span class="tip-edu-row"><span><span style="color:#2a9d8f">●</span> Wage Growth</span><b>{v.wage?.toFixed(1)}%</b></span>{/if}
                    {#if v.cpi != null}<span class="tip-edu-row"><span><span style="color:#e63946">●</span> CPI Inflation</span><b>{v.cpi?.toFixed(1)}%</b></span>{/if}
                    {#if v.mich != null}<span class="tip-edu-row"><span><span style="color:#f4a261">●</span> 1Y Expectation</span><b>{v.mich?.toFixed(1)}%</b></span>{/if}
                  {/if}
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">
        Source: FRED — <a href={fredUrl('ces0500000003')} target="_blank" rel="noopener">CES0500000003</a> (Average Hourly Earnings, Total Private) ·
        <a href={fredUrl('cpiaucsl')} target="_blank" rel="noopener">CPIAUCSL</a> ·
        <a href={fredUrl('mich')} target="_blank" rel="noopener">MICH</a>
        &nbsp;· When the green line sits below the red, wages are losing ground to inflation
      </p>
    </div>

    {#if realWageHasData}
    <!-- Real Wage Growth: earnings after inflation -->
    <div class="card wide" id="real-wage-growth">
      <h2>Real Wage Growth (After Inflation) <span class="badge badge-actual">actual</span> <a class="anchor-link" href="#real-wage-growth">#</a></h2>
      <p class="meta">
        Monthly · Year-over-Year % Change in CPI-deflated earnings, all private employees &nbsp;·&nbsp;
        <span class="legend-swatch" style="background:#2a9d8f"></span> Real Avg. Hourly Earnings &nbsp;
        <span class="legend-swatch" style="background:#457b9d"></span> Real Avg. Weekly Earnings
        {#if realHourlyLatest}
          &nbsp;·&nbsp; Latest ({fmt(realHourlyLatest.date)}): hourly
          <b style:color={realHourlyLatest.value >= 0 ? 'var(--gain)' : 'var(--loss)'}>{realHourlyLatest.value >= 0 ? '+' : ''}{realHourlyLatest.value.toFixed(1)}%</b>{#if realWeeklyLatest}, weekly
          <b style:color={realWeeklyLatest.value >= 0 ? 'var(--gain)' : 'var(--loss)'}>{realWeeklyLatest.value >= 0 ? '+' : ''}{realWeeklyLatest.value.toFixed(1)}%</b>{/if}
        {/if}
      </p>
      <LazyChart height={280}>
      <Plot height={280} marginLeft={44} marginRight={10} x={{ type: 'time', domain: dataDomain(realHourlyYoy) }} y={{ label: '%', grid: true }}>
        <Frame />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <AreaY data={realHourlyGain} x="date" y1="lo" y2="hi" fill="var(--gain)" fillOpacity={0.18} />
        <AreaY data={realHourlyLoss} x="date" y1="lo" y2="hi" fill="var(--loss)" fillOpacity={0.18} />
        <RuleY data={[0]} />
        <GapLine data={realWeeklyYoy} x="date" y="value" stroke="#457b9d" strokeWidth={1.5} />
        <GapLine data={realHourlyYoy} x="date" y="value" stroke="#2a9d8f" strokeWidth={1.5} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={realWageML.all} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                {const v = $derived(realWageML.byDate.get(datum.date.getTime()))}
                <div class="tip" style:transform={datum.date > realWageMid ? 'translate(calc(-100% - 8px), -50%)' : 'translate(8px, -50%)'}>
                  <span class="tip-label">Real Wage Growth</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  {#if v}
                    {#if v.hourly != null}<span class="tip-edu-row"><span><span style="color:#2a9d8f">●</span> Real Hourly</span><b>{v.hourly >= 0 ? '+' : ''}{v.hourly.toFixed(1)}%</b></span>{/if}
                    {#if v.weekly != null}<span class="tip-edu-row"><span><span style="color:#457b9d">●</span> Real Weekly</span><b>{v.weekly >= 0 ? '+' : ''}{v.weekly.toFixed(1)}%</b></span>{/if}
                  {/if}
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">
        Source: BLS Real Earnings — <a href={blsUrl('ces0500000013')} target="_blank" rel="noopener">CES0500000013</a> (hourly) ·
        <a href={blsUrl('ces0500000012')} target="_blank" rel="noopener">CES0500000012</a> (weekly), in 1982–84 dollars deflated by CPI-U
        &nbsp;· Green shading: hourly pay beating inflation; red: losing to it. Weekly earnings also move with average hours worked.
        No October 2025 reading (no CPI was published during the appropriations lapse).
      </p>
    </div>
    {/if}

  </section>
  {/if}

  <!-- ── Inflation Expectations ────────────────────────────────── -->
  <h3 class="section-label">Inflation Expectations</h3>
  <section class="grid">
    <!-- Inflation Expectations: Survey vs Market -->
    <div class="card wide" id="infl-exp">
      <h2>Inflation Expectations <span class="badge badge-forecast">forecast</span> <a class="anchor-link" href="#infl-exp">#</a></h2>
      <p class="meta">
        Sentiment &amp; market pricing, not realized inflation &nbsp;·&nbsp;
        <span class="legend-swatch" style="background:#e63946"></span> U. Michigan 1-Year (survey, monthly, NSA) &nbsp;
        <span class="legend-swatch" style="background:#457b9d"></span> 5-Year Breakeven (market-based, daily) &nbsp;
        <span class="legend-swatch dashed" style="border-color:#74b3ce"></span> 10-Year Breakeven (market-based, daily)
      </p>
      <LazyChart height={280}>
      <Plot height={280} marginLeft={44} marginRight={10} x={{ type: 'time' }} y={{ label: '%', grid: true }}>
        <Frame />
        <RuleY data={[0]} />
        <RuleY data={[2]} stroke="var(--rule-color)" strokeDasharray="4,3" />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <Line data={t10yie} x="date" y="value" stroke="#74b3ce" strokeWidth={1.5} strokeDasharray="5,3" />
        <Line data={t5yie} x="date" y="value" stroke="#457b9d" strokeWidth={1.5} />
        <Line data={mich} x="date" y="value" stroke="#e63946" strokeWidth={1.5} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={inflExpML.all} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                {const v = $derived(inflExpML.byDate.get(datum.date.getTime()))}
                <div class="tip" style:transform={tipTransform(datum)}>
                  <span class="tip-label">Inflation Expectations</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  {#if v}
                    {#if v.mich != null}<span class="tip-edu-row"><span><span style="color:#e63946">●</span> UMich 1Y</span><b>{v.mich?.toFixed(1)}%</b></span>{/if}
                    {#if v.b5y != null}<span class="tip-edu-row"><span><span style="color:#457b9d">●</span> 5Y Breakeven</span><b>{v.b5y?.toFixed(2)}%</b></span>{/if}
                    {#if v.b10y != null}<span class="tip-edu-row"><span><span style="color:#74b3ce">●</span> 10Y Breakeven</span><b>{v.b10y?.toFixed(2)}%</b></span>{/if}
                  {/if}
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">Source: FRED — <a href={fredUrl('mich')} target="_blank" rel="noopener">MICH</a> · <a href={fredUrl('t5yie')} target="_blank" rel="noopener">T5YIE</a> · <a href={fredUrl('t10yie')} target="_blank" rel="noopener">T10YIE</a></p>
    </div>

  </section>

  <!-- ── Interest Rates ───────────────────────────────────────── -->
  <h3 class="section-label">Interest Rates</h3>
  <section class="grid">
    <!-- Mortgage Rates -->
    <div class="card wide" id="mortgage-rates">
      <h2>30- &amp; 15-Year Fixed Mortgage Rates <a class="anchor-link" href="#mortgage-rates">#</a></h2>
      <p class="meta">
        Weekly · Not Seasonally Adjusted · Freddie Mac Primary Mortgage Market Survey &nbsp;·&nbsp;
        <span class="legend-swatch" style="background:#e63946"></span> 30-Year Fixed &nbsp;
        <span class="legend-swatch" style="background:#2a9d8f"></span> 15-Year Fixed
      </p>
      <LazyChart height={280}>
      <Plot height={280} marginLeft={44} marginRight={10} x={{ type: 'time' }} y={{ label: '%', grid: true }}>
        <Frame />
        <RuleY data={[0]} />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <Line data={mort30} x="date" y="value" stroke="#e63946" strokeWidth={1.5} />
        <Line data={mort15} x="date" y="value" stroke="#2a9d8f" strokeWidth={1.5} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={mortML.all} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                {const v = $derived(mortML.byDate.get(datum.date.getTime()))}
                <div class="tip" style:transform={datum.date > ratesMid ? 'translate(calc(-100% - 8px), -50%)' : 'translate(8px, -50%)'}>
                  <span class="tip-label">Mortgage Rates</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  {#if v}
                    {#if v.m30 != null}<span class="tip-edu-row"><span><span style="color:#e63946">●</span> 30-Year</span><b>{v.m30?.toFixed(2)}%</b></span>{/if}
                    {#if v.m15 != null}<span class="tip-edu-row"><span><span style="color:#2a9d8f">●</span> 15-Year</span><b>{v.m15?.toFixed(2)}%</b></span>{/if}
                  {/if}
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">Source: FRED — <a href={fredUrl('mortgage30us')} target="_blank" rel="noopener">MORTGAGE30US</a> · <a href={fredUrl('mortgage15us')} target="_blank" rel="noopener">MORTGAGE15US</a> (Freddie Mac PMMS)</p>
    </div>

    <!-- Treasury Yields & Fed Funds Rate -->
    <div class="card wide" id="interest-rates">
      <h2>Treasury Yields &amp; Federal Funds Rate <a class="anchor-link" href="#interest-rates">#</a></h2>
      <p class="meta">
        <span class="legend-swatch" style="background:#6d6875"></span> Fed Funds Rate &nbsp;
        <span class="legend-swatch" style="background:#6d6875; opacity:0.35; height:10px; border-radius:2px; border: 1.5px solid #6d6875"></span> Fed Target Range (since 2008) &nbsp;
        <span class="legend-swatch" style="background:#f4a261"></span> 2-Year Treasury &nbsp;
        <span class="legend-swatch" style="background:#e63946"></span> 10-Year Treasury &nbsp;
        <span class="legend-swatch" style="background:#457b9d"></span> 20-Year Treasury &nbsp;
        <span class="legend-swatch" style="background:#2a9d8f"></span> 30-Year Treasury
      </p>
      <LazyChart height={280}>
      <Plot height={280} marginLeft={44} marginRight={10} x={{ type: 'time' }} y={{ label: '%', grid: true }}>
        <Frame />
        <RuleY data={[0]} />
        <RuleX data={recessionLines} stroke="var(--band-fill)" strokeOpacity={0.5} />
        <AreaY data={targetBand} x="date" y1="lower" y2="upper" fill="#6d6875" fillOpacity={0.15} stroke="none" />
        <Line data={gs30} x="date" y="value" stroke="#2a9d8f" strokeWidth={1.5} />
        <GapLine data={gs20} x="date" y="value" stroke="#457b9d" strokeWidth={1.5} />
        <Line data={gs10} x="date" y="value" stroke="#e63946" strokeWidth={1.5} />
        <Line data={gs2} x="date" y="value" stroke="#f4a261" strokeWidth={1.5} />
        <Line data={fedfunds} x="date" y="value" stroke="#6d6875" strokeWidth={1.5} />
        {#snippet overlay()}<RecessionHover bands={recessions} />
          <HTMLTooltip data={ratesML.all} x="date" y="value">
            {#snippet children({ datum })}
              {#if datum}
                {const v = $derived(ratesML.byDate.get(datum.date.getTime()))}
                <div class="tip" style:transform={datum.date > ratesMid ? 'translate(calc(-100% - 8px), -50%)' : 'translate(8px, -50%)'}>
                  <span class="tip-label">Interest Rates</span>
                  <span class="tip-date">{fmt(datum.date)}</span>{#each annotationsFor(datum.date) as note}<span class="tip-note">{note}</span>{/each}
                  {#if v}
                    {#if v.fedfunds != null}<span class="tip-edu-row"><span><span style="color:#6d6875">●</span> Fed Funds</span><b>{v.fedfunds?.toFixed(2)}%</b></span>{/if}
                    {#if v.gs2 != null}<span class="tip-edu-row"><span><span style="color:#f4a261">●</span> 2-Year</span><b>{v.gs2?.toFixed(2)}%</b></span>{/if}
                    {#if v.gs10 != null}<span class="tip-edu-row"><span><span style="color:#e63946">●</span> 10-Year</span><b>{v.gs10?.toFixed(2)}%</b></span>{/if}
                    {#if v.gs20 != null}<span class="tip-edu-row"><span><span style="color:#457b9d">●</span> 20-Year</span><b>{v.gs20?.toFixed(2)}%</b></span>{/if}
                    {#if v.gs30 != null}<span class="tip-edu-row"><span><span style="color:#2a9d8f">●</span> 30-Year</span><b>{v.gs30?.toFixed(2)}%</b></span>{/if}
                  {/if}
                </div>
              {/if}
            {/snippet}
          </HTMLTooltip>
        {/snippet}
      </Plot>
      </LazyChart>
      <p class="source">Source: FRED — <a href={fredUrl('fedfunds')} target="_blank" rel="noopener">FEDFUNDS</a> · <a href={fredUrl('dfedtaru')} target="_blank" rel="noopener">DFEDTARU</a> · <a href={fredUrl('dfedtarl')} target="_blank" rel="noopener">DFEDTARL</a> · <a href={fredUrl('gs2')} target="_blank" rel="noopener">GS2</a> · <a href={fredUrl('gs10')} target="_blank" rel="noopener">GS10</a> · <a href={fredUrl('gs20')} target="_blank" rel="noopener">GS20</a> · <a href={fredUrl('gs30')} target="_blank" rel="noopener">GS30</a></p>
    </div>

  </section>

  <footer class="site-footer">
    <a href="https://github.com/fartbagxp/economics" target="_blank" rel="noopener" aria-label="View source on GitHub">
      <svg viewBox="0 0 16 16" width="18" height="18" fill="currentColor" aria-hidden="true">
        <path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8Z"/>
      </svg>
      <span>View on GitHub</span>
    </a>
  </footer>
</main>

<style>
  :global(:root) {
    --bg: #f8f9fa;
    --text: #1a1a2e;
    --text-muted: #666;
    --text-faint: #999;
    --text-source: #aaa;
    --card-bg: #fff;
    --card-border: #e5e7eb;
    --card-shadow: rgba(0, 0, 0, 0.04);
    --band-fill: #5b8dc7;
    --gain: #1a7a5e;
    --loss: #c62f3b;
    --rule-color: #bbb;
    --tooltip-bg: rgba(15, 15, 30, 0.88);
    --tooltip-text: #fff;
    --tooltip-border: rgba(255, 255, 255, 0.14);
    --note-bg: rgba(255, 255, 255, 0.92);
    --note-border: #d9dce1;
    --note-text: #444;
    --anchor-color: #bbb;
    --anchor-hover: #555;
    --badge-forecast-bg: #fef3e2;
    --badge-forecast-text: #b6760a;
    --badge-actual-bg: #e6f4ef;
    --badge-actual-text: #1a7a5e;
    --toggle-hover-bg: rgba(0, 0, 0, 0.06);
    /* Wealth percentile bands: an ordered ladder, so lightness steps light-to-dark,
       but the hue also walks green → teal → blue → indigo — four steps of one
       blue sat too close together (adjacent ΔE ~10) to tell apart */
    --wealth-1: #76bf64;
    --wealth-2: #17958d;
    --wealth-3: #3564cc;
    --wealth-4: #2a2676;
    --debt-line: #d03b3b;
    /* Bankruptcy age bands: one violet hue stepped light-to-dark — same ordered
       ladder treatment as the wealth bands, in a hue that keeps the two apart */
    --age-1: #c6b2ed;
    --age-2: #b196e1;
    --age-3: #9c7bd2;
    --age-4: #8760c3;
    --age-5: #724aab;
    --age-6: #5a3a89;
    --bankruptcy-total-line: #e3770e;
    color-scheme: light;
  }

  :global(:root[data-theme='dark']) {
    --bg: #14161c;
    --text: #e7e9ee;
    --text-muted: #a6a9b4;
    --text-faint: #82858f;
    --text-source: #6b6e78;
    --card-bg: #1b1e26;
    --card-border: #2c3038;
    --card-shadow: rgba(0, 0, 0, 0.35);
    --band-fill: #7ab0f0;
    --gain: #4fcfa0;
    --loss: #ff6b74;
    --rule-color: #4d525e;
    --tooltip-bg: rgba(230, 232, 240, 0.95);
    --tooltip-text: #14161c;
    --tooltip-border: rgba(0, 0, 0, 0.12);
    --note-bg: rgba(27, 30, 38, 0.92);
    --note-border: #363a44;
    --note-text: #c7cad2;
    --anchor-color: #4a4e58;
    --anchor-hover: #c7cad2;
    --badge-forecast-bg: #3a2c14;
    --badge-forecast-text: #f0b357;
    --badge-actual-bg: #123027;
    --badge-actual-text: #4fcfa0;
    --toggle-hover-bg: rgba(255, 255, 255, 0.08);
    /* Same ramp restepped for the dark surface, not an automatic flip */
    --wealth-1: #ade08a;
    --wealth-2: #38bbad;
    --wealth-3: #4a8ae8;
    --wealth-4: #5f4cc4;
    --debt-line: #e66767;
    /* Same ramp restepped for the dark surface, not an automatic flip */
    --age-1: #d8c6fc;
    --age-2: #c4acf2;
    --age-3: #b192e7;
    --age-4: #9d78da;
    --age-5: #8961c6;
    --age-6: #744faa;
    --bankruptcy-total-line: #ff9b45;
    color-scheme: dark;
  }

  :global(body) {
    margin: 0;
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    background: var(--bg);
    color: var(--text);
  }

  main {
    max-width: 1100px;
    margin: 0 auto;
    padding: 2rem 1.5rem 4rem;
  }

  .page-header {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 1rem;
  }

  h1 {
    font-size: 1.75rem;
    font-weight: 700;
    margin: 0 0 0.25rem;
    letter-spacing: -0.02em;
  }

  .subtitle {
    color: var(--text-muted);
    margin: 0 0 2rem;
    font-size: 0.875rem;
  }

  .theme-toggle {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 34px;
    height: 34px;
    flex: none;
    border: 1px solid var(--card-border);
    border-radius: 8px;
    background: var(--card-bg);
    color: var(--text);
    cursor: pointer;
    transition: background 0.15s;
  }

  .theme-toggle:hover {
    background: var(--toggle-hover-bg);
  }

  .site-footer {
    margin-top: 3rem;
    padding-top: 1.5rem;
    border-top: 1px solid var(--card-border);
    text-align: center;
  }

  .site-footer a {
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
    color: var(--text-muted);
    text-decoration: none;
    font-size: 0.875rem;
  }

  .site-footer a:hover {
    color: var(--text);
  }

  .section-label {
    font-size: 0.7rem;
    font-weight: 700;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: var(--text-faint);
    margin: 2rem 0 0.75rem;
    padding-bottom: 0.4rem;
    border-bottom: 1px solid var(--card-border);
  }

  .grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 1.25rem;
  }

  .card {
    background: var(--card-bg);
    border: 1px solid var(--card-border);
    border-radius: 10px;
    padding: 1.25rem 1.25rem 0.75rem;
    box-shadow: 0 1px 3px var(--card-shadow);
    color: var(--text);
    /* Grid items default to min-width: auto, sizing to their content's
       min-content. A chart's SVG has a fixed pixel width attribute, so
       without this override its intrinsic size pins the whole grid track,
       stopping the row (and the page) from ever shrinking below it. */
    min-width: 0;
  }

  .card.wide {
    grid-column: 1 / -1;
  }

  h2 {
    font-size: 0.95rem;
    font-weight: 600;
    margin: 0 0 0.1rem;
  }

  .badge {
    display: inline-block;
    font-size: 0.62rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    padding: 0.1rem 0.4rem;
    border-radius: 4px;
    vertical-align: middle;
    position: relative;
    top: -0.1rem;
  }

  .badge-forecast {
    background: var(--badge-forecast-bg);
    color: var(--badge-forecast-text);
  }

  .badge-actual {
    background: var(--badge-actual-bg);
    color: var(--badge-actual-text);
  }

  .meta {
    font-size: 0.72rem;
    color: var(--text-faint);
    margin: 0 0 0.75rem;
  }

  .sub-label {
    font-size: 0.75rem;
    font-weight: 600;
    color: var(--text-muted);
    margin: 1.25rem 0 0.6rem;
    text-transform: uppercase;
    letter-spacing: 0.06em;
  }

  .legend-swatch {
    display: inline-block;
    width: 18px;
    height: 3px;
    border-radius: 2px;
    vertical-align: middle;
    margin-right: 2px;
  }

  .legend-swatch.dashed {
    background: none;
    border-top: 2.5px dashed;
    border-radius: 0;
  }

  :global(.tip) {
    display: flex;
    flex-direction: column;
    gap: 0.1rem;
    padding: 0.5rem 0.75rem;
    background: var(--tooltip-bg);
    color: var(--tooltip-text);
    border-radius: 7px;
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    font-size: 0.8rem;
    backdrop-filter: blur(4px);
    box-shadow: 0 4px 14px rgba(0, 0, 0, 0.22);
    white-space: nowrap;
    pointer-events: none;
  }

  :global(.tip-label) {
    font-weight: 600;
    font-size: 0.68rem;
    opacity: 0.7;
    text-transform: uppercase;
    letter-spacing: 0.06em;
  }

  :global(.tip-date) {
    font-size: 0.78rem;
    opacity: 0.85;
  }

  :global(.tip-note) {
    font-size: 0.72rem;
    font-style: italic;
    opacity: 0.7;
    margin-top: 0.2rem;
    padding-top: 0.2rem;
    border-top: 1px solid var(--tooltip-border);
    max-width: 16rem;
  }

  :global(.tip-val) {
    font-size: 1.05rem;
    font-weight: 700;
    margin-top: 0.1rem;
  }

  :global(.tip-edu-row) {
    display: flex;
    justify-content: space-between;
    gap: 1rem;
    font-size: 0.8rem;
    font-variant-numeric: tabular-nums;
  }

  .source {
    font-size: 0.68rem;
    color: var(--text-source);
    margin: 0.4rem 0 0;
  }

  .source a {
    color: var(--text-source);
    text-decoration: underline;
    text-underline-offset: 2px;
  }

  .source a:hover {
    color: var(--text-muted);
  }

  h2 .anchor-link {
    opacity: 0;
    margin-left: 0.35em;
    color: var(--anchor-color);
    font-weight: 400;
    font-size: 0.82em;
    text-decoration: none;
    transition: opacity 0.15s;
  }
  h2:hover .anchor-link,
  h2 .anchor-link:focus {
    opacity: 1;
  }
  h2 .anchor-link:hover {
    color: var(--anchor-hover);
  }

  .card {
    scroll-margin-top: 1rem;
  }

  @media (max-width: 700px) {
    main {
      padding: 1.25rem 1rem 3rem;
    }

    h1 {
      font-size: 1.4rem;
    }

    .grid {
      grid-template-columns: 1fr;
    }

    .card.wide {
      grid-column: auto;
    }
  }
</style>
