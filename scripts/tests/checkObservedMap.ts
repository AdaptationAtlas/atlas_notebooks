// Run with: quarto run scripts/tests/checkObservedMap.ts [previous-notebook.qmd]
import assert from "node:assert/strict";
import * as d3 from "npm:d3@7.9.2";
import { Runtime } from "npm:@observablehq/runtime@6.1.0";
import { notebookCells } from "./ojsTestHelpers.ts";

const notebook = await Deno.readTextFile(
  new URL("../../notebooks/climateRationale/notebook.qmd", import.meta.url),
);
const selected = [
  "clr",
  "speiRamp_obs",
  "ramps_obs",
  "paddedBounds_obs",
  "observedMapArea_obs",
  "observedMapRaster_obs",
  "observedMapColours_obs",
  "observedMapPixels_obs",
  "observedMapCanvas_obs",
  "observedMapOverlay_obs",
  "observedMapLegend_obs",
  "observedMapCaption_obs",
  "recentChangesMap_obs",
];

// Record canvas pixels and drawing commands, keeping the real D3 geometry and
// colour calculations. This checks rendering inputs rather than browser layout.
function canvas() {
  const node = {
    width: 0,
    height: 0,
    style: {},
    commands: [],
    image: null,
    smoothing: null,
  };
  const context = {
    createImageData: (w, h) => ({
      width: w,
      height: h,
      data: new Uint8ClampedArray(w * h * 4),
    }),
    putImageData: (image) => {
      node.image = image;
    },
    drawImage: (...args) => {
      node.commands.push(["drawImage", ...args]);
      node.smoothing = [
        context.imageSmoothingEnabled,
        context.imageSmoothingQuality,
      ];
    },
  };
  for (
    const method of [
      "beginPath",
      "moveTo",
      "lineTo",
      "closePath",
      "arc",
      "clip",
    ]
  ) {
    context[method] = (...args) => node.commands.push([method, ...args]);
  }
  return Object.assign(node, { getContext: () => context });
}
function svgSelection(tag: string) {
  const node = { tag, attrs: {}, styles: {}, children: [], text: "" };
  const selection = {
    attr(key, value) {
      node.attrs[key] = value;
      return selection;
    },
    style(key, value) {
      node.styles[key] = value;
      return selection;
    },
    text(value) {
      node.text = value;
      return selection;
    },
    append(childTag) {
      const child = svgSelection(childTag);
      node.children.push(child.node());
      return child;
    },
    call(fn) {
      fn(selection);
      return selection;
    },
    node: () => node,
  };
  return selection;
}
function feature(name: string, x0: number, x1: number) {
  // Clockwise rings for D3's spherical bounds/centroid convention.
  return {
    type: "Feature",
    properties: { iso3: "KEN", admin1_name: name },
    geometry: {
      type: "Polygon",
      coordinates: [[[x0, 0], [x0, 4], [x1, 4], [x1, 0], [x0, 0]]],
    },
  };
}
const regions = [feature("West", 0, 4), feature("East", 4, 8)];
const raster = {
  data: Float64Array.from([
    NaN,
    -9999,
    -32768,
    Infinity,
    ...d3.range(28).map((i) => 10 + i),
  ]),
  w: 8,
  h: 4,
  bbox: { xmin: 0, xmax: 8, ymin: 0, ymax: 4 },
  noData: -32768,
};
const initial = {
  d3: { ...d3, create: svgSelection },
  document: {
    createElement: (tag) => {
      assert.equal(tag, "canvas");
      return canvas();
    },
  },
  html: (strings, ...values) => ({ strings: [...strings], values }),
  Plot: { legend: (options) => ({ legend: options }) },
  multiLineText: (lines, cls) => ({ lines, cls }),
  dlButtons: (figure, options) => ({ figure, options }),
  captionDetails: (caption, summary, download) => ({
    caption,
    summary,
    download,
  }),
  countryRaster_obs: raster,
  adminGeo_obs: { admin1: { features: regions } },
  admin0_feature_obs: feature("Country", 0, 8),
  admin1_features_obs: [],
  obsAdmin0Iso3: "KEN",
  obsAdmin0Name: "Kenya",
  climateVarSelect: { id: "TAVG" },
  seasonSelect: { season: "annual" },
  mapStat_obs: "mean",
  isSPEI_obs: false,
  mapPalette_obs: "default",
  mapClasses_obs: "continuous",
  rampLockFixed_obs: false,
  mapSmooth_obs: false,
  showGraticule_obs: false,
  showAdmin1Labels_obs: false,
  plotTextSize: 10,
  plotTextBold: false,
  plotLineWidth: 1.5,
};

const runtime = new Runtime();
// Observable treats document as a browser global, not a reactive dependency.
const previousDocument = globalThis.document;
globalThis.document = initial.document;
const module = runtime.module();
const calls = new Map<string, number>();
for (const [name, value] of Object.entries(initial)) {
  module.define(name, [], () => value);
}
for (const cell of notebookCells(notebook, selected)) {
  module.define(cell.name, cell.dependencies, (...args) => {
    calls.set(cell.name, (calls.get(cell.name) ?? 0) + 1);
    return cell.run(...args);
  });
}
module.variable({ fulfilled() {}, rejected() {} }).define("display", [
  "recentChangesMap_obs",
], (map) => map);
const render = () => module.value("recentChangesMap_obs");
async function change(name: string, value: unknown) {
  module.redefine(name, [], () => value);
  return await render();
}
const stages = [
  "observedMapRaster_obs",
  "observedMapColours_obs",
  "observedMapPixels_obs",
  "observedMapCanvas_obs",
  "observedMapOverlay_obs",
];
const counts = () => stages.map((name) => calls.get(name) ?? 0);
async function expectWork(name: string, value: unknown, expected: number[]) {
  const before = counts();
  await change(name, value);
  assert.deepEqual(
    counts().map((n, i) => n - before[i]),
    expected,
    `Unexpected map work after ${name}`,
  );
  await compareReference();
}

// Optional before/after comparison covers pixels, clipping, SVG, legend and export.
const reference = Deno.args[0]
  ? notebookCells(await Deno.readTextFile(Deno.args[0]), [
    "recentChangesMap_obs",
  ])[0]
  : null;
if (Deno.args[0]) {
  assert.ok(reference, "Reference notebook must contain recentChangesMap_obs");
}
function snapshot(value) {
  if (ArrayBuffer.isView(value)) return Array.from(value);
  if (Array.isArray(value)) return value.map(snapshot);
  if (value && typeof value === "object") {
    return Object.fromEntries(
      Object.entries(value)
        .filter(([key]) => key !== "getContext")
        .map(([key, child]) => [key, snapshot(child)]),
    );
  }
  return typeof value === "function" ? "[formatter]" : value;
}
async function compareReference() {
  if (!reference) return;
  const args = await Promise.all(
    reference.dependencies.map((name) => module.value(name)),
  );
  assert.deepEqual(snapshot(await render()), snapshot(reference.run(...args)));
}

try {
  await render();
  assert.deepEqual(counts(), [1, 1, 1, 1, 1]);
  await compareReference();
  const crop = await module.value("observedMapRaster_obs");
  const pixels = await module.value("observedMapPixels_obs");
  assert.equal(crop.vMin, 10);
  assert.equal(crop.vMax, 37);
  assert.deepEqual(
    Array.from(pixels.image.data.slice(0, 16)),
    Array(16).fill(0),
    "No-data pixels stay transparent",
  );

  // Annotation changes must not crop, colour or redraw the canvas.
  for (
    const [name, value] of [
      ["showAdmin1Labels_obs", true],
      ["showGraticule_obs", true],
      ["plotTextSize", 16],
      ["plotTextBold", true],
      ["plotLineWidth", 3],
    ]
  ) {
    await expectWork(name as string, value, [0, 0, 0, 0, 1]);
    assert.equal(await module.value("observedMapRaster_obs"), crop);
    assert.equal(await module.value("observedMapPixels_obs"), pixels);
  }
  // Smoothing resamples the existing pixels; palette/class changes only recolour.
  await expectWork("mapSmooth_obs", true, [0, 0, 0, 1, 0]);
  await expectWork("mapPalette_obs", "viridis", [0, 1, 1, 1, 0]);
  await expectWork("mapClasses_obs", "5", [0, 1, 1, 1, 0]);
  await expectWork("rampLockFixed_obs", true, [0, 1, 1, 1, 0]);
  assert.equal(await module.value("observedMapRaster_obs"), crop);
  await expectWork("obsAdmin0Name", "Kenya translated", [0, 0, 0, 0, 0]);

  // Changing selected regions or source data rebuilds every stage.
  await expectWork("admin1_features_obs", [regions[0]], [1, 1, 1, 1, 1]);
  const selectedCrop = await module.value("observedMapRaster_obs");
  assert.ok(selectedCrop.sw < crop.sw);
  await expectWork("admin1_features_obs", regions, [1, 1, 1, 1, 1]);
  await expectWork("countryRaster_obs", {
    ...raster,
    data: Float64Array.from(raster.data, (v) => v > 0 ? v * 2 : v),
  }, [1, 1, 1, 1, 1]);

  // Empty/constant rasters retain the fixed-domain fallback; never throw on invalid values.
  await change("rampLockFixed_obs", false);
  for (const value of [12, NaN]) {
    await change("countryRaster_obs", {
      ...raster,
      data: new Float64Array(32).fill(value),
    });
    const colours = await module.value("observedMapColours_obs");
    assert.equal(colours.lo, 0);
    assert.equal(colours.hi, 40);
    await compareReference();
  }
  await change("countryRaster_obs", raster);
  module.redefine("climateVarSelect", [], () => ({ id: "SPEI-03" }));
  module.redefine("mapStat_obs", [], () => "sd");
  await change("isSPEI_obs", true);
  assert.match(
    (await module.value("observedMapLegend_obs")).legend.label,
    /interannual variability/,
  );
  await compareReference();

  // Failed fetches must bypass all drawing stages and recover on the next source.
  await change("countryRaster_obs", { error: "Map unavailable" });
  for (
    const name of [
      "observedMapRaster_obs",
      "observedMapColours_obs",
      "observedMapPixels_obs",
      "observedMapCanvas_obs",
      "observedMapOverlay_obs",
      "observedMapLegend_obs",
    ]
  ) {
    assert.equal(await module.value(name), null);
  }
  await compareReference();
  await change("countryRaster_obs", raster);
  await compareReference();
  console.log(
    "Observed map checks passed: reactive stage isolation, pixels, clipping, colours, labels, legends, exports, and error recovery.",
  );
} finally {
  runtime.dispose();
  if (previousDocument === undefined) delete globalThis.document;
  else globalThis.document = previousDocument;
}
