// Run with: quarto run scripts/tests/checkObservedClimate.ts
// Exercise the actual OJS dependency graph without remote data or a browser.
import assert from "node:assert/strict";
import * as d3 from "npm:d3@7.9.2";
import { Runtime } from "npm:@observablehq/runtime@6.1.0";
import { notebookCells } from "./ojsTestHelpers.ts";

const root = new URL("../../", import.meta.url);
const read = (path: string) => Deno.readTextFile(new URL(path, root));
const notebook = await read("notebooks/climateRationale/notebook.qmd");
const trendSource = await read("notebooks/climateRationale/trend.ojs");
const uncertaintySource = await read(
  "notebooks/climateRationale/observationalUncertainty.ojs",
);
const nbText = JSON.parse(await read("data/climateRationale/text/en.json"));

const selected = [
  "clr",
  "baselines_obs",
  "observed_obs",
  "extremeColour_obs",
  "bandColours_obs",
  "observedByAdmin_obs",
  "observedRanges_obs",
  "trendStatsByAdmin_obs",
  "showTrendOverlay_obs",
  "observedLayout_obs",
  "observedOverlays_obs",
  "observedMarks_obs",
  "observedFigure_obs",
  "observedTrendText_obs",
  "observedLegend_obs",
  "observedCaption_obs",
  "recentChanges_obs",
];

const cells = notebookCells(notebook, selected);
const definitions = new Map(
  cells.filter((cell) => cell.name).map((cell) => [cell.name, cell]),
);

// Record plot specifications and HTML composition; no screenshots or remote requests needed.
const Plot = Object.fromEntries(
  ["rect", "line", "dot", "ruleY", "text", "areaY", "plot"].map(
    (type) => [type, (...args) => ({ type, args })],
  ),
);
const html = (strings, ...values) => ({
  strings: [...strings],
  values,
  children: [],
  appendChild(child) {
    this.children.push(child);
  },
});
const library = new Function(
  "d3",
  "Plot",
  `${trendSource}
  let calls = 0;
  const fit = mannKendall;
  mannKendall = (...args) => { calls++; return fit(...args); };
  return { mannKendall, trendOverlayMarks, calls: () => calls };
`,
)(d3, Plot);
const uncertainty = new Function(
  "d3",
  "Plot",
  `${uncertaintySource}; return observationalUncertaintyMarks;`,
)(d3, Plot);

function rowsFor(adminName: string, count = 44, monthly = false) {
  return d3.range(count).map((i) => ({
    adminName,
    year: 1981 + (monthly ? Math.floor(i / 12) : i),
    ...(monthly ? { month: i % 12 + 1 } : {}),
    value_mean: 20 + i * 0.07 + Math.sin(i * 1.3),
  }));
}
const annual = [...rowsFor("North"), ...rowsFor("South")];
const initial = {
  d3,
  Plot,
  html,
  nbText,
  ui: nbText.general.ui,
  mannKendall: library.mannKendall,
  trendOverlayMarks: library.trendOverlayMarks,
  observationalUncertaintyMarks: uncertainty,
  observed_obs_raw: annual,
  adminNames_obs: ["North", "South"],
  admin1Names: ["North", "South"],
  obsAdmin0Iso3: "KEN",
  obsAdmin0Name: "Kenya",
  baselineYears_obs: { start: 1991, end: 2020 },
  baselinePeriod_obs: "1991-2020",
  climateVarSelect: { id: "TAVG", name: { en: "Temperature" } },
  seasonSelect: { season: "annual" },
  obsVarCodes: ["TAVG", "PTOT", "SPEI-03", "SPEI-12"],
  useAnomaly_obs: true,
  isSPEI_obs: false,
  viewType_obs: "periods",
  plotType_obs: "line",
  showTrend_obs: true,
  showObsUncertainty_obs: false,
  plotTextSize: 10,
  plotTextBold: false,
  plotLineWidth: 1.5,
  facetCols: 3,
  _lang: (value) => value?.en,
  atlasTable: (data, options) => ({ table: data, options }),
  downloadCsvButton: (data, options) => ({ csv: data, options }),
  dlButtons: (figure, options) => ({ download: figure, options }),
  multiLineText: (lines, cls) => ({ lines, cls }),
  captionDetails: (caption, summary, download) => ({
    caption,
    summary,
    download,
  }),
};

const runtime = new Runtime();
const module = runtime.module();
for (const [name, value] of Object.entries(initial)) {
  module.define(name, [], () => value);
}
for (const name of selected) {
  const cell = definitions.get(name);
  assert.ok(cell, `Missing cell: ${name}`);
  module.define(name, cell.dependencies, cell.run);
}
// Keep the figure observed, as Quarto does. A one-shot module.value() alone lets
// Runtime discard unreachable cells between interactions, including their caches.
module.variable({ fulfilled() {}, rejected() {} })
  .define("display", ["recentChanges_obs"], (figure) => figure);
const render = () => module.value("recentChanges_obs");
async function change(name: string, value: unknown) {
  module.redefine(name, [], () => value);
  return await render();
}

// Optional reference notebook for a one-off comparison during a refactor.
const referencePath = Deno.args[0];
let reference;
if (referencePath) {
  const old = await Deno.readTextFile(referencePath);
  reference = notebookCells(old, selected)
    .find((cell) => cell.name === "recentChanges_obs");
  assert.ok(reference, "Reference notebook must contain recentChanges_obs");
}
function snapshot(value) {
  if (Array.isArray(value)) return value.map(snapshot);
  if (value && typeof value === "object") {
    // Evaluate mark channels against their actual data, so equivalent closures compare equal.
    if (value.type && value.type !== "plot") {
      const [data, options] = value.args;
      return {
        type: value.type,
        data: snapshot(data),
        options: snapshot(Object.fromEntries(
          Object.entries(options).map((
            [key, option],
          ) => [key, typeof option === "function" ? data.map(option) : option]),
        )),
      };
    }
    return Object.fromEntries(
      Object.entries(value).filter(([key]) => key !== "appendChild").map((
        [key, child],
      ) => [key, snapshot(child)]),
    );
  }
  return typeof value === "function" ? "[formatter]" : value;
}
let referenceFits = 0;
const countFits = () => library.calls() - referenceFits;
async function compareReference() {
  if (!reference) return;
  const args = await Promise.all(
    reference.dependencies.map((name) => module.value(name)),
  );
  const before = library.calls();
  const expected = reference.run(...args);
  referenceFits += library.calls() - before;
  assert.deepEqual(
    snapshot(await render()),
    snapshot(expected),
    "Rendered marks, captions, badges and exports match the original renderer",
  );
}

try {
  await render();
  assert.equal(countFits(), 2, "Initial render fits each region exactly once");
  await compareReference();
  const stats = await module.value("trendStatsByAdmin_obs");
  const layout = await module.value("observedLayout_obs");
  const options = {
    xField: "year",
    yField: "value_plot",
    groupField: "adminName",
    preserveFields: ["_fx", "_fy"],
    fx: "_fx",
    fy: "_fy",
  };
  const before = countFits();
  const cached = library.trendOverlayMarks(layout.rows, {
    ...options,
    statsByGroup: stats,
  });
  assert.equal(countFits(), before, "Cached overlays never fit trends");
  const uncached = library.trendOverlayMarks(layout.rows, options);
  assert.deepEqual(
    cached,
    uncached,
    "Cached overlay coordinates and confidence intervals match the original calculation",
  );
  assert.deepEqual(
    library.trendOverlayMarks(layout.rows, {
      ...options,
      statsByGroup: new Map(),
    }),
    [],
  );

  const fits = countFits();
  for (
    const [name, value] of [
      ["plotTextSize", 16],
      ["plotTextBold", true],
      ["plotLineWidth", 3],
      ["facetCols", 2],
      ["plotType_obs", "bars"],
      ["plotType_obs", "stripes"],
      ["plotType_obs", "line+stripes"],
      ["plotType_obs", "table"],
      ["plotType_obs", "line"],
      ["showTrend_obs", false],
      ["showTrend_obs", true],
      ["showObsUncertainty_obs", true],
      ["showObsUncertainty_obs", false],
    ]
  ) {
    await change(name as string, value);
    assert.equal(countFits(), fits, `${name} must not refit trends`);
    assert.equal(
      await module.value("trendStatsByAdmin_obs"),
      stats,
      `${name} preserves the cached map`,
    );
    if (value === "table") {
      assert.equal(await module.value("observedFigure_obs"), null);
    }
    await compareReference();
  }

  await compareReference();
  await change("observed_obs_raw", [...annual, {
    adminName: "North",
    year: 2025,
    value_mean: 24,
  }]);
  assert.equal(
    countFits(),
    fits + 2,
    "Data changes recompute the region statistics",
  );
  await change("useAnomaly_obs", false);
  assert.equal(
    countFits(),
    fits + 4,
    "Changing plotted values recomputes statistics",
  );
  await compareReference();

  // Exercise SPEI badges and single-region rendering, including too-short series.
  module.redefine("climateVarSelect", [], () => ({ id: "SPEI-03" }));
  module.redefine("isSPEI_obs", [], () => true);
  module.redefine("adminNames_obs", [], () => ["North"]);
  module.redefine("admin1Names", [], () => ["North"]);
  const speiFits = countFits();
  await change("observed_obs_raw", rowsFor("North"));
  assert.equal(
    countFits(),
    speiFits + 1,
    "SPEI badge and overlay share one fit",
  );
  await compareReference();
  const shortFits = countFits();
  await change("observed_obs_raw", rowsFor("North", 5));
  assert.equal(countFits(), shortFits + 1);
  assert.ok((await module.value("trendStatsByAdmin_obs")).get("North").error);
  assert.deepEqual(
    (await module.value("observedOverlays_obs")).trendLineMarks,
    [],
  );
  await compareReference();

  // Monthly data retains its existing numerical convention; cached and uncached marks agree.
  module.redefine("isSPEI_obs", [], () => false);
  module.redefine("climateVarSelect", [], () => ({ id: "PTOT" }));
  module.redefine("viewType_obs", [], () => "monthly");
  await change("observed_obs_raw", rowsFor("North", 360, true));
  const monthlyLayout = await module.value("observedLayout_obs");
  const monthlyStats = await module.value("trendStatsByAdmin_obs");
  const monthlyOptions = {
    xField: "year",
    yField: "value_plot",
    groupField: "adminName",
  };
  assert.deepEqual(
    library.trendOverlayMarks(monthlyLayout.rows, {
      ...monthlyOptions,
      statsByGroup: monthlyStats,
    }),
    library.trendOverlayMarks(monthlyLayout.rows, monthlyOptions),
  );
  await compareReference();
  await change("observed_obs_raw", []);
  assert.equal(await module.value("observedFigure_obs"), null);
  await compareReference();
  await change("obsAdmin0Iso3", null);
  await compareReference();
  await change("climateVarSelect", {
    id: "HSH-max",
    name: { en: "Heat stress" },
  });
  await compareReference();
  console.log(
    "Observed climate checks passed: cached/uncached numerical parity, reactive invalidation, view switches, SPEI, monthly, and empty data.",
  );
} finally {
  runtime.dispose();
}
