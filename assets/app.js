// Vedānta interactive timeline.
// Cladogram swim-lanes + sticky lane rail + manhattan-routed lineage edges.
// Detail pane: hero thesis, nested work→passage cards, Pāṇinian tables.
// Canvas-style 2D pan (drag) + wheel scroll + zoom.
// Sanskrit-term popover glossary (loads from data/glossary/).
// Vanilla ES module. No framework, no build step.

// ---------- layout constants (kept in sync with style.css :root) -----------
// Read responsive values from CSS so JS and CSS stay in sync.
function cssVar(name, fallback) {
  const v = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  if (!v) return fallback;
  const n = parseFloat(v);
  return Number.isFinite(n) ? n : fallback;
}
let TOPBAR_H = 48;
let LANE_H = 96;
let LANE_RAIL_W = 188;
let ERA_STRIP_H = 26;
const AXIS_H = 28;

function refreshLayoutConstants() {
  TOPBAR_H = cssVar("--topbar-h", 48);
  LANE_H = cssVar("--lane-h", 96);
  LANE_RAIL_W = cssVar("--lane-rail-w", 188);
  ERA_STRIP_H = cssVar("--era-strip-h", 26);
}

const PX_PER_YEAR_DEFAULT = 1.9;
const PAD_LEFT = 60;
const PAD_RIGHT = 80;

// On first load, center the viewport here (densest period of Vedānta thinkers).
const INITIAL_FOCUS_YEAR = 1100;

const LANE_ORDER = [
  "proto",
  "advaita",
  "bhedabheda",
  "vishishtadvaita",
  "dvaita",
  "acintya",
  "shuddha",
  "avibhaga",
  "purna-advaita",
  "sankhya-comparator",
  "yoga-comparator",
  "nath-hatha-comparator",
  "nyaya-comparator",
  "navya-nyaya-comparator",
  "vaisesika-comparator",
  "mimamsa-comparator",
  "vyakarana-comparator",
  "alankara-comparator",
  "jaina-comparator",
  "ajivika-comparator",
  "carvaka-comparator",
  "madhyamaka-comparator",
  "yogacara-comparator",
  "buddhist-pramana-comparator",
  "sarvastivada-comparator",
  "theravada-comparator",
  "tathagatagarbha-comparator",
  "trika-comparator",
  "kashmir-shaiva-dualist",
  "saiva-siddhanta-comparator",
  "sivadvaita-comparator",
  "shakta-kalakula",
  "shakta-srividya",
  "pasupata-comparator",
  "pancaratra-comparator",
  "virashaiva-comparator",
  "bhairava-tantra-comparator",
];

const LANE_DISPLAY = {
  "proto": "Proto-Vedānta",
  "advaita": "Advaita",
  "bhedabheda": "Bhedābheda",
  "vishishtadvaita": "Viśiṣṭādvaita",
  "dvaita": "Tattva-vāda",
  "acintya": "Acintya-Bhedābheda",
  "shuddha": "Śuddhādvaita",
  "avibhaga": "Avibhāgādvaita",
  "purna-advaita": "Pūrṇa-Advaita",
  "sankhya-comparator": "Sāṅkhya",
  "yoga-comparator": "Yoga",
  "nath-hatha-comparator": "Nāth–Haṭha Yoga",
  "nyaya-comparator": "Nyāya",
  "navya-nyaya-comparator": "Navya-Nyāya",
  "vaisesika-comparator": "Vaiśeṣika",
  "mimamsa-comparator": "Pūrva-Mīmāṃsā",
  "vyakarana-comparator": "Vyākaraṇa",
  "alankara-comparator": "Alaṅkāra / Sanskrit poetics",
  "jaina-comparator": "Jaina",
  "ajivika-comparator": "Ājīvika",
  "carvaka-comparator": "Cārvāka",
  "madhyamaka-comparator": "Mādhyamaka",
  "yogacara-comparator": "Yogācāra",
  "buddhist-pramana-comparator": "Buddhist Pramāṇa",
  "sarvastivada-comparator": "Sarvāstivāda / Sautrāntika",
  "theravada-comparator": "Theravāda",
  "tathagatagarbha-comparator": "Tathāgatagarbha",
  "trika-comparator": "Pratyabhijñā / Trika",
  "kashmir-shaiva-dualist": "Kashmir Śaiva-Siddhānta",
  "saiva-siddhanta-comparator": "Śaiva Siddhānta",
  "sivadvaita-comparator": "Śivādvaita",
  "shakta-kalakula": "Śākta · Krama / Kālīkula",
  "shakta-srividya": "Śākta · Śrīvidyā",
  "pasupata-comparator": "Pāśupata",
  "pancaratra-comparator": "Pāñcarātra",
  "virashaiva-comparator": "Vīraśaiva",
  "bhairava-tantra-comparator": "Bhairava-tantra",
  "cross-tradition": "Cross-tradition",
};

// Compact labels for narrow viewports.
const LANE_DISPLAY_COMPACT = {
  "dvaita": "Tattva-vāda",
  "acintya": "Acintya-Bhed.",
  "avibhaga": "Avibhāgādv.",
};
const COMPARATOR_GROUP_LABEL_COMPACT = "Other";
function isNarrowViewport() {
  return window.matchMedia && window.matchMedia("(max-width: 720px)").matches;
}
function laneDisplayName(tok) {
  if (isNarrowViewport() && LANE_DISPLAY_COMPACT[tok]) return LANE_DISPLAY_COMPACT[tok];
  return state.schools[tok]?.display_name || LANE_DISPLAY[tok] || tok;
}

// Vedāntic schools always render as their own lanes.
const VEDANTA_LANES = new Set([
  "proto", "advaita", "bhedabheda", "vishishtadvaita",
  "dvaita", "acintya", "shuddha", "avibhaga", "purna-advaita",
]);
// Other darśanas / cross-tradition collapse into one virtual group lane by default.
const COMPARATOR_LANES = [
  "sankhya-comparator", "yoga-comparator", "nath-hatha-comparator",
  "nyaya-comparator",
  "navya-nyaya-comparator", "vaisesika-comparator", "mimamsa-comparator",
  "vyakarana-comparator", "alankara-comparator",
  "jaina-comparator", "ajivika-comparator", "carvaka-comparator",
  "madhyamaka-comparator", "yogacara-comparator", "buddhist-pramana-comparator",
  "sarvastivada-comparator", "theravada-comparator", "tathagatagarbha-comparator",
  "trika-comparator",
  "kashmir-shaiva-dualist", "saiva-siddhanta-comparator", "sivadvaita-comparator",
  "shakta-kalakula", "shakta-srividya",
  "pasupata-comparator", "pancaratra-comparator",
  "virashaiva-comparator", "bhairava-tantra-comparator",
];
const COMPARATOR_GROUP_KEY = "__comparator_group__";
const COMPARATOR_GROUP_LABEL = "Indic interlocutors";

// A navigation taxonomy, not a claim that all traditions in a group agree.
// Vedānta remains the centre of the map; these categories make its actual
// historical interlocutors independently navigable rather than an "other" bin.
const COMPARATOR_FILTER_GROUPS = [
  { label: "Other Hindu traditions", tokens: [
    "sankhya-comparator", "yoga-comparator", "nath-hatha-comparator",
    "nyaya-comparator", "navya-nyaya-comparator", "vaisesika-comparator",
    "mimamsa-comparator", "vyakarana-comparator", "alankara-comparator",
    "trika-comparator", "kashmir-shaiva-dualist", "saiva-siddhanta-comparator",
    "sivadvaita-comparator", "shakta-kalakula", "shakta-srividya",
    "pasupata-comparator", "pancaratra-comparator", "virashaiva-comparator",
    "bhairava-tantra-comparator",
  ] },
  { label: "Buddhist traditions", tokens: [
    "madhyamaka-comparator", "yogacara-comparator", "buddhist-pramana-comparator",
    "sarvastivada-comparator", "theravada-comparator", "tathagatagarbha-comparator",
  ] },
  { label: "Jain and materialist traditions", tokens: [
    "jaina-comparator", "ajivika-comparator", "carvaka-comparator",
  ] },
];

// One canonical color per historical period. Used by both views:
//   • the lanes view era-band overlay (full vertical stripes)
//   • the network view era-band overlay (same SVG renderer)
//   • the era-strip labels at the top (text tinted to its period color)
// Anything tagged with these era names must use the same `fill` everywhere.
// Modern caps at 2050 (current year + buffer for living thinkers); the
// chronology axis never extends past this point.
const ERA_BANDS = [
  { name: "Pre-Śaṅkara",  low: -800, high:  700, fill: "#a8a29e", fillOpacity: 0.10 },
  { name: "Classical",    low:  700, high: 1100, fill: "#94a3b8", fillOpacity: 0.12 },
  { name: "Late-Medieval",low: 1100, high: 1500, fill: "#d97706", fillOpacity: 0.08 },
  { name: "Early-Modern", low: 1500, high: 1800, fill: "#9333ea", fillOpacity: 0.07 },
  { name: "Modern",       low: 1800, high: 2050, fill: "#0891b2", fillOpacity: 0.08 },
];

const TIER_1 = new Set([
  "sankara","ramanuja","madhva","caitanya","vallabha",
  "madhusudana","vyasatirtha","jiva-gosvami","nimbarka",
  "bhaskara","yamuna","sureshvara","mandana",
  "vijnanabhiksu","appayya","gaudapada","badarayana",
  "vidyaranya","prakasatman","abhinavagupta",
]);

// ---------- DOM refs -----------
const stage = document.getElementById("stage");
const detailPane = document.getElementById("detailPane");
const detailContent = document.getElementById("detailContent");
const closeDetail = document.getElementById("closeDetail");
// Unified panel: dp-* ids point at the five tab panes; the legacy
// readerModal / articleReader DOM nodes were removed when those flows
// migrated into the panel as tabs.
const dpTabBar = detailPane && detailPane.querySelector(".dp-tabbar");
const dpTranslationHead = document.getElementById("dpTranslationHead");
const dpTranslationBody = document.getElementById("dpTranslationBody");
const dpArticleHead = document.getElementById("dpArticleHead");
const dpTabTitle = document.getElementById("dpTabTitle");
const dpReaderMode = document.getElementById("dpReaderMode");
const dpArticleBody = document.getElementById("dpArticleBody");
const dpCitationBody = document.getElementById("dpCitationBody");
const dpSourceSearch = document.getElementById("dpSourceSearch");
const dpSourceTree = document.getElementById("dpSourceTree");
const dpSourceViewer = document.getElementById("dpSourceViewer");
const scroller = document.getElementById("timelineScroller");
const canvas = document.getElementById("canvas");
const dotsLayer = document.getElementById("timelineDots");
const axisEl = document.getElementById("timelineAxis");
const svg = document.getElementById("timelineSvg");
const laneRailEl = document.getElementById("laneRail");
const eraStripEl = document.getElementById("eraStrip");
const subtitleEl = document.getElementById("subtitle");
const mobileSubtitleEl = document.getElementById("mobileSubtitle");
const timelineLoadingEl = document.getElementById("timelineLoading");
const readingModeBtn = document.getElementById("readingModeBtn");
const chronologyToggle = document.querySelector(".chronology-toggle");

// ---------- state -----------
const state = {
  thinkers: [],
  thinkersById: new Map(),
  schools: {},
  subSchools: {},
  primitiveGraph: null,
  comparativeClaims: [],
  glossary: new Map(),       // term-key → entry
  glossaryRegex: null,
  citationIndex: null,       // {entries: {key: passage}, aliases: {key: targetKey}}
  citationIndexPromise: null, // one in-flight acquisition; failures remain retryable
  range: { low: -800, high: 2050 },
  pxPerYear: PX_PER_YEAR_DEFAULT,
  layout: new Map(),         // id → {x, y, lane, shade, subRow, tier, barX1, barX2}
  clusters: [],              // [{ids: [...]}] groups of 3+ dots tight in x within a lane
  activeId: null,
  // Filter state: which top-level lane tokens are currently visible.
  // Comparator traditions share a lane only until expanded; each remains
  // independently selectable in the filter.
  visibleLanes: new Set([...VEDANTA_LANES, COMPARATOR_GROUP_KEY]),
  comparatorTokens: new Set(COMPARATOR_LANES),
  comparatorExpanded: true,
  // Effective render order, recomputed when filter / expansion changes.
  renderLanes: [],
  laneToIndex: new Map(),
  hasInitialScroll: false,
  // View mode: "lanes" (swim-lane cladogram) or "network" (free-form,
  // date-ordered, lineage-gravity collision-avoidance layout).
  viewMode: (function () {
    try {
      const v = localStorage.getItem("vedanta-view-mode");
      return v === "network" ? "network" : "lanes";
    } catch (_) { return "lanes"; }
  })(),
  // Selected date basis. It is initialized after thinker data has loaded so a
  // corpus-level default_variant can be honoured when neither URL nor storage
  // makes an explicit choice.
  chronologyMode: null,
};

// ---------- chronology ----------------------------------------------------
// Thinker records may carry the backwards-compatible structured form:
//
// chronology: {
//   default_variant: "academic" | "traditional",
//   variants: { academic?: {low, high, tier, source_kind, notes, evidence},
//               traditional?: {low, high, tier, source_kind, notes, evidence} }
// }
//
// Existing top-level dates_* fields remain the authoritative legacy fallback.
// A missing traditional variant never becomes an invented traditional date: its
// resolver result is explicitly marked as a fallback to a real available range.
const CHRONOLOGY_MODES = new Set(["academic", "traditional"]);
const CHRONOLOGY_STORAGE_KEY = "vedanta-chronology-mode";

function validChronologyMode(value) {
  return CHRONOLOGY_MODES.has(value) ? value : null;
}

function requestedChronologyMode() {
  try {
    const fromUrl = validChronologyMode(new URLSearchParams(location.search).get("chronology"));
    if (fromUrl) return fromUrl;
  } catch (_) {}
  try { return validChronologyMode(localStorage.getItem(CHRONOLOGY_STORAGE_KEY)); } catch (_) { return null; }
}

function chronologyVariant(t, mode) {
  const candidate = t?.chronology?.variants?.[mode];
  return candidate && typeof candidate === "object" && typeof candidate.low === "number"
    ? candidate : null;
}

function defaultChronologyMode(t) {
  return validChronologyMode(t?.chronology?.default_variant) || "academic";
}

function resolveChronology(t, requestedMode = state.chronologyMode) {
  const requested = validChronologyMode(requestedMode) || defaultChronologyMode(t);
  const variants = t?.chronology?.variants || {};
  const requestedVariant = chronologyVariant(t, requested);
  const defaultVariant = chronologyVariant(t, defaultChronologyMode(t));
  const academicVariant = chronologyVariant(t, "academic");
  const traditionalVariant = chronologyVariant(t, "traditional");
  const legacyAvailable = typeof t?.dates_low === "number";

  // Prefer the requested evidence record. If it is absent, use another actual
  // stored record, then the historical top-level fields; both cases are marked
  // so display code can distinguish a fallback from the selected chronology.
  const record = requestedVariant || defaultVariant || academicVariant || traditionalVariant || null;
  const fallback = !requestedVariant;
  const effective = requestedVariant ? requested
    : record === traditionalVariant ? "traditional"
      : record ? "academic" : "legacy";
  const low = record ? record.low : (legacyAvailable ? t.dates_low : null);
  const high = record ? (typeof record.high === "number" ? record.high : null)
    : (typeof t?.dates_high === "number" ? t.dates_high : null);
  const isLiving = typeof low === "number" && high === null;

  return {
    low,
    high,
    tier: record?.tier || t?.dates_tier || "",
    notes: record?.notes || t?.dates_notes || "",
    sourceKind: record?.source_kind || "legacy",
    evidence: record?.evidence || null,
    publicationStatus: record?.publication_status || (t?.editorial_contract === "v2" ? "pending-acquisition" : "legacy"),
    publiclySupported: t?.editorial_contract !== "v2" || record?.publication_status === "verified",
    isLiving,
    highForLayout: typeof high === "number" ? high : CURRENT_YEAR,
    availability: {
      academic: Boolean(academicVariant),
      traditional: Boolean(traditionalVariant),
      legacy: legacyAvailable,
      requested,
      effective,
      requestedAvailable: Boolean(requestedVariant),
      isFallback: fallback,
    },
  };
}

function chronologyModeLabel(mode = state.chronologyMode) {
  return mode === "traditional" ? "Traditional" : "Academic";
}

function chooseInitialChronologyMode() {
  return requestedChronologyMode()
    || state.thinkers.map(defaultChronologyMode).find((mode) => validChronologyMode(mode))
    || "academic";
}

function updateChronologyControl() {
  document.body.classList.toggle("chronology-traditional", state.chronologyMode === "traditional");
  document.querySelectorAll("[data-chronology]").forEach((button) => {
    const active = button.dataset.chronology === state.chronologyMode;
    button.classList.toggle("is-active", active);
    button.setAttribute("aria-pressed", active ? "true" : "false");
  });
}

function setChronologyMode(mode, options = {}) {
  if (!validChronologyMode(mode)) return;
  const changed = state.chronologyMode !== mode;
  state.chronologyMode = mode;
  if (options.persist !== false) {
    try { localStorage.setItem(CHRONOLOGY_STORAGE_KEY, mode); } catch (_) {}
  }
  if (options.syncUrl !== false) {
    try {
      const url = new URL(location.href);
      url.searchParams.set("chronology", mode);
      history.replaceState(history.state, "", url.pathname + url.search + url.hash);
    } catch (_) {}
  }
  updateChronologyControl();
  if (!changed || options.render === false || !state.thinkers.length) return;
  state.hasInitialScroll = false;
  renderAll();
  renderFilterChips();
  updateSubtitle();
  scrollToInitialFocus();
  if (state.activeId) openThinker(state.activeId);
}

if (chronologyToggle) {
  chronologyToggle.addEventListener("click", (event) => {
    const button = event.target.closest("[data-chronology]");
    if (button) setChronologyMode(button.dataset.chronology);
  });
}

function setViewMode(mode) {
  if (mode !== "lanes" && mode !== "network") return;
  if (state.viewMode === mode) return;
  state.viewMode = mode;
  try { localStorage.setItem("vedanta-view-mode", mode); } catch (_) {}
  document.querySelectorAll(".view-toggle-btn").forEach((b) => {
    const on = b.dataset.view === mode;
    b.classList.toggle("is-active", on);
    b.setAttribute("aria-selected", on ? "true" : "false");
  });
  // Re-center on the dense period after layout swap.
  state.hasInitialScroll = false;
  renderAll();
  renderFilterChips();
  scrollToInitialFocus();
}

// ---------- loaders -----------
const DATA_VERSION = "__BUILD_ID__-reading-links-v3";

async function loadJSON(path) {
  try {
    const url = new URL(path, location.href);
    url.searchParams.set("v", DATA_VERSION);
    const r = await fetch(url);
    if (!r.ok) return null;
    return await r.json();
  } catch (e) { return null; }
}

async function loadPrimitiveGraph() {
  if (state.primitiveGraph) return state.primitiveGraph;
  state.primitiveGraph = await loadJSON("data/registries/primitive_graph.json");
  try { window.__primitiveGraph = state.primitiveGraph; } catch (_) {}
  return state.primitiveGraph;
}

async function loadThinkerById(thinkerId) {
  if (!thinkerId) return null;
  const cached = state.thinkersById.get(thinkerId);
  if (cached && !cached.__timelineSummary) return cached;
  const thinker = await loadJSON(`data/thinkers/${thinkerId}.json`);
  if (thinker) state.thinkersById.set(thinkerId, thinker);
  return thinker;
}

async function getPrimitiveCommitments(thinkerId) {
  const thinker = await loadThinkerById(thinkerId);
  return Array.isArray(thinker?.primitive_commitments) ? thinker.primitive_commitments : [];
}

async function getCrossEngagements(thinkerId) {
  const thinker = await loadThinkerById(thinkerId);
  return Array.isArray(thinker?.cross_engagements) ? thinker.cross_engagements : [];
}

async function loadSupportData(manifest) {
  const [ftIdx, claims, glossBundle] = await Promise.all([
    loadJSON("data/full_translations/index.json"),
    Promise.all(
      (manifest.comparative_claims || []).map((filename) =>
        loadJSON(`data/comparative_claims/${filename}`)
      )
    ),
    loadJSON("data/glossary/bundle.json"),
  ]);

  state.fullTranslationSet = new Set();
  if (ftIdx && Array.isArray(ftIdx.files)) {
    for (const filename of ftIdx.files) {
      state.fullTranslationSet.add(String(filename).replace(/\.md$/, ""));
    }
  }
  state.comparativeClaims = claims.filter(Boolean);

  let glossaryTerms = Array.isArray(glossBundle?.terms) ? glossBundle.terms : null;
  if (!glossaryTerms) {
    const glossManifest = await loadJSON("data/glossary/manifest.json");
    if (glossManifest && Array.isArray(glossManifest.terms)) {
      glossaryTerms = await Promise.all(
        glossManifest.terms.map((filename) => loadJSON(`data/glossary/${filename}`))
      );
    }
  }
  for (const term of (glossaryTerms || []).filter(Boolean)) {
    state.glossary.set(term.term_key, term);
    for (const alias of (term.aliases || [])) state.glossary.set(alias, term);
  }
  buildGlossaryRegex();
  _searchIndex = null;

  ensurePerspectivesLoaded();
}

async function loadAll() {
  const [manifest, timelineIndex, schools, subSchools] = await Promise.all([
    loadJSON("data/manifest.json"),
    loadJSON("data/timeline_index.json"),
    loadJSON("data/registries/schools.json"),
    loadJSON("data/registries/sub_schools.json"),
  ]);
  if (!manifest) {
    showEmptyState("No data yet — corpus pipeline is still populating.");
    return;
  }
  state.schools = schools || {};
  state.subSchools = subSchools || {};

  const hasTimelineIndex = Array.isArray(timelineIndex?.thinkers);
  const thinkers = hasTimelineIndex
    ? timelineIndex.thinkers
    : await Promise.all(
        (manifest.thinkers || []).map((filename) => loadJSON(`data/thinkers/${filename}`))
      );
  // display:false entries (e.g. the imported Western comparators) are kept in
  // the data but hidden from the public timeline/network and all links.
  state.thinkers = thinkers.filter(Boolean).filter((t) => t.display !== false);
  state.thinkers.forEach((thinker) => {
    if (hasTimelineIndex) {
      Object.defineProperty(thinker, "__timelineSummary", { value: true });
    }
    state.thinkersById.set(thinker.id, thinker);
  });
  setChronologyMode(chooseInitialChronologyMode(), {
    // Query/local storage decide the mode; do not rewrite the initial URL or
    // persistence while simply resolving the data-provided default.
    persist: false,
    syncUrl: false,
    render: false,
  });

  state.fullTranslationSet = new Set();

  computeRange();
  renderAll();
  renderFilterChips();
  updateSubtitle();
  scrollToInitialFocus();
  if (timelineLoadingEl) timelineLoadingEl.hidden = true;

  // The visible timeline is now interactive. Reader-only support data starts
  // only when the main thread is idle, so parsing the glossary cannot compete
  // with the first pan, tap, or panel open. Citation data remains fully lazy.
  const loadSupport = () => state.supportPromise ||= loadSupportData(manifest).catch(() => {
    state.supportPromise = null;
  });
  state.ensureSupport = loadSupport;
  if (typeof requestIdleCallback === "function") {
    requestIdleCallback(loadSupport, { timeout: 2500 });
  } else {
    setTimeout(loadSupport, 1200);
  }
}

try {
  window.loadPrimitiveGraph = loadPrimitiveGraph;
  window.getPrimitiveCommitments = getPrimitiveCommitments;
  window.getCrossEngagements = getCrossEngagements;
} catch (_) {}

function scrollToInitialFocus() {
  if (state.hasInitialScroll) return;
  const x = yearToX(INITIAL_FOCUS_YEAR);
  const paneW = scroller.clientWidth;
  const railOffset = state.viewMode === "network" ? 0 : LANE_RAIL_W;
  scroller.scrollLeft = Math.max(0, x - paneW / 2 + railOffset);
  if (state.viewMode === "network") {
    const paneH = scroller.clientHeight;
    scroller.scrollTop = Math.max(0, NETWORK_CANVAS_H / 2 - paneH / 2 + ERA_STRIP_H);
  }
  state.hasInitialScroll = true;
}

// Hard upper bound on the chronology axis. Modern era caps at 2050 by
// convention (current year + ~25-year buffer for living thinkers). The
// auto-fit pass below clamps to this so a single 2050-dated thinker can't
// push the axis out to 2100.
const RANGE_HIGH_MAX = 2050;

function computeRange() {
  if (!state.thinkers.length) return;
  let lo = Infinity, hi = -Infinity;
  for (const t of state.thinkers) {
    const chronology = resolveChronology(t);
    if (typeof chronology.low === "number") lo = Math.min(lo, chronology.low);
    if (typeof chronology.low === "number") hi = Math.max(hi, chronology.highForLayout);
  }
  if (!Number.isFinite(lo) || !Number.isFinite(hi)) return;
  state.range.low = Math.floor(lo / 50) * 50 - 50;
  // Snap to the next 50-year tick above hi, then clamp to RANGE_HIGH_MAX.
  const snapped = Math.ceil(hi / 50) * 50 + 50;
  state.range.high = Math.min(snapped, RANGE_HIGH_MAX);
}

function updateSubtitle() {
  // Count only the thinkers that actually render on the timeline.
  // Cross-tradition entries (Hegel, Kant, etc.) are in the corpus for
  // article cross-references but aren't dots on the map; the subtitle
  // should reflect what the reader sees.
  const n = state.thinkers.filter((t) =>
    (t.school_color_token || "proto") !== "cross-tradition"
  ).length;
  const span = state.range.high - state.range.low;
  const traditional = state.chronologyMode === "traditional";
  subtitleEl.textContent = traditional
    ? `${n} thinkers · traditional ordering; dates under construction`
    : `${n} thinkers across ~${span} years`;
  if (mobileSubtitleEl) mobileSubtitleEl.textContent = traditional ? "dates pending" : `${n} thinkers`;
}

// ---------- layout -----------
function yearToX(y) {
  return PAD_LEFT + (y - state.range.low) * state.pxPerYear;
}
function totalWidth() {
  return PAD_LEFT + (state.range.high - state.range.low) * state.pxPerYear + PAD_RIGHT;
}
function totalHeight() {
  if (state.viewMode === "network") return NETWORK_CANVAS_H + AXIS_H + 8;
  return state.renderLanes.length * LANE_H + AXIS_H + 8;
}
function plotHeight() {
  // height of the dots / svg layer (excludes axis)
  if (state.viewMode === "network") return NETWORK_CANVAS_H;
  return state.renderLanes.length * LANE_H;
}

// Build the effective rendered lane order from filter + expansion state.
// Each entry is { key, kind: "school" | "group" | "sub", token? } where
// `key` is what `laneIndex()` resolves a thinker into.
function computeRenderLanes() {
  const lanes = [];
  for (const tok of LANE_ORDER) {
    if (VEDANTA_LANES.has(tok)) {
      if (state.visibleLanes.has(tok)) lanes.push({ key: tok, kind: "school", token: tok });
    } else if (COMPARATOR_LANES.includes(tok)) {
      // handled below as one block
    }
  }
  // Insert comparator group lane (or expanded sub-lanes) at end.
  if (state.visibleLanes.has(COMPARATOR_GROUP_KEY)) {
    if (state.comparatorExpanded) {
      lanes.push({ key: COMPARATOR_GROUP_KEY, kind: "group", token: COMPARATOR_GROUP_KEY, expanded: true });
      for (const tok of COMPARATOR_LANES) {
        if (state.comparatorTokens.has(tok)) lanes.push({ key: tok, kind: "sub", token: tok });
      }
    } else {
      lanes.push({ key: COMPARATOR_GROUP_KEY, kind: "group", token: COMPARATOR_GROUP_KEY, expanded: false });
    }
  }
  state.renderLanes = lanes;
  state.laneToIndex.clear();
  lanes.forEach((l, i) => state.laneToIndex.set(l.key, i));
  // Map every comparator token to the group row when collapsed.
  if (!state.comparatorExpanded && state.laneToIndex.has(COMPARATOR_GROUP_KEY)) {
    const groupIdx = state.laneToIndex.get(COMPARATOR_GROUP_KEY);
    for (const tok of COMPARATOR_LANES) state.laneToIndex.set(tok, groupIdx);
  }
}

function laneIndex(token) {
  if (state.laneToIndex.has(token)) return state.laneToIndex.get(token);
  // Fallback: route unknown tokens to the comparator group if visible, else hide.
  if (state.laneToIndex.has(COMPARATOR_GROUP_KEY)) {
    return state.laneToIndex.get(COMPARATOR_GROUP_KEY);
  }
  return -1;
}

function isThinkerVisible(t) {
  const tok = t.school_color_token || "proto";
  // Cross-tradition entries (Western interlocutors and modern comparators
  // like Hegel, Leibniz, Bergson, Deleuze, Foucault, McGilchrist) remain
  // in the corpus for article cross-references but do not appear as dots
  // on the timeline — the timeline is for the Indic darśanas only.
  if (tok === "cross-tradition") return false;
  if (VEDANTA_LANES.has(tok)) return state.visibleLanes.has(tok);
  return state.visibleLanes.has(COMPARATOR_GROUP_KEY) && state.comparatorTokens.has(tok);
}
function tierOf(t) {
  if (TIER_1.has(t.id)) return 1;
  if (resolveChronology(t).tier === "oral-tradition-only") return 3;
  return 2;
}

function colorFor(thinker, paletteIdx = 2) {
  const token = thinker.school_color_token || "proto";
  const school = state.schools[token];
  if (school?.color_palette) {
    const idx = Math.max(0, Math.min(4, paletteIdx));
    return school.color_palette[idx];
  }
  const base = {
    advaita: "#2563eb", vishishtadvaita: "#059669", dvaita: "#d97706",
    bhedabheda: "#9333ea", acintya: "#db2777", shuddha: "#be123c",
    avibhaga: "#0891b2", "purna-advaita": "#38bdf8", "trika-comparator": "#475569",
    "cross-tradition": "#475569", proto: "#6b7280",
    "sankhya-comparator": "#16a34a", "yoga-comparator": "#14b8a6",
    "nyaya-comparator": "#ca8a04", "navya-nyaya-comparator": "#a16207",
    "vaisesika-comparator": "#6d28d9", "mimamsa-comparator": "#7c3aed",
    "vyakarana-comparator": "#0d9488", "alankara-comparator": "#be185d",
    "jaina-comparator": "#65a30d", "carvaka-comparator": "#57534e",
    "madhyamaka-comparator": "#7c2d12", "yogacara-comparator": "#155e75",
    "buddhist-pramana-comparator": "#3f3f46",
    "sarvastivada-comparator": "#92400e", "theravada-comparator": "#b45309",
    "tathagatagarbha-comparator": "#0e7490",
    "pasupata-comparator": "#b91c1c", "pancaratra-comparator": "#1e40af",
    "virashaiva-comparator": "#831843", "bhairava-tantra-comparator": "#4c1d95",
    "kashmir-shaiva-dualist": "#4338ca", "shakta-kalakula": "#7f1d1d",
    "shakta-srividya": "#a16207",
  };
  return base[token] || "#6b7280";
}

function shadeFor(thinker) {
  const s = thinker.sub_school_shade;
  if (typeof s === "number" && s >= 1 && s <= 5) return s;
  return 3;
}

// Network layout: vertical canvas height (used by totalHeight when in network mode).
const NETWORK_CANVAS_H = 1500;
const NETWORK_PAD_TOP = 50;
const NETWORK_PAD_BOTTOM = 60;

// Default y-band centroid for each school color token, normalized 0..1.
// Vedāntic schools cluster in the central band; comparators above/below.
// Hand-tuned so lineages naturally separate; greedy avoidance perturbs from here.
const SCHOOL_BAND = {
  // Comparators ABOVE (top third)
  "sankhya-comparator":         0.08,
  "yoga-comparator":            0.11,
  "nyaya-comparator":           0.14,
  "navya-nyaya-comparator":     0.17,
  "vaisesika-comparator":       0.20,
  "mimamsa-comparator":         0.23,
  "vyakarana-comparator":       0.19,
  "alankara-comparator":        0.41,
  "jaina-comparator":           0.26,
  "carvaka-comparator":         0.29,
  // Buddhist family — upper-middle
  "madhyamaka-comparator":      0.32,
  "yogacara-comparator":        0.35,
  "buddhist-pramana-comparator":0.36,
  "sarvastivada-comparator":    0.32,
  "theravada-comparator":       0.29,
  "tathagatagarbha-comparator": 0.38,
  // Vedānta — central band
  "proto":                      0.50,
  "advaita":                    0.45,
  "bhedabheda":                 0.50,
  "vishishtadvaita":            0.55,
  "dvaita":                     0.60,
  "acintya":                    0.66,
  "shuddha":                    0.62,
  "avibhaga":                   0.58,
  // Śaiva / Tantra / Vaiṣṇava-tantra — lower band
  "trika-comparator":           0.78,
  "pasupata-comparator":        0.75,
  "pancaratra-comparator":      0.72,
  "virashaiva-comparator":      0.82,
  "bhairava-tantra-comparator": 0.85,
  "cross-tradition":            0.92,
};

function computeLayout() {
  if (state.viewMode === "network") computeNetworkLayout();
  else computeLanesLayout();
}

// Within-lane sub-row assignment + x-jitter fallback.
//
// Each lane is divided into N vertical micro-rows. A thinker's preferred row
// comes from its hand-tuned `sub_school_shade` (1..5 → rows around center).
// If that row is already occupied at this x, we walk outward in alternating
// up/down steps until we find a row whose nearest neighbor on that row sits
// at least MIN_X_GAP away.
//
// When the half-lane is exhausted (every available row is occupied at this x),
// we fall back to **x-jitter**: shift the dot horizontally by a small offset
// so it gets its own clickable column even within the most occupied row.
// This guarantees every dot is independently clickable even in the densest
// historical periods (e.g. advaita ~1910s, dvaita ~1280s).
//
// Output: the layout map stores y, lane, and the assigned sub-row. A second
// pass detects residual tight clusters (>= 2 dots with very close x within
// the same lane); the renderer offers hover-fan expansion for those.
const SUB_ROW_STEP_DESKTOP = 12;
const SUB_ROW_STEP_MOBILE = 10;
const MIN_X_GAP = 26;          // ~ tier-1 dot diameter + generous breathing room
const X_JITTER_STEP = 14;      // horizontal nudge when all rows are full
const CLUSTER_X_THRESHOLD = 18;
const CLUSTER_MIN_MEMBERS = 2;

function computeLanesLayout() {
  state.layout.clear();
  state.clusters = [];

  // Bucket visible thinkers by lane index.
  const byLane = new Map();
  for (const t of state.thinkers) {
    if (!isThinkerVisible(t)) continue;
    const chronology = resolveChronology(t);
    if (typeof chronology.low !== "number") continue;
    const lane = laneIndex(t.school_color_token);
    if (lane < 0) continue;
    const xMid = yearToX((chronology.low + chronology.highForLayout) / 2);
    const x1 = yearToX(chronology.low);
    const x2 = yearToX(chronology.highForLayout);
    const entry = {
      t, xMid, x1, x2,
      tier: tierOf(t),
      prefShade: shadeFor(t),
    };
    const arr = byLane.get(lane) || [];
    arr.push(entry);
    byLane.set(lane, arr);
  }

  const stepPx = LANE_H <= 72 ? SUB_ROW_STEP_MOBILE : SUB_ROW_STEP_DESKTOP;
  // Use the full half-lane down to ~4 px from the rule, since the visible dot
  // is small and labels float outside the lane band anyway.
  const MAX_OFFSET_STEPS = Math.max(3, Math.floor((LANE_H / 2 - 4) / stepPx));

  for (const [lane, items] of byLane) {
    items.sort((a, b) => a.xMid - b.xMid);

    // occupancy[rowIdx] = last placed dot's effective x for that row.
    const occupancy = new Map();

    items.forEach((item, idx) => {
      // Preferred row from sub_school_shade (1..5 → -2..+2).
      const prefRow = (item.prefShade || 3) - 3;

      // Walk outward from the preferred row, alternating up/down so adjacent
      // contemporaries fan symmetrically. Place into the first row that has
      // enough horizontal clearance from its last occupant.
      let chosen = prefRow;
      let found = false;
      for (let step = 0; step <= MAX_OFFSET_STEPS * 2 && !found; step++) {
        const candidates = step === 0
          ? [prefRow]
          : [prefRow + step, prefRow - step];
        for (const r of candidates) {
          if (Math.abs(r) > MAX_OFFSET_STEPS) continue;
          const last = occupancy.get(r);
          if (last === undefined || (item.xMid - last) >= MIN_X_GAP) {
            chosen = r;
            found = true;
            break;
          }
        }
      }

      // Fallback: every row is full at this x. Pick the row with the most
      // distant last-occupant and shift this dot horizontally by enough to
      // clear MIN_X_GAP. Alternate left/right per item so the fan is symmetric.
      let xShift = 0;
      if (!found) {
        let bestRow = prefRow;
        let bestDist = -Infinity;
        for (let r = -MAX_OFFSET_STEPS; r <= MAX_OFFSET_STEPS; r++) {
          const last = occupancy.get(r);
          const dist = last === undefined ? Infinity : (item.xMid - last);
          if (dist > bestDist) { bestDist = dist; bestRow = r; }
        }
        chosen = bestRow;
        const dir = (idx % 2 === 0) ? +1 : -1;
        xShift = dir * X_JITTER_STEP;
      }

      const effX = item.xMid + xShift;
      occupancy.set(chosen, effX);

      const y = lane * LANE_H + LANE_H / 2 + chosen * stepPx;

      state.layout.set(item.t.id, {
        thinker: item.t,
        x: effX,
        xRaw: item.xMid,
        y,
        lane,
        shade: item.prefShade,
        subRow: chosen,
        tier: item.tier,
        barX1: item.x1,
        barX2: item.x2,
      });
    });
  }

  // Detect residual tight clusters. Even with sub-rows + x-jitter, dots whose
  // visible centers land within CLUSTER_X_THRESHOLD of each other in the same
  // lane get a hover-fan affordance so each is individually clickable.
  // Clusters now include 2-member pairs (not just 3+) so even adjacent
  // contemporaries that the renderer placed close get the fan-out treatment.
  for (const [lane, items] of byLane) {
    if (items.length < CLUSTER_MIN_MEMBERS) continue;
    // Build cluster sets based on effective layout x (after jitter), grouping
    // any pair within CLUSTER_X_THRESHOLD that also shares a lane.
    const placed = items
      .map((it) => state.layout.get(it.t.id))
      .filter(Boolean)
      .sort((a, b) => a.x - b.x);
    let i = 0;
    while (i < placed.length) {
      const groupIds = [placed[i].thinker.id];
      let j = i + 1;
      while (j < placed.length && (placed[j].x - placed[j - 1].x) < CLUSTER_X_THRESHOLD) {
        groupIds.push(placed[j].thinker.id);
        j++;
      }
      if (groupIds.length >= CLUSTER_MIN_MEMBERS) {
        state.clusters.push({ ids: groupIds, lane });
      }
      i = Math.max(j, i + 1);
    }
  }
}

// Greedy date-ordered placement with lineage gravity + per-school band centroids.
// Deterministic given the input data. No external libs.
//
// For each thinker, in the active chronology's low-date order:
//   1. desired y = blend(school-band centroid, mean-y of already-placed lineage_in)
//   2. step outward in 18 px increments from desired y until no other dot's
//      bounding box intersects within ± xPad of x.
//   3. clamp into [PAD_TOP, NETWORK_CANVAS_H - PAD_BOTTOM].
function computeNetworkLayout() {
  state.layout.clear();
  const sorted = [...state.thinkers].sort((a, b) => {
    const aChronology = resolveChronology(a);
    const bChronology = resolveChronology(b);
    const al = (typeof aChronology.low === "number") ? aChronology.low : 0;
    const bl = (typeof bChronology.low === "number") ? bChronology.low : 0;
    if (al !== bl) return al - bl;
    return ((al + aChronology.highForLayout) / 2) - ((bl + bChronology.highForLayout) / 2);
  });

  // Only nodes less than X_PAD apart horizontally can collide. Keep each
  // placed node in one x bucket; probing the adjacent buckets preserves the
  // original collision rule without rescanning distant centuries per slot.
  const placedByX = new Map();
  const STEP = 18;
  const X_PAD = 60;
  const Y_PAD = 26;

  const usableH = NETWORK_CANVAS_H - NETWORK_PAD_TOP - NETWORK_PAD_BOTTOM;
  const yFromBand = (b) => NETWORK_PAD_TOP + b * usableH;

  for (const t of sorted) {
    if (!isThinkerVisible(t)) continue;
    const chronology = resolveChronology(t);
    if (typeof chronology.low !== "number") continue;
    const tok = t.school_color_token || "proto";
    const tier = tierOf(t);
    const xMid = yearToX((chronology.low + chronology.highForLayout) / 2);
    const x1 = yearToX(chronology.low);
    const x2 = yearToX(chronology.highForLayout);

    const xBucket = Math.floor(xMid / X_PAD);
    const neighbors = [];
    for (let bucket = xBucket - 1; bucket <= xBucket + 1; bucket++) {
      for (const point of (placedByX.get(bucket) || [])) {
        if (Math.abs(point.x - xMid) < X_PAD) neighbors.push(point);
      }
    }

    // Lineage gravity: average y of already-placed predecessors.
    let lineageY = null;
    let lineageN = 0;
    let lineageSum = 0;
    for (const inId of (t.lineage_in || [])) {
      const p = state.layout.get(inId);
      if (p) { lineageSum += p.y; lineageN++; }
    }
    if (lineageN > 0) lineageY = lineageSum / lineageN;

    const bandY = yFromBand(SCHOOL_BAND[tok] != null ? SCHOOL_BAND[tok] : 0.5);
    // Pull strongly toward lineage when present, else use band centroid.
    const desiredY = lineageY != null ? (0.55 * lineageY + 0.45 * bandY) : bandY;

    // Walk outward from desiredY in STEP increments, alternating sign,
    // until we find a slot with no neighbor within (X_PAD x, Y_PAD y).
    const dotR = tier === 1 ? 9 : (tier === 2 ? 6 : 4);
    const minTop = NETWORK_PAD_TOP;
    const maxTop = NETWORK_CANVAS_H - NETWORK_PAD_BOTTOM;
    let chosenY = desiredY;
    let found = false;
    for (let k = 0; k <= 200 && !found; k++) {
      const offsets = k === 0 ? [0] : [k * STEP, -k * STEP];
      for (const off of offsets) {
        const y = Math.max(minTop, Math.min(maxTop, desiredY + off));
        let conflict = false;
        for (const q of neighbors) {
          if (Math.abs(q.x - xMid) < X_PAD && Math.abs(q.y - y) < (Y_PAD + (q.r + dotR) * 0.5)) {
            conflict = true;
            break;
          }
        }
        if (!conflict) { chosenY = y; found = true; break; }
      }
    }

    const bucket = placedByX.get(xBucket) || [];
    bucket.push({ x: xMid, y: chosenY, r: dotR, id: t.id });
    placedByX.set(xBucket, bucket);
    state.layout.set(t.id, {
      thinker: t, x: xMid, y: chosenY,
      lane: 0, shade: shadeFor(t), tier,
      barX1: x1, barX2: x2,
    });
  }
}

// ---------- render: lane rail -----------
function renderLaneRail() {
  laneRailEl.innerHTML = "";
  if (state.viewMode === "network") {
    // Network view collapses the rail; legend is shown instead.
    laneRailEl.style.height = "0px";
    return;
  }
  // Per-token thinker counts (real schools only).
  const counts = new Map();
  for (const t of state.thinkers) {
    const tok = t.school_color_token || "proto";
    counts.set(tok, (counts.get(tok) || 0) + 1);
  }
  let comparatorTotal = 0;
  for (const tok of state.comparatorTokens) comparatorTotal += counts.get(tok) || 0;

  for (const lane of state.renderLanes) {
    const row = document.createElement("div");
    row.style.height = LANE_H + "px";
    row.dataset.lane = lane.key;

    if (lane.kind === "group") {
      row.className = "lane-row lane-row--group" + (lane.expanded ? " is-expanded" : "");
      row.setAttribute("role", "button");
      row.setAttribute("tabindex", "0");
      row.setAttribute("aria-expanded", lane.expanded ? "true" : "false");
      const selectedGroups = COMPARATOR_FILTER_GROUPS
        .filter((group) => group.tokens.some((tok) => state.comparatorTokens.has(tok)))
        .map((group) => group.label);
      const groupLabel = isNarrowViewport()
        ? COMPARATOR_GROUP_LABEL_COMPACT
        : selectedGroups.length === 1 ? selectedGroups[0] : COMPARATOR_GROUP_LABEL;
      const groupCount = isNarrowViewport()
        ? `${comparatorTotal} · ${state.comparatorTokens.size}`
        : `${comparatorTotal} thinkers · ${state.comparatorTokens.size} schools`;
      row.innerHTML = `
        <span class="swatch-bar"></span>
        <div class="lane-meta">
          <span class="lane-name">${escape(groupLabel)}</span>
          <span class="lane-count">${escape(groupCount)}</span>
        </div>
        <span class="lane-chevron" aria-hidden="true">▸</span>
      `;
      const toggle = () => { state.comparatorExpanded = !state.comparatorExpanded; rerender(); };
      row.addEventListener("click", toggle);
      row.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") { e.preventDefault(); toggle(); }
      });
    } else {
      const tok = lane.token;
      const display = laneDisplayName(tok);
      const swatch = state.schools[tok]?.color_palette?.[2]
                  || state.schools[tok]?.color_hex
                  || colorFor({ school_color_token: tok }, 2);
      const count = counts.get(tok) || 0;
      const subClass = lane.kind === "sub" ? " lane-row--sub" : "";
      row.className = "lane-row" + subClass;
      row.innerHTML = `
        <span class="swatch-bar" style="background:${swatch}"></span>
        <div class="lane-meta">
          <span class="lane-name">${escape(display)}</span>
          <span class="lane-count">${count} ${count === 1 ? "thinker" : "thinkers"}</span>
        </div>
      `;
      if (isNarrowViewport()) {
        row.classList.add("lane-row--tap");
        row.setAttribute("role", "button");
        row.setAttribute("tabindex", "0");
        row.setAttribute("aria-label", `Show only ${display}, ${count} ${count === 1 ? "thinker" : "thinkers"}`);
        const activate = () => toggleLaneSolo(tok);
        row.addEventListener("click", activate);
        row.addEventListener("keydown", (event) => {
          if (event.key === "Enter" || event.key === " ") {
            event.preventDefault();
            activate();
          }
        });
      }
    }
    laneRailEl.appendChild(row);
  }
  laneRailEl.style.height = (state.renderLanes.length * LANE_H) + "px";
}

function toggleLaneSolo(token) {
  const comparator = COMPARATOR_LANES.includes(token);
  const alreadySolo = comparator
    ? state.visibleLanes.size === 1
      && state.visibleLanes.has(COMPARATOR_GROUP_KEY)
      && state.comparatorTokens.size === 1
      && state.comparatorTokens.has(token)
    : state.visibleLanes.size === 1 && state.visibleLanes.has(token);

  if (alreadySolo) {
    state.visibleLanes = new Set([...VEDANTA_LANES, COMPARATOR_GROUP_KEY]);
    state.comparatorTokens = new Set(COMPARATOR_LANES);
  } else if (comparator) {
    state.visibleLanes = new Set([COMPARATOR_GROUP_KEY]);
    state.comparatorTokens = new Set([token]);
    state.comparatorExpanded = true;
  } else {
    state.visibleLanes = new Set([token]);
  }
  rerender();
}

// ---------- render: era strip -----------
function renderEraStrip() {
  eraStripEl.innerHTML = "";
  // The canvas is pushed right by the lane-label gutter (.canvas has
  // margin-left: --lane-rail-w); the strip is not, so every label must add the
  // same offset to sit over its band. Without this they were shifted left by
  // one rail-width and the period colors didn't line up with the bands.
  eraStripEl.style.width = (LANE_RAIL_W + totalWidth()) + "px";
  if (state.chronologyMode === "traditional") return;
  for (const era of ERA_BANDS) {
    if (era.high < state.range.low || era.low > state.range.high) continue;
    const lo = Math.max(era.low, state.range.low);
    const hi = Math.min(era.high, state.range.high);
    const x = yearToX(lo);
    const w = yearToX(hi) - x;
    const el = document.createElement("div");
    el.className = "era-label";
    el.style.left = (LANE_RAIL_W + x) + "px";
    el.style.width = w + "px";
    // Tint each label with its canonical period color so lanes-view and
    // network-view share the same color-vocabulary for periods.
    el.style.color = era.fill;
    el.textContent = era.name;
    eraStripEl.appendChild(el);
  }
}

// ---------- render: era bands (svg) -----------
function renderEraBands() {
  const ns = "http://www.w3.org/2000/svg";
  const g = document.createElementNS(ns, "g");
  g.setAttribute("class", "era-bands");
  if (state.chronologyMode === "traditional") {
    svg.appendChild(g);
    return;
  }
  const h = plotHeight();
  for (const era of ERA_BANDS) {
    if (era.high < state.range.low || era.low > state.range.high) continue;
    const lo = Math.max(era.low, state.range.low);
    const hi = Math.min(era.high, state.range.high);
    const x = yearToX(lo);
    const w = yearToX(hi) - x;
    const r = document.createElementNS(ns, "rect");
    r.setAttribute("class", "era-band");
    r.setAttribute("x", x);
    r.setAttribute("y", 0);
    r.setAttribute("width", w);
    r.setAttribute("height", h);
    r.setAttribute("fill", era.fill);
    r.setAttribute("fill-opacity", era.fillOpacity);
    g.appendChild(r);
  }
  if (state.viewMode === "network") {
    // Faint horizontal anchor at canvas vertical-midpoint.
    const spine = document.createElementNS(ns, "line");
    spine.setAttribute("class", "network-spine");
    spine.setAttribute("x1", 0);
    spine.setAttribute("x2", totalWidth());
    spine.setAttribute("y1", h / 2);
    spine.setAttribute("y2", h / 2);
    g.appendChild(spine);
  } else {
    // lane separators
    for (let i = 1; i < state.renderLanes.length; i++) {
      const line = document.createElementNS(ns, "line");
      line.setAttribute("class", "lane-separator");
      line.setAttribute("x1", 0);
      line.setAttribute("x2", totalWidth());
      line.setAttribute("y1", i * LANE_H);
      line.setAttribute("y2", i * LANE_H);
      g.appendChild(line);
    }
  }
  svg.appendChild(g);
}

// ---------- render: lineage edges (view-aware) -----------
function renderEdges() {
  const ns = "http://www.w3.org/2000/svg";
  const g = document.createElementNS(ns, "g");
  g.setAttribute("class", "edges");
  const edgeFn = state.viewMode === "network" ? bezierEdge : manhattanEdge;

  for (const [, p] of state.layout) {
    const t = p.thinker;
    for (const targetId of (t.lineage_out || [])) {
      const target = state.layout.get(targetId);
      if (!target) continue;
      const path = edgeFn(p, target);
      const el = document.createElementNS(ns, "path");
      el.setAttribute("class", "lineage-edge");
      el.setAttribute("d", path);
      el.style.setProperty("--edge-color", colorFor(t, 2));
      el.dataset.from = t.id;
      el.dataset.to = targetId;
      g.appendChild(el);
    }
    for (const pol of (t.lineage_polemical || [])) {
      const target = state.layout.get(pol.thinker_id);
      if (!target) continue;
      const path = edgeFn(p, target);
      const el = document.createElementNS(ns, "path");
      el.setAttribute("class", "lineage-edge lineage-edge--polemical");
      el.setAttribute("d", path);
      el.dataset.from = t.id;
      el.dataset.to = pol.thinker_id;
      g.appendChild(el);
    }
  }
  svg.appendChild(g);
}

function manhattanEdge(a, b) {
  const x1 = a.x, y1 = a.y, x2 = b.x, y2 = b.y;
  if (Math.abs(y1 - y2) < 4) {
    return `M ${x1} ${y1} L ${x2} ${y2}`;
  }
  const stub = 8;
  const midX = x1 + 0.55 * (x2 - x1);
  return `M ${x1} ${y1} L ${x1} ${y1 + Math.sign(y2-y1)*stub} L ${midX} ${y1 + Math.sign(y2-y1)*stub} L ${midX} ${y2 - Math.sign(y2-y1)*stub} L ${x2} ${y2 - Math.sign(y2-y1)*stub} L ${x2} ${y2}`;
}

// Smooth cubic bezier for the network view: control points at the horizontal
// midpoint, anchored to the source/target y. Reads as an organic flow.
function bezierEdge(a, b) {
  const x1 = a.x, y1 = a.y, x2 = b.x, y2 = b.y;
  const dx = x2 - x1;
  if (Math.abs(dx) < 2) {
    return `M ${x1} ${y1} L ${x2} ${y2}`;
  }
  const cx1 = x1 + dx * 0.5;
  const cx2 = x1 + dx * 0.5;
  return `M ${x1} ${y1} C ${cx1} ${y1}, ${cx2} ${y2}, ${x2} ${y2}`;
}

// ---------- render: date-range bars (svg) -----------
function renderDateBars() {
  const ns = "http://www.w3.org/2000/svg";
  const g = document.createElementNS(ns, "g");
  g.setAttribute("class", "date-bars");
  if (state.chronologyMode === "traditional") {
    svg.appendChild(g);
    return;
  }
  for (const [, p] of state.layout) {
    const t = p.thinker;
    if (p.barX2 - p.barX1 < 4) continue;
    if (resolveChronology(t).tier === "oral-tradition-only") {
      const line = document.createElementNS(ns, "line");
      line.setAttribute("class", "date-bar--oral");
      line.setAttribute("x1", p.barX1);
      line.setAttribute("x2", p.barX2);
      line.setAttribute("y1", p.y);
      line.setAttribute("y2", p.y);
      line.style.setProperty("--dot-color", colorFor(t, 2));
      g.appendChild(line);
    } else {
      const r = document.createElementNS(ns, "rect");
      r.setAttribute("class", "date-bar");
      r.setAttribute("x", p.barX1);
      r.setAttribute("y", p.y - 1.5);
      r.setAttribute("width", p.barX2 - p.barX1);
      r.setAttribute("height", 3);
      r.setAttribute("rx", 1.5);
      r.style.setProperty("--dot-color", colorFor(t, 2));
      r.setAttribute("fill", colorFor(t, 2));
      r.setAttribute("fill-opacity", "0.45");
      g.appendChild(r);
    }
  }
  svg.appendChild(g);
}

// Place label boxes without allowing one tradition's names or connector lines
// to enter another tradition's lane. Kept as a pure function so the geometry
// contract can be regression-tested without booting the application.
function computeLaneLabelPlacements(layoutValues, {
  laneHeight,
  plotBottom,
  laneLocal = true,
  compact = laneHeight <= 72,
} = {}) {
  // Label de-collision (lanes view): names are anchored at the dot's x with
  // nowrap text, so in dense periods (e.g. Advaita ~1850–1990) they pile onto
  // the same pixels and become unreadable / unclickable. A binary above/below
  // flip gives only two slots and is exhausted instantly.
  //
  // We instead place every label as a real box in canvas-absolute coordinates
  // and fan each new one outward from its dot — slot 0 just above the dot,
  // slot 1 just below, then progressively farther above/below — taking the
  // first offset whose box overlaps no already-placed box in BOTH x and y.
  // Working in absolute y (not slot index) is essential: dots in the same lane
  // sit on different sub-rows, so two labels in nominally different "slots" can
  // still collide if their dots' y differ — the earlier slot-index-only scheme
  // missed exactly that and left Aurobindo / K.C. Bhattacharyya overlapping.
  //
  // Zooming in (larger pxPerYear) spreads the dot x's apart, so boxes stop
  // overlapping and labels settle back toward slot 0 — i.e. zoom declutters
  // the labels too. Process in x order so neighbours resolve consistently.
  const LABEL_BASE = laneLocal ? (compact ? 7 : 9) : 11;
  const LABEL_TIER_DY = compact ? 12 : 19;
  // Box height used for packing. Desktop cluster labels temporarily restore
  // their dates on hover/focus/active, so reserve their full expanded height;
  // otherwise that interaction could push the name across its lane boundary.
  // Mobile hides dates at rest, so its normal packing height matches the
  // rendered one-line label (the detail overlay covers an activated timeline).
  const LABEL_H_FULL = compact ? 24 : 36;
  const GAP_X = 5;           // min horizontal breathing room between labels
  const GAP_Y = 4;           // min vertical breathing room between labels
  const MAX_LABEL_SLOTS = 22;
  const laneInset = compact ? 1 : 3;
  const bucketsByLane = new Map();
  const LABEL_BUCKET_WIDTH = 120;
  const placements = new Map();
  const sortedLayout = [...layoutValues].sort((a, b) =>
    (laneLocal ? a.lane - b.lane : 0) || a.x - b.x);
  for (const p of sortedLayout) {
    const t = p.thinker;
    const nm = t.name || t.id;
    const LABEL_H = LABEL_H_FULL;
    const labelW = compact ? Math.min(nm.length * 6 + 14, 114) : nm.length * 6 + 14;
    const x1 = p.x - labelW / 2;
    const x2 = p.x + labelW / 2;
    const laneTop = laneLocal ? p.lane * laneHeight + laneInset : 6;
    const laneBottom = laneLocal
      ? (p.lane + 1) * laneHeight - laneInset
      : plotBottom - 4;
    const laneKey = laneLocal ? p.lane : "plot";
    const buckets = bucketsByLane.get(laneKey) || new Map();
    bucketsByLane.set(laneKey, buckets);
    // A rejected slot has a neighbor within GAP_X/GAP_Y, so its nearest
    // distance is at most hypot(GAP_X, GAP_Y). The wider sum is a cheap
    // conservative bound: boxes outside this x window can affect neither
    // overlap nor the fallback clearance ranking.
    const clearanceMargin = GAP_X + GAP_Y;
    const nearby = new Set();
    for (let bucket = Math.floor((x1 - clearanceMargin) / LABEL_BUCKET_WIDTH);
      bucket <= Math.floor((x2 + clearanceMargin) / LABEL_BUCKET_WIDTH); bucket++) {
      for (const box of (buckets.get(bucket) || [])) nearby.add(box);
    }
    const boxFor = (slot) => {
      const where = slot % 2 === 0 ? "above" : "below";
      const dy = LABEL_BASE + Math.floor(slot / 2) * LABEL_TIER_DY;
      const y2 = where === "above" ? p.y - dy : p.y + dy + LABEL_H;
      const y1 = y2 - LABEL_H;
      const inBounds = y1 >= laneTop && y2 <= laneBottom;
      return { where, dy, x1, x2, y1, y2, inBounds };
    };
    const overlaps = (b) => {
      for (const q of nearby) {
        if (!(q.x2 < b.x1 - GAP_X || q.x1 > b.x2 + GAP_X ||
          q.y2 < b.y1 - GAP_Y || q.y1 > b.y2 + GAP_Y)) return true;
      }
      return false;
    };
    let placed = null;
    let bestBox = null;
    let bestClearance = -Infinity;
    for (let s = 0; s < MAX_LABEL_SLOTS; s++) {
      const b = boxFor(s);
      if (!b.inBounds) continue;
      if (!overlaps(b)) { placed = b; break; }
      // Track the least-bad fallback by max nearest-neighbour clearance.
      let clr = Infinity;
      for (const q of nearby) {
        const dx = Math.max(q.x1 - b.x2, b.x1 - q.x2, 0);
        const dyv = Math.max(q.y1 - b.y2, b.y1 - q.y2, 0);
        // Only the ordering of distances matters. Squared distance retains
        // the same closest-box/fallback ordering without a square root.
        const d = dx * dx + dyv * dyv;
        if (d < clr) clr = d;
      }
      if (clr > bestClearance) { bestClearance = clr; bestBox = b; }
    }
    if (!placed) placed = bestBox;
    // Last resort: retain the least-overlapping in-lane candidate. If unusual
    // custom data leaves no candidate on either side of its dot, pin the box
    // to the roomier side and derive dy from that exact pinned edge. This keeps
    // CSS label placement and connector length in agreement.
    if (!placed) {
      const roomAbove = p.y - laneTop;
      const roomBelow = laneBottom - p.y;
      if (roomAbove >= roomBelow) {
        const y1 = laneTop;
        const y2 = Math.min(laneBottom, y1 + LABEL_H);
        placed = { where: "above", dy: Math.max(0, p.y - y2), x1, x2, y1, y2 };
      } else {
        const y2 = laneBottom;
        const y1 = Math.max(laneTop, y2 - LABEL_H);
        placed = { where: "below", dy: Math.max(0, y1 - p.y), x1, x2, y1, y2 };
      }
    }
    const box = { x1: placed.x1, x2: placed.x2, y1: placed.y1, y2: placed.y2 };
    for (let bucket = Math.floor(box.x1 / LABEL_BUCKET_WIDTH);
      bucket <= Math.floor(box.x2 / LABEL_BUCKET_WIDTH); bucket++) {
      const boxes = buckets.get(bucket) || [];
      boxes.push(box);
      buckets.set(bucket, boxes);
    }
    placements.set(t.id, placed);
  }

  return placements;
}

// ---------- render: dots -----------
function renderDots() {
  dotsLayer.innerHTML = "";

  // Map each thinker id to its cluster index (if any). Only used in lanes view —
  // network view does its own free-form placement and rarely produces stacks.
  const clusterOf = new Map();
  const denseClusters = new Set();  // clusters with 3+ members get the stack marker
  if (state.viewMode === "lanes" && Array.isArray(state.clusters)) {
    state.clusters.forEach((c, idx) => {
      for (const id of c.ids) clusterOf.set(id, idx);
      if (c.ids.length >= 3) denseClusters.add(idx);
    });
  }

  const slotOf = computeLaneLabelPlacements(state.layout.values(), {
    laneHeight: LANE_H,
    plotBottom: plotHeight(),
    laneLocal: state.viewMode === "lanes",
  });

  for (const [, p] of state.layout) {
    const t = p.thinker;
    const slot = slotOf.get(t.id) || { where: "above", dy: LANE_H <= 72 ? 7 : 9 };
    const where = slot.where;

    const dot = document.createElement("div");
    dot.className = `thinker-dot thinker-dot--tier-${p.tier} label-${where}`;
    dot.style.setProperty("--label-dy", slot.dy + "px");
    if (resolveChronology(t).tier === "oral-tradition-only") dot.classList.add("thinker-dot--oral");
    dot.dataset.id = t.id;
    dot.dataset.school = t.school_color_token;
    dot.dataset.shade = p.shade;
    dot.dataset.tier = p.tier;
    const cIdx = clusterOf.get(t.id);
    if (cIdx !== undefined) {
      dot.dataset.cluster = String(cIdx);
      if (denseClusters.has(cIdx)) dot.classList.add("thinker-dot--in-cluster");
    }
    dot.style.left = p.x + "px";
    dot.style.top = p.y + "px";
    dot.style.setProperty("--dot-color", colorFor(t, 2));
    dot.setAttribute("tabindex", "0");
    dot.setAttribute("role", "button");
    dot.setAttribute("aria-label", t.name_iast || t.name || t.id);
    dot.innerHTML = `
      <div class="node"></div>
      <button type="button" class="label" tabindex="-1" aria-label="${escape(t.name_iast || t.name || t.id)}">
        <span class="name">${escape(t.name || t.id)}</span>
        <span class="dates">${formatDates(t)}</span>
      </button>
    `;
    dot.addEventListener("click", (e) => { e.stopPropagation(); openThinker(t.id); });
    // Label is a real button so a tap/click on the name tag opens the thinker.
    // We still stop propagation to keep the surrounding canvas drag handler
    // from interpreting label clicks as a pan-start.
    const labelBtn = dot.querySelector(".label");
    if (labelBtn) {
      labelBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        e.preventDefault();
        openThinker(t.id);
      });
    }
    dot.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") { e.preventDefault(); openThinker(t.id); }
    });
    dot.addEventListener("mouseenter", () => onDotHover(t.id, true));
    dot.addEventListener("mouseleave", () => onDotHover(t.id, false));
    dotsLayer.appendChild(dot);
  }

  // Cluster hover-fan: on hovering any dot belonging to a cluster, fan the
  // whole cluster horizontally (alternating ± offsets from the cluster
  // centroid) so each member is independently clickable. Plays on top of
  // the greedy sub-row layout — most clusters disappear there, this is a
  // safety net for the densest periods.
  state.clusters.forEach((c, idx) => {
    if (c.ids.length < 2) return;
    const members = c.ids
      .map((id) => ({ id, el: dotsLayer.querySelector(`.thinker-dot[data-id="${CSS.escape(id)}"]`) }))
      .filter((m) => m.el);
    if (members.length < 2) return;
    const fanStep = 24;  // px between fanned dots — generous enough to clear labels
    const centerIdx = (members.length - 1) / 2;
    const enter = () => {
      dotsLayer.classList.add("has-cluster-fan");
      members.forEach((m, i) => {
        const dx = (i - centerIdx) * fanStep;
        m.el.classList.add("is-fanned");
        m.el.style.setProperty("--fan-dx", dx + "px");
      });
    };
    const leave = () => {
      members.forEach((m) => {
        m.el.classList.remove("is-fanned");
        m.el.style.removeProperty("--fan-dx");
      });
      dotsLayer.classList.remove("has-cluster-fan");
    };
    members.forEach((m) => {
      m.el.addEventListener("mouseenter", enter);
      m.el.addEventListener("mouseleave", (e) => {
        // Only collapse when the cursor truly leaves all cluster members.
        const to = e.relatedTarget;
        if (to && members.some((mm) => mm.el === to || mm.el.contains(to))) return;
        leave();
      });
      m.el.addEventListener("focus", enter);
      m.el.addEventListener("blur", (e) => {
        const to = e.relatedTarget;
        if (to && members.some((mm) => mm.el === to || mm.el.contains(to))) return;
        leave();
      });
    });
  });
}

function onDotHover(id, on) {
  dotsLayer.classList.toggle("has-hover", on);
  document.querySelectorAll(".lineage-edge").forEach((el) => {
    el.classList.toggle("is-lit", on && (el.dataset.from === id || el.dataset.to === id));
  });
}

// ---------- render: axis -----------
function renderAxis() {
  axisEl.innerHTML = "";
  axisEl.style.width = totalWidth() + "px";
  if (state.chronologyMode === "traditional") return;
  const start = Math.ceil(state.range.low / 100) * 100;
  for (let y = start; y <= state.range.high; y += 100) {
    const el = document.createElement("div");
    el.className = "year-tick";
    el.style.left = yearToX(y) + "px";
    el.textContent = y < 0 ? `${-y} BCE` : `${y} CE`;
    axisEl.appendChild(el);
  }
}

// ---------- render: orchestrator -----------
function renderAll() {
  refreshLayoutConstants();
  computeRenderLanes();
  // Narrowing the field should create room to read, not preserve the same
  // cramped density. Network geometry intentionally stays unchanged.
  if (state.viewMode === "lanes") {
    const baseLaneHeight = LANE_H;
    if (state.renderLanes.length <= 2) LANE_H = Math.round(baseLaneHeight * 1.75);
    else if (state.renderLanes.length <= 4) LANE_H = Math.round(baseLaneHeight * 1.35);
  }
  // The rail stylesheet locks its rows to the custom property so labels and
  // canvas coordinates cannot drift. Scope the temporary density override to
  // the rail rather than changing the root value used as next-render baseline.
  laneRailEl.style.setProperty("--lane-h", `${LANE_H}px`);
  // Reapply layout in case visibleLanes / expansion / view-mode changed.
  computeLayout();
  document.body.classList.toggle("view-network", state.viewMode === "network");
  document.body.classList.toggle("view-lanes", state.viewMode === "lanes");
  const w = totalWidth();
  const h = totalHeight();
  const ph = plotHeight();
  canvas.style.width = w + "px";
  canvas.style.height = h + "px";
  dotsLayer.style.width = w + "px";
  dotsLayer.style.height = ph + "px";
  svg.setAttribute("width", w);
  svg.setAttribute("height", ph);
  svg.style.width = w + "px";
  svg.style.height = ph + "px";
  while (svg.firstChild) svg.removeChild(svg.firstChild);

  renderLaneRail();
  renderEraStrip();
  renderEraBands();
  renderEdges();
  renderDateBars();
  renderDots();
  renderAxis();
  renderNetworkLegend();
  ensureResetViewButton();
}

// Recompute lane order + filter and re-render. Preserves scroll position
// in BOTH axes so toggling a chip or expanding the comparator group never
// makes the user feel the viewport shifted under them — the chronology
// axis and the visible thinkers stay where the user was looking.
function rerender() {
  const prevLeft = scroller.scrollLeft;
  const prevTop = scroller.scrollTop;
  renderAll();
  scroller.scrollLeft = prevLeft;
  scroller.scrollTop = prevTop;
  renderFilterChips();
}

// ---------- canvas pan (drag) + wheel + zoom -----------
function wirePanZoom() {
  let isDragging = false;
  let dragStartX = 0, dragStartY = 0;
  let scrollStartX = 0, scrollStartY = 0;
  let didDrag = false;

  scroller.addEventListener("mousedown", (e) => {
    if (e.button !== 0) return;
    if (e.target.closest(".thinker-dot, .lane-row, button, a")) return;
    isDragging = true;
    didDrag = false;
    dragStartX = e.clientX;
    dragStartY = e.clientY;
    scrollStartX = scroller.scrollLeft;
    scrollStartY = scroller.scrollTop;
    scroller.style.cursor = "grabbing";
    scroller.style.userSelect = "none";
    e.preventDefault();
  });

  window.addEventListener("mousemove", (e) => {
    if (!isDragging) return;
    const dx = e.clientX - dragStartX;
    const dy = e.clientY - dragStartY;
    if (Math.abs(dx) + Math.abs(dy) > 4) didDrag = true;
    scroller.scrollLeft = scrollStartX - dx;
    scroller.scrollTop = scrollStartY - dy;
  });

  window.addEventListener("mouseup", () => {
    if (isDragging) {
      isDragging = false;
      scroller.style.cursor = "";
      scroller.style.userSelect = "";
    }
  });

  // wheel: vertical wheel pans Y; shift+wheel pans X; ctrl+wheel zooms.
  //
  // Smooth-zoom strategy (desktop + trackpad pinch):
  //   1. During an active zoom gesture, apply a GPU-accelerated CSS
  //      transform (translateX + scaleX) to `.canvas`. No layout recompute,
  //      no DOM teardown — just a compositor matrix update. Coalesced into
  //      requestAnimationFrame so wheel bursts (60-120/s) collapse to one
  //      paint per frame.
  //   2. When wheel events stop (~140 ms idle), "commit": fold the visual
  //      scale into state.pxPerYear, reset the transform, run the full
  //      computeLayout()+renderAll() once, and adjust scrollLeft so the
  //      year that was under the cursor stays under the cursor.
  //
  // This collapses dozens of full re-renders into one, while giving
  // immediate (60 fps) visual feedback on every wheel tick.
  let zoomActive = false;
  let zoomStartPpy = 0;
  let zoomVisualSx = 1;       // accumulated scale since zoom-start
  let zoomTx = 0;             // accumulated translateX in screen px
  let zoomScrollLeft = 0;     // scroll position at the latest zoom input
  let zoomRailOffset = 0;     // canvas natural left within scroller content
  let zoomScrollerLeft = 0;   // scroller.getBoundingClientRect().left
  let zoomLastCursorX = 0;    // last clientX (for commit anchor)
  let zoomRaf = 0;
  let zoomEndTimer = 0;
  let zoomPendingFactor = 1;
  let zoomPendingCursorX = 0;
  function applyPendingZoom() {
    if (!zoomActive) return;
    // Resolve cx under cursor in canvas coords using the CURRENT transform,
    // then apply pendingFactor about that anchor.
    const screenBase = zoomScrollerLeft - zoomScrollLeft + zoomRailOffset;
    const cursorScreenX = zoomPendingCursorX;
    const cxAnchor = (cursorScreenX - screenBase - zoomTx) / zoomVisualSx;
    const factor = zoomPendingFactor;
    zoomPendingFactor = 1;
    let newSx = zoomVisualSx * factor;
    // Clamp visual scale so it can't exceed effective pxPerYear bounds.
    const minSx = 0.6 / zoomStartPpy;
    const maxSx = 6 / zoomStartPpy;
    newSx = Math.max(minSx, Math.min(maxSx, newSx));
    if (newSx === zoomVisualSx) return;
    const newTx = cursorScreenX - screenBase - cxAnchor * newSx;
    zoomVisualSx = newSx;
    zoomTx = newTx;
    canvas.style.transform = `translate3d(${newTx}px,0,0) scaleX(${newSx})`;
  }
  // Multiple wheel events in one frame share one matrix update. The identity
  // guard also makes a cancelled old callback harmless to a later gesture.
  function scheduleZoomFrame() {
    if (zoomRaf) return;
    const frame = requestAnimationFrame(() => {
      if (zoomRaf !== frame) return;
      zoomRaf = 0;
      applyPendingZoom();
    });
    zoomRaf = frame;
  }
  // Folds the visual scale into pxPerYear, re-runs layout, restores scroll.
  function commitZoom() {
    if (zoomEndTimer) { clearTimeout(zoomEndTimer); zoomEndTimer = 0; }
    if (!zoomActive) return;
    // Touch/gesture end or a click can arrive before the next frame. Consume
    // its queued delta now and prevent a late frame restoring the transform.
    if (zoomRaf) { cancelAnimationFrame(zoomRaf); zoomRaf = 0; }
    applyPendingZoom();
    const newPpy = Math.max(0.6, Math.min(6, zoomStartPpy * zoomVisualSx));
    // Compute the year that's currently under the cursor (in pre-commit coords).
    // Native scroll/scrollbar movement may have occurred since the last zoom
    // input. Keep that movement while converting the existing transform.
    const screenBase = zoomScrollerLeft - scroller.scrollLeft + zoomRailOffset;
    const cxAnchor = (zoomLastCursorX - screenBase - zoomTx) / zoomVisualSx;
    const yearAtCursor = state.range.low + (cxAnchor - PAD_LEFT) / zoomStartPpy;
    // Reset transform first so subsequent layout/render writes are crisp.
    canvas.style.transform = "";
    canvas.style.transformOrigin = "";
    canvas.style.willChange = "";
    canvas.style.backfaceVisibility = "";
    zoomActive = false;
    if (newPpy !== state.pxPerYear) {
      state.pxPerYear = newPpy;
      renderAll();
    }
    // Restore scrollLeft so the same year stays under the cursor.
    const newCx = PAD_LEFT + (yearAtCursor - state.range.low) * state.pxPerYear;
    scroller.scrollLeft = newCx + zoomRailOffset - (zoomLastCursorX - zoomScrollerLeft);
    zoomVisualSx = 1;
    zoomTx = 0;
  }
  function startZoom(e) {
    zoomActive = true;
    zoomStartPpy = state.pxPerYear;
    zoomVisualSx = 1;
    zoomTx = 0;
    zoomScrollLeft = scroller.scrollLeft;
    const rect = scroller.getBoundingClientRect();
    zoomScrollerLeft = rect.left;
    zoomRailOffset = state.viewMode === "network" ? 0 : LANE_RAIL_W;
    canvas.style.transformOrigin = "0 0";
    canvas.style.willChange = "transform";
    canvas.style.backfaceVisibility = "hidden";
  }

  scroller.addEventListener("wheel", (e) => {
    // Finish the preceding zoom before applying Shift pan or allowing native
    // wheel scrolling; its idle commit must not overwrite the later movement.
    if (!e.ctrlKey && !e.metaKey && zoomActive) commitZoom();
    if (e.ctrlKey || e.metaKey) {
      e.preventDefault();
      // Normalize delta. deltaMode=1 (LINE) → multiply; deltaMode=0 (PIXEL,
      // trackpad pinch) → use raw px. Clamp to keep one tick gentle.
      const rawDelta = e.deltaMode === 1 ? e.deltaY * 16 : e.deltaY;
      const clampedDelta = Math.max(-50, Math.min(50, rawDelta));
      // Sensitivity matches the previous gesture: factor ≈ exp(-delta*0.0018).
      const factor = Math.exp(-clampedDelta * 0.0018);
      if (!zoomActive) startZoom(e);
      // Anchor this input in the current scroll position. Keep the existing
      // transform: compensating it for native pan would undo that movement.
      const currentScrollLeft = scroller.scrollLeft;
      // A prior input may still be queued when native momentum/scrollbar pan
      // intervenes. Apply it at its original anchor before adopting the new
      // scroll position; combining both factors here would reorder the pan.
      if (currentScrollLeft !== zoomScrollLeft) applyPendingZoom();
      zoomScrollLeft = currentScrollLeft;
      // Accumulate factor and cursor so the rAF callback handles the latest.
      zoomPendingFactor *= factor;
      zoomPendingCursorX = e.clientX;
      zoomLastCursorX = e.clientX;
      scheduleZoomFrame();
      // Reset the idle timer; commit only after the wheel burst ends.
      if (zoomEndTimer) clearTimeout(zoomEndTimer);
      zoomEndTimer = setTimeout(commitZoom, 140);
    } else if (e.shiftKey) {
      e.preventDefault();
      // Native Shift-wheel may already use the horizontal axis (Firefox).
      // Normalize line/page units before applying the horizontal movement.
      const unit = e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? scroller.clientWidth : 1;
      scroller.scrollLeft += (e.deltaX || e.deltaY) * unit;
    }
    // otherwise: native vertical scroll behavior
  }, { passive: false });

  // Safari-only pinch gestures (iOS + macOS Safari fire `gesture*` events
  // for trackpad/touch pinches in addition to wheel). Mirror the wheel
  // codepath so pinch produces the same smooth visual scale + commit
  // behaviour. Chrome / Firefox fall back to the touchmove pinch below.
  let gestureStartScale = 1;
  scroller.addEventListener("gesturestart", (e) => {
    e.preventDefault();
    if (isNarrowViewport()) return;
    gestureStartScale = e.scale || 1;
    if (!zoomActive) startZoom(e);
    zoomPendingCursorX = e.clientX || (window.innerWidth / 2);
    zoomLastCursorX = zoomPendingCursorX;
  });
  scroller.addEventListener("gesturechange", (e) => {
    e.preventDefault();
    if (isNarrowViewport()) return;
    if (!zoomActive) startZoom(e);
    // Convert absolute gesture scale into a multiplicative factor relative
    // to the last gesturechange. Without this the zoom would re-apply the
    // full pinch each frame and runaway.
    const cur = e.scale || 1;
    const factor = cur / gestureStartScale;
    gestureStartScale = cur;
    zoomPendingFactor *= factor;
    zoomPendingCursorX = e.clientX || zoomPendingCursorX;
    zoomLastCursorX = zoomPendingCursorX;
    scheduleZoomFrame();
    if (zoomEndTimer) clearTimeout(zoomEndTimer);
    zoomEndTimer = setTimeout(commitZoom, 140);
  });
  scroller.addEventListener("gestureend", (e) => {
    e.preventDefault();
    if (isNarrowViewport()) return;
    commitZoom();
  });

  // Two-finger touch pinch for non-Safari mobile (Chrome/Firefox on
  // Android). Tracks the distance between the two pointers; the ratio
  // since the last move becomes the zoom factor. Pan-while-pinching is
  // intentionally NOT supported here — the existing drag handler covers
  // single-touch pan, and a hybrid behaviour would fight Safari's
  // built-in gesture handling.
  const activeTouches = new Map();
  let pinchPrevDist = 0;
  function touchPairDist() {
    const arr = [...activeTouches.values()];
    if (arr.length < 2) return 0;
    const [a, b] = arr;
    const dx = a.x - b.x, dy = a.y - b.y;
    return Math.hypot(dx, dy);
  }
  function touchPairMidX() {
    const arr = [...activeTouches.values()];
    if (arr.length < 2) return 0;
    return (arr[0].x + arr[1].x) / 2;
  }
  scroller.addEventListener("touchstart", (e) => {
    if (isNarrowViewport()) return;
    for (const t of e.changedTouches) {
      activeTouches.set(t.identifier, { x: t.clientX, y: t.clientY });
    }
    if (activeTouches.size === 2) {
      pinchPrevDist = touchPairDist();
      if (!zoomActive) startZoom({ clientX: touchPairMidX() });
      zoomPendingCursorX = touchPairMidX();
      zoomLastCursorX = zoomPendingCursorX;
    }
  }, { passive: true });
  scroller.addEventListener("touchmove", (e) => {
    if (isNarrowViewport()) return;
    if (activeTouches.size < 2) return;
    for (const t of e.changedTouches) {
      if (activeTouches.has(t.identifier)) {
        activeTouches.set(t.identifier, { x: t.clientX, y: t.clientY });
      }
    }
    const d = touchPairDist();
    if (pinchPrevDist > 0 && d > 0) {
      const factor = d / pinchPrevDist;
      pinchPrevDist = d;
      if (!zoomActive) startZoom({ clientX: touchPairMidX() });
      zoomPendingFactor *= factor;
      zoomPendingCursorX = touchPairMidX();
      zoomLastCursorX = zoomPendingCursorX;
      scheduleZoomFrame();
      if (zoomEndTimer) clearTimeout(zoomEndTimer);
      zoomEndTimer = setTimeout(commitZoom, 140);
      e.preventDefault();
    }
  }, { passive: false });
  function clearPinch(e) {
    for (const t of e.changedTouches) activeTouches.delete(t.identifier);
    if (activeTouches.size < 2) {
      pinchPrevDist = 0;
      if (zoomActive) commitZoom();
    }
  }
  scroller.addEventListener("touchend", clearPinch, { passive: true });
  scroller.addEventListener("touchcancel", clearPinch, { passive: true });
  scroller.addEventListener("dblclick", (e) => e.preventDefault());

  // If the user clicks or starts dragging mid-zoom (rare on trackpads),
  // commit immediately so hit-detection uses the final layout.
  scroller.addEventListener("pointerdown", () => {
    if (zoomActive) {
      if (zoomEndTimer) { clearTimeout(zoomEndTimer); zoomEndTimer = 0; }
      commitZoom();
    }
  }, true);

  // Hold-Space → grab cursor + drag-pan everywhere (Figma / Sketch
  // convention). The existing mousedown path already supports drag-pan on
  // empty canvas; Space-mode extends it so the user can grab through dots
  // and edges without accidentally opening a thinker entry.
  let spaceHeld = false;
  function setSpaceMode(on) {
    if (spaceHeld === on) return;
    spaceHeld = on;
    document.body.classList.toggle("is-space-pan", on);
    scroller.style.cursor = on ? "grab" : "";
  }
  window.addEventListener("keydown", (e) => {
    if (e.code === "Space" && !e.repeat && document.activeElement === document.body) {
      e.preventDefault();
      setSpaceMode(true);
    }
  });
  window.addEventListener("keyup", (e) => {
    if (e.code === "Space") setSpaceMode(false);
  });
  window.addEventListener("blur", () => setSpaceMode(false));

  // When Space is held, every mousedown becomes a pan-drag (even over dots).
  scroller.addEventListener("mousedown", (e) => {
    if (!spaceHeld && e.button !== 1) return; // middle-click also pans
    isDragging = true;
    didDrag = false;
    dragStartX = e.clientX;
    dragStartY = e.clientY;
    scrollStartX = scroller.scrollLeft;
    scrollStartY = scroller.scrollTop;
    scroller.style.cursor = "grabbing";
    scroller.style.userSelect = "none";
    e.preventDefault();
    e.stopPropagation();
  }, true);
}

// ---------- Reset View button (Network mode) -----------
// Frames the network at default zoom + initial focus year. Visible only in
// network mode; positioned top-right of the timeline pane.
function ensureResetViewButton() {
  let btn = document.getElementById("resetViewBtn");
  if (!btn) {
    btn = document.createElement("button");
    btn.id = "resetViewBtn";
    btn.className = "reset-view-btn";
    btn.type = "button";
    btn.title = "Reset view (frames the network)";
    btn.setAttribute("aria-label", "Reset view");
    btn.textContent = "Reset view";
    btn.addEventListener("click", () => {
      state.pxPerYear = PX_PER_YEAR_DEFAULT;
      state.hasInitialScroll = false;
      computeLayout();
      renderAll();
      scrollToInitialFocus();
    });
    const pane = document.getElementById("timelinePane");
    if (pane) pane.appendChild(btn);
  }
  btn.hidden = state.viewMode !== "network";
}

// ---------- unified right-side panel (tabs) -----------
// Single panel hosts the reader-facing tabs. The legacy raw-source pane remains
// internally reachable for maintenance but is not a public reading surface.
// One tab is active at a time; the others retain their last-rendered content.
const PANEL_TABS = ["thinker", "translation", "article", "citation", "source"];
const panelState = {
  open: false,
  activeTab: "thinker",
  articleLoadGeneration: 0,
  articleMount: null,
  articleModeMount: null,
  // content-loaded flags so we can show "(empty)" placeholders when
  // a tab is opened directly without an upstream load.
  loaded: { thinker: false, translation: false, article: false, citation: false, source: false },
  // For mobile (≤720 px): Citation falls back to the legacy bottom-sheet
  // popover so a one-line locus check doesn't take over the screen.
};

function isPanelMobile() {
  return window.matchMedia("(max-width: 720px)").matches;
}

// ---- detail-panel width (drag-to-resize) ----
// User-chosen panel width in px, or null to use the CSS default. It is applied
// as an inline `grid-template-columns` override on #stage only while the panel
// is OPEN, and cleared on close so the panel column collapses (an inline value
// would otherwise outrank the closed-state stylesheet and pin the panel open).
let detailPaneWidthPx = (() => {
  try {
    const v = parseFloat(localStorage.getItem("dp-width-px"));
    return Number.isFinite(v) && v > 0 ? v : null;
  } catch (_) { return null; }
})();

function clampPaneWidth(px) {
  const max = Math.max(360, window.innerWidth - 320);
  const desiredMin = document.body.classList.contains("is-article-context")
    ? 680
    : window.innerWidth <= 1024 ? 380 : 440;
  const min = Math.min(desiredMin, max);
  return Math.min(max, Math.max(min, px));
}

// minmax(0,1fr) lets the timeline column shrink so the panel can grow.
function applyDetailPaneWidth() {
  if (!stage) return;
  // Reading mode owns the whole stage. Deep-link startup applies `?r=1`
  // before opening the routed article, and openPanel() then calls this helper;
  // a persisted side-panel width must never recreate two grid columns after
  // the timeline has been hidden. Keeping the guard here also covers viewport
  // resize and drag-finalization callers.
  if (document.body.classList.contains("is-reading-mode")) {
    stage.style.gridTemplateColumns = "";
    return;
  }
  stage.style.gridTemplateColumns =
    detailPaneWidthPx == null ? "" : `minmax(0,1fr) ${clampPaneWidth(detailPaneWidthPx)}px`;
}

function clearDetailPaneWidth() {
  if (stage) stage.style.gridTemplateColumns = "";
}

function openPanel(tab) {
  if (tab !== "article" && panelState.activeTab === "article") panelState.reading?.leave();
  panelState.open = true;
  document.body.classList.add("is-detail-open");
  detailPane.setAttribute("aria-hidden", "false");
  applyDetailPaneWidth();
  if (tab) setPanelTab(tab);
}

function closePanel() {
  if (panelState.reading?.back()) return;
  panelState.reading = null;
  invalidateArticleLoad();
  // Closing while full-screen must also leave reading mode, or the timeline
  // stays hidden behind a now-empty panel (blank screen).
  if (document.body.classList.contains("is-reading-mode")) setReadingMode(false);
  panelState.open = false;
  document.body.classList.remove("is-detail-open");
  clearDetailPaneWidth();
  detailPane.setAttribute("aria-hidden", "true");
  state.activeId = null;
  document.querySelectorAll(".thinker-dot").forEach((d) => d.classList.remove("is-active"));
  document.querySelectorAll(".lineage-edge").forEach((el) => el.classList.remove("is-lit"));
  if (!router._suspendSerialize) {
    try { history.replaceState(null, "", location.pathname + location.search); } catch (_) {}
  }
  rememberPwaRoute();
}

function setPanelTab(tab) {
  if (!PANEL_TABS.includes(tab)) return;
  panelState.activeTab = tab;
  // Tab buttons
  if (dpTabBar) {
    dpTabBar.querySelectorAll(".dp-tab").forEach((btn) => {
      const isActive = btn.dataset.pane === tab;
      btn.classList.toggle("is-active", isActive);
      btn.setAttribute("aria-selected", isActive ? "true" : "false");
    });
  }
  // Panes
  for (const t of PANEL_TABS) {
    const pane = document.getElementById("dpPane" + t[0].toUpperCase() + t.slice(1));
    if (!pane) continue;
    const isActive = t === tab;
    pane.classList.toggle("is-active", isActive);
    pane.hidden = !isActive;
    pane.setAttribute("aria-hidden", isActive ? "false" : "true");
  }
  if (tab === "source") ensureSourceTreeRendered();
  try { localStorage.setItem("vedanta-panel-tab", tab); } catch (_) {}
}

function showTab(tab) {
  // Show the tab button (some tabs are hidden until first use, e.g.
  // Translation, Article, Citation — exposed by an action that loads
  // content into them).
  if (!dpTabBar) return;
  const btn = dpTabBar.querySelector(`.dp-tab[data-pane="${tab}"]`);
  if (btn) btn.hidden = false;
}

// Show only the tabs that belong to the current panel content. A thinker shows
// Thinker (Translation/Citation are revealed lazily by showTab() as a work or
// citation is opened). A standalone article (e.g. the Gītā reading) has no
// thinker, so it shows only the Article tab.
// Re-running this also clears stale lazy tabs when switching content.
function applyTabContext(kind) {
  if (!dpTabBar) return;
  document.body.classList.toggle("is-article-context", kind === "article");
  if (kind !== "article" && dpReaderMode) {
    dpReaderMode.replaceChildren();
    dpReaderMode.hidden = true;
  }
  const visible = kind === "article" ? ["article"] : ["thinker"];
  if (kind !== "article" && panelState.reading?.away) visible.push("article");
  dpTabBar.querySelectorAll(".dp-tab").forEach((btn) => {
    btn.hidden = !visible.includes(btn.dataset.pane);
  });
  if (panelState.open && !document.body.classList.contains("is-reading-mode")) {
    applyDetailPaneWidth();
  }
}

if (dpTabBar) {
  dpTabBar.querySelectorAll(".dp-tab").forEach((btn) => {
    btn.addEventListener("click", () => {
      const t = btn.dataset.pane;
      if (!t) return;
      if (t === "article" && panelState.reading?.back()) return;
      if (t !== panelState.activeTab) panelNavigationVersion += 1;
      setPanelTab(t);
      // When the user clicks a tab directly, reflect the active surface in
      // the URL so back / forward / reload restores the same view.
      if (t === "article" && panelState.articleRoute) {
        router.push(panelState.articleRoute);
      } else if (t === "thinker" && state.activeId) {
        router.push({ kind: "thinker", thinkerId: state.activeId });
      } else if (t === "citation" && sourceTabState.activeCiteKey) {
        router.push({ kind: "citation", thinkerId: state.activeId || sourceTabState.activeCiteKey.split("/")[0], citeKey: sourceTabState.activeCiteKey });
      }
    });
  });
}

// ---------- detail pane (Thinker tab) -----------
// ---------- URL hash router (Fix 3) -----------
// Every navigable state change is mirrored in the URL hash so back / forward
// / reload / share work. Format:
//   #/thinker/<id>
//   #/thinker/<id>/translation/<work_id>
//   #/thinker/<id>/citation/<thinker>/<work>/<locus...>
//   #/article/<slug>
//   #/perspective/<slug>
// The router is reentrancy-guarded: when we apply a parsed hash we set a
// flag so the open* handlers do not push a redundant hash update back.
const PWA_ROUTE_KEY = "vedanta:pwa:last-route:v1";

function isInstalledPwa() {
  return new URLSearchParams(location.search).get("app") === "vedanta"
    || window.matchMedia?.("(display-mode: standalone)").matches
    || navigator.standalone === true;
}

function rememberPwaRoute() {
  if (!isInstalledPwa()) return;
  try {
    if (location.hash.startsWith("#/")) localStorage.setItem(PWA_ROUTE_KEY, location.hash);
    else localStorage.removeItem(PWA_ROUTE_KEY);
  } catch (_) {}
}

function restorePwaRoute() {
  if (!isInstalledPwa() || location.hash) return;
  try {
    const saved = localStorage.getItem(PWA_ROUTE_KEY);
    if (saved?.startsWith("#/")) history.replaceState(null, "", location.pathname + location.search + saved);
  } catch (_) {}
}

// An alias belongs directly to one canonical article. Ambiguous ownership is
// never resolved by manifest order; publication validation reports the cause.
function resolveArticleEntry(entries, slug) {
  if (!Array.isArray(entries) || typeof slug !== "string" || !slug) return null;
  let found = null;
  for (const entry of entries) {
    if (!entry || typeof entry.slug !== "string") continue;
    const aliases = Array.isArray(entry.aliases)
      ? entry.aliases.filter(alias => typeof alias === "string" && alias && !/[\s/?#]/.test(alias))
      : [];
    const matches = (entry.slug === slug ? 1 : 0) + aliases.filter(alias => alias === slug).length;
    if (!matches) continue;
    if (matches > 1 || found) return null;
    found = entry;
  }
  return found;
}

const router = {
  _suspendSerialize: false,
  _applyVersion: 0,

  parse(hash) {
    const h = (hash || "").replace(/^#\/?/, "").replace(/^\/+/, "");
    if (!h) return null;
    const parts = h.split("/").filter(Boolean).map((s) => {
      try { return decodeURIComponent(s); } catch (_) { return s; }
    });
    if (parts[0] === "thinker" && parts[1]) {
      const tid = parts[1];
      if (parts[2] === "translation" && parts[3]) {
        return { kind: "translation", thinkerId: tid, workId: parts[3] };
      }
      if (parts[2] === "citation" && parts[3]) {
        return { kind: "citation", thinkerId: tid, citeKey: parts.slice(3).join("/") };
      }
      return { kind: "thinker", thinkerId: tid };
    }
    if (parts[0] === "article" && parts[1]) {
      const route = { kind: "article", slug: parts[1] };
      if (parts[1] === "shankara-aurobindo" && parts[2]) route.section = parts.slice(2, 4).join("/");
      return route;
    }
    if (parts[0] === "perspective" && parts[1]) {
      return { kind: "perspective", slug: parts[1] };
    }
    return null;
  },

  serialize(state) {
    if (!state) return "";
    const enc = (s) => encodeURIComponent(s || "").replace(/%2F/gi, "/");
    if (state.kind === "thinker") return `#/thinker/${enc(state.thinkerId)}`;
    if (state.kind === "translation") return `#/thinker/${enc(state.thinkerId)}/translation/${enc(state.workId)}`;
    if (state.kind === "citation") {
      const tid = state.thinkerId || (state.citeKey || "").split("/")[0] || "";
      const keyParts = (state.citeKey || "").split("/").map(enc).join("/");
      return `#/thinker/${enc(tid)}/citation/${keyParts}`;
    }
    if (state.kind === "article") return `#/article/${enc(state.slug)}` + (state.section ? "/" + enc(state.section) : "");
    if (state.kind === "perspective") return `#/perspective/${enc(state.slug)}`;
    return "";
  },

  push(state, { allowDuringApply = false } = {}) {
    if (this._suspendSerialize && !allowDuringApply) return;
    const target = this.serialize(state);
    if (!target) return;
    if (location.hash === target) return;
    try {
      const url = location.pathname + location.search + target;
      // Preserve the reading as one Back step, even if the reader then
      // follows more references within the same thinker panel.
      if (panelState.reading?.away && location.hash === this.serialize(panelState.articleRoute)) {
        history.pushState({ returnToReading: panelState.reading.entry }, "", url);
      } else {
        history.replaceState(panelState.reading ? history.state : null, "", url);
      }
    } catch (_) {
      location.hash = target.replace(/^#/, "");
    }
    rememberPwaRoute();
  },

  apply(parsed) {
    if (!parsed) return;
    this._applyVersion += 1;
    this._suspendSerialize = true;
    try {
      if (parsed.kind === "thinker") {
        openThinker(parsed.thinkerId);
      } else if (parsed.kind === "translation") {
        openThinker(parsed.thinkerId);
        openReader(parsed.workId, parsed.thinkerId);
      } else if (parsed.kind === "citation") {
        openThinker(parsed.thinkerId);
        openCitationPanel(parsed.citeKey, null, { direct: true });
      } else if (parsed.kind === "article" || parsed.kind === "perspective") {
        openArticleBySlug(parsed);
      }
    } finally {
      this._suspendSerialize = false;
    }
  },
};

function setUrlViewState(patch) {
  const params = new URLSearchParams(location.search);
  for (const [key, value] of Object.entries(patch || {})) {
    if (value == null || value === "") params.delete(key);
    else params.set(key, String(value));
  }
  const qs = params.toString();
  const next = `${location.pathname}${qs ? `?${qs}` : ""}${location.hash || ""}`;
  try { history.replaceState(history.state, "", next); } catch (_) {}
}

function restoreGlossaryFromUrl(value) {
  const q = String(value || "").trim();
  if (!q) return;
  state.ensureSupport().then(() => {
    if (new URLSearchParams(location.search).get("g") !== q) return;
    openGlossary(state.glossary.has(q) ? q : null, document.getElementById("glossaryBtn"),
      { initialQuery: state.glossary.has(q) ? "" : q, fromUrl: true });
  });
}

function applyUrlViewState() {
  const params = new URLSearchParams(location.search);
  if (params.get("r") === "1") setReadingMode(true, { skipAutoOpen: true });
  const glossaryQuery = params.get("g");
  if (glossaryQuery) restoreGlossaryFromUrl(glossaryQuery);
}

window.addEventListener("hashchange", () => {
  rememberPwaRoute();
  const parsed = router.parse(location.hash);
  if (parsed) router.apply(parsed);
  else closePanel();
});

document.addEventListener("visibilitychange", () => {
  if (document.visibilityState === "hidden") rememberPwaRoute();
});

async function openThinker(id) {
  const preview = state.thinkersById.get(id);
  if (!preview) return;
  invalidateArticleLoad();
  state.activeId = id;
  document.querySelectorAll(".thinker-dot").forEach((d) => {
    d.classList.toggle("is-active", d.dataset.id === id);
  });
  document.querySelectorAll(".lineage-edge").forEach((el) => {
    el.classList.toggle("is-lit", el.dataset.from === id || el.dataset.to === id);
  });
  detailContent.style.setProperty("--dot-color", colorFor(preview, 2));
  detailContent.style.setProperty("--school-light", colorFor(preview, 1));
  detailContent.innerHTML = '<p class="dp-loading">Loading entry…</p>';
  openPanel("thinker");
  applyTabContext("thinker");
  router.push({ kind: "thinker", thinkerId: id });
  scrollDotIntoView(preview);

  const t = await loadThinkerById(id);
  if (!t || state.activeId !== id) {
    if (!t && state.activeId === id) {
      detailContent.innerHTML = '<p class="dp-empty">This entry could not be loaded.</p>';
    }
    return;
  }
  detailContent.innerHTML = renderDetail(t);
  panelState.loaded.thinker = true;
  detailContent.scrollTop = 0;
  if (dpTabTitle) dpTabTitle.textContent = "";
  // wire read-full buttons
  detailContent.querySelectorAll("[data-read-full]").forEach((btn) => {
    btn.addEventListener("click", () => openReader(btn.dataset.readFull, btn.dataset.thinker));
  });
  detailContent.querySelectorAll("[data-open-article]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      await openArticleBySlug({ kind: "article", slug: btn.dataset.openArticle });
    });
  });
  detailContent.querySelectorAll("[data-chronology-toggle]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const notes = detailContent.querySelector(`#${btn.getAttribute("aria-controls")}`);
      if (!notes) return;
      const opening = notes.hidden;
      notes.hidden = !opening;
      btn.setAttribute("aria-expanded", opening ? "true" : "false");
    });
  });
  // wire perspective open buttons
  detailContent.querySelectorAll(".perspective-open").forEach((btn) => {
    btn.addEventListener("click", () => {
      const slug = btn.dataset.perspectiveSlug;
      const list = (perspectivesManifest && perspectivesManifest.perspectives) || [];
      const p = list.find((x) => x.slug === slug);
      if (p) openArticle({ ...p, kind: "perspective" });
    });
  });
}

function scrollDotIntoView(t) {
  const p = state.layout.get(t.id);
  if (!p) return;
  const paneW = scroller.clientWidth;
  const paneH = scroller.clientHeight;
  const railOffset = state.viewMode === "network" ? 0 : LANE_RAIL_W;
  // horizontal: center the dot
  const desiredLeft = Math.max(0, p.x - paneW / 2 + railOffset);
  // vertical: center the lane
  const desiredTop = Math.max(0, p.y - paneH / 2 + ERA_STRIP_H);
  scroller.scrollTo({ left: desiredLeft, top: desiredTop, behavior: "smooth" });
}

// Legacy alias for the close handler — close the entire unified panel.
function closeDetailPane() { closePanel(); }
closeDetail.addEventListener("click", closePanel);
["pointerdown", "pointerup", "mousedown", "mouseup", "touchstart", "touchend"].forEach((type) => {
  detailPane.addEventListener(type, (e) => {
    // Exempt the resize handle: this capture-phase guard otherwise swallows
    // the handle's own mousedown/pointerdown before it can start a drag.
    if (e.target && e.target.closest && e.target.closest(".dp-resize-handle, [data-chronology-toggle], a[href^='cite://']")) return;
    e.stopPropagation();
  }, true);
});

// Click-on-empty-timeline-area closes the panel. Lets the user "click back
// to the map" instead of hunting for the close button. Drag/pan and clicks
// on interactive timeline elements (dots, edges, lane rail, era strip,
// axis, view-toggle, etc.) are exempted so existing flows still work.
(function wireTimelineDismiss() {
  if (!scroller) return;
  let downX = 0, downY = 0, downOnScroller = false;
  scroller.addEventListener("pointerdown", (e) => {
    if (e.button !== 0 && e.pointerType === "mouse") { downOnScroller = false; return; }
    downX = e.clientX; downY = e.clientY;
    downOnScroller = true;
  });
  scroller.addEventListener("pointerup", (e) => {
    if (!downOnScroller) return;
    downOnScroller = false;
    if (!document.body.classList.contains("is-detail-open")) return;
    // Drag threshold: if the pointer moved >4px between down and up,
    // treat it as a pan, not a click.
    if (Math.abs(e.clientX - downX) + Math.abs(e.clientY - downY) > 4) return;
    // Don't dismiss when the user clicked an interactive timeline target;
    // their own handlers (openThinker, lineage hover, etc.) take precedence.
    const target = e.target;
    if (target && detailPane && detailPane.contains(target)) return;
    if (target && target.closest && target.closest(
      ".thinker-dot, .lineage-edge, .lane-row, .lane-rail, .era-strip, .timeline-axis, button, a, input, [role='tab']"
    )) return;
    closePanel();
  });
})();

// ---------- detail rendering -----------
function renderDetail(t) {
  return [
    renderHero(t),
    renderProfileSections(t),
    renderLineageBlock(t),
    renderEngagedWorks(t),
    renderOrphanPassages(t),
    renderComparativeBlock(t),
    renderPerspectivesBlock(t),
  ].filter(Boolean).join("");
}

function renderClaimParagraphs(claims, counter, className) {
  const footnotes = [];
  const html = (claims || []).filter((claim) => claim &&
    claim.status !== "pending-acquisition" && claim.status !== "private-rights-restricted"
  ).map((claim) => {
    const cites = (claim.citations || []).map((cite) => `cite://${cite.replace(/^cite:\/\//, "")}`);
    const citationTail = cites.length ? ` [${cites.join("; ")}]` : "";
    const rendered = numberCitations(md(`${claim.text || ""}${citationTail}`), counter);
    footnotes.push(...rendered.footnotes);
    return `<p class="${className} ${className}--${escape(claim.claim_kind || "textual")}">${rendered.html}</p>`;
  }).join("");
  return { html, footnotes };
}

function renderProfileSections(t) {
  const sections = Array.isArray(t.argument_sections) ? t.argument_sections : [];
  const ctr = { n: 0 };
  const footnotes = [];
  let html = sections.map((section) => {
    const rendered = renderClaimParagraphs(section.claims, ctr, "argument-claim");
    footnotes.push(...rendered.footnotes);
    if (!rendered.html) return "";
    return `<section class="profile-section profile-section--${escape(section.kind || "argument")}">
      <h3 class="section-head">${escape(section.title || "Argument")}</h3>
      <div class="profile-section-body">${rendered.html}</div>
    </section>`;
  }).filter(Boolean).join("");
  // v1 is an additive migration format. Its orientation is useful, but it
  // may not silently replace the legacy analysis before that analysis has
  // been broken into verified argument sections.
  if (!html && t.editorial_contract === "v1" && t.core_thesis) {
    const rendered = numberCitations(md(t.core_thesis), ctr);
    footnotes.push(...rendered.footnotes);
    html = `<section class="profile-section profile-section--legacy-depth">
      <h3 class="section-head">Philosophical development</h3>
      <div class="profile-section-body"><p class="argument-claim">${rendered.html}</p></div>
    </section>`;
  }
  const sourceLimits = (t.intro_claims || []).filter((claim) => claim &&
    (claim.status === "pending-acquisition" || claim.status === "private-rights-restricted") && claim.text
  );
  const sourceLimitHtml = sourceLimits.length
    ? `<details class="profile-source-note">
        <summary>Evidence and source note</summary>
        <div class="profile-section-body">${sourceLimits.map((claim) => `<p class="argument-claim argument-claim--source-limit">${md(claim.text)}</p>`).join("")}</div>
      </details>`
    : "";
  return html || sourceLimitHtml ? `${html}${sourceLimitHtml}${renderFootnoteList(footnotes)}` : "";
}

// ---------- name metadata -----------
// Identity metadata is distinct from doctrinal prose. Preserve qualifiers and
// never infer that arbitrary parentheses contain an alias.
function nameKey(value) {
  return normalizeDia(value).replace(/[^\p{L}\p{N}]/gu, "");
}

function distinctNames(values, excluded = []) {
  const seen = new Set(excluded.map(nameKey));
  return (values || []).filter(value => {
    if (typeof value !== "string" || !value.trim()) return false;
    const key = nameKey(value);
    if (seen.has(key)) return false;
    seen.add(key);
    return true;
  });
}

function schoolNames(t) {
  const school = state.schools[t.school_color_token] || {};
  const sub = Object.values(state.subSchools).find(s => s.display_name === t.sub_school) || {};
  // Move only explicit aliases out of parentheses; keep actual qualifications.
  const compact = (value, aliases = []) => String(value || "").replace(/\s*\(([^)]*)\)/g,
    (whole, inner) => aliases.some(alias => nameKey(alias) === nameKey(inner)) ? "" : whole).trim();
  const primary = compact(school.display_name || t.school, school.aliases);
  const secondary = compact(t.sub_school, sub.aliases);
  const familyAliases = distinctNames(school.aliases, [primary]);
  const subAliases = distinctNames(sub.aliases, [secondary]);
  // Only whole compound components count as repetition: Advaita must not match
  // the inside of Viśiṣṭādvaita, Śuddhādvaita or Dvaitādvaita.
  const words = value => normalizeDia(value).replace(/[^\p{L}\p{N}]+/gu, " ").trim();
  const repeatsFamily = primary && (` ${words(secondary)} `).includes(` ${words(primary)} `);
  const groups = [];
  if (primary && (!secondary || !repeatsFamily || familyAliases.length)) groups.push([primary, ...familyAliases]);
  if (secondary && nameKey(secondary) !== nameKey(primary)) groups.push([secondary, ...subAliases]);
  else if (secondary && !groups.length) groups.push([secondary, ...subAliases]);
  else if (groups.length) groups[0].push(...distinctNames(subAliases, groups[0]));
  return {
    groups,
    labels: distinctNames([primary, secondary]),
    aliases: distinctNames([...subAliases, ...familyAliases], [primary, secondary]),
    classification: distinctNames([school.display_name || t.school, t.sub_school]).join(" · "),
  };
}

function renderInlineNames(primary, alternatives) {
  const aliases = distinctNames(alternatives, [primary]);
  return escape(primary) + aliases.map(name =>
    ` <span class="alternate-name">/ ${escape(name)}</span>`).join("");
}

function renderWorkTitle(w) {
  return renderInlineNames(w.title_iast || w.title || w.work_id, [w.title, ...(w.alternate_titles || [])]);
}

function renderWorkNames(w) {
  const related = distinctNames(w.related_titles);
  return related.length
    ? `<p class="related-titles">Related titles: ${related.map(escape).join(" · ")}</p>` : "";
}

function renderHero(t) {
  const chronology = resolveChronology(t);
  // Only exact glossary headwords are interactive; a matching component of a
  // different school name must not masquerade as a definition of the whole.
  const linkGlossaryText = label => state.glossary.has(label)
    ? `<button type="button" class="school-term" data-term="${escape(label)}" aria-label="Explain ${escape(label)}">${escape(label)}</button>`
    : escape(label);
  const names = schoolNames(t);
  // Number citations in the core thesis. The footnote counter is local to
  // the hero block; engaged-works cards each start their own counter so
  // numbering does not balloon across the whole entry.
  const heroCtr = { n: 0 };
  const structuredClaims = ["v1", "v2"].includes(t.editorial_contract) && Array.isArray(t.intro_claims)
    ? t.intro_claims.filter((claim) => claim && claim.status !== "pending-acquisition" && claim.status !== "private-rights-restricted")
    : [];
  let heroThesisHtml = "";
  let heroFootnotes = "";
  if (structuredClaims.length) {
    const rendered = renderClaimParagraphs(structuredClaims, heroCtr, "thesis-claim");
    heroThesisHtml = `<div class="thesis-claims">${rendered.html}</div>`;
    heroFootnotes = renderFootnoteList(rendered.footnotes);
  } else {
    const heroRendered = numberCitations(md(t.core_thesis || "Core thesis: not yet written."), heroCtr);
    heroThesisHtml = heroRendered.html;
    heroFootnotes = renderFootnoteList(heroRendered.footnotes);
  }
  const chronologyInfo = (mode) => {
    const record = t?.chronology?.variants?.[mode] || null;
    const isSelected = state.chronologyMode === mode;
    const hasRange = typeof record?.low === "number";
    const publiclySupported = t.editorial_contract !== "v2" || record?.publication_status === "verified";
    const range = hasRange && publiclySupported
      ? formatDatesLong(t, { low: record.low, high: record.high, isLiving: record.high == null })
      : mode === "academic" && typeof t.dates_low === "number" && t.editorial_contract !== "v2"
        ? formatDatesLong(t, chronology)
        : mode === "traditional" && t?.chronology?.traditional_status === "not-attested"
          ? "No traditional date documented"
          : "Date record pending evidence";
    // A lineage relation is valuable historical information, but it is not a
    // licence to manufacture a numeric traditional date.
    const evidence = record?.notes || (mode === "academic"
      ? (t.dates_notes || "Academic evidence note pending.")
      : (t?.chronology?.traditional_status === "not-attested"
        ? "No traditional date claim is currently attested in this corpus."
        : "A traditional placement requires a dated traditional witness; lineage alone is not converted into a year."));
    return { label: chronologyModeLabel(mode), range, evidence, isSelected, hasPublicRange: hasRange && publiclySupported };
  };
  const academicChronology = chronologyInfo("academic");
  const traditionalChronology = chronologyInfo("traditional");
  // Traditional mode currently expresses ordering only. Numeric traditional
  // dates remain withheld until the corpus has a coherent sourced chronology.
  traditionalChronology.hasPublicRange = false;
  const chronologyPill = (item) => `<span class="chronology-pill${item.isSelected ? " is-selected" : ""}">
    <span>${escape(item.label)}</span><strong>${escape(item.range)}</strong>
  </span>`;
  return `
    <div class="detail-hero">
      <h2>${renderInlineNames(t.name_iast || t.name || t.id, [t.name, ...(t.alternate_names || [])])}</h2>
      <div class="meta-row">
        <span class="school-pill">${names.groups.map(group => group.map(linkGlossaryText).join(" / ")).join(" · ")}</span>
      </div>
      <div class="chronology-summary" aria-label="Academic and traditional chronology evidence">
        ${chronologyPill(academicChronology)}
        ${traditionalChronology.hasPublicRange ? chronologyPill(traditionalChronology) : ""}
        <button class="chronology-details-toggle" type="button" data-chronology-toggle aria-expanded="false" aria-controls="chronology-notes-${escape(t.id)}">Dating notes</button>
        <div class="chronology-details" id="chronology-notes-${escape(t.id)}" hidden>
          <div><strong>Academic.</strong> ${md(academicChronology.evidence)}</div>
          ${traditionalChronology.hasPublicRange ? `<div><strong>Traditional.</strong> ${md(traditionalChronology.evidence)}</div>` : ""}
          ${chronology.availability.isFallback ? `<p>Timeline placement currently uses the only stored numeric range; it does not manufacture the selected chronology.</p>` : ""}
        </div>
      </div>
      <div class="thesis">${heroThesisHtml}</div>
      ${heroFootnotes}
    </div>
  `;
}

function renderLineageBlock(t) {
  const v2 = t.editorial_contract === "v2";
  const linkList = (ids) => (ids || []).map(linkThinker).filter(Boolean).join(", ");
  const inHTML = v2 ? "" : linkList(t.lineage_in);
  const traditional = t.traditional_succession;
  const successionHTML = traditional && Array.isArray(traditional.chain) && traditional.chain.length
    ? traditional.chain.map((member) => {
      const label = escape(member.name_iast || member.name || "");
      const linked = member.thinker_id ? linkThinker(member.thinker_id) : "";
      return linked || label;
    }).filter(Boolean).join(" <span class=\"lin-arrow\" aria-hidden=\"true\">→</span> ")
    : "";
  // A traditional chain that names an intermediate teacher is more precise
  // than the compressed graph edge, so do not repeat it as a false direct
  // teacher/student "To" relation in the reader-facing profile.
  const outHTML = successionHTML || v2 ? "" : linkList(t.lineage_out);
  const polHTML = (v2 ? [] : (t.lineage_polemical || []))
    .map((p) => {
      const link = linkThinker(p.thinker_id);
      if (!link) return "";
      return `${link} <em>(${escape(p.direction || "engages")})</em>`;
    })
    .filter(Boolean).join(", ");
  if (!inHTML && !outHTML && !polHTML && !successionHTML) return "";
  return `
    <h3 class="section-head">Lineage</h3>
    <div class="lineage-block">
      ${inHTML ? `<div class="lin-row"><span class="lin-label">From</span>${inHTML}</div>` : ""}
      ${successionHTML ? `<div class="lin-row"><span class="lin-label">${escape(traditional.label || "Traditional succession")}</span>${successionHTML}${traditional.note ? `<div class="lin-note">${escape(traditional.note)}</div>` : ""}</div>` : ""}
      ${outHTML ? `<div class="lin-row"><span class="lin-label">To</span>${outHTML}</div>` : ""}
      ${polHTML ? `<div class="lin-row"><span class="lin-label">Polemics</span>${polHTML}</div>` : ""}
    </div>
  `;
}

function renderEngagedWorks(t) {
  const works = t.engaged_works || [];
  if (!works.length) return "";
  const allPassages = t.key_passages || [];
  const cards = works.map((w) => {
    const passages = allPassages.filter((p) => p.work_id === w.work_id);
    // Flag whether an annotated translation dossier is on disk so the work card can
    // decide between opening that dossier + suppressed
    // passage list, or surfacing the key passages with an honest
    // "(full work pending)" framing.
    const txKey = `${t.id}__${w.work_id}`;
    w.__hasFullTranslation = state.fullTranslationSet
      ? state.fullTranslationSet.has(txKey)
      : false;
    w.__entryContract = t.editorial_contract || "legacy";
    return renderWorkCard(w, passages, t.id);
  }).join("");
  return `<h3 class="section-head">Engaged works</h3>${cards}`;
}

// Distinguish *why* a primary text is absent from the corpus, so the panel can
// be honest rather than emit a vague "not in corpus" that reads like a bug:
//
//   "on-disk"          — a Sanskrit witness is present (clean / acceptable / degraded).
//   "original"         — the work's own language IS on disk (english/bengali/tamil-original).
//   "copyright"        — a modern, in-copyright work we will never redistribute; held
//                        in the private reference library only.
//   "not-yet-acquired" — public-domain primary we simply have not acquired yet.
//
// The copyright test keys off the *author's* dates: a living author, or one who
// died recently enough that copyright has not lapsed (~70 yr; threshold tuned so
// classical/medieval/early-modern authors are never flagged). It is deliberately
// conservative — when unsure we say "not yet acquired", which is the safe,
// non-accusatory default.
function isModernCopyrightAuthor(thinker) {
  if (!thinker) return false;
  const lo = thinker.dates_low;
  const hi = thinker.dates_high;
  if (hi == null && typeof lo === "number" && lo >= 1900) return true; // living
  if (typeof hi === "number" && hi >= 1956) return true;               // died recently
  return false;
}

function classifyWorkSource(w, thinker) {
  const status = w.source_status || "";
  if (status === "clean-on-disk" || status === "acceptable-on-disk") return "on-disk";
  if (status === "degraded-on-disk") return "on-disk-degraded";
  if (status === "english-original" || status === "bengali-original" ||
      status === "tamil-original" || status === "primary-text-consulted") return "original";
  if (status === "primary-text-not-in-corpus") {
    return isModernCopyrightAuthor(thinker) ? "copyright" : "not-yet-acquired";
  }
  return "unknown";
}

// Honest message for a citation whose Sanskrit was not found in the index,
// keyed off whether the cited work is copyrighted-and-private vs. simply
// not-yet-acquired. Used by both the citation popover and the citation tab.
function citationAbsenceMessage(thinkerId, workId) {
  const thinker = state.thinkersById.get(thinkerId);
  const work = thinker && (thinker.engaged_works || []).find((x) => x.work_id === workId);
  const kind = work ? classifyWorkSource(work, thinker) : "unknown";
  if (kind === "copyright") {
    return "The cited work is under copyright and is held in the private reference library, not reproduced in this public corpus. The locus and attribution are preserved; the passage text is not shown here.";
  }
  if (kind === "not-yet-acquired") {
    return "The cited locus is named here, but its primary text is not yet in our corpus (it is on the acquisition list). Open the thinker entry below to see what <em>is</em> currently engaged.";
  }
  return "This passage is not yet engaged line-by-line in our corpus. The cited locus is named here; open the thinker entry below to see what <em>is</em> currently engaged.";
}

function renderWorkCard(w, passages, thinkerId) {
  const v2 = w.__entryContract === "v2";
  const rawAscription = {
    "securely-authored": "Authorship secure",
    "traditionally-ascribed": "Traditionally ascribed",
    "traditionally-attributed": "Traditionally attributed",
    "school-ascribed": "School ascribed",
    "lineage-attributed": "Lineage attributed",
    "compiled-redacted": "Compiled or redacted",
    "attributed": "Attributed",
    "disputed": "Disputed attribution",
  }[w.ascription_tier] || (w.ascription_tier || "").replace(/-/g, " ");
  const hasAscriptionRecord = Array.isArray(w.ascription_source_record_ids) && w.ascription_source_record_ids.length > 0;
  const ascr = v2 && !hasAscriptionRecord
    ? (w.ascription_tier === "traditionally-ascribed" || w.ascription_tier === "traditionally-attributed"
      ? "Reported traditional attribution — attestation pending"
      : "Authorship record pending")
    : rawAscription;
  const status = w.source_status || "";
  const thinker = state.thinkersById.get(thinkerId);
  const sourceKind = classifyWorkSource(w, thinker);
  const statusLabel = {
    "on-disk": status === "acceptable-on-disk"
      ? "Sanskrit text in our corpus (OCR — usable)"
      : "Sanskrit text in our corpus",
    "on-disk-degraded": "Sanskrit text on disk but degraded — locus-only",
    "original": {
      "english-original": "English original (in our corpus)",
      "bengali-original": "Bengali original (in our corpus)",
      "tamil-original": "Tamil original (in our corpus)",
      "primary-text-consulted": "Primary text consulted",
    }[status] || "Primary text in our corpus",
    "copyright": "Under copyright — held in the private reference library, not in this public corpus",
    "not-yet-acquired": "Primary text not yet in our corpus (on the acquisition list)",
  }[sourceKind] || "";
  const statusKind = (sourceKind === "on-disk-degraded" || sourceKind === "not-yet-acquired")
    ? "missing"
    : (sourceKind === "copyright" ? "copyright" : "present");
  // Number citations in the work summary + ascription notes. One counter
  // per card so the user sees [1] [2] … fresh in each work.
  const workCtr = { n: 0 };
  const summary = w.editorial_summary || (w.__entryContract === "v2"
    ? "This work is retained with the displayed attribution and source-status label. A reader-facing account of its arguments will be added only after a reviewed source packet supplies exact public loci."
    : (w.summary || ""));
  const summaryRendered = numberCitations(md(summary), workCtr);
  const ascriptionNote = w.editorial_ascription_note || (v2
    ? (w.ascription_tier === "traditionally-ascribed" || w.ascription_tier === "traditionally-attributed"
      ? "A reported traditional attribution is retained here; a public attestation packet is still required before this card makes further historical or doctrinal claims."
      : "")
    : w.ascription_notes);
  const ascrRendered = ascriptionNote
    ? numberCitations(md(ascriptionNote), workCtr)
    : { html: "", footnotes: [] };
  const allFootnotes = summaryRendered.footnotes.concat(ascrRendered.footnotes);
  // Passages section framing — depends on whether an annotated translation
  // dossier is on disk. When it is available the user reads it via the
  // dossier button; the partial passage cards
  // would be redundant. When only key_passages exist on disk, surface them
  // under an honest "Engaged passages (full work pending)" header so the
  // user knows these are selected loci, not a representative sample.
  const hasFullTx = !!w.__hasFullTranslation;
  let passagesBlock = "";
  if (passages.length && !hasFullTx) {
    passagesBlock = `
      <div class="passages-nested">
        <p class="nested-head">Engaged passages <span class="nested-sub">(full work pending)</span></p>
        ${passages.map(renderPassageCard).join("")}
      </div>`;
  }
  // The Translation tab is only worth opening when there is something to read:
  // a full on-disk translation, or at least one engaged passage. Otherwise the
  // tab would only have shown the old (misleading) "queued for a future pass"
  // placeholder, so we suppress the button entirely and let the source-status
  // line carry the honest acknowledgement.
  const hasReadable = hasFullTx || passages.length > 0;
  const readLabel = hasFullTx
    ? "Open translation dossier"
    : "Open engaged passages";
  const readButton = hasReadable
    ? `<button class="read-full-link" data-read-full="${escape(w.work_id)}" data-thinker="${escape(thinkerId)}">${readLabel}</button>`
    : "";
  const interactiveButton = w.interactive_article_slug
    ? `<button class="read-full-link" data-open-article="${escape(w.interactive_article_slug)}">Open complete reader</button>`
    : "";
  return `
    <div class="work-card" data-work-id="${escape(w.work_id)}" data-source-status="${escape(status)}">
      <div class="title-line">
        <span class="title">${renderWorkTitle(w)}</span>
        ${ascr ? `<span class="ascr">${escape(ascr)}</span>` : ""}
      </div>
      ${renderWorkNames(w)}
      <p class="summary">${summaryRendered.html}</p>
      ${ascrRendered.html ? `<p class="ascr-notes">${ascrRendered.html}</p>` : ""}
      ${statusLabel && !w.reader_source_note ? `<p class="source-status source-status--${statusKind}"><span class="dot"></span>${escape(statusLabel)}</p>` : ""}
      ${w.reader_source_note ? `<p class="work-source-note"><strong>Source qualification.</strong> ${escape(w.reader_source_note)}</p>` : ""}
      ${interactiveButton || readButton}
      ${renderFootnoteList(allFootnotes)}
      ${passagesBlock}
    </div>
  `;
}

function renderOrphanPassages(t) {
  const works = new Set((t.engaged_works || []).map((w) => w.work_id));
  const orphans = (t.key_passages || []).filter((p) => !works.has(p.work_id));
  if (!orphans.length) return "";
  return `<h3 class="section-head">Other key passages</h3>${orphans.map(renderPassageCard).join("")}`;
}

function renderPassageCard(p) {
  return `
    <div class="passage-card" data-passage-id="${escape(p.passage_id || "")}" data-work-id="${escape(p.work_id || "")}">
      <p class="locus">${escape(p.locus_long || p.locus_short || "")}</p>
      ${p.sanskrit_iast ? `<p class="sanskrit">${mdVerse(p.sanskrit_iast)}</p>` : ""}
      <p class="english">${md(p.english_close || "")}</p>
      ${p.why_this_passage ? `<p class="why">${md(p.why_this_passage)}</p>` : ""}
      ${renderPaniniDetails(p)}
    </div>
  `;
}

function renderPaniniDetails(p) {
  const pb = p.panini_breakdown;
  if (!pb) return "";
  const sections = [];
  if (pb.pada_analysis?.length) {
    sections.push(paniniTable("Pada-analysis",
      ["Pada","Stem","Pratyaya","Morphology","Gloss"],
      pb.pada_analysis.map((r) => [r.pada, r.stem, r.pratyaya || "", r.morphology, r.gloss])));
  }
  if (pb.samasa_vigrahas?.length) {
    sections.push(paniniTable("Samāsa-vigraha",
      ["Compound","Type","Resolution","Note"],
      pb.samasa_vigrahas.map((r) => [r.compound, r.type, r.resolution, r.note || ""])));
  }
  if (pb.karaka_structure?.length) {
    sections.push(paniniTable("Kāraka structure",
      ["Role","Pada","Note"],
      pb.karaka_structure.map((r) => [r.role, r.pada, r.note || ""])));
  }
  if (pb.verb_modality?.length) {
    sections.push(paniniTable("Verbal modality",
      ["Pada","Lakāra","Pada (P/Ā)","Voice","Note"],
      pb.verb_modality.map((r) => [r.pada, r.lakara, r.pada_PA, r.voice, r.note || ""])));
  }
  if (!sections.length) return "";
  return `<details><summary>Pāṇinian breakdown</summary>${sections.join("")}</details>`;
}

function paniniTable(title, headers, rows) {
  const head = headers.map((h) => `<th>${escape(h)}</th>`).join("");
  const body = rows.map((r) => `<tr>${r.map((c) => `<td>${escape(c)}</td>`).join("")}</tr>`).join("");
  return `<div class="panini-section"><h4>${escape(title)}</h4><table class="panini-table"><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table></div>`;
}

function renderComparativeBlock(t) {
  const ids = t.comparative_claim_ids || [];
  if (!ids.length) return "";
  const cards = ids.map((cid) => {
    const claim = state.comparativeClaims.find((c) => c.claim_id === cid);
    if (!claim) return "";
    return renderComparativeCard(claim, t.id);
  }).filter(Boolean).join("");
  if (!cards) return "";
  return `<h3 class="section-head">Comparative claims</h3>${cards}`;
}

function renderComparativeCard(claim, thinkerId) {
  const otherId = claim.thinker_a === thinkerId ? claim.thinker_b : claim.thinker_a;
  const other = state.thinkersById.get(otherId);
  const otherName = other?.name_iast || other?.name || otherId;
  const verdict = claim.verdict || "contested";
  const verdictLabel = verdict.replace(/-/g, " ");
  return `
    <div class="compclaim-card" data-claim-id="${escape(claim.claim_id || "")}" data-verdict="${escape(verdict)}">
      <span class="verdict-pill">${escape(verdictLabel)}</span>
      <p class="pair">vs. ${linkThinker(otherId)} on <strong>${escape(claim.category || "")}</strong>${claim.sub_axis ? ` <em>(${escape(claim.sub_axis)})</em>` : ""}</p>
      <div class="body">
        ${claim.surface_disagreement ? `<p><em>Surface:</em> ${md(claim.surface_disagreement)}</p>` : ""}
        ${claim.world_model_unpacking?.structural_mapping ? `<p><em>Structural mapping:</em> ${md(claim.world_model_unpacking.structural_mapping)}</p>` : ""}
        ${claim.commentary ? `<p>${md(claim.commentary)}</p>` : ""}
      </div>
    </div>
  `;
}

// ---------- perspectives layer (interpretive readings flagged as such) -----------
let perspectivesManifest = null;
let perspectivesLoading = null;
async function ensurePerspectivesLoaded() {
  if (perspectivesManifest) return perspectivesManifest;
  if (!perspectivesLoading) {
    perspectivesLoading = loadJSON("data/perspectives/manifest.json").then((m) => {
      perspectivesManifest = m;
      return perspectivesManifest;
    }).finally(() => {
      perspectivesLoading = null;
    });
  }
  return perspectivesLoading;
}

function renderPerspectivesBlock(t) {
  const list = (perspectivesManifest && perspectivesManifest.perspectives) || [];
  const matches = list.filter((p) => Array.isArray(p.for_thinker_ids) && p.for_thinker_ids.includes(t.id));
  if (!matches.length) {
    // Trigger a background load and re-open the thinker once available so handlers re-bind.
    if (!perspectivesManifest) {
      const navigation = panelNavigationVersion;
      ensurePerspectivesLoaded().then((manifest) => {
        if (manifest && state.activeId === t.id && navigation === panelNavigationVersion
          && panelState.open && panelState.activeTab === "thinker") openThinker(t.id);
      });
    }
    return "";
  }
  const cards = matches.map((p) => `
    <div class="perspective-card" data-perspective-slug="${escape(p.slug)}">
      <span class="perspective-pill">PERSPECTIVE</span>
      <p class="perspective-title">${inlineMarkdown(p.title)}</p>
      ${p.subtitle ? `<p class="perspective-subtitle">${md(p.subtitle)}</p>` : ""}
      <p class="perspective-disclaimer"><em>Reading discipline.</em> An interpretive reading. The school's own self-understanding is preserved in this thinker entry; what follows is what the corpus's interpretive perspective implies about the tradition. The school may very well disagree.</p>
      <button class="perspective-open" data-perspective-slug="${escape(p.slug)}">Read perspective →</button>
    </div>
  `).join("");
  return `<h3 class="section-head">Perspectives — interpretive readings, flagged as such</h3>${cards}`;
}

function linkThinker(id) {
  const t = state.thinkersById.get(id);
  if (!t) return "";
  return `<a href="#" data-thinker-link="${escape(id)}">${escape(t.name_iast || t.name || id)}</a>`;
}

document.addEventListener("click", (e) => {
  const a = e.target.closest("[data-thinker-link]");
  if (a) {
    e.preventDefault();
    openThinker(a.dataset.thinkerLink);
    return;
  }
  // citation panel / popover (clickable primary-source citations)
  const cite = e.target.closest("a[href^='cite://']");
  if (cite) {
    e.preventDefault();
    const key = cite.getAttribute("href").replace(/^cite:\/\//, "");
    openCitationPanel(key, cite);
    return;
  }
  // glossary popovers
  const term = e.target.closest("[data-term]");
  if (term) {
    e.preventDefault();
    openGlossary(term.dataset.term, term);
  }
});

// ---------- Translation tab (full work translation, in the unified panel) -----------
async function openReader(workId, thinkerId) {
  // The timeline index has no works. A direct link or article preview may
  // arrive before the full thinker record, and may be left during either load.
  if (!state.thinkersById.has(thinkerId)) return;
  const request = ++panelNavigationVersion;
  const t = await loadThinkerById(thinkerId);
  if (!t || request !== panelNavigationVersion) return;
  const work = (t.engaged_works || []).find((w) => w.work_id === workId);
  if (!work) return;
  // Show the tab + open it immediately with a spinner so the click feels responsive.
  showTab("translation");
  if (dpTranslationHead) {
    dpTranslationHead.innerHTML = `
      <p class="dp-eyebrow">Translation</p>
      <p class="dp-title">${escape(work.title_iast || work.title)}</p>
      <p class="dp-attrib">${escape(t.name_iast || t.name)} · ${escape((work.genre || "").replace(/-/g, " "))} · ${escape(work.language || "sanskrit")}</p>
    `;
  }
  if (dpTranslationBody) dpTranslationBody.innerHTML = "<article><p style=\"padding:0 8px;color:var(--muted);font-style:italic\">Loading…</p></article>";
  openPanel("translation");
  router.push({ kind: "translation", thinkerId, workId });

  const url = `data/full_translations/${thinkerId}__${workId}.md`;
  const r = await fetch(url);
  let body;
  if (r.ok) {
    body = await r.text();
  } else {
    // No extended translation .md on disk. Build an honest page from the
    // work-summary + any engaged key-passages, with a "Status" section whose
    // wording matches *why* the full translation is absent (copyrighted and
    // held privately vs. public-domain and not yet acquired). No "pipeline" /
    // "Codex" framing — most works legitimately have no word-by-word edition.
    const passages = (t.key_passages || []).filter((p) => p.work_id === workId);
    const sourceKind = classifyWorkSource(work, t);
    const passagesBlock = passages.length
      ? "## Engaged passages\n\n" + passages.map((p) => {
          // Strip an authored whole-verse `*…*` wrapper before re-wrapping, so a
          // pre-italicized verse doesn't become accidental **bold**.
          const skRaw = p.sanskrit_iast ? p.sanskrit_iast.replace(/\n/g, " ").trim().replace(/^\*([\s\S]*)\*$/, "$1") : "";
          const sk = skRaw ? `> *${skRaw}*` : "";
          const en = p.english_close ? p.english_close : "";
          const why = p.why_this_passage ? `\n*Why this passage:* ${p.why_this_passage}` : "";
          return `### ${p.locus_long || p.locus_short || ""}\n\n${sk}\n\n${en}${why}`;
        }).join("\n\n---\n\n")
      : "";

    // The leading sentence of the Status section, by source kind.
    const statusLead =
      sourceKind === "copyright"
        ? "This work is under copyright. It is held in the private reference library and is **not** reproduced in this public corpus, so no word-by-word translation is published here."
        : sourceKind === "not-yet-acquired"
        ? "No word-by-word translation has been produced for this text. Its primary source is public-domain but **not yet in our corpus** — it is on the acquisition list."
        : sourceKind === "on-disk-degraded"
        ? "No word-by-word translation has been produced for this text. The on-disk witness is degraded (locus-only), so only the engaged loci below are surfaced."
        : "No word-by-word translation has been produced for this text yet.";

    const engagedLine = passages.length
      ? `${passages.length} engaged passage${passages.length === 1 ? "" : "s"} below carr${passages.length === 1 ? "ies" : "y"} the Sanskrit (IAST), a faithful English rendering, and the *why-this-passage* justification.`
      : "There are no engaged key-passages for this work; the work-summary above is what the site currently presents.";

    body = `${work.summary || ""}

---

## Status of translation

${statusLead}

${engagedLine}

${passagesBlock}`;
  }
  if (request !== panelNavigationVersion) return;
  if (dpTranslationBody) {
    dpTranslationBody.innerHTML = `<article>${renderTranslationDocument(body, { thinkerId, workId, work, thinker: t })}</article>`;
    dpTranslationBody.scrollTop = 0;
    wireTranslationDisclosures(dpTranslationBody, { thinkerId, workId });
  }
  panelState.loaded.translation = true;
}

// ---------- Translation document parser + reading-first renderer -----------
//
// The Translation tab now reads as a translation, not a grammar exercise.
// Each `### LOCUS` section is parsed into a structured record:
//
//   {
//     locus,                                  // verse/section identifier
//     default_translation: { lang, text },    // primary readable surface
//     iast,                                   // Sanskrit in IAST (italic)
//     devanagari,                             // optional Sanskrit in Devanāgarī
//     morphology: { wordByWord, compound, karaka, verbal },
//     note,                                   // short interpretive aside
//   }
//
// The default-language slot is parameterized: today every translation in
// the corpus is English, but the same parser will accept Hindi, Bengali,
// Tamil, Telugu, Marathi, Gujarati, Kannada, or Malayalam in future
// passes. The header convention is `**<Language> (translation):**` or
// the legacy `**English (line-by-line):**`. Whatever language the file
// supplies for its readable surface becomes the default-language slot;
// IAST and Devanāgarī always remain Sanskrit.
//
// Grammar (word-by-word table, samāsa-vigraha, kāraka structure, verbal
// modality) is hidden by default behind a single disclosure. The Note
// stays inline as a subtle italic aside because it helps the reader
// rather than cluttering the page.

// Headings we recognize as the readable default-language slot. The first
// match wins. New languages are added by listing their conventional
// English name; the renderer emits the same prose styling regardless.
const DEFAULT_LANG_HEADINGS = [
  { match: /^\*\*English\s*\(line-by-line\)\s*:\*\*\s*$/i, lang: "en" },
  { match: /^\*\*English\s*\(translation\)\s*:\*\*\s*$/i, lang: "en" },
  { match: /^\*\*English\s*:\*\*\s*$/i, lang: "en" },
  { match: /^\*\*Translation\s*\(English\)\s*:\*\*\s*$/i, lang: "en" },
  { match: /^\*\*Hindi\s*\(translation\)\s*:\*\*\s*$/i, lang: "hi" },
  { match: /^\*\*Bengali\s*\(translation\)\s*:\*\*\s*$/i, lang: "bn" },
  { match: /^\*\*Tamil\s*\(translation\)\s*:\*\*\s*$/i, lang: "ta" },
  { match: /^\*\*Telugu\s*\(translation\)\s*:\*\*\s*$/i, lang: "te" },
  { match: /^\*\*Marathi\s*\(translation\)\s*:\*\*\s*$/i, lang: "mr" },
  { match: /^\*\*Gujarati\s*\(translation\)\s*:\*\*\s*$/i, lang: "gu" },
  { match: /^\*\*Kannada\s*\(translation\)\s*:\*\*\s*$/i, lang: "kn" },
  { match: /^\*\*Malayalam\s*\(translation\)\s*:\*\*\s*$/i, lang: "ml" },
];

const SECTION_HEADINGS = {
  iast: /^\*\*Sanskrit\s*\(IAST\)\s*:\*\*\s*$/i,
  devanagari: /^\*\*Sanskrit\s*\(Devan[āa]gar[īi]\)\s*:\*\*\s*$/i,
  wordByWord: /^\*\*Word-by-word\s*:\*\*\s*$/i,
  compound: /^\*\*Compound\s+resolution\s*\(sam[āa]sa-vigraha\)\s*:\*\*\s*$/i,
  karaka: /^\*\*K[āa]raka\s+structure\s*:\*\*\s*$/i,
  verbal: /^\*\*Verbal\s+modality\s*:\*\*\s*$/i,
  note: /^\*\*Note\s*:\*\*\s*$/i,
};

// Parse a single `### LOCUS` block (the contents *after* the heading
// line) into a structured record. Returns null if the block does not
// look like a per-verse translation card — in that case the caller
// falls back to renderMarkdownFull for the raw markdown.
function parseTranslationSection(rawBody, locus) {
  const lines = rawBody.split("\n");
  const slots = {
    iast: [],
    devanagari: [],
    defaultLang: null,
    defaultText: [],
    wordByWord: [],
    compound: [],
    karaka: [],
    verbal: [],
    note: [],
  };
  let current = null;
  for (const line of lines) {
    const trimmed = line.trim();
    let matched = false;
    for (const { match, lang } of DEFAULT_LANG_HEADINGS) {
      if (match.test(trimmed)) {
        slots.defaultLang = lang;
        current = "defaultText";
        matched = true;
        break;
      }
    }
    if (matched) continue;
    for (const [key, re] of Object.entries(SECTION_HEADINGS)) {
      if (re.test(trimmed)) {
        current = key;
        matched = true;
        break;
      }
    }
    if (matched) continue;
    if (current) {
      slots[current].push(line);
    } else {
      // Content before any recognized heading — keep with the IAST
      // bucket as a fallback so it isn't silently dropped.
      slots.iast.push(line);
    }
  }
  // A real verse card must have at least an IAST block and a default-
  // language translation. If neither is present we treat this section
  // as free-form prose (e.g. an editorial aside written as "### Foo").
  const hasIast = slots.iast.join("").trim().length > 0;
  const hasDefault = slots.defaultText.join("").trim().length > 0;
  if (!hasIast && !hasDefault) return null;
  const trim = (a) => a.join("\n").trim();
  return {
    locus,
    default_translation: { lang: slots.defaultLang || "en", text: trim(slots.defaultText) },
    iast: trim(slots.iast),
    devanagari: trim(slots.devanagari),
    morphology: {
      wordByWord: trim(slots.wordByWord),
      compound: trim(slots.compound),
      karaka: trim(slots.karaka),
      verbal: trim(slots.verbal),
    },
    note: trim(slots.note),
  };
}

// Strip leading YAML-ish frontmatter (--- … ---) and return parsed
// key→value pairs alongside the remaining body.
function stripFrontmatter(src) {
  const m = /^---\s*\n([\s\S]*?)\n---\s*\n?/.exec(src);
  if (!m) return { meta: {}, body: src };
  const meta = {};
  for (const line of m[1].split("\n")) {
    const kv = /^([A-Za-z_][\w-]*):\s*(.*)$/.exec(line);
    if (kv) {
      let v = kv[2].trim();
      // Strip surrounding quotes (single, double, triple) — values come
      // from the python audit script which uses repr() for evidence.
      if ((v.startsWith("'") && v.endsWith("'")) || (v.startsWith('"') && v.endsWith('"'))) {
        v = v.slice(1, -1);
      }
      meta[kv[1]] = v;
    }
  }
  return { meta, body: src.slice(m[0].length) };
}

// Coverage banner. Honest about what the reader is actually looking at.
function renderCoverageBanner(meta, work, thinker) {
  const cov = (meta.coverage || "").toLowerCase();
  const title = (work && (work.title_iast || work.title)) || "the work";
  if (cov === "full") {
    return `<div class="tx-coverage tx-coverage-full"><span class="tx-coverage-tag">Full text</span> The complete <em>${escape(title)}</em>.</div>`;
  }
  if (cov === "selection") {
    return `<div class="tx-coverage tx-coverage-selection"><span class="tx-coverage-tag">Selected passages</span> An annotated dossier from <em>${escape(title)}</em>; the full text extends beyond what is rendered here.</div>`;
  }
  if (cov === "placeholder") {
    return `<div class="tx-coverage tx-coverage-placeholder"><span class="tx-coverage-tag">Acquisition queued</span> A defensible Sanskrit witness for <em>${escape(title)}</em> is not yet on disk; the page below summarizes what is and is not engaged.</div>`;
  }
  return "";
}

function slugifyLocus(s) {
  return String(s).toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 80);
}

function disclosureKey(thinkerId, workId, locus) {
  return `tx-disc:${thinkerId}:${workId}:${slugifyLocus(locus)}`;
}

function readDisclosureState(key) {
  try {
    return localStorage.getItem(key) === "open";
  } catch (_) {
    return false;
  }
}

function writeDisclosureState(key, open) {
  try {
    localStorage.setItem(key, open ? "open" : "closed");
  } catch (_) { /* private mode, etc. — silent */ }
}

// Render one parsed verse card. Reading-first hierarchy: locus, then
// default-language translation prominently, then IAST + Devanāgarī
// (when present) muted underneath, then a single disclosure for the
// grammatical breakdown, and finally the Note as a subtle italic aside.
function renderVerseCard(section, ctx) {
  const { thinkerId, workId } = ctx;
  const dKey = disclosureKey(thinkerId, workId, section.locus);
  const startOpen = readDisclosureState(dKey);
  const morph = section.morphology || {};
  const hasMorph = morph.wordByWord || morph.compound || morph.karaka || morph.verbal;

  const langClass = `tx-default-lang tx-lang-${section.default_translation.lang}`;
  const defaultBlock = section.default_translation.text
    ? `<div class="${langClass}" lang="${escape(section.default_translation.lang)}">${renderMarkdownFull(section.default_translation.text)}</div>`
    : "";
  const iastBlock = section.iast
    ? `<div class="tx-iast" lang="sa-Latn">${renderMarkdownFull(section.iast)}</div>`
    : "";
  const devBlock = section.devanagari
    ? `<div class="tx-devanagari" lang="sa-Deva">${renderMarkdownFull(section.devanagari)}</div>`
    : "";

  let morphInner = "";
  if (hasMorph) {
    const parts = [];
    if (morph.wordByWord) parts.push(`<div class="tx-morph-block tx-morph-words"><div class="tx-morph-label">Word by word</div>${renderMarkdownFull(morph.wordByWord)}</div>`);
    if (morph.compound) parts.push(`<div class="tx-morph-block"><div class="tx-morph-label">Compound resolution <span class="tx-morph-sub">(samāsa-vigraha)</span></div>${renderMarkdownFull(morph.compound)}</div>`);
    if (morph.karaka) parts.push(`<div class="tx-morph-block"><div class="tx-morph-label">Kāraka structure</div>${renderMarkdownFull(morph.karaka)}</div>`);
    if (morph.verbal) parts.push(`<div class="tx-morph-block"><div class="tx-morph-label">Verbal modality</div>${renderMarkdownFull(morph.verbal)}</div>`);
    morphInner = parts.join("");
  }

  const disclosure = hasMorph
    ? `<details class="tx-grammar"${startOpen ? " open" : ""} data-tx-disclosure="${escape(dKey)}">
         <summary><span class="tx-grammar-caret" aria-hidden="true"></span><span class="tx-grammar-label">Word-by-word and grammar</span></summary>
         <div class="tx-grammar-body">${morphInner}</div>
       </details>`
    : "";

  const noteBlock = section.note
    ? `<aside class="tx-note">${renderMarkdownFull(section.note)}</aside>`
    : "";

  return `<section class="tx-verse" data-tx-locus="${escape(section.locus)}">
    <header class="tx-verse-head"><span class="tx-locus">${escape(section.locus)}</span></header>
    ${defaultBlock}
    ${iastBlock}
    ${devBlock}
    ${disclosure}
    ${noteBlock}
  </section>`;
}

// Top-level renderer for a translation document. Splits into:
//   (1) optional YAML frontmatter (consumed for the coverage banner)
//   (2) preamble — everything before the first `### LOCUS` heading
//   (3) per-verse sections — parsed structurally where possible,
//       falling back to renderMarkdownFull when a section does not
//       look like a verse card
//   (4) trailing prose (e.g. "## Editorial closing")
function renderTranslationDocument(rawSrc, ctx) {
  const { meta, body } = stripFrontmatter(rawSrc);
  const banner = renderCoverageBanner(meta, ctx.work, ctx.thinker);

  // Split on lines that begin a verse card. Anything before the first
  // such heading is the preamble; subsequent material is split into
  // (heading-line, body-up-to-next-heading-or-h2) pairs. An H2
  // (`## …`) terminates the verse-card stream and re-opens free
  // markdown for editorial closings.
  const lines = body.split("\n");
  let preamble = [];
  const sections = []; // {locus, body}
  let trailing = []; // any content after the verse stream ends (## heading)
  let mode = "preamble";
  let cur = null;
  for (const line of lines) {
    if (mode === "preamble") {
      const h3 = /^###\s+(.+?)\s*$/.exec(line);
      if (h3) {
        mode = "section";
        cur = { locus: h3[1].trim(), body: [] };
        sections.push(cur);
        continue;
      }
      // An H2 inside the preamble keeps us in preamble mode.
      preamble.push(line);
      continue;
    }
    if (mode === "section") {
      const h3 = /^###\s+(.+?)\s*$/.exec(line);
      if (h3) {
        cur = { locus: h3[1].trim(), body: [] };
        sections.push(cur);
        continue;
      }
      const h2 = /^##\s+/.exec(line);
      if (h2) {
        // Editorial closing or similar — drop back to free-form mode.
        mode = "trailing";
        trailing.push(line);
        continue;
      }
      // Horizontal rules between sections: swallow.
      if (/^---+\s*$/.test(line) && cur && cur.body.length === 0) continue;
      cur.body.push(line);
      continue;
    }
    // mode === "trailing"
    trailing.push(line);
  }

  const preambleHtml = preamble.length
    ? `<div class="tx-preamble">${renderMarkdownFull(preamble.join("\n"))}</div>`
    : "";

  const sectionHtml = sections.map((s) => {
    const parsed = parseTranslationSection(s.body.join("\n"), s.locus);
    if (parsed) return renderVerseCard(parsed, ctx);
    // Fallback — render the section verbatim (preserves arbitrary
    // editorial content that doesn't fit the verse-card schema).
    return `<section class="tx-verse-fallback">${renderMarkdownFull(`### ${s.locus}\n\n${s.body.join("\n")}`)}</section>`;
  }).join("");

  const trailingHtml = trailing.join("\n").trim()
    ? `<div class="tx-trailing">${renderMarkdownFull(trailing.join("\n"))}</div>`
    : "";

  return banner + preambleHtml + sectionHtml + trailingHtml;
}

function wireTranslationDisclosures(root, ctx) {
  if (!root) return;
  // Persist open/closed state on toggle. Native <details> handles the
  // visual state; we just remember it in localStorage.
  root.querySelectorAll("details[data-tx-disclosure]").forEach((d) => {
    d.addEventListener("toggle", () => {
      writeDisclosureState(d.dataset.txDisclosure, d.open);
    });
  });
}

// ---------- popover manager (single-popover discipline) -----------
// Centralises the rule "only one popover is open at a time". Every popover
// (glossary, citation, topbar-search results) registers its close function;
// opening a new one closes whatever was open before.
//
// Without this discipline, glossary + citation could stack (closing one
// would leave the other open), and the new top-bar glossary search results
// would race against any open popover. A singleton keeps the rule cheap and
// explicit, and centralises Esc / outside-click behaviour for free.
const popoverManager = (() => {
  let activeClose = null;
  function closeActive() {
    if (!activeClose) return false;
    const fn = activeClose;
    activeClose = null;
    try { fn(); } catch (_) {}
    return true;
  }
  return {
    open(closeFn) {
      // Close whatever was open first. The close function is responsible
      // for removing its own DOM + scrim + listeners; we just invoke it.
      if (activeClose && activeClose !== closeFn) {
        try { activeClose(); } catch (_) {}
      }
      activeClose = closeFn;
    },
    // Called by a popover's own close function as it tears down, so the
    // manager doesn't try to re-invoke it.
    notifyClosed(closeFn) {
      if (activeClose === closeFn) activeClose = null;
    },
    // Returns whether a surface was closed. The global Escape handler uses
    // this to stop after dismissing the top surface instead of also closing
    // the still-open article/thinker reader beneath it.
    closeTop: closeActive,
    closeAll: closeActive,
  };
})();

// ---------- popover drag helper -----------
// Shared between the glossary popover and the citation popover. The popover
// itself is the drag surface — there is no separate handle bar. We bail on
// interactive children (links, buttons, inputs, anything marked
// [data-no-drag]) so clicks on glossary terms, the close button, and the
// "Open thinker" button still work normally. A 4 px movement threshold lets
// the user select text without accidentally starting a drag.
//
//   • Bounds clamping keeps the popover at least partially on-screen.
//   • Optional session persistence: pass a storageKey to remember the user's
//     preferred placement across opens (via localStorage).
//
// Skipped on mobile (≤720 px): the popover is a bottom-sheet there and a
// drag would conflict with the sheet's CSS-fixed positioning.
const POP_DRAG_THRESHOLD = 4;

function makePopoverDraggable(pop, opts) {
  const isMobile = window.matchMedia("(max-width: 720px)").matches;
  if (isMobile) return;
  let armed = false;        // pointerdown landed on a draggable region
  let dragging = false;     // movement has crossed the threshold
  let startX = 0, startY = 0, startLeft = 0, startTop = 0;
  let activePointerId = null;

  function clampLeft(x, el) {
    const w = el.offsetWidth || 400;
    const minLeft = -w + 100;                       // keep >=100 px visible
    const maxLeft = window.innerWidth - 100;
    return Math.max(minLeft, Math.min(maxLeft, x));
  }
  function clampTop(y, el) {
    const minTop = 8;
    const maxTop = window.innerHeight - 80;
    return Math.max(minTop, Math.min(maxTop, y));
  }

  const key = opts && opts.storageKey;
  if (key) {
    try {
      const raw = localStorage.getItem(key);
      if (raw) {
        const saved = JSON.parse(raw);
        if (saved && typeof saved.left === "number" && typeof saved.top === "number") {
          pop.style.left = clampLeft(saved.left, pop) + "px";
          pop.style.top = clampTop(saved.top, pop) + "px";
        }
      }
    } catch (_) {}
  }

  function isInteractiveTarget(target) {
    if (!target || target.nodeType !== 1) return false;
    return !!target.closest(
      "a, button, input, select, textarea, [data-no-drag], [contenteditable=''], [contenteditable='true']",
    );
  }

  // A pointerdown inside the popover's scrollbar gutter must scroll, not drag.
  function isOnScrollbar(e) {
    const r = pop.getBoundingClientRect();
    const scrollbarWidth = pop.offsetWidth - pop.clientWidth;
    return scrollbarWidth > 0 && (e.clientX > r.right - scrollbarWidth - 1);
  }

  pop.addEventListener("pointerdown", (e) => {
    if (e.button !== undefined && e.button !== 0) return; // primary button only
    if (isInteractiveTarget(e.target)) return;
    if (isOnScrollbar(e)) return;
    armed = true;
    dragging = false;
    activePointerId = e.pointerId;
    startX = e.clientX;
    startY = e.clientY;
    const r = pop.getBoundingClientRect();
    startLeft = r.left;
    startTop = r.top;
  });

  pop.addEventListener("pointermove", (e) => {
    if (!armed || e.pointerId !== activePointerId) return;
    const dx = e.clientX - startX;
    const dy = e.clientY - startY;
    if (!dragging) {
      if (Math.abs(dx) < POP_DRAG_THRESHOLD && Math.abs(dy) < POP_DRAG_THRESHOLD) return;
      // Don't begin a drag if the user is actively selecting text.
      const sel = window.getSelection && window.getSelection();
      if (sel && sel.toString().length > 0) { armed = false; return; }
      dragging = true;
      try { pop.setPointerCapture(e.pointerId); } catch (_) {}
      pop.classList.add("is-dragging");
      e.preventDefault();
    }
    pop.style.left = clampLeft(startLeft + dx, pop) + "px";
    pop.style.top = clampTop(startTop + dy, pop) + "px";
  });

  const endDrag = (e) => {
    if (!armed) return;
    const wasDragging = dragging;
    armed = false;
    dragging = false;
    if (wasDragging) {
      pop.classList.remove("is-dragging");
      try { pop.releasePointerCapture(e.pointerId); } catch (_) {}
      if (key) {
        try {
          const r = pop.getBoundingClientRect();
          localStorage.setItem(key, JSON.stringify({ left: r.left, top: r.top }));
        } catch (_) {}
      }
    }
    activePointerId = null;
  };
  pop.addEventListener("pointerup", endDrag);
  pop.addEventListener("pointercancel", endDrag);
}

// ---------- glossary popover -----------
// IAST-aware word boundary. Native `\b` treats IAST diacritics
// (ā, ī, ū, ṛ, ṝ, ḷ, ḹ, ṅ, ñ, ṭ, ḍ, ṇ, ś, ṣ, ṃ, ḥ) as word breaks, so
// "karman" against the term "karma" matched as `karma|n`. We instead
// require the preceding and following characters to be *not* a Latin
// letter, IAST diacritic, or digit.
//
// Letter class covers: ASCII letters + digits, every long-vowel /
// retroflex / sibilant diacritic in standard IAST (Kyoto-Harvard
// and ISO 15919 compatible), the alternate anusvāra `ṁ`, ISO-15919
// long-mid vowels `ē`/`ō` (used by some Dravidian source texts), the
// Dravidian retroflex `ḻ`, the alveolar `ṟ`/`ṉ`. Both cases included.
//
// Hyphens, periods, commas, parens, asterisks, apostrophes, etc. are
// NOT in the class, so `karma-yoga`, `(karma)`, `*karma*`, and
// `karma.` all match correctly.
//
// SANDHI / COMPOUND CAVEAT — not handled:
//   • Internal sandhi: `tat+tvam → tattvam`. The regex sees `tattvam`
//     as one token; if only `tat` and `tvam` are in the glossary they
//     do not split out. (Splitting would require a sandhi-undo pass
//     against the glossary as a dictionary — substantial follow-up.)
//   • Compound boundaries without hyphens: `sāṅkhyaśāstra` won't match
//     the prefix `sāṅkhya` because `ś` is in the letter class. This
//     is correct: arbitrary prefix matching produces false positives
//     (`saṅghaśakti` ≠ `saṅgha` + `śakti` in general).
//   • Inflected forms: `karmaṇaḥ` against the term `karman` will not
//     match because `karma` is the surface boundary and `ṇaḥ` is in
//     the letter class. Inflected forms must be added as explicit
//     aliases on the canonical entry.
// TODO(sandhi): if/when a sandhi-undo pass is added, run it BEFORE
// this regex on prose text and produce a `<span data-term-resolved>`
// wrapper so the click target stays the surface form.
const IAST_LETTER_CLASS =
  "A-Za-z0-9" +
  "āīūṛṝḷḹṅñṭḍṇśṣṃḥĀĪŪṚṜḶḸṄÑṬḌṆŚṢṂḤ" +
  "ṁṀēōĒŌḻṟṉḺṞṈ";
function buildGlossaryRegex() {
  if (state.glossary.size === 0) return;
  const keys = [...state.glossary.keys()].sort((a, b) => b.length - a.length);
  const escaped = keys.map((k) => k.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  state.glossaryRegex = new RegExp(
    `(?<![${IAST_LETTER_CLASS}])(${escaped.join("|")})(?![${IAST_LETTER_CLASS}])`,
    "g",
  );
}

// Active mobile glossary dock (swipeable bottom dock). Held so a re-tap on a
// new term updates it in place rather than tearing it down and rebuilding —
// avoiding a close→reopen flicker. Null when no dock is open or on desktop.
let activeGlossDock = null;

// Open the glossary popover.
//   • termKey   — surface form the user clicked. If null/undefined, the
//                 popover opens with the search input focused and no term
//                 selected (summoned from the topbar Glossary button).
//   • anchorEl  — element to anchor the popover against on desktop. If
//                 null, the popover is anchored to the topbar Glossary
//                 button (or top-right of the viewport as a last resort).
function openGlossary(termKey, anchorEl, opts) {
  const initialQuery = String((opts && opts.initialQuery) || "").trim();
  const syncGlossaryUrl = (value) => {
    const next = String(value || "").trim();
    setUrlViewState({ g: next || null });
  };
  // If a termKey was passed but is not in the glossary, abort silently
  // (matches the previous behaviour of "click-only" entry points).
  if (termKey != null && !state.glossary.get(termKey)) return;
  // `fromReader` (opened from the Gītā word-card "Explain …" button): the
  // popover must persist until the user explicitly closes it (× / Esc) — no
  // close-on-scroll or click-away — and it parks in the reading column's side
  // margin so it never covers the text being read.
  const fromReader = !!(opts && opts.fromReader);
  const isMobile = window.matchMedia("(max-width: 720px)").matches;
  // Mobile: if the bottom dock is already up, update it in place and expand —
  // no full close→reopen, so tapping a new term while docked never flickers.
  if (isMobile && activeGlossDock && document.body.contains(activeGlossDock.el)) {
    activeGlossDock.show(termKey);
    return;
  }
  // Single-popover discipline: any other open popover (glossary, citation)
  // is dismissed before this one opens.
  popoverManager.closeAll();
  if (termKey || initialQuery) syncGlossaryUrl(termKey || initialQuery);
  // Belt-and-braces cleanup in case a popover failed to register itself.
  document.querySelectorAll(".glossary-popover, .gloss-scrim").forEach((el) => el.remove());
  const pop = document.createElement("div");
  pop.className = "glossary-popover";
  const fallbackAnchor = anchorEl || document.getElementById("glossaryBtn");

  // The popover is rendered in two parts:
  //   • a persistent search row at the top (input + close button)
  //   • a body region that swaps between "term view" (definition + per-school
  //     rows + footnotes) and "search-results view" as the user types.
  // The search-results view is purely transient; clicking a result re-renders
  // the body in "term view" without closing the popover.
  pop.innerHTML = `
    <div class="gp-search-row">
      <svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true"><circle cx="7" cy="7" r="4.5" stroke="currentColor" stroke-width="1.4" fill="none"/><path d="M10.5 10.5L13.5 13.5" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/></svg>
      <input class="gp-search-input" type="search" placeholder="Search names, works and terms…" autocomplete="off" spellcheck="false" aria-label="Search thinkers, works and glossary terms" data-no-drag />
      <button class="gp-close" aria-label="Close" data-no-drag type="button">×</button>
    </div>
    <div class="gp-body"></div>
  `;
  const bodyEl = pop.querySelector(".gp-body");
  const inputEl = pop.querySelector(".gp-search-input");

  // Render the per-term view (definition, per-school rows, framing, footnotes).
  function renderTermView(key) {
    const entry = state.glossary.get(key);
    if (!entry) { bodyEl.innerHTML = ""; return; }
    const v2 = entry.editorial_contract === "v2";
    const legacyVisible = (field) => !v2 || entry.legacy_coverage?.[field]?.status === "retained-below";
    // One footnote counter for the entire body so [1] [2] … is continuous
    // across the invariant definition, per-school rows, and translator note.
    const popCtr = { n: 0 };
    const definitionClaims = ["v1", "v2"].includes(entry.editorial_contract) && Array.isArray(entry.definition_claims)
      ? entry.definition_claims.filter((claim) => claim && claim.status !== "pending-acquisition" && claim.status !== "private-rights-restricted")
      : [];
    const allFootnotes = [];
    const invariantHtml = definitionClaims.length
      ? definitionClaims.map((claim) => {
        const cites = (claim.citations || []).map((cite) => `cite://${cite.replace(/^cite:\/\//, "")}`);
        const citationTail = cites.length ? ` [${cites.join("; ")}]` : "";
        const rendered = numberCitations(md(`${claim.text}${citationTail}`), popCtr);
        allFootnotes.push(...rendered.footnotes);
        return `<p class="gp-claim gp-claim--${escape(claim.claim_kind || "textual")}">${rendered.html}</p>`;
      }).join("")
      : (() => {
        const rendered = numberCitations(md(entry.invariant_definition || ""), popCtr);
        allFootnotes.push(...rendered.footnotes);
        return rendered.html;
      })();
    const expositionSections = entry.editorial_contract === "v2" && Array.isArray(entry.exposition_sections)
      ? entry.exposition_sections : [];
    let expositionHtml = expositionSections.map((section) => {
      const rendered = renderClaimParagraphs(section.claims, popCtr, "gp-exposition-claim");
      allFootnotes.push(...rendered.footnotes);
      if (!rendered.html) return "";
      return `<section class="gp-exposition"><span class="gp-label">${escape(section.title || "Conceptual exposition")}</span>${rendered.html}</section>`;
    }).filter(Boolean).join("");
    if (!expositionHtml && entry.editorial_contract === "v1" && entry.invariant_definition) {
      const rendered = numberCitations(md(entry.invariant_definition), popCtr);
      allFootnotes.push(...rendered.footnotes);
      expositionHtml = `<section class="gp-exposition"><span class="gp-label">Conceptual exposition</span><div>${rendered.html}</div></section>`;
    }
    // Skip placeholder rows (a school where the term doesn't apply, or whose
    // loci we haven't sourced yet) — internal state, not for readers.
    const isPlaceholderDef = (t) => {
      const x = String(t || "").trim();
      return x === "" || x === "NOT-APPLICABLE" || x === "NOT-APPLICABLE." || x === "[NOT YET RETRIEVED]";
    };
    const stripMarker = (t) => String(t || "").replace(/^\[NOT YET RETRIEVED\]\s*/, "");
    const perSchool = (legacyVisible("per_school") ? (entry.per_school || []) : []).filter((s) => !isPlaceholderDef(s.definition)).map((s) => {
      const r = numberCitations(md(stripMarker(s.definition)), popCtr);
      allFootnotes.push(...r.footnotes);
      return `<div class="gp-row"><span class="gp-school">${escape(s.school)}</span><span class="gp-def">${r.html}</span></div>`;
    }).join("");
    const translatorR = legacyVisible("translator_note") && entry.translator_note
      ? numberCitations(md(entry.translator_note), popCtr)
      : { html: "", footnotes: [] };
    allFootnotes.push(...translatorR.footnotes);
    const translatorNote = legacyVisible("translator_note") && entry.translator_note
      ? `<div class="gp-translator"><span class="gp-label">Translator note</span><div>${translatorR.html}</div></div>`
      : "";
    const framing = legacyVisible("school_framing") ? entry.school_framing : null;
    const framingLabel = (() => {
      if (!framing || !framing.framing_status) return "";
      switch (framing.framing_status) {
        case "same_concept_different_aspect": return "Same concept, different aspect";
        case "real_disagreement":              return "Same concept, real disagreement";
        case "different_concepts":             return "Different concepts (homonymy)";
        case "mixed":                          return "Mixed — same concept where noted; real disagreement where noted";
        default: return escape(framing.framing_status);
      }
    })();
    // The public encyclopedia presents ordinary-language school framing. The
    // retired internal register/axis notation remains migration metadata only;
    // it must not leak into a reader's definition.
    const framingBlock = framing
      ? `<div class="gp-framing"><span class="gp-label">School framing</span>
           <div class="gp-framing-status">${framingLabel}</div>
           ${framing.shared_core ? `<div class="gp-shared-core">${md(framing.shared_core)}</div>` : ""}
         </div>`
      : "";
    // Diachronic "Across the texts": earliest attestations and how the term /
    // its imagery developed (Vedic → Upaniṣadic → classical), with verbatim
    // primary text and our own renderings.
    // "Across the texts": an encyclopedic one-paragraph summary of how the term's
    // usage evolved, plus compact citations the reader can look up — NOT the full
    // verses (kept in the data for grounding, but not rendered).
    // A citation chip shows the bare locus only: strip parentheticals and any
    // appended note after a ' ; ' or ' — ' (e.g. "…4.4.7 ; the first hemistich
    // is verbatim identical to…"), which otherwise runs off the popover.
    const cleanCite = (s) => String(s || "")
      .replace(/\s*\([^)]*\)\s*/g, " ")
      .split(/\s+[;—]\s+/)[0]
      .trim();
    const th = legacyVisible("textual_history") ? entry.textual_history : null;
    const cites = (th && th.stages || []).map((s) => cleanCite(s.locus)).filter(Boolean);
    const historyBlock = (th && th.summary)
      ? `<div class="gp-history"><span class="gp-label">Across the texts</span>
           <div class="gp-history-summary">${md(th.summary)}</div>
           ${cites.length ? `<div class="gp-history-cites">${cites.map((c) => `<span class="gp-cite">${escape(c)}</span>`).join("")}</div>` : ""}
         </div>`
      : "";
    // Cognates: compact tags only (Greek/Latin/…), no markdown, no prose.
    const cog = entry.cognates;
    const cogClass = (lang) => {
      const l = String(lang || "").toLowerCase();
      if (l.includes("greek")) return "cog-greek";
      if (l.includes("latin")) return "cog-latin";
      return "cog-other";
    };
    const cognatesBlock = legacyVisible("cognates") && (cog && cog.items && cog.items.length)
      ? `<div class="gp-cognates"><span class="gp-cog-label">Cognates</span> <span class="gp-cog-tags">${cog.items.map((i) => `<span class="gp-cog-tag ${cogClass(i.lang)}">${escape(i.lang)} <i>${escape(i.form)}</i></span>`).join("")}</span></div>`
      : "";
    const footnoteList = renderFootnoteList(allFootnotes);
    // Heading: prefer the surface form the user actually clicked when it
    // differs from the canonical term_iast (alias resolution makes them
    // diverge — e.g. clicking "guṇātīta" used to silently open "guṇa").
    const canonical = entry.term_iast || entry.term_key || key;
    const surface = key;
    const showAlias = String(surface).normalize("NFC") !== String(canonical).normalize("NFC");
    const heading = showAlias
      ? `<div class="gp-eyebrow">Listed under <em>${escape(canonical)}</em></div>
         <div class="gp-term">${escape(surface)}</div>`
      : `<div class="gp-term">${escape(canonical)}</div>`;
    bodyEl.innerHTML = `
      ${heading}
      ${legacyVisible("literal") && entry.literal ? `<div class="gp-literal">Literally: <em>${inlineMarkdown(entry.literal)}</em></div>` : ""}
      ${cognatesBlock}
      <div class="gp-invariant"><span class="gp-label">${definitionClaims.length ? "Reader orientation" : entry.invariant_definition && entry.invariant_definition.toLowerCase().includes("no shared invariant") ? "No invariant" : "Invariant"}</span><div>${invariantHtml}</div></div>
      ${expositionHtml}
      ${v2 && Object.values(entry.legacy_coverage || {}).some((coverage) => coverage?.status === "intentionally-omitted") ? `<details class="gp-source-scope"><summary>Evidence and source note</summary><div>Only the reviewed sections above are public exposition. Earlier supplemental material remains in the editorial record until it has a source packet or an explicit migration decision.</div></details>` : ""}
      ${perSchool ? `<div class="gp-perschool"><span class="gp-label">By school</span>${framingBlock}${perSchool}</div>` : ""}
      ${historyBlock}
      ${translatorNote}
      ${footnoteList}
    `;
  }

  // Render the search-results view inside the body. The first row is
  // highlighted (`is-active`) so Enter opens it.
  let searchRows = [];
  let discoveryStatus = nameIndex ? "ready" : "loading";
  const discoveryNotice = () => discoveryStatus === "loading"
    ? '<p class="gp-search-hint" role="status">Loading names and works…</p>'
    : discoveryStatus === "failed"
      ? '<p class="gp-search-hint" role="status">Names and works could not be loaded. <button type="button" class="name-search-retry">Retry</button></p>' : "";
  function renderResultsView(q, preserveSelection = false) {
    const selected = preserveSelection ? bodyEl.querySelector(".gp-result.is-active") : null;
    const focused = preserveSelection && bodyEl.contains(document.activeElement)
      ? document.activeElement.closest(".gp-result") : null;
    const selectedResult = selected ? searchRows[Number(selected.dataset.resultIndex)] : null;
    const focusedResult = focused ? searchRows[Number(focused.dataset.resultIndex)] : null;
    searchRows = rankSearchResults(q);
    const indexOf = result => result ? searchRows.findIndex(r => r.kind === result.kind && r.key === result.key) : -1;
    const selectedIndex = Math.max(0, indexOf(selectedResult));
    bodyEl.innerHTML = searchRows.length
      ? `<div class="gp-results">${searchRows.map((r, i) => `
        <button class="gp-result${i === selectedIndex ? " is-active" : ""}" data-result-index="${i}" type="button">
          <span class="ts-term">${escape(r.canonical)}</span>
          <span class="ts-gloss">${escape(r.blurb)}${r.literal ? ` · ${escape(r.literal.length > 100 ? r.literal.slice(0, 97) + "…" : r.literal)}` : ""}</span>
          ${r.matchedAlias ? `<span class="ts-match">Matched: ${escape(r.matchedAlias)}</span>` : ""}
        </button>`).join("")}</div>${discoveryNotice()}`
      : `<p class="gp-search-empty">No matches for “${escape(q)}”.</p>${discoveryNotice()}`;
    if (focusedResult) {
      const index = indexOf(focusedResult);
      const target = index >= 0 ? bodyEl.querySelector(`[data-result-index="${index}"]`) : inputEl;
      target?.focus({ preventScroll: true });
    }
  }

  function renderEmptyView() {
    bodyEl.innerHTML = '<p class="gp-search-hint">Search thinkers, works and glossary terms. Diacritics are optional.</p>' + discoveryNotice();
  }

  async function loadDiscovery() {
    discoveryStatus = "loading";
    try {
      await Promise.all([ensureNameIndex(), state.glossary.size ? Promise.resolve() :
        loadJSON("data/manifest.json").then(manifest => {
          if (!manifest) throw new Error("Glossary manifest unavailable");
          return loadSupportData(manifest);
        })]);
      discoveryStatus = "ready";
    } catch (_) { discoveryStatus = "failed"; }
    // A closed/replaced popover cannot regain content or focus after loading.
    if (!pop.isConnected) return;
    if (nameKey(inputEl.value)) renderResultsView(inputEl.value, true);
    else if (!termKey) renderEmptyView();
  }

  // Initial body content.
  if (termKey) renderTermView(termKey);
  else if (initialQuery) {
    inputEl.value = initialQuery;
    renderResultsView(initialQuery);
  } else {
    renderEmptyView();
  }

  loadDiscovery();

  // Search-input handlers. As the user types, the body region becomes the
  // results list; clearing the input restores the previously-selected term
  // (or the empty hint when the popover was summoned with no term).
  inputEl.addEventListener("input", () => {
    const q = inputEl.value;
    if (normalizeDia(q)) syncGlossaryUrl(q);
    else syncGlossaryUrl(termKey || "");
    if (!normalizeDia(q)) {
      if (termKey) renderTermView(termKey);
      else renderEmptyView();
      return;
    }
    renderResultsView(q);
  });
  inputEl.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      e.preventDefault();
      e.stopPropagation();
      closeGloss();
      if (fallbackAnchor?.isConnected) fallbackAnchor.focus();
      return;
    }
    if (e.key !== "ArrowDown" && e.key !== "ArrowUp" && e.key !== "Enter") return;
    const items = bodyEl.querySelectorAll(".gp-result");
    if (!items.length) return;
    let activeIdx = -1;
    items.forEach((el, i) => { if (el.classList.contains("is-active")) activeIdx = i; });
    if (e.key === "Enter") {
      e.preventDefault();
      const target = activeIdx >= 0 ? items[activeIdx] : items[0];
      if (target) target.click();
      return;
    }
    e.preventDefault();
    const nextIdx = e.key === "ArrowDown" ? 0 : items.length - 1;
    items.forEach((el, i) => el.classList.toggle("is-active", i === nextIdx));
    items[nextIdx].focus();
  });
  bodyEl.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      e.preventDefault();
      e.stopPropagation();
      closeGloss();
      if (fallbackAnchor?.isConnected) fallbackAnchor.focus();
      return;
    }
    const current = e.target.closest(".gp-result");
    if (!current || !["ArrowDown", "ArrowUp"].includes(e.key)) return;
    e.preventDefault();
    const items = [...bodyEl.querySelectorAll(".gp-result")];
    const delta = e.key === "ArrowDown" ? 1 : -1;
    const next = (items.indexOf(current) + delta + items.length) % items.length;
    items.forEach((el, i) => el.classList.toggle("is-active", i === next));
    items[next].focus();
  });
  bodyEl.addEventListener("click", async (e) => {
    if (e.target.closest(".name-search-retry")) {
      e.stopPropagation();
      const pending = loadDiscovery();
      if (nameKey(inputEl.value)) renderResultsView(inputEl.value); else renderEmptyView();
      inputEl.focus({ preventScroll: true });
      await pending;
      return;
    }
    const btn = e.target.closest(".gp-result");
    if (!btn) return;
    e.stopPropagation();
    const result = searchRows[Number(btn.dataset.resultIndex)];
    if (!result) return;
    if (result.kind !== "term") {
      closeGloss();
      await openThinker(result.thinkerId);
      if (state.activeId !== result.thinkerId || !panelState.open || panelState.activeTab !== "thinker") return;
      const card = result.workId ? [...detailContent.querySelectorAll(".work-card")]
        .find(el => el.dataset.workId === result.workId) : null;
      const target = card || detailContent.querySelector("h2");
      if (target) {
        target.setAttribute("tabindex", "-1");
        target.scrollIntoView({ block: "start" });
        target.focus({ preventScroll: true });
      }
      return;
    }
    termKey = result.key;
    inputEl.value = "";
    syncGlossaryUrl(termKey);
    renderTermView(termKey);
    inputEl.focus({ preventScroll: true });
  });

  let scrim = null;
  if (isMobile) {
    // ---- Mobile: swipeable, minimizable bottom dock ----
    // The sheet has three states: expanded (full content, light dim behind),
    // minimized (a slim dock pinned at the bottom showing just the search row +
    // current term name, no dim, reading visible above), and closed (gone).
    // Gestures (pointer events, touch + mouse):
    //   • swipe the handle/header DOWN from expanded  → minimize
    //   • swipe DOWN again, or past a large threshold  → close
    //   • swipe the handle/header UP, or TAP the dock  → expand
    //   • the × button or Esc                          → close
    pop.classList.add("gloss-dock");
    const handle = document.createElement("button");
    handle.className = "gp-handle";
    handle.type = "button";
    handle.setAttribute("aria-label", "Drag to minimize or expand the glossary");
    pop.insertBefore(handle, pop.firstChild);

    scrim = document.createElement("div");
    scrim.className = "gloss-scrim";
    document.body.appendChild(scrim);
    document.body.appendChild(pop);
    scrim.addEventListener("click", () => closeGloss());

    let dockState = "expanded";          // "expanded" | "minimized"
    function setDockState(next) {
      dockState = next;
      const min = next === "minimized";
      pop.classList.toggle("is-minimized", min);
      pop.setAttribute("aria-expanded", String(!min));
      scrim.classList.toggle("is-hidden", min);
      // Clear any in-flight drag transform so the CSS resting position wins.
      pop.style.transform = "";
      pop.style.transition = "";
      if (!min) setTimeout(() => { try { inputEl.focus({ preventScroll: true }); } catch (_) {} }, 0);
    }

    // Tap the minimized dock (anywhere outside the search input / close button)
    // to expand it again. Suppressed right after a drag so a minimize gesture's
    // trailing click doesn't immediately re-expand.
    pop.addEventListener("click", (e) => {
      if (suppressClick) { suppressClick = false; return; }
      if (dockState !== "minimized") return;
      if (e.target.closest(".gp-search-input") || e.target.closest(".gp-close")) return;
      setDockState("expanded");
    });

    // Pointer-drag gestures on the handle and the header (handle + search row).
    // Dragging on the scrolling body is left alone so content can scroll.
    const dragZone = [handle, pop.querySelector(".gp-search-row")];
    let dragId = null, startY = 0, lastY = 0, dragging = false, suppressClick = false;
    const MINIMIZE_THRESHOLD = 60;       // px down from expanded to minimize
    const CLOSE_THRESHOLD = 110;         // px down from minimized to close
    const EXPAND_THRESHOLD = 40;         // px up from minimized to expand

    function onPointerDown(e) {
      if (e.target.closest(".gp-search-input") || e.target.closest(".gp-close")) return;
      dragId = e.pointerId; startY = lastY = e.clientY; dragging = true;
      pop.style.transition = "none";
      try { e.currentTarget.setPointerCapture(e.pointerId); } catch (_) {}
    }
    function onPointerMove(e) {
      if (!dragging || e.pointerId !== dragId) return;
      lastY = e.clientY;
      const dy = lastY - startY;
      if (dockState === "expanded") {
        // Follow the finger when pulling down; resist pulling up past the top.
        pop.style.transform = `translateY(${Math.max(0, dy)}px)`;
      } else {
        // Minimized: allow a small downward nudge (toward close) and upward
        // movement is absorbed (expand happens on release).
        pop.style.transform = `translateY(${Math.max(-4, Math.min(dy, CLOSE_THRESHOLD + 30))}px)`;
      }
      e.preventDefault();
    }
    function onPointerUp(e) {
      if (!dragging || e.pointerId !== dragId) return;
      dragging = false; dragId = null;
      const dy = lastY - startY;
      if (Math.abs(dy) > 6) suppressClick = true;   // it was a drag, not a tap
      pop.style.transition = "";
      pop.style.transform = "";
      if (dockState === "expanded") {
        if (dy > MINIMIZE_THRESHOLD) setDockState("minimized");
      } else {
        if (dy > CLOSE_THRESHOLD) closeGloss();
        else if (dy < -EXPAND_THRESHOLD) setDockState("expanded");
      }
    }
    dragZone.forEach((z) => {
      if (!z) return;
      z.addEventListener("pointerdown", onPointerDown);
      z.addEventListener("pointermove", onPointerMove);
      z.addEventListener("pointerup", onPointerUp);
      z.addEventListener("pointercancel", onPointerUp);
    });

    // In-place update for re-taps while docked: swap content, expand smoothly.
    function show(nextKey) {
      if (nextKey != null && !state.glossary.get(nextKey)) return;
      termKey = nextKey;
      inputEl.value = "";
      syncGlossaryUrl(nextKey || "");
      if (nextKey) renderTermView(nextKey); else renderEmptyView();
      pop.scrollTop = 0;
      setDockState("expanded");
    }
    activeGlossDock = { el: pop, show };
    setDockState("expanded");
  } else if (fromReader) {
    // Side-pin into the reading column's margin so the popover never covers
    // the text. Prefer the wider margin; clamp to the viewport.
    document.body.appendChild(pop);
    pop.style.position = "fixed";
    const popW = pop.offsetWidth || 420;
    const popH = pop.offsetHeight || 320;
    const margin = 12;
    const vw = window.innerWidth, vh = window.innerHeight;
    const colEl = document.querySelector(".dp-article-body") || document.getElementById("detailPanel");
    const col = colEl ? colEl.getBoundingClientRect() : null;
    const ar = anchorEl && anchorEl.getBoundingClientRect ? anchorEl.getBoundingClientRect() : null;
    let left;
    if (col && (vw - col.right) >= popW + margin * 2) left = col.right + margin;
    else if (col && col.left >= popW + margin * 2) left = col.left - popW - margin;
    else left = vw - popW - margin;
    left = Math.max(margin, Math.min(left, vw - popW - margin));
    let top = ar ? Math.min(ar.top, vh - popH - margin) : 70;
    top = Math.max(margin, top);
    pop.style.left = left + "px";
    pop.style.top = top + "px";
  } else {
    document.body.appendChild(pop);
    pop.style.position = "fixed";
    if (fallbackAnchor) {
      const r = fallbackAnchor.getBoundingClientRect();
      const popH = pop.offsetHeight || 240;
      const placeBelow = (r.bottom + popH + 8) < window.innerHeight;
      pop.style.top = (placeBelow ? r.bottom + 8 : Math.max(10, r.top - popH - 8)) + "px";
      // Popover width is 420 px (see .glossary-popover in style.css); leave a
      // 10 px gutter so it never clips against the viewport's right edge or
      // is occluded by the detail-pane scrollbar.
      pop.style.left = Math.max(10, Math.min(r.left, window.innerWidth - 430)) + "px";
    } else {
      // No anchor available — pin under the topbar at right edge.
      pop.style.top = "60px";
      pop.style.left = Math.max(10, window.innerWidth - 440) + "px";
    }
  }
  function closeGloss() {
    pop.remove();
    if (scrim) scrim.remove();
    if (activeGlossDock && activeGlossDock.el === pop) activeGlossDock = null;
    syncGlossaryUrl("");
    popoverManager.notifyClosed(closeGloss);
  }
  pop.querySelector(".gp-close").addEventListener("click", closeGloss);
  // The popover is sticky: a click outside it does NOT dismiss it. It stays put
  // until the user explicitly closes it (× button, Esc, or — on the mobile dock —
  // the scrim/swipe-down gesture), so they can read and click around the page
  // (timeline, article text, other terms) while keeping the definition open.
  makePopoverDraggable(pop, { storageKey: "vedanta-gloss-popover-pos" });
  popoverManager.open(closeGloss);

  // When the popover was summoned (no term selected), focus the input so
  // the user can start typing immediately. Defer so the mobile bottom-sheet
  // animation isn't cancelled by the keyboard pop-up.
  if (!termKey) {
    setTimeout(() => inputEl.focus(), 30);
  }
}

// ---------- citation popover (clickable primary-source citations) -----------
async function loadCitationIndex() {
  if (state.citationIndex) return;
  if (!state.citationIndexPromise) {
    state.citationIndexPromise = loadJSON("data/citation_index.json")
      .then((idx) => { if (idx) state.citationIndex = idx; })
      .finally(() => { state.citationIndexPromise = null; });
  }
  await state.citationIndexPromise;
}

function lookupCitationEntry(key) {
  const idx = state.citationIndex;
  if (!idx || !key) return null;
  const direct = idx.entries && idx.entries[key];
  if (direct) return direct;
  const aliasTarget = idx.aliases && idx.aliases[key];
  if (aliasTarget) return idx.entries && idx.entries[aliasTarget];
  return null;
}

// New multilingual witnesses require explicit verification. Legacy Sanskrit
// presentation keeps precedence; an English original is not a translation.
function citationOriginal(entry) {
  if (!entry || entry.verified !== true || entry.sanskrit_iast || entry.source_language === "Sanskrit" || !entry.original_text) return null;
  const language = entry.source_language || "source text";
  return {
    text: entry.romanized_text || entry.original_text,
    label: `Original ${language}${entry.romanized_text ? " (romanized)" : ""}`,
    english: language === "English",
  };
}


// Interpretations are distinct from quotations. Optional metadata is plain text;
// only an explicitly verified entry may supply an interpretive source note.
function renderCitationSourceNotes(entry, surface) {
  if (!entry) return "";
  const panel = surface === "panel";
  const blockClass = panel ? "cpa-en" : "cp-block cp-english";
  const labelClass = panel ? "cpa-translation-label" : "cp-label";
  const block = (label, text) => `<div class="${blockClass}"><span class="${labelClass}">${label}</span><p>${escape(text)}</p></div>`;
  let html = entry.verified === true && entry.evidence_note
    ? block("Interpretive source note", entry.evidence_note)
    : "";
  if (entry.notes) html += block("Witness and scope", entry.notes);
  const sourceUrl = typeof entry.source_url === "string" ? entry.source_url.trim() : "";
  if (/^https?:\/\//i.test(sourceUrl)) {
    try {
      const url = new URL(sourceUrl);
      if (url.protocol === "http:" || url.protocol === "https:") {
        html += `<div class="${blockClass}"><p><a href="${escape(url.href)}" target="_blank" rel="noopener noreferrer">Read source ↗</a></p></div>`;
      }
    } catch (_) { /* Malformed source links are omitted. */ }
  }
  return html;
}

async function openCitationPopover(key, anchorEl, isCurrent = () => true) {
  await loadCitationIndex();
  if (!isCurrent()) return;
  // Single-popover discipline (managed centrally so we don't have to keep
  // every popover's class name in sync here). The belt-and-braces cleanup
  // below catches stragglers if a popover failed to register itself.
  popoverManager.closeAll();
  document.querySelectorAll(".citation-popover, .glossary-popover, .gloss-scrim, .cite-scrim")
    .forEach((el) => el.remove());

  const entry = lookupCitationEntry(key);
  const isMobile = window.matchMedia("(max-width: 720px)").matches;

  // Parse the key for display (thinker / work / locus)
  const parts = key.split("/");
  const tid = parts[0] || "";
  const wid = parts[1] || "";
  const loc = parts.slice(2).join("/");
  const t = state.thinkersById.get(tid);
  const thinkerName = t ? (t.name_iast || t.name) : (entry && entry.author_name) || tid;
  let workTitle = (entry && entry.work_title) || wid;
  if (t) {
    const w = (t.engaged_works || []).find((x) => x.work_id === wid);
    if (w) workTitle = w.title_iast || w.title || wid;
  }

  const pop = document.createElement("div");
  pop.className = "citation-popover";

  let bodyHtml;
  if (entry) {
    const locusDisplay = entry.locus || entry.locus_short || loc;
    const isPending = entry.verified === "pending-acquisition";
    const isUnverified = entry.verified === false;
    const statusBlock = isUnverified
      ? `<div class="cp-block cp-pending"><span class="cp-label">Unverified cited locus</span><p>The Sanskrit passage referenced here was not located in the on-disk source. Locus and attribution are preserved; the passage text is withheld until it can be verified against the primary text.${entry.verification_note ? ` <em>${escape(entry.verification_note)}</em>` : ""}</p></div>`
      : isPending
      ? `<div class="cp-block cp-pending"><span class="cp-label">Pending acquisition</span><p>${entry.pending_target_work
          ? `<em>${escape(entry.pending_target_work)}</em>${entry.pending_target_thinker ? ` (${escape(entry.pending_target_thinker)})` : ""} is not yet in our corpus in clean form.`
          : `The cited work is not yet in our corpus in clean form.`} The claim above relies on this work; its primary text is on the acquisition list. The text shown below is the locus on which it comments, included as context — not itself the attestation.${entry.pending_acquisition_note || entry.verification_note ? ` <em>${escape(entry.pending_acquisition_note || entry.verification_note)}</em>` : ""}</p></div>`
      : "";
    const original = citationOriginal(entry);
    const sk = !isUnverified && entry.sanskrit_iast
      ? `<div class="cp-block cp-sanskrit"><span class="cp-label">${isPending ? "Sanskrit (IAST) — context" : "Verified witness (IAST)"}</span><div class="cp-sk">${mdVerse(entry.sanskrit_iast)}</div></div>`
      : original ? `<div class="cp-block cp-sanskrit"><span class="cp-label">${escape(original.label)}</span><div class="cp-sk">${mdVerse(original.text)}</div></div>` : "";
    const en = !isUnverified && entry.english_close && !original?.english
      ? `<div class="cp-block cp-english"><span class="cp-label">${isPending ? "Literal English — context" : "Literal English rendering"}</span><div class="cp-en">${md(entry.english_close)}</div></div>`
      : "";
    const openWork = t
      ? `<button class="cp-open-thinker" data-thinker-id="${escape(tid)}">Open ${escape(thinkerName)} →</button>`
      : "";
    const hasDossier = state.fullTranslationSet && state.fullTranslationSet.has(`${tid}__${wid}`);
    const openDossier = hasDossier
      ? `<button class="cp-open-dossier" data-work-id="${escape(wid)}" data-thinker-id="${escape(tid)}">Open annotated passage dossier →</button>`
      : "";
    bodyHtml = `
      <div class="cp-header">
        <div class="cp-locus">${escape(locusDisplay)}${isPending ? ` <span class="cp-pending-badge">Pending</span>` : isUnverified ? ` <span class="cp-pending-badge">Unverified</span>` : ""}</div>
        <div class="cp-attrib">${escape(thinkerName)} · <em>${escape(workTitle)}</em></div>
      </div>
      ${statusBlock}
      ${sk}
      ${en}
      ${renderCitationSourceNotes(entry, "popover")}
      <div class="cp-actions">${openDossier}${openWork}</div>
    `;
  } else {
    const openWork = t
      ? `<button class="cp-open-thinker" data-thinker-id="${escape(tid)}">Open ${escape(thinkerName)} →</button>`
      : "";
    bodyHtml = `
      <div class="cp-header">
        <div class="cp-locus">${escape(loc || key)}</div>
        <div class="cp-attrib">${escape(thinkerName)}${workTitle ? ` · <em>${escape(workTitle)}</em>` : ""}</div>
      </div>
      <div class="cp-block cp-pending">
        <p>${citationAbsenceMessage(tid, wid)}</p>
      </div>
      <div class="cp-actions">${openWork}</div>
    `;
  }

  pop.innerHTML = `<button class="cp-close" aria-label="Close" data-no-drag type="button">×</button>${bodyHtml}`;

  let scrim = null;
  if (isMobile) {
    scrim = document.createElement("div");
    scrim.className = "cite-scrim";
    document.body.appendChild(scrim);
    document.body.appendChild(pop);
    scrim.addEventListener("click", () => closeCite());
  } else {
    document.body.appendChild(pop);
    const r = anchorEl.getBoundingClientRect();
    pop.style.position = "fixed";
    const popH = pop.offsetHeight || 280;
    const placeBelow = (r.bottom + popH + 8) < window.innerHeight;
    pop.style.top = (placeBelow ? r.bottom + 8 : Math.max(10, r.top - popH - 8)) + "px";
    pop.style.left = Math.max(10, Math.min(r.left, window.innerWidth - 460)) + "px";
  }

  function closeCite() {
    pop.remove();
    if (scrim) scrim.remove();
    document.removeEventListener("click", outsideClose);
    popoverManager.notifyClosed(closeCite);
  }
  function outsideClose(e) {
    if (!pop.contains(e.target) && e.target !== anchorEl && e.target !== scrim) {
      closeCite();
    }
  }
  pop.querySelector(".cp-close").addEventListener("click", closeCite);
  const openBtn = pop.querySelector(".cp-open-thinker");
  if (openBtn) {
    openBtn.addEventListener("click", () => {
      closeCite();
      openThinker(openBtn.dataset.thinkerId);
    });
  }
  const dossierBtn = pop.querySelector(".cp-open-dossier");
  if (dossierBtn) {
    dossierBtn.addEventListener("click", () => {
      closeCite();
      openReader(dossierBtn.dataset.workId, dossierBtn.dataset.thinkerId);
    });
  }
  setTimeout(() => document.addEventListener("click", outsideClose), 0);
  makePopoverDraggable(pop, { storageKey: "vedanta-cite-popover-pos" });
  popoverManager.open(closeCite);
}

// ---------- Citation tab + Source tab (in the unified panel) -----------
// Tab-shared state: manifest, file cache, active selections.
const sourceTabState = {
  manifestLoaded: false,
  manifest: null,
  fileCache: new Map(), // path -> text
  activeFilePath: null,
  activeCiteKey: null,
};

// Article citations stay beside the reading: standalone articles hide the
// thinker tabs, so replacing their pane would strand the reader in Citation.
// Mobile retains its existing bottom-sheet popover; other desktop routes use
// the citation tab, including route restoration without an anchor.
async function openCitationPanel(key, anchorEl, { direct = false } = {}) {
  // A reference changes the active surface, not the cached article content:
  // supplemental passages may finish while the citation is being inspected.
  const request = ++panelNavigationVersion;
  const isCurrent = () => request === panelNavigationVersion;
  if (!direct && (isPanelMobile() || anchorEl?.closest?.(".dp-article-body"))) {
    return openCitationPopover(key, anchorEl, isCurrent);
  }
  showTab("citation");
  openPanel("citation");
  panelState.loaded.citation = false;
  dpCitationBody.innerHTML = '<p class="dp-loading">Loading citation…</p>';
  await loadCitationIndex();
  if (!isCurrent() || !panelState.open) return;
  sourceTabState.activeCiteKey = key;
  try { localStorage.setItem("vedanta-cite-panel-cite-key", key); } catch (_) {}
  renderCitationTab(key);
  panelState.loaded.citation = true;
  router.push({ kind: "citation", thinkerId: state.activeId || (key.split("/")[0] || ""), citeKey: key });
}

function renderCitationTab(key) {
  const entry = lookupCitationEntry(key);
  const parts = (key || "").split("/");
  const tid = parts[0] || "";
  const wid = parts[1] || "";
  const loc = parts.slice(2).join("/");
  const t = state.thinkersById.get(tid);
  const thinkerName = t ? (t.name_iast || t.name) : (entry && entry.author_name) || tid;
  let workTitle = (entry && entry.work_title) || wid;
  if (t) {
    const w = (t.engaged_works || []).find((x) => x.work_id === wid);
    if (w) workTitle = w.title_iast || w.title || wid;
  }

  const surrounding = collectSurroundingPassages(tid, wid, entry);
  const before = surrounding.before;
  const after = surrounding.after;

  const locusDisplay = entry ? (entry.locus || entry.locus_short || loc) : (loc || key);

  const renderContext = (passages, label) => {
    if (!passages || !passages.length) return "";
    const rows = passages.map((p) => {
      const sk = p.sanskrit_iast
        ? `<div class="ccr-sk">${mdVerse(p.sanskrit_iast)}</div>`
        : "";
      const en = p.english_close
        ? `<div class="ccr-en">${md(p.english_close)}</div>`
        : "";
      return `
        <div class="cite-context-row">
          <div class="ccr-locus">${escape(p.locus_short || p.locus_long || "")}</div>
          ${sk}
          ${en}
        </div>
      `;
    }).join("");
    return `<div class="ccb-context-label">${escape(label)}</div>${rows}`;
  };

  // Honour the audit: entries flagged `verified: false` had their IAST
  // fragment checked against the on-disk source and not found. Entries
  // flagged `verified: "pending-acquisition"` point at a text we do not
  // yet hold on disk (typically: a commentary whose on-disk record only
  // covers the parent text it comments on). In either case we still show
  // the locus + attribution, but suppress the Sanskrit and the close
  // English so an unverified passage can't be mistaken for a quotation.
  const isPending = entry && entry.verified === "pending-acquisition";
  const pendingTargetWork = entry && (entry.pending_target_work || "");
  const pendingTargetThinker = entry && (entry.pending_target_thinker || "");
  const pendingNote = entry && (entry.pending_acquisition_note || entry.verification_note || "");
  const sourceNotes = renderCitationSourceNotes(entry, "panel");
  const original = citationOriginal(entry);
  const anchorHtml = entry
    ? (isPending
        ? `
      <div class="cite-passage-anchor cite-passage-anchor--pending">
        <div class="cpa-locus">Locus · ${escape(entry.locus_short || locusDisplay)}</div>
        <div class="cpa-pending">
          <strong>Pending acquisition</strong>${pendingTargetWork
            ? ` — <em>${escape(pendingTargetWork)}</em>${pendingTargetThinker ? ` (${escape(pendingTargetThinker)})` : ""} is not yet in our corpus in clean form.`
            : "."} The claim above relies on this work; its primary text is on the acquisition list. The cited text shown below is the locus on which it comments, included as context — not itself the attestation.
          ${pendingNote ? `<div class="cpa-note"><em>${escape(pendingNote)}</em></div>` : ""}
        </div>
        ${entry.sanskrit_iast ? `<div class="cpa-sk cpa-sk--context">${mdVerse(entry.sanskrit_iast)}</div>` : ""}
        ${entry.english_close ? `<div class="cpa-en cpa-en--context">${md(entry.english_close)}</div>` : ""}
        ${sourceNotes}
      </div>
    `
        : entry.verified === false
        ? `
      <div class="cite-passage-anchor cite-passage-anchor--unverified">
        <div class="cpa-locus">Unverified cited locus · ${escape(entry.locus_short || locusDisplay)}</div>
        <div class="cpa-pending">
          The Sanskrit passage referenced here was not located in the on-disk
          source by the citation audit. Locus and attribution are preserved;
          the passage text is withheld until it can be verified against the
          primary text. ${entry.verification_note ? `<em>${escape(entry.verification_note)}</em>` : ""}
        </div>
        ${sourceNotes}
      </div>
    `
        : `
      <div class="cite-passage-anchor">
        <div class="cpa-locus">${entry.sanskrit_iast || entry.english_close || original ? "Verified source passage" : "Source locus"} · ${escape(entry.locus_short || locusDisplay)}</div>
        ${entry.sanskrit_iast ? `<div class="cpa-sk">${mdVerse(entry.sanskrit_iast)}</div>` : original ? `<div class="cpa-sk"><span class="cpa-translation-label">${escape(original.label)}</span>${mdVerse(original.text)}</div>` : ""}
        ${entry.english_close && !original?.english ? `<div class="cpa-en"><span class="cpa-translation-label">Literal English rendering</span>${md(entry.english_close)}</div>` : ""}
        ${sourceNotes}
      </div>
    `)
    : `
      <div class="cite-passage-anchor">
        <div class="cpa-locus">Locus · ${escape(locusDisplay)}</div>
        <div class="cpa-pending">${citationAbsenceMessage(tid, wid)}</div>
      </div>
    `;

  const noContextNote = entry && !before.length && !after.length
    ? `<p class="ccb-note">No surrounding key-passages indexed for this work yet.</p>`
    : "";

  const hasDossier = state.fullTranslationSet && state.fullTranslationSet.has(`${tid}__${wid}`);
  const actions = `
    <div class="ccb-actions">
      ${hasDossier ? `<button class="ccb-action" data-act="open-dossier" data-thinker-id="${escape(tid)}" data-work-id="${escape(wid)}">Open annotated passage dossier →</button>` : ""}
      ${t ? `<button class="ccb-action ccb-action--primary" data-act="open-thinker" data-thinker-id="${escape(tid)}">Open ${escape(thinkerName)} →</button>` : ""}
    </div>
  `;

  const pendingBadge = isPending
    ? `<span class="ccb-pending-badge" title="The cited work is not yet on disk; context shown is the locus on which it comments.">Pending acquisition</span>`
    : (entry && entry.verified === false
        ? `<span class="ccb-pending-badge ccb-pending-badge--unverified" title="Passage IAST not located in the on-disk source.">Unverified</span>`
        : "");
  dpCitationBody.innerHTML = `
    <div class="ccb-head">
      <div class="ccb-locus">${escape(locusDisplay)} ${pendingBadge}</div>
      <div class="ccb-attrib">${escape(thinkerName)}${workTitle ? ` · <em>${escape(workTitle)}</em>` : ""}</div>
    </div>
    ${renderContext(before, "Preceding context")}
    ${anchorHtml}
    ${renderContext(after, "Following context")}
    ${noContextNote}
    ${actions}
  `;
  dpCitationBody.scrollTop = 0;

  dpCitationBody.querySelectorAll(".ccb-action").forEach((btn) => {
    btn.addEventListener("click", () => {
      const act = btn.dataset.act;
      if (act === "open-thinker") {
        openThinker(btn.dataset.thinkerId);
      } else if (act === "open-dossier") {
        openReader(btn.dataset.workId, btn.dataset.thinkerId);
      }
    });
  });
}

// Pull preceding/following key_passages from the same thinker+work. The citation
// entry's `source` field points at thinker_jsons/<id>.json#key_passages[N]; we
// use that index when available, else match by locus.
function collectSurroundingPassages(tid, wid, entry) {
  const empty = { before: [], after: [] };
  const t = state.thinkersById.get(tid);
  if (!t || !Array.isArray(t.key_passages)) return empty;
  const sameWork = t.key_passages.filter((p) => p.work_id === wid);
  if (sameWork.length <= 1) return empty;
  let idx = -1;
  if (entry && entry.source) {
    const m = /key_passages\[(\d+)\]/.exec(entry.source);
    if (m) {
      const globalIdx = parseInt(m[1], 10);
      const target = t.key_passages[globalIdx];
      if (target) idx = sameWork.indexOf(target);
    }
  }
  if (idx < 0 && entry) {
    idx = sameWork.findIndex((p) =>
      (p.locus_short && entry.locus_short && p.locus_short === entry.locus_short) ||
      (p.locus_long && entry.locus && p.locus_long === entry.locus));
  }
  if (idx < 0) return empty;
  const N = 2;
  return {
    before: sameWork.slice(Math.max(0, idx - N), idx),
    after:  sameWork.slice(idx + 1, idx + 1 + N),
  };
}

// ---------- Source tab ----------
// The Source tab browses the in-repo primary-text mirror at
// `data/sources/`. The full corpus (~8 GB) lives outside the site repo;
// `scripts/build_site_sources.py` syncs only the files referenced by
// citation_index.json into `site/data/sources/`, and rewrites the manifest
// to reflect what is actually shipped to GitHub Pages. Thus the manifest +
// the fetch path must agree on `data/sources/<path>` (see fetch below).
const SOURCE_FETCH_BASE = "data/sources/";
// Everything the tree offers is served from this site's own origin. There is
// deliberately no raw.githubusercontent.com fallback: it made the reader depend
// on the repository's visibility and on `main` keeping this exact layout. The
// Pages build copies the manifest-listed text sources into the artifact and
// republishes the manifest describing only what it copied
// (.github/workflows/deploy-pages.yml). Page-image PDF scans are listed in the
// on-disk manifest but are never shipped and are not renderable as text.

async function ensureSourceTreeRendered() {
  if (sourceTabState.manifestLoaded) return;
  if (!dpSourceTree) return;
  dpSourceTree.innerHTML = "<p class=\"dp-empty\" style=\"padding:8px 14px\">Loading manifest…</p>";
  const m = await loadJSON("data/primary_text_manifest.json");
  sourceTabState.manifest = m;
  sourceTabState.manifestLoaded = true;
  if (!m || !Array.isArray(m.files) || m.files.length === 0) {
    dpSourceTree.innerHTML = "<p class=\"dp-empty\" style=\"padding:8px 14px\">No primary-text manifest found. Run scripts/build_site_sources.py.</p>";
    return;
  }
  renderSourceTree("");
  try {
    const last = localStorage.getItem("vedanta-cite-panel-source-file");
    if (last && m.files.some((f) => f.path === last)) selectSourceFile(last);
  } catch (_) {}
}

function renderSourceTree(filter) {
  const m = sourceTabState.manifest;
  if (!m || !Array.isArray(m.files)) return;
  const f = (filter || "").trim().toLowerCase();
  const files = f
    ? m.files.filter((fl) =>
        fl.path.toLowerCase().includes(f) ||
        (fl.title || "").toLowerCase().includes(f))
    : m.files;

  const groups = {};
  for (const fl of files) {
    const lang = fl.language || "other";
    const cat = fl.category || "_root";
    if (!groups[lang]) groups[lang] = {};
    if (!groups[lang][cat]) groups[lang][cat] = [];
    groups[lang][cat].push(fl);
  }

  const langOrder = ["sanskrit", "english", "german", "french", "latin", "tibetan"];
  const langs = Object.keys(groups).sort((a, b) => {
    const ai = langOrder.indexOf(a);
    const bi = langOrder.indexOf(b);
    return (ai < 0 ? 99 : ai) - (bi < 0 ? 99 : bi) || a.localeCompare(b);
  });

  const html = langs.map((lang) => {
    const cats = Object.keys(groups[lang]).sort();
    const catCount = cats.reduce((n, c) => n + groups[lang][c].length, 0);
    const catsHtml = cats.map((cat) => {
      const fls = groups[lang][cat].slice().sort((a, b) =>
        (a.title || a.path).localeCompare(b.title || b.path));
      const leaves = fls.map((fl) => {
        const label = fl.title || fl.path.split("/").pop().replace(/\.[^.]+$/, "");
        const isActive = fl.path === sourceTabState.activeFilePath ? " is-active" : "";
        return `<div class="cst-leaf${isActive}" data-path="${escape(fl.path)}" title="${escape(fl.path)}">${escape(label)}</div>`;
      }).join("");
      const catLabel = cat === "_root" ? "(top level)" : cat.replace(/_/g, " ");
      const open = f ? " open" : "";
      return `
        <details class="cst-group"${open}>
          <summary><span class="cst-group-label">${escape(catLabel)}</span><span class="cst-count">${fls.length}</span></summary>
          ${leaves}
        </details>
      `;
    }).join("");
    const open = f ? " open" : (lang === "sanskrit" ? " open" : "");
    return `
      <details class="cst-group"${open}>
        <summary><span class="cst-group-label">${escape(lang)}</span><span class="cst-count">${catCount}</span></summary>
        ${catsHtml}
      </details>
    `;
  }).join("");

  dpSourceTree.innerHTML = html || "<p class=\"dp-empty\" style=\"padding:8px 14px\">No matches.</p>";
  dpSourceTree.querySelectorAll(".cst-leaf").forEach((el) => {
    el.addEventListener("click", () => selectSourceFile(el.dataset.path));
  });
}

let _sourceSearchTimer = null;
if (dpSourceSearch) {
  dpSourceSearch.addEventListener("input", () => {
    clearTimeout(_sourceSearchTimer);
    _sourceSearchTimer = setTimeout(() => renderSourceTree(dpSourceSearch.value), 120);
  });
}

async function selectSourceFile(path) {
  if (!path) return;
  sourceTabState.activeFilePath = path;
  try { localStorage.setItem("vedanta-cite-panel-source-file", path); } catch (_) {}
  dpSourceTree.querySelectorAll(".cst-leaf").forEach((el) => {
    el.classList.toggle("is-active", el.dataset.path === path);
  });
  const meta = (sourceTabState.manifest && sourceTabState.manifest.files || []).find((f) => f.path === path) || {};
  dpSourceViewer.innerHTML = `
    <div class="csv-head">
      <p class="csv-title">${inlineMarkdown(meta.title || path.split("/").pop())}</p>
      <div class="csv-meta">
        <span>${escape(meta.language || "")}</span>
        ${meta.category ? `<span>${escape(meta.category)}</span>` : ""}
        ${meta.edition ? `<span>${escape(meta.edition)}</span>` : ""}
        ${meta.line_count ? `<span>${meta.line_count} lines</span>` : ""}
        ${meta.format ? `<span>${escape(meta.format)}</span>` : ""}
      </div>
    </div>
    <p class="csv-loading">Loading…</p>
  `;
  let text = sourceTabState.fileCache.get(path);
  if (text == null) {
    if (/\.pdf$/i.test(path)) {
      text = "[this witness is a page-image scan, not machine-readable text — it is catalogued here but cannot be displayed in the browser]";
    } else {
      try {
        const r = await fetch(SOURCE_FETCH_BASE + path);
        text = r.ok ? await r.text() : "[failed to load — this source is not part of the published mirror]";
      } catch (_) {
        text = "[failed to load]";
      }
    }
    sourceTabState.fileCache.set(path, text);
  }
  if (sourceTabState.activeFilePath !== path) return;

  // Decide rendering strategy from `format` (set by build_site_sources.py).
  // - markdown    → renderMarkdownFull (sanskrit-aside, GFM tables, headings)
  // - plain-text / text-with-locus-marker → render line-preserving with `# `
  //   headings promoted to <h2>/<h3> so users see styled headings, not raw
  //   `#` characters. We do NOT eat asterisks in plain text: they may be
  //   editorial markup (footnote markers in djvu OCR) the user wants verbatim.
  const fmt = (meta.format || "plain-text");
  const body = document.createElement("div");
  body.className = "csv-body" + (fmt === "markdown" ? " csv-body--md" : " csv-body--pre");
  if (fmt === "markdown") {
    body.innerHTML = renderMarkdownFull(text);
  } else {
    body.innerHTML = renderPlainSourceText(text);
  }
  const loading = dpSourceViewer.querySelector(".csv-loading");
  if (loading) loading.replaceWith(body);
  dpSourceViewer.scrollTop = 0;
  router.push({ kind: "source", thinkerId: state.activeId || "", sourcePath: path });
}

// Render a plain-text source: preserve linebreaks (most files in
// data/sources/ are line-oriented GRETIL verse text or djvu OCR), recognize
// `# Heading` / `## Subheading` lines so they render as styled headings, but
// leave content otherwise verbatim. Group consecutive verse lines into <pre>
// blocks separated by headings so the user can read in chunks.
//
// GRETIL Sanskrit files begin with a boilerplate `# Header` block (license,
// publisher, contribution metadata) before the actual `# Text`. The block
// is useful for provenance but visually overwhelms the reader landing on
// the file. We collapse it into a <details> element so the actual text is
// what the user reads first.
function renderPlainSourceText(text) {
  text = collapseGretilHeader(text || "");
  const lines = text.split(/\r?\n/);
  const out = [];
  let buf = [];
  const flush = () => {
    while (buf.length && !buf[buf.length - 1].trim()) buf.pop();
    if (!buf.length) return;
    out.push(`<pre class="csv-block">${escape(buf.join("\n"))}</pre>`);
    buf = [];
  };
  for (const raw of lines) {
    const line = raw.replace(/\s+$/, "");
    if (line === "@@CSV_GRETIL_HEADER_PLACEHOLDER@@") {
      flush();
      out.push(_pendingGretilHeaderHtml);
      _pendingGretilHeaderHtml = "";
      continue;
    }
    const m = /^(#{1,4})\s+(.+)$/.exec(line);
    if (m) {
      flush();
      const level = Math.min(4, Math.max(2, m[1].length + 1));
      out.push(`<h${level} class="csv-heading">${inlineMarkdown(m[2])}</h${level}>`);
      continue;
    }
    buf.push(line);
  }
  flush();
  return out.join("\n");
}

let _pendingGretilHeaderHtml = "";
function collapseGretilHeader(text) {
  // Match the GRETIL `# Header` block: starts with `# Header` (anywhere in
  // first 400 chars) and ends right before the next top-level `# ` heading.
  const headIdx = text.search(/(^|\n)# Header\s*\n/);
  if (headIdx < 0 || headIdx > 600) return text;
  // Find the end: the next `\n# ` (a top-level heading other than this one).
  const after = text.indexOf("\n# ", headIdx + 8);
  if (after < 0) return text;
  const block = text.slice(headIdx, after).replace(/^\n/, "");
  const before = text.slice(0, headIdx);
  const remainder = text.slice(after + 1); // keep the leading `# ` for the next heading
  _pendingGretilHeaderHtml = `<details class="csv-gretil-header"><summary>GRETIL provenance &amp; license metadata</summary><pre class="csv-block">${escape(block)}</pre></details>`;
  return before + "@@CSV_GRETIL_HEADER_PLACEHOLDER@@\n" + remainder;
}

function guessSourceFileForCitation(thinkerId, workId) {
  const m = sourceTabState.manifest;
  if (!m || !Array.isArray(m.files)) return null;
  const tid = (thinkerId || "").toLowerCase();
  const wid = (workId || "").toLowerCase().replace(/-/g, "_");
  const score = (fl) => {
    const p = fl.path.toLowerCase();
    let s = 0;
    if (tid && p.includes(tid)) s += 3;
    if (wid && p.includes(wid)) s += 5;
    if (fl.language === "sanskrit") s += 1;
    return s;
  };
  let best = null;
  let bestScore = 0;
  for (const fl of m.files) {
    const s = score(fl);
    if (s > bestScore) { bestScore = s; best = fl; }
  }
  return bestScore >= 3 ? best.path : null;
}

// ---------- markdown helpers -----------
function escape(s) {
  if (s == null) return "";
  return String(s).replace(/[&<>"']/g, (c) => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
}

// Convert markdown emphasis to <strong>/<em>/<code> on text that has ALREADY
// been HTML-escaped. Centralizes the asterisk handling that several renderers
// duplicated (md, inlineMarkdown, renderMarkdown, renderMarkdownFull,
// renderMarkdownListBlock) so the boundary rules stay consistent.
//
// Order matters and fixes the long-standing "literal asterisk" leak:
//   1. ***x***  → bold+italic.
//   2. **x**    → bold. The closing `**` carries a `(?!\*)` guard so it does NOT
//      steal the third star of a `…*italic***` run — that star is the nested
//      italic's closing delimiter. Inner italic is converted recursively, so
//      `**plain *nested* end**` and `**end with *italic***` both render with
//      correctly nested tags instead of leaking `**`.
//   3. *x*      → italic. Lookbehind/lookahead forbid whitespace next to the
//      asterisk (so "2 * 3" is left alone) but allow adjacency to punctuation
//      and string boundaries ("*foo*-bar", "(*baz*)").
// Inline code is protected before these passes, so its literal stars cannot
// pair with stars in another code span or in the surrounding prose.
// Unpaired / lone asterisks are deliberately left as literal text.
//
// Pass { underscore: true } to also treat `_x_` as italic (only some surfaces
// authored underscores; keeping it opt-in avoids touching prose like file_names).
function applyEmphasis(out, opts) {
  const codeSpans = [];
  out = out.replace(/`([^`\n]+?)`/g, (_m, body) => {
    codeSpans.push(`<code>${body}</code>`);
    return `\u0001EMPHCODE${codeSpans.length - 1}\u0001`;
  });
  out = out.replace(
    /\*\*\*(?=\S)([\s\S]*?\S)\*\*\*/g,
    (_m, inner) => `<strong><em>${convertItalic(inner)}</em></strong>`,
  );
  out = out.replace(
    /\*\*(?=\S)([\s\S]*?\S)\*\*(?!\*)/g,
    (_m, inner) => `<strong>${convertItalic(inner)}</strong>`,
  );
  out = convertItalic(out);
  if (opts && opts.underscore) {
    out = out.replace(/(^|[\s(\[])_([^_\n\s][^_\n]*?[^_\n\s]|[^_\n\s])_(?=[\s).,!?;:\]]|$)/g, "$1<em>$2</em>");
  }
  out = out.replace(/\u0001EMPHCODE(\d+)\u0001/g, (_m, i) => codeSpans[+i]);
  return out;
}
function convertItalic(out) {
  return out.replace(/\*(?!\s)([^*\n]+?)(?<!\s)\*/g, "<em>$1</em>");
}

// Render a verse-shaped string (e.g. citation_index `sanskrit_iast`): authored
// with newlines for line breaks and sometimes wrapped in a single `*…*` that is
// meant to italicize the whole block across those line breaks. Plain inline
// emphasis can't span `\n`, so handle the whole-block wrapper explicitly, then
// convert any inner inline emphasis, then turn newlines into <br>. Escapes
// first; safe to drop in wherever `escape(x).replace(/\n/g,"<br>")` was used on
// markdown-authored verse text.
function mdVerse(s) {
  if (s == null) return "";
  let out = escape(s).trim();
  out = out.replace(/^\*(?=\S)([\s\S]*?\S)\*$/, (_m, inner) => `<em>${convertItalic(inner)}</em>`);
  out = convertItalic(out);
  return out.replace(/\n/g, "<br>");
}

// Inline-only markdown for short strings (titles, headwords, attributions,
// locus labels). Renders **bold** → <strong>, *italic* → <em>, _italic_ → <em>,
// `code` → <code>. HTML-escapes everything else. No paragraph splitting, no
// block elements, no glossary tagging — keep it cheap and predictable. Use
// for any short string that comes from a JSON manifest authored with markdown
// emphasis (most of them).
function inlineMarkdown(s) {
  if (s == null) return "";
  return applyEmphasis(escape(s), { underscore: true });
}

// Pre-escape pass that rewrites two informal citation idioms into the
// canonical `[X](cite://Y)` form so the downstream URL regex can match them.
//
//   1. Angle-bracketed URLs        → `(<cite://X>)`   → `(cite://X)`
//      (markdown "autolink" punctuation that some authors typed when the URL
//      contains parens or whitespace; the angle brackets serve no purpose
//      here because the renderer already tolerates those characters.)
//   2. Footnote-bracket idiom      → `[[X](cite://Y)]` → `[X](cite://Y)`
//      (and chained variants like `[[X](cite://Y); [W](cite://Z)]`.) The
//      outer brackets become noise once the visible text is replaced by a
//      numbered superscript footnote downstream, so strip them up front.
//
// The transformation runs in source space (before HTML-escaping). It only
// touches text that already contains a `(cite://…)` URL, so non-citation
// prose is never altered.
// A bare citation carries no visible text, so derive a readable one from the
// key itself: cite://nagarjuna/mula-madhyamaka-karika/3.1 → "Mula Madhyamaka
// Karika 3.1". Slugs cannot carry diacritics, so this is a fallback label —
// numberCitations replaces it with a numbered superscript wherever footnotes
// are on, and the footnote row shows the resolved passage.
function citeLabelFromKey(url) {
  const parts = String(url).replace(/^cite:\/\//, "").split("/").filter(Boolean);
  if (!parts.length) return "citation";
  const locus = parts.length > 2 ? parts[parts.length - 1] : "";
  const work = parts.length > 1 ? parts[parts.length - 2] : parts[0];
  const pretty = work.replace(/-/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
  return locus ? `${pretty} ${locus}` : pretty;
}

function normalizeCitationSyntax(s) {
  if (s == null) return s;
  let out = String(s);
  out = out.replace(/\(<\s*(cite:\/\/[^>\n]+?)\s*>\)/g, "($1)");
  out = out.replace(
    /\[((?:\[[^\]]+?\]\(cite:\/\/[^)\n]+\)(?:[;,]?\s*)?)+)\]/g,
    "$1",
  );
  //   3. Bare bracketed citation     → `[cite://X]`  → `[label](cite://X)`
  //      (and chained `[cite://X, cite://Y]`.) This form has no visible text
  //      and no parentheses, so neither the URL regex nor rule 2 matched it —
  //      it reached the reader as literal "[cite://…]" markup. 148 of these
  //      sit in data/glossary alone.
  // Keys may contain spaces (…/mayavada-khandana/Upaniṣad 1.3.10), so the key
  // charset excludes only the separators and the closing bracket.
  out = out.replace(
    /\[((?:cite:\/\/[^\],;]+)(?:\s*[;,]\s*cite:\/\/[^\],;]+)*)\]/g,
    (_m, inner) => inner
      .split(/\s*[;,]\s*/)
      .map((k) => k.trim())
      .filter(Boolean)
      .map((k) => `[${citeLabelFromKey(k)}](${k})`)
      .join(" "),
  );
  return out;
}

function md(s) {
  if (s == null) return "";
  // Normalize the two citation idioms before escaping so the URL regex can be
  // anchored on the literal `(cite://…)`:
  //   • angle-bracketed URLs  → `[X](<cite://…>)`  (markdown autolink form)
  //   • footnote-style outer brackets → `[[X](cite://…)]` (and chained variants)
  // Both forms appear in the on-disk JSON and were rendered as raw markdown
  // before this normalization was added.
  s = normalizeCitationSyntax(s);
  let out = escape(s);
  // Emphasis: bold (incl. nested italic) → italic → code. See applyEmphasis.
  out = applyEmphasis(out);
  // Citation links: [visible](cite://thinker/work/locus). Stash the rendered
  // anchor in a placeholder so the glossary-regex pass below cannot tag tokens
  // inside the href (which would break the markup).
  const citeStash = [];
  out = out.replace(
    /\[([^\]]+?)\]\(cite:\/\/([^)\n]+)\)/g,
    (_m, visible, key) => {
      const i = citeStash.length;
      citeStash.push({ visible, key });
      return `CITE${i}`;
    },
  );
  // glossary tagging — wrap matched terms in clickable spans (after italics so we don't double-wrap inside <em>)
  if (state.glossaryRegex) {
    out = out.replace(state.glossaryRegex, (m, _g, offset, full) => {
      return `<span class="term" data-term="${escape(m)}">${m}</span>`;
    });
  }
  // Re-inflate citation links. The visible text was already HTML-escaped and
  // had italics applied; the key is HTML-safe (no entities expected).
  out = out.replace(/CITE(\d+)/g, (_m, i) => {
    const c = citeStash[+i];
    return `<a href="cite://${c.key}" class="cite-link">${c.visible}</a>`;
  });
  return out;
}

// Post-process rendered HTML: convert in-prose `<a class="cite-link" href="cite://…">…</a>`
// into a bare superscript `<sup class="cite-fn">[N]</sup>` link. The inline
// visible text is DROPPED — the locus information lives in the footnote list
// at the end of the block and in the Citation tab popover, not duplicated
// inline. This produces clean prose like "…against *avidyā*[1], including…"
// rather than "…against *avidyā* (Śruta-Prakāśikā on Śrī-Bhāṣya 1.1.1)[1]…".
//
// If the same cite key recurs in one passage, the same number is reused
// (cf. how scholarly footnotes treat repeated loci). The N counter is local
// to one call — pass a shared counter object across multiple prose blocks
// for continuous numbering across a section. Returns `{ html, footnotes }`
// so the caller can choose where to render the footnote list.
//
// A small grammatical clean-up runs after substitution: when the dropped
// visible text was wrapped in parentheses ("(see [Foo 1.1](cite://...))"),
// the surrounding parens become orphans ("()") — we strip these, along with
// dangling separators that bordered the dropped text.
function numberCitations(html, counter) {
  if (!html) return { html: "", footnotes: [] };
  // KaTeX has nested spans and a literal TeX annotation. Protect the complete
  // renderer-owned region before citation matching and prose cleanup; stopping
  // at the first </span> would leave most of the expression exposed.
  const math = [];
  html = html.replace(/<!--article-math:start-->[\s\S]*?<!--article-math:end-->/g, (fragment) => {
    math.push(fragment);
    return `\u0001CITEMATH${math.length - 1}\u0001`;
  });
  const ctr = counter || { n: 0 };
  const footnotes = [];
  // Track keys already seen in this counter run so repeated cites reuse N.
  const keyToIdx = new Map();
  // Match any `<a … class="cite-link" …>…</a>`. Attribute order is not fixed
  // (md() emits `href` first; renderMarkdownFull may emit the class first).
  let out = html.replace(
    /<a\b([^>]*?\bclass="[^"]*\bcite-link\b[^"]*"[^>]*)>([\s\S]*?)<\/a>/g,
    (m, attrs, visible) => {
      const hrefMatch = /href="cite:\/\/([^"]+)"/.exec(attrs);
      if (!hrefMatch) return m;
      const key = hrefMatch[1];
      let idx = keyToIdx.get(key);
      if (idx == null) {
        ctr.n += 1;
        idx = ctr.n;
        keyToIdx.set(key, idx);
        footnotes.push({ idx, key, visible });
      }
      return `<sup class="cite-fn"><a href="cite://${key}" class="cite-fn-link" data-fn-idx="${idx}" aria-label="Footnote ${idx}">[${idx}]</a></sup>`;
    }
  );
  // Cleanup: many existing prose passages wrapped the (now-empty) inline cite
  // text in editorial parentheses, e.g. "(Śruta-Prakāśikā on [Śrī-Bhāṣya
  // 1.1.1](cite://...), Mahā-Siddhānta)". After dropping the visible text we
  // can be left with patterns like "( <sup>...</sup>, foo)" or "( <sup>...
  // </sup>)". When what remains inside the parens is purely a run of
  // superscript footnotes plus whitespace and short connective separators,
  // collapse to the superscripts alone.
  // Prose cleanup must not alter literal code or diagram alignment.
  out = out.split(/(<pre\b[^>]*>[\s\S]*?<\/pre>|<code\b[^>]*>[\s\S]*?<\/code>)/gi)
    .map((part, index) => {
      if (index % 2) return part;
      let prose = part;
      prose = prose.replace(
        /\(\s*((?:(?:see\s+|cf\.\s*|,\s*|;\s*|and\s+)*<sup class="cite-fn">[\s\S]*?<\/sup>\s*)+)\)/g,
        (_m, inner) => inner.trim(),
      );
      // Collapse orphan separators left adjacent to the superscripts.
      prose = prose.replace(/\(\s*,\s*/g, "(");
      prose = prose.replace(/,\s*\)/g, ")");
      prose = prose.replace(/\(\s*\)/g, "");
      // Tidy double spaces produced by the strip.
      prose = prose.replace(/[ \t]{2,}/g, " ");
      prose = prose.replace(/\s+([,.;:])/g, "$1");
      return prose;
    }).join("");
  out = out.replace(/\u0001CITEMATH(\d+)\u0001/g, (_m, i) => math[+i]);
  return { html: out, footnotes };
}

// Render a tidy footnote list, given the array produced by numberCitations.
// Each row is a numbered locus that links back into the Citation tab.
function footnoteMetadata(key) {
  const text = (value) => typeof value === "string" ? value.trim() : "";
  const parts = key.split("/");
  const tid = parts[0] || "";
  const wid = parts[1] || "";
  const loc = parts.slice(2).join("/");
  const entry = lookupCitationEntry(key);
  const t = state.thinkersById.get(tid);
  const w = t && (t.engaged_works || []).find((x) => x.work_id === wid);
  return {
    thinkerName: text(t && t.name_iast) || text(t && t.name)
      || text(entry && entry.author_name) || tid,
    workTitle: text(w && w.title_iast) || text(w && w.title)
      || text(entry && entry.work_title) || wid,
    locus: text(entry && entry.locus) || text(entry && entry.locus_short) || loc,
  };
}

function renderFootnoteList(footnotes) {
  if (!footnotes || !footnotes.length) return "";
  const rows = footnotes.map((f) => {
    const { thinkerName, workTitle, locus } = footnoteMetadata(f.key);
    return `<li class="cite-fn-row" id="cite-fn-${f.idx}">`
      + `<span class="cite-fn-num">[${f.idx}]</span>`
      + `<span class="cite-fn-body">`
      + `<a href="cite://${f.key}" class="cite-link cite-fn-rowlink">`
      + `<em>${escape(workTitle)}</em> ${escape(locus)}`
      + `</a>`
      + `<span class="cite-fn-attrib"> — ${escape(thinkerName)}</span>`
      + `</span>`
      + `</li>`;
  }).join("");
  return `<div class="cite-fn-wrap">`
    + `<p class="cite-fn-head">Footnotes</p>`
    + `<ol class="cite-fn-list">${rows}</ol>`
    + `</div>`;
}

function renderMarkdownListBlock(block) {
  const lines = block.trim().split("\n");
  if (!lines.length) return block;
  const ordered = /^\s*\d+\.\s+/.test(lines[0]);
  const itemRe = ordered ? /^\s*\d+\.\s+([\s\S]+)$/ : /^\s*[-+*]\s+([\s\S]+)$/;
  const items = [];
  let current = null;
  for (const line of lines) {
    const m = line.match(itemRe);
    if (m) {
      if (current != null) items.push(current.trim());
      current = m[1];
    } else if (current != null) {
      current += " " + line.trim();
    }
  }
  if (current != null) items.push(current.trim());
  if (!items.length) return block;
  const html = items.map((item) => {
    const escaped = applyEmphasis(
      item.replace(/[&<>]/g, (c) => ({"&":"&amp;","<":"&lt;",">":"&gt;"}[c])),
    );
    return `<li>${escaped}</li>`;
  }).join("");
  return ordered ? `<ol>${html}</ol>` : `<ul>${html}</ul>`;
}

function renderMarkdownParagraphs(src) {
  return src
    .split(/\n{2,}/)
    .map((block) => {
      const trimmed = block.trim();
      if (!trimmed) return "";
      if (/^<(?:h[1-6]|blockquote|pre|ul|ol|div\b|table\b|hr\b)/.test(trimmed)) return trimmed;
      // Markdown source is softly wrapped for editing. A single newline is
      // therefore a space in rendered prose; only Markdown's explicit hard
      // breaks (two trailing spaces or a backslash) become <br>.
      const hardBreak = "\u0000MDHARDBREAK\u0000";
      const paragraph = trimmed
        .replace(/[ \t]{2,}\n/g, hardBreak)
        .replace(/\\\n/g, hardBreak)
        .replace(/[ \t]*\n[ \t]*/g, " ")
        .replaceAll(hardBreak, "<br>");
      return `<p>${paragraph}</p>`;
    })
    .filter(Boolean)
    .join("\n");
}

function renderMarkdown(s) {
  const esc = (x) => x.replace(/[&<>]/g, (c) => ({"&":"&amp;","<":"&lt;",">":"&gt;"}[c]));
  let out = esc(s)
    .replace(/^# (.+)$/gm, "<h1>$1</h1>")
    .replace(/^## (.+)$/gm, "<h2>$1</h2>")
    .replace(/^### (.+)$/gm, "<h3>$1</h3>")
    .replace(/^&gt; (.+)$/gm, "<blockquote>$1</blockquote>");
  out = applyEmphasis(out);
  return out
    .replace(/\n\n+/g, "</p><p>")
    .replace(/^/, "<p>") + "</p>";
}

// The active chronology resolver preserves open-ended historical records:
// layout extends them to the current year, but display never fabricates a
// death year. Copyright classification below deliberately reads legacy author
// dates and must not depend on this display preference.
const CURRENT_YEAR = new Date().getFullYear();
function thinkerHigh(t) { return resolveChronology(t).highForLayout; }
function isLiving(t) { return resolveChronology(t).isLiving; }

function formatDates(t, chronology = resolveChronology(t)) {
  if (state.chronologyMode === "traditional") return "";
  if (chronology.publiclySupported === false) return "Sources pending";
  if (chronology.low == null && chronology.high == null) return "";
  const fmt = (y) => y < 0 ? `${-y} BCE` : `${y}`;
  if (chronology.isLiving) return `${fmt(chronology.low)}–`;
  if (chronology.low === chronology.high) return fmt(chronology.low);
  return `${fmt(chronology.low)}–${fmt(chronology.high)}`;
}
function formatDatesLong(t, chronology = resolveChronology(t)) {
  if (chronology.publiclySupported === false) return "Date record pending evidence";
  if (chronology.low == null) return "";
  const lo = chronology.low, hi = chronology.high;
  const fmt = (y) => y < 0 ? `${-y} BCE` : `${y} CE`;
  if (chronology.isLiving) return `${fmt(lo)} – present`;
  return lo === hi ? fmt(lo) : `${fmt(lo)} – ${fmt(hi)}`;
}

function showEmptyState(msg) {
  detailContent.innerHTML = `<h2>Setting up</h2><p>${escape(msg)}</p>`;
  document.body.classList.add("is-detail-open");
}

// ---------- reading mode -----------
function setReadingMode(on, opts = {}) {
  document.body.classList.toggle("is-reading-mode", on);
  // A resized panel stores its grid columns inline. That declaration outranks
  // the reading-mode stylesheet, so it otherwise leaves the article confined
  // to its old side-pane width while the timeline is hidden. Clear it for the
  // duration of reading mode and reapply the saved preference on return.
  if (on) {
    clearDetailPaneWidth();
  } else if (panelState.open) {
    applyDetailPaneWidth();
  } else {
    clearDetailPaneWidth();
  }
  setUrlViewState({ r: on ? "1" : null });
  updateFullscreenControl();
  if (readingModeBtn) {
    const txt = readingModeBtn.querySelector(".btn-text");
    const label = on ? "Back to timeline" : "Reading";
    if (txt) txt.textContent = label;
    else readingModeBtn.textContent = label;
    readingModeBtn.setAttribute("aria-label", on ? "Back to timeline" : "Reading mode");
    readingModeBtn.classList.toggle("is-active", on);
  }
  // Only auto-open a thinker when nothing is already open. If a panel is up
  // (e.g. the Gītā reading in the Article tab), reading mode should just
  // full-screen that — not hijack to a thinker.
  if (on && !opts.skipAutoOpen && !state.activeId && !panelState.open && state.thinkers.length) {
    const sorted = [...state.thinkers].sort((a, b) => {
      const aChronology = resolveChronology(a);
      const bChronology = resolveChronology(b);
      return (aChronology.low + aChronology.highForLayout) / 2
        - (bChronology.low + bChronology.highForLayout) / 2;
    });
    openThinker(sorted[0].id);
  }
}
if (readingModeBtn) {
  readingModeBtn.addEventListener("click", () => {
    const on = !document.body.classList.contains("is-reading-mode");
    setReadingMode(on);
  });
}
let readerControlStatusTimer = 0;
function showReaderControlStatus(message) {
  const status = document.getElementById("dpControlStatus");
  if (!status) return;
  window.clearTimeout(readerControlStatusTimer);
  status.textContent = message;
  status.hidden = false;
  readerControlStatusTimer = window.setTimeout(() => { status.hidden = true; }, 1800);
}

async function copyCurrentViewUrl(url) {
  try {
    if (navigator.clipboard?.writeText) {
      await navigator.clipboard.writeText(url);
      return true;
    }
  } catch (_) { /* Fall through to the older-browser path. */ }
  const input = document.createElement("textarea");
  input.value = url;
  input.setAttribute("readonly", "");
  input.setAttribute("aria-hidden", "true");
  input.style.cssText = "position:fixed;opacity:0;pointer-events:none";
  document.body.append(input);
  input.select();
  let copied = false;
  try { copied = document.execCommand("copy"); } catch (_) {}
  input.remove();
  return copied;
}

function shouldUseNativeShare() {
  if (typeof navigator.share !== "function") return false;
  return window.matchMedia?.("(pointer: coarse)")?.matches
    || window.matchMedia?.("(display-mode: standalone)")?.matches
    || window.matchMedia?.("(display-mode: fullscreen)")?.matches
    || navigator.userAgentData?.mobile === true;
}

const dpShareBtn = document.getElementById("dpShare");
if (dpShareBtn) {
  dpShareBtn.addEventListener("click", async () => {
    const title = dpTabTitle?.textContent || document.title;
    const url = panelState.reading?.shareUrl() || location.href;
    if (shouldUseNativeShare()) {
      try {
        await navigator.share({ title, url });
        return;
      } catch (error) {
        if (error?.name === "AbortError") return;
      }
    }
    showReaderControlStatus(await copyCurrentViewUrl(url) ? "Link copied" : "Could not copy link");
  });
}

const dpFullscreenBtn = document.getElementById("dpFullscreen");
function updateFullscreenControl() {
  if (!dpFullscreenBtn) return;
  const reading = document.body.classList.contains("is-reading-mode");
  const label = reading ? "Exit full screen" : "Enter full screen";
  dpFullscreenBtn.setAttribute("aria-label", label);
  dpFullscreenBtn.title = label;
  dpFullscreenBtn.setAttribute("aria-pressed", String(reading));
}
if (dpFullscreenBtn) {
  updateFullscreenControl();
  dpFullscreenBtn.addEventListener("click", () => {
    setReadingMode(!document.body.classList.contains("is-reading-mode"));
  });
}

// ---------- view toggle (Lanes / Network) -----------
function wireViewToggle() {
  document.querySelectorAll(".view-toggle-btn").forEach((b) => {
    const on = b.dataset.view === state.viewMode;
    b.classList.toggle("is-active", on);
    b.setAttribute("aria-selected", on ? "true" : "false");
    b.addEventListener("click", () => setViewMode(b.dataset.view));
  });
}

// ---------- network legend (school-color key, only in network view) -----------
const networkLegendEl = document.getElementById("networkLegend");
const networkLegendListEl = document.getElementById("networkLegendList");
const networkLegendToggleEl = document.getElementById("networkLegendToggle");

function renderNetworkLegend() {
  if (!networkLegendEl) return;
  if (state.viewMode !== "network") {
    networkLegendEl.hidden = true;
    networkLegendEl.setAttribute("aria-hidden", "true");
    return;
  }
  networkLegendEl.hidden = false;
  networkLegendEl.setAttribute("aria-hidden", "false");

  // Build legend from schools that actually have visible thinkers.
  const present = new Set();
  for (const t of state.thinkers) {
    if (!isThinkerVisible(t)) continue;
    present.add(t.school_color_token || "proto");
  }
  // Stable order: Vedānta first (in LANE_ORDER), then comparators.
  const ordered = LANE_ORDER.filter((tok) => present.has(tok));

  networkLegendListEl.innerHTML = "";
  for (const tok of ordered) {
    const li = document.createElement("li");
    const color = state.schools[tok]?.color_palette?.[2]
               || state.schools[tok]?.color_hex
               || colorFor({ school_color_token: tok }, 2);
    const label = state.schools[tok]?.display_name || LANE_DISPLAY[tok] || tok;
    li.innerHTML = `<span class="swatch" style="background:${color}"></span><span>${escape(label)}</span>`;
    networkLegendListEl.appendChild(li);
  }
}

if (networkLegendToggleEl) {
  networkLegendToggleEl.addEventListener("click", () => {
    const open = networkLegendEl.classList.toggle("is-open");
    networkLegendToggleEl.setAttribute("aria-expanded", open ? "true" : "false");
  });
}

// ---------- filter drawer (school visibility) -----------
const filterBtn = document.getElementById("filterBtn");
const filterDrawer = document.getElementById("filterDrawer");
const filterChipsEl = document.getElementById("filterChips");
const filterSoloPill = document.getElementById("filterSoloPill");

// All toggleable lane keys (Vedānta schools + the comparator group).
function allLaneKeys() {
  const keys = [];
  for (const tok of LANE_ORDER) {
    if (VEDANTA_LANES.has(tok)) keys.push(tok);
  }
  keys.push(COMPARATOR_GROUP_KEY);
  return keys;
}

function laneDisplayLabel(key) {
  if (key === COMPARATOR_GROUP_KEY) return COMPARATOR_GROUP_LABEL;
  return state.schools[key]?.display_name || LANE_DISPLAY[key] || key;
}

// "Solo" = exactly one lane is currently visible. Returns its key, or null.
function currentSoloKey() {
  if (state.visibleLanes.size !== 1) return null;
  const [only] = state.visibleLanes;
  return only;
}

function updateSoloIndicator() {
  if (!filterSoloPill) return;
  const solo = currentSoloKey();
  if (filterBtn) filterBtn.classList.toggle("has-solo", Boolean(solo));
  if (solo) {
    filterSoloPill.hidden = false;
    filterSoloPill.textContent = `Solo: ${laneDisplayLabel(solo)}`;
    filterSoloPill.setAttribute("aria-label", `Showing only ${laneDisplayLabel(solo)}. Click to show all.`);
  } else {
    filterSoloPill.hidden = true;
    filterSoloPill.textContent = "";
  }
}

function renderFilterChips() {
  if (!filterChipsEl) return;
  filterChipsEl.innerHTML = "";
  const thinkerCounts = new Map();
  for (const thinker of state.thinkers) {
    const token = thinker.school_color_token || "proto";
    thinkerCounts.set(token, (thinkerCounts.get(token) || 0) + 1);
  }

  // Preset row (named presets).
  const presets = document.createElement("div");
  presets.className = "filter-chip-row";
  presets.innerHTML = `
    <button class="filter-chip filter-chip--preset" data-preset="vedanta" type="button">Vedānta only</button>
    <button class="filter-chip filter-chip--preset" data-preset="all" type="button">All schools</button>
    <button class="filter-chip filter-chip--preset" data-preset="comparators" type="button">Comparators only</button>
  `;
  filterChipsEl.appendChild(presets);

  // Bulk-action row (deselect/select all). Plain text-buttons, no chip swatches.
  const bulkRow = document.createElement("div");
  bulkRow.className = "filter-chip-row filter-bulk-row";
  bulkRow.innerHTML = `
    <button class="filter-bulk-btn" data-bulk="none" type="button">Deselect all</button>
    <button class="filter-bulk-btn" data-bulk="all" type="button">Select all</button>
  `;
  filterChipsEl.appendChild(bulkRow);

  // Per-school chips: each chip has a main toggle and a small "solo" affordance.
  const chipsRow = document.createElement("div");
  chipsRow.className = "filter-chip-row";
  const makeChip = (key, label, color) => {
    const on = state.visibleLanes.has(key);
    const wrap = document.createElement("span");
    wrap.className = "filter-chip-wrap" + (on ? " is-on" : "");
    // Set the school colour on the wrap so both the toggle and its solo button
    // inherit it (the "on" highlight is the school's own colour).
    wrap.style.setProperty("--chip-color", color);

    const btn = document.createElement("button");
    btn.className = "filter-chip" + (on ? " is-on" : "");
    btn.dataset.lane = key;
    btn.type = "button";
    btn.style.setProperty("--chip-color", color);
    btn.innerHTML = `<span class="chip-swatch"></span><span>${escape(label)}</span><span class="filter-chip-count">${thinkerCounts.get(key) || 0}</span>`;
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      if (state.visibleLanes.has(key)) state.visibleLanes.delete(key);
      else state.visibleLanes.add(key);
      rerender();
    });

    const solo = document.createElement("button");
    solo.className = "filter-chip-solo";
    solo.type = "button";
    solo.dataset.solo = key;
    solo.setAttribute("aria-label", `Show only ${label}`);
    solo.title = `Show only ${label}`;
    solo.textContent = "solo";
    solo.addEventListener("click", (e) => {
      e.stopPropagation();
      state.visibleLanes.clear();
      state.visibleLanes.add(key);
      if (key === COMPARATOR_GROUP_KEY) state.comparatorExpanded = true;
      rerender();
    });

    wrap.appendChild(btn);
    wrap.appendChild(solo);
    return wrap;
  };
  for (const tok of LANE_ORDER) {
    if (!VEDANTA_LANES.has(tok)) continue;
    const label = state.schools[tok]?.display_name || LANE_DISPLAY[tok] || tok;
    const color = state.schools[tok]?.color_palette?.[2] || colorFor({ school_color_token: tok }, 2);
    chipsRow.appendChild(makeChip(tok, label, color));
  }
  filterChipsEl.appendChild(chipsRow);

  const makeComparatorChip = (key) => {
    const label = laneDisplayLabel(key);
    const color = state.schools[key]?.color_palette?.[2] || colorFor({ school_color_token: key }, 2);
    const on = state.comparatorTokens.has(key);
    const btn = document.createElement("button");
    btn.className = "filter-chip" + (on ? " is-on" : "");
    btn.type = "button";
    btn.style.setProperty("--chip-color", color);
    btn.innerHTML = `<span class="chip-swatch"></span><span>${escape(label)}</span><span class="filter-chip-count">${thinkerCounts.get(key) || 0}</span>`;
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      if (state.comparatorTokens.has(key)) state.comparatorTokens.delete(key);
      else state.comparatorTokens.add(key);
      if (state.comparatorTokens.size) state.visibleLanes.add(COMPARATOR_GROUP_KEY);
      else state.visibleLanes.delete(COMPARATOR_GROUP_KEY);
      rerender();
    });
    return btn;
  };
  const comparatorGroups = document.createElement("div");
  comparatorGroups.className = "filter-comparator-groups";
  comparatorGroups.innerHTML = `<p class="filter-group-title">Indic interlocutors</p>`;
  for (const group of COMPARATOR_FILTER_GROUPS) {
    const section = document.createElement("details");
    section.className = "filter-group";
    section.open = group.tokens.some((key) => state.comparatorTokens.has(key));
    const selected = group.tokens.filter((key) => state.comparatorTokens.has(key)).length;
    section.innerHTML = `<summary>${escape(group.label)} <span>${selected}/${group.tokens.length}</span></summary>`;
    const row = document.createElement("div");
    row.className = "filter-chip-row filter-chip-row--nested";
    for (const key of group.tokens) row.appendChild(makeComparatorChip(key));
    section.appendChild(row);
    comparatorGroups.appendChild(section);
  }
  filterChipsEl.appendChild(comparatorGroups);

  // Wire presets.
  filterChipsEl.querySelectorAll("[data-preset]").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      const p = btn.dataset.preset;
      state.visibleLanes.clear();
      if (p === "vedanta") {
        for (const t of VEDANTA_LANES) state.visibleLanes.add(t);
      } else if (p === "comparators") {
        state.visibleLanes.add(COMPARATOR_GROUP_KEY);
        state.comparatorTokens = new Set(COMPARATOR_LANES);
        state.comparatorExpanded = true;
      } else {
        for (const t of VEDANTA_LANES) state.visibleLanes.add(t);
        state.visibleLanes.add(COMPARATOR_GROUP_KEY);
        state.comparatorTokens = new Set(COMPARATOR_LANES);
      }
      rerender();
    });
  });

  // Wire bulk actions.
  filterChipsEl.querySelectorAll("[data-bulk]").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      const action = btn.dataset.bulk;
      state.visibleLanes.clear();
      if (action === "all") {
        for (const k of allLaneKeys()) state.visibleLanes.add(k);
        state.comparatorTokens = new Set(COMPARATOR_LANES);
      }
      rerender();
    });
  });

  updateSoloIndicator();
}

function closeFilterDrawer() {
  if (!filterDrawer) return;
  filterDrawer.classList.remove("is-open");
  filterDrawer.setAttribute("aria-hidden", "true");
  if (filterBtn) filterBtn.classList.remove("is-active");
  popoverManager.notifyClosed(closeFilterDrawer);
}

if (filterBtn) {
  filterBtn.addEventListener("click", (e) => {
    e.stopPropagation();
    const opening = !filterDrawer.classList.contains("is-open");
    if (!opening) {
      closeFilterDrawer();
      return;
    }
    popoverManager.closeAll();
    filterDrawer.classList.add("is-open");
    filterDrawer.setAttribute("aria-hidden", "false");
    filterBtn.classList.add("is-active");
    popoverManager.open(closeFilterDrawer);
  });
  // Stop drawer-internal clicks from bubbling to the document handler. This is
  // load-bearing: chip clicks call rerender(), which rebuilds the chip DOM.
  // By the time the bubbling click reaches `document`, e.target is detached
  // and `filterDrawer.contains(e.target)` is false, so the outside-click
  // branch would otherwise (incorrectly) close the drawer.
  if (filterDrawer) {
    filterDrawer.addEventListener("click", (e) => { e.stopPropagation(); });
  }
  // Close drawer on outside click only.
  document.addEventListener("click", (e) => {
    if (!filterDrawer.classList.contains("is-open")) return;
    if (filterDrawer.contains(e.target) || filterBtn.contains(e.target)) return;
    closeFilterDrawer();
  });
}

// Clicking the solo pill restores the full default selection.
if (filterSoloPill) {
  filterSoloPill.addEventListener("click", (e) => {
    e.stopPropagation();
    state.visibleLanes.clear();
    for (const t of VEDANTA_LANES) state.visibleLanes.add(t);
    state.visibleLanes.add(COMPARATOR_GROUP_KEY);
    state.comparatorTokens = new Set(COMPARATOR_LANES);
    rerender();
  });
}

// ---------- glossary search index -----------
// The search input lives inside the glossary popover itself (see
// openGlossary above). These helpers build and rank the candidate list;
// the popover consumes them through `rankSearchResults`.

// Normalises diacritics so "atman" matches "ātman".
function normalizeDia(s) {
  return String(s || "")
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .toLowerCase();
}

let nameIndex = null;
let nameIndexRequest = null;
let _searchIndex = null;

function installNameIndex(data) {
  if (!Array.isArray(data?.thinkers)) throw new Error("Invalid name index");
  nameIndex = data.thinkers.filter(t => t && t.display !== false && typeof t.id === "string");
  _searchIndex = null;
}

async function ensureNameIndex() {
  if (nameIndex) return;
  if (!nameIndexRequest) {
    nameIndexRequest = loadJSON("data/name_index.json")
      .then(installNameIndex)
      .finally(() => { nameIndexRequest = null; });
  }
  return nameIndexRequest;
}

function buildSearchCandidates() {
  const seen = new Set();
  const out = [];
  for (const [key, entry] of state.glossary) {
    const canonical = entry.term_iast || entry.term_key || key;
    if (seen.has(canonical)) continue;
    seen.add(canonical);
    out.push({ kind: "term", key, canonical, literal: entry.literal || "",
      aliases: entry.aliases || [], blurb: "Glossary term" });
  }
  for (const t of (nameIndex || [])) {
    const canonical = t.name_iast || t.name || t.id;
    const school = schoolNames(t);
    out.push({ kind: "thinker", key: t.id, thinkerId: t.id, canonical,
      aliases: distinctNames([t.name, ...(t.alternate_names || [])], [canonical]),
      keywords: [...school.labels, ...school.aliases, school.classification],
      blurb: `Thinker · ${school.groups.map(group => group.join(" / ")).join(" · ")}` });
    for (const w of (t.engaged_works || [])) {
      const title = w.title_iast || w.title || w.work_id;
      out.push({ kind: "work", key: `${t.id}/${w.work_id}`, thinkerId: t.id, workId: w.work_id,
        canonical: title, aliases: distinctNames([w.title, ...(w.alternate_titles || [])], [title]),
        blurb: `Work · ${canonical}` });
    }
  }
  return out;
}

function ensureSearchIndex() {
  if (!_searchIndex) {
    _searchIndex = buildSearchCandidates().map(c => ({ ...c, norm: nameKey(c.canonical),
      normLiteral: nameKey(c.literal), normAliases: c.aliases.map(nameKey),
      normKeywords: (c.keywords || []).map(nameKey) }));
  }
  return _searchIndex;
}

function rankSearchResults(q) {
  const norm = nameKey(q);
  if (!norm) return [];
  const ranked = [];
  for (const c of ensureSearchIndex()) {
    const exactAlias = c.normAliases.indexOf(norm);
    const partialAlias = c.normAliases.findIndex(a => a.includes(norm));
    const score = c.norm === norm ? 0 : exactAlias >= 0 ? 1 :
      c.norm.startsWith(norm) ? 2 : c.normAliases.some(a => a.startsWith(norm)) ? 3 :
      c.norm.includes(norm) ? 4 : partialAlias >= 0 ? 5 :
      c.normKeywords.some(a => a.includes(norm)) ? 6 : c.normLiteral.includes(norm) ? 7 : -1;
    if (score < 0) continue;
    const alias = exactAlias >= 0 ? c.aliases[exactAlias] : partialAlias >= 0 ? c.aliases[partialAlias] : "";
    ranked.push({ ...c, score, matchedAlias: alias });
  }
  return ranked.sort((a, b) => a.score - b.score || a.canonical.localeCompare(b.canonical)).slice(0, 30);
}

// Topbar Glossary button: open the glossary popover with the search input
// focused and no term selected. The same popover is also opened from any
// inline Sanskrit term (with that term's definition pre-rendered).
const glossaryBtn = document.getElementById("glossaryBtn");
if (glossaryBtn) {
  glossaryBtn.addEventListener("click", (e) => {
    e.stopPropagation();
    openGlossary(null, glossaryBtn);
  });
}

// ---------- theme toggle -----------
// Light / dark theme with localStorage persistence. Initial theme is the
// stored value if any; otherwise the system preference. Applied as a
// `data-theme` attribute on <html> so every CSS rule can branch on it.
const THEME_KEY = "vedanta-theme";
function resolveInitialTheme() {
  try {
    const stored = localStorage.getItem(THEME_KEY);
    if (stored === "dark" || stored === "light") return stored;
  } catch (_) {}
  if (window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches) return "dark";
  return "light";
}
function applyTheme(theme) {
  if (theme === "dark") {
    document.documentElement.setAttribute("data-theme", "dark");
  } else {
    document.documentElement.removeAttribute("data-theme");
  }
}
applyTheme(resolveInitialTheme());

const themeBtn = document.getElementById("themeBtn");
if (themeBtn) {
  themeBtn.addEventListener("click", (e) => {
    e.stopPropagation();
    const current = document.documentElement.getAttribute("data-theme") === "dark" ? "dark" : "light";
    const next = current === "dark" ? "light" : "dark";
    applyTheme(next);
    try { localStorage.setItem(THEME_KEY, next); } catch (_) {}
  });
}

// ---------- about modal -----------
const aboutBtn = document.getElementById("aboutBtn");
const aboutModal = document.getElementById("aboutModal");
const closeAbout = document.getElementById("closeAbout");
function closeAboutModal() {
  aboutModal.classList.remove("is-open");
  aboutModal.setAttribute("aria-hidden", "true");
}
aboutBtn.addEventListener("click", () => {
  popoverManager.closeAll();
  closeArticlesModal();
  aboutModal.classList.add("is-open");
  aboutModal.setAttribute("aria-hidden", "false");
});
closeAbout.addEventListener("click", closeAboutModal);
aboutModal.addEventListener("click", (e) => {
  if (e.target === aboutModal) closeAboutModal();
});

// ---------- articles -----------
const articlesBtn = document.getElementById("articlesBtn");
const articlesModal = document.getElementById("articlesModal");
const closeArticles = document.getElementById("closeArticles");
const articlesList = document.getElementById("articlesList");

function closeArticlesModal() {
  articlesModal.classList.remove("is-open");
  articlesModal.setAttribute("aria-hidden", "true");
}

let articlesManifest = null;

async function ensureArticlesLoaded() {
  if (articlesManifest) return;
  articlesManifest = await loadJSON("data/articles/manifest.json");
  if (!articlesManifest || !articlesManifest.articles) {
    articlesList.innerHTML = "<p class=\"articles-intro\">No articles yet.</p>";
    return;
  }
  articlesList.innerHTML = "";
  // Hide superseded articles (only show the latest of each lineage) and
  // unpublished ones (taken offline; source kept on disk for easy re-publish).
  const visible = articlesManifest.articles.filter((a) => a.status !== "superseded" && a.status !== "unpublished");
  // Five user-facing buckets. Superseded `perspective-investigation` drafts are
  // hidden by the `status === "superseded"` filter above; the kind label is kept
  // on disk for the historical record but does not surface as a section.
  const sectionOrder = ["reading", "perspective", "essay", "comparative", "framework", "methodology", "engagement", "other"];
  const sectionLabels = {
    "reading": "Primary-text readings",
    "perspective": "Perspectives",
    "essay": "Per-thinker engagements",
    "comparative": "Comparative readings",
    "framework": "Frameworks & methodology",
    "methodology": "Frameworks & methodology",
    "engagement": "Text engagements",
    "other": "Other",
  };
  const sectionBlurbs = {
    "reading": "Word-by-word primary-text readings with literal translation, grammar, and commentary.",
    "perspective": "Explicit user-position-driven readings. Flagged with the PERSPECTIVE pill and a reading-discipline preamble.",
    "essay": "Sustained reading-sessions through one thinker's primary corpus, in source language where it matters.",
    "comparative": "Paired analyses across thinkers and schools.",
    "framework": "Methodological documents underwriting the comparative work.",
    "methodology": "Methodological documents underwriting the comparative work.",
    "engagement": "Sustained walk-throughs of one Sanskrit primary work, with locus, IAST, and close English at every load-bearing passage.",
  };
  const groups = {};
  for (const a of visible) {
    const k = sectionOrder.includes(a.kind) ? a.kind : "other";
    (groups[k] = groups[k] || []).push(a);
  }
  // Sections we've already rendered (so collapsed labels like
  // framework / methodology don't print twice).
  const renderedLabels = new Set();
  for (const k of sectionOrder) {
    if (!groups[k] || !groups[k].length) continue;
    const label = sectionLabels[k];
    if (!renderedLabels.has(label)) {
      const head = document.createElement("div");
      head.className = "articles-section-head";
      head.innerHTML = `<p class="articles-section-title">${escape(label)}</p>${sectionBlurbs[k] ? `<p class="articles-section-blurb">${escape(sectionBlurbs[k])}</p>` : ""}`;
      articlesList.appendChild(head);
      renderedLabels.add(label);
    }
    for (const a of groups[k]) {
      const row = document.createElement("div");
      row.className = "article-row";
      row.dataset.slug = a.slug;
      const pillHTML = a.kind === "perspective" ? '<span class="perspective-pill perspective-pill--inline">PERSPECTIVE</span> ' : "";
      const metaBits = [
        a.word_count_approx ? "~" + a.word_count_approx.toLocaleString() + " words" : "",
        a.interactive ? "interactive reading" : "",
        a.date ? escape(a.date) : "",
      ].filter(Boolean).join(" · ");
      row.innerHTML = `
        <p class="article-title">${pillHTML}${md(a.title)}${a.status === "in-progress" ? ' <em style="color:#92400e;font-weight:500">(in progress)</em>' : ""}</p>
        ${a.subtitle ? `<p class="article-subtitle">${md(a.subtitle)}</p>` : ""}
        <p class="article-meta">${metaBits}</p>
      `;
      row.addEventListener("click", () => openArticle(a));
      articlesList.appendChild(row);
    }
  }
}

articlesBtn.addEventListener("click", async () => {
  popoverManager.closeAll();
  closeAboutModal();
  // Raise the chooser before awaiting its manifest. This makes it the active
  // modal immediately, so another topbar surface cannot slip into the loading
  // gap and leave two competing surfaces open.
  articlesModal.classList.add("is-open");
  articlesModal.setAttribute("aria-hidden", "false");
  await ensureArticlesLoaded();
});
closeArticles.addEventListener("click", closeArticlesModal);
articlesModal.addEventListener("click", (e) => {
  if (e.target === articlesModal) closeArticlesModal();
});

// Load a classic script once (idempotent), resolving when ready.
const scriptLoads = new Map();
function loadScriptOnce(src) {
  if (scriptLoads.has(src)) return scriptLoads.get(src);
  const promise = new Promise((resolve, reject) => {
    const s = document.createElement("script");
    s.src = src; s.async = false; s.dataset.dyn = src;
    s.onload = () => resolve();
    s.onerror = () => {
      s.remove();
      scriptLoads.delete(src);
      reject(new Error("failed to load " + src));
    };
    document.head.appendChild(s);
  });
  scriptLoads.set(src, promise);
  return promise;
}

// Escape text and wrap any glossary headword/alias in a clickable .term span
// (the document-level handler opens the glossary popover). Used by the Gītā
// reader for free English text so inserted Sanskrit terms are tappable.
function linkifyGlossaryText(s) {
  let out = escape(s);
  if (state.glossaryRegex) {
    out = out.replace(state.glossaryRegex, (m) => `<span class="term" data-term="${escape(m)}">${m}</span>`);
  }
  return out;
}

// Resolve a word-part form (e.g. "vidheya", "ātman") or a glossaryKey to the
// glossary entry it belongs to, for the reader's word-card "Explain …" buttons.
// Returns { key, iast } (the canonical term to link + its display form) or null.
function gitaGlossaryResolve(form) {
  if (!form) return null;
  const e = state.glossary.get(form) || state.glossary.get(String(form).normalize("NFC"));
  return e ? { key: e.term_key, iast: e.term_iast || e.term_key } : null;
}

// Render the interactive Gītā reading into the Article pane.
// The word-by-word Sanskrit readings. Each declares where its data files live,
// which globals they populate, and the header the Article pane shows. Several
// readings can be open in one session, so the data is handed to GitaReader
// explicitly rather than being read off a single fixed set of globals.
const GITA_READINGS = {
  "gita-sthitaprajna": {
    base: "gita/sthitaprajna/",
    files: ["verses.js", "audio.js", "commentaries.js", "aurobindo.js", "parallels.js"],
    title: "Bhagavad-Gītā 2.54–72",
    blurb: "The <em>sthitaprajña</em> answer — word by word, with the commentators in their own voices.",
    data: () => ({
      verses: window.GITA_VERSES, commentary: window.GITA_COMMENTARY,
      aurobindo: window.GITA_AUROBINDO, parallels: window.GITA_PARALLELS,
      audio: window.GITA_AUDIO,
    }),
  },
  "gita-kama": {
    base: "gita/kama/",
    files: ["verses.js", "audio.js", "commentaries.js", "aurobindo.js", "parallels.js"],
    title: "Bhagavad-Gītā 3.36–43",
    blurb: "Word by word, with the commentators in their own voices.",
    data: () => ({
      verses: window.GITA3_VERSES, commentary: window.GITA3_COMMENTARY,
      aurobindo: window.GITA3_AUROBINDO, parallels: window.GITA3_PARALLELS,
      audio: window.GITA3_AUDIO,
    }),
  },
  "gita-ch5": {
    base: "gita/ch5/",
    files: ["verses.js"],
    title: "Bhagavad-Gītā 5",
    blurb: "The adhyāya entire — the root text, word by word.",
    // Mūla only: no commentary, no recitation. The reader renders without
    // the voice bar and the audio dock when they are absent.
    data: () => ({
      verses: window.CH5_VERSES, commentary: null,
      aurobindo: null, parallels: null, audio: null,
    }),
  },
  "gita-ch12": {
    base: "gita/ch12/",
    files: ["verses.js", "audio.js"],
    title: "Bhagavad-Gītā 12",
    blurb: "The adhyāya entire — the root text, word by word, with recitation.",
    data: () => ({
      verses: window.CH12_VERSES, commentary: null,
      aurobindo: null, parallels: null, audio: window.CH12_AUDIO || null,
    }),
  },
  "yogavasistha-dama": {
    base: "gita/yogavasistha-dama/",
    files: ["verses.js", "apparatus.js", "enhancer.js"],
    title: "The Story of Dāma, Vyāla, and Kaṭa",
    blurb: "<em>Laghu-Yoga-Vāsiṣṭha</em>, Sthiti-prakaraṇa 2.31–86 — Sanskrit from the Paṇaśīkara edition (Bombay, 1933), word by word.",
    data: () => {
      const apparatus = window.YV_DAMA_APPARATUS;
      return {
        verses: window.YVDamaEnhancer.prepare(window.YV_DAMA_VERSES, apparatus.semantic_fields),
        commentary: null, aurobindo: null, parallels: null, audio: null, apparatus,
      };
    },
    afterRender: (root, data) => window.YVDamaEnhancer.afterRender(root, data.verses),
  },
};

const SAHASRANAMA_READING = {
  slug: "vishnu-sahasranama",
  title: "Viṣṇu Sahasranāma",
  blurb: "English definitions and commentary by Swami Chinmayananda, from <em>Thousand Ways to the Transcendental</em>.",
  dataUrl: `gita/vishnu-sahasranama/reader-core.json?v=${DATA_VERSION}`,
  detailsUrl: `gita/vishnu-sahasranama/reader-details.json?v=${DATA_VERSION}`,
};

let panelNavigationVersion = 0;
function showArticleLoadError(request, retry, message = "This reading could not be loaded. Check your connection and try again.") {
  if (!isCurrentArticleLoad(request) || !dpArticleBody) return;
  dpArticleBody.innerHTML = `<article><p role="status">${escape(message)}</p><button type="button" class="read-full-link" data-article-retry>Retry</button></article>`;
  dpArticleBody.querySelector("[data-article-retry]")?.addEventListener("click", retry);
}

function prepareArticle(a) {
  // Articles render in the unified panel's Article tab. The articles
  // chooser modal closes on selection (the user picked one already).
  panelState.reading = null;
  const request = invalidateArticleLoad();
  state.activeId = null;
  panelState.loaded.article = false;
  closeArticlesModal();
  // A standalone article has no thinker context: show only the Article tab.
  applyTabContext("article");
  if (dpReaderMode) {
    dpReaderMode.replaceChildren();
    dpReaderMode.hidden = true;
  }
  // Title for the tab-row (shown in full-screen reading mode); plain text.
  if (dpTabTitle) dpTabTitle.textContent = String(a.title || "").replace(/[*_`\[\]]/g, "");
  if (dpArticleHead) {
    dpArticleHead.hidden = false;
    const pill = a.kind === "perspective"
      ? '<span class="perspective-pill perspective-pill--inline">PERSPECTIVE</span> '
      : "";
    const eyebrowKind = a.kind === "perspective" ? "Perspective" : (a.kind || "Article");
    dpArticleHead.innerHTML = `
      <p class="dp-eyebrow">${escape(eyebrowKind.charAt(0).toUpperCase() + eyebrowKind.slice(1))}</p>
      <p class="dp-title">${pill}${md(a.title)}</p>
      ${a.subtitle ? `<p class="dp-attrib">${md(a.subtitle)}</p>` : ""}
    `;
  }
  if (dpArticleBody) dpArticleBody.innerHTML = "<article><p style=\"color:var(--muted);font-style:italic\">Loading…</p></article>";
  openPanel("article");
  if (a.interactive) setReadingMode(true, { skipAutoOpen: true });

  panelState.articleRoute = { kind: a.kind === "perspective" ? "perspective" : "article", slug: a.slug };
  if (a.section) panelState.articleRoute.section = a.section;
  router.push(panelState.articleRoute, { allowDuringApply: true });
  return request;
}

// Keep the mounted text and its open disclosures while visiting references.
// Keys belong to history entries, not hashes: two visits to the same verse
// can have different scroll offsets. Drop the map when the reader is replaced.
function trackReading(root) {
  const pane = dpArticleBody;
  const title = dpTabTitle?.textContent || "";
  const toc = root.querySelector(".sa-toc");
  const positions = new Map();
  let sequence = 0;
  function mark() {
    const entry = panelState.articleLoadGeneration + ":" + (++sequence);
    history.replaceState({ readingEntry: entry }, "");
    return entry;
  }
  function save(entry) {
    root.cancelAlignment?.();
    const focus = document.activeElement;
    positions.set(entry, {
      scroll: pane.scrollTop, contents: toc?.open,
      focus: root.contains(focus) ? focus : null,
    });
    window.GitaReader?.clearWords();
    popoverManager.closeAll();
  }
  return {
    entry: mark(), away: false,
    leave() {
      save(this.entry);
      this.away = true;
    },
    back() {
      if (!this.away || !location.hash) return false;
      if (history.state?.returnToReading === this.entry) history.back();
      else location.hash = router.serialize(panelState.articleRoute);
      return true;
    },
    resume(route) {
      if (route.kind !== "article" || route.slug !== panelState.articleRoute.slug) return false;
      panelNavigationVersion++;
      if (!this.away) save(this.entry);
      else {
        this.away = false;
        popoverManager.closeAll();
        state.activeId = null;
        applyTabContext("article");
        openPanel("article");
        if (dpTabTitle) dpTabTitle.textContent = title;
        setReadingMode(new URLSearchParams(location.search).get("r") === "1", {skipAutoOpen:true});
        // Finish only the width transition before restoring a nested scroll.
        // Otherwise the browser anchors text at the narrower thinker width.
        for (const animation of stage.getAnimations()) {
          if (animation.transitionProperty === "grid-template-columns") animation.finish();
        }
      }
      panelState.articleRoute = route;
      const saved = positions.get(history.state?.readingEntry);
      if (saved) {
        this.entry = history.state.readingEntry;
        if (toc) toc.open = saved.contents;
        pane.scrollTop = saved.scroll;
        saved.focus?.focus({preventScroll:true});
      } else {
        this.entry = mark();
        root.goToSection?.(route.section);
      }
      return true;
    },
    shareUrl() {
      if (this.away || !root.goToSection) return null;
      const top = pane.getBoundingClientRect().top + 16;
      const current = [...root.querySelectorAll("section[data-locus]")].find(el => {
        const r = el.getBoundingClientRect();
        return r.top <= top && r.bottom > top;
      });
      if (!current) return null;
      const url = new URL(location.href);
      const section = current.closest("[data-part]").dataset.part + "/" + current.dataset.locus;
      url.hash = router.serialize({ ...panelState.articleRoute, section });
      return url.href;
    }
  };
}

async function openArticleBySlug(parsed) {
  // A passage link in the current reading must not discard the article,
  // open footnotes, word cards, or other reader choices and rebuild the DOM.
  if (panelState.reading?.resume(parsed)) return;
  const list = parsed.kind === "perspective"
    ? perspectivesManifest?.perspectives : articlesManifest?.articles;
  const found = parsed.kind === "article"
    ? resolveArticleEntry(list, parsed.slug)
    : list?.find((a) => a.slug === parsed.slug);
  if (found) return openArticle({ ...found, kind: parsed.kind, section: parsed.section });
  if (list) return;
  const request = prepareArticle({ ...parsed, title: "Loading reading…" });
  const navigation = panelNavigationVersion;
  const applyVersion = router._applyVersion;
  try {
    if (parsed.kind === "perspective") await ensurePerspectivesLoaded();
    else await ensureArticlesLoaded();
    if (!isCurrentArticleLoad(request)) return;
    if (navigation !== panelNavigationVersion || applyVersion !== router._applyVersion) {
      showArticleLoadError(request, () => openArticleBySlug(parsed), "Select Retry to finish opening this reading.");
      return;
    }
    const loaded = parsed.kind === "perspective"
      ? perspectivesManifest?.perspectives : articlesManifest?.articles;
    const article = parsed.kind === "article"
      ? resolveArticleEntry(loaded, parsed.slug)
      : loaded?.find((a) => a.slug === parsed.slug);
    if (!article) throw new Error("Reading is not available");
    return openArticle({ ...article, kind: parsed.kind, section: parsed.section });
  } catch (_) {
    showArticleLoadError(request, () => openArticleBySlug(parsed));
  }
}

async function openGitaReading(slug, token, mount) {
  const reading = GITA_READINGS[slug];
  if (!reading) return;
  if (dpTabTitle) dpTabTitle.textContent = reading.title;
  for (const f of reading.files) {
    await loadScriptOnce(`${reading.base}${f}?v=${DATA_VERSION}`);
    if (!isCurrentArticleLoad(token, mount)) return;
  }
  await loadScriptOnce(`assets/gita.js?v=${DATA_VERSION}`);
  if (state.ensureSupport) await state.ensureSupport();
  if (!isCurrentArticleLoad(token, mount)) return;
  if (dpArticleHead) {
    dpArticleHead.hidden = false;
    dpArticleHead.innerHTML = `<p class="dp-eyebrow">Reading</p>
      <p class="dp-title">${reading.title}</p>
      <p class="dp-attrib">${reading.blurb}</p>`;
  }
  if (!window.GitaReader || !mount) throw new Error("Reader unavailable");
  if (window.GitaReader && mount) {
    const readingData = reading.data();
    await window.GitaReader.render(mount, {
      glossaryBase: "data/glossary/", audioBase: reading.base, data: readingData,
      onGlossary: (term, anchor, opts) => openGlossary(term, anchor, opts),
      onThinker: (id) => openThinker(id),
      linkifyGlossary: linkifyGlossaryText, glossaryResolve: gitaGlossaryResolve,
    });
    if (isCurrentArticleLoad(token, mount) && reading.afterRender) reading.afterRender(mount, readingData);
  }

}

async function openSahasranamaReading(token, mount, modeMount) {
  if (dpTabTitle) dpTabTitle.textContent = SAHASRANAMA_READING.title;
  await loadScriptOnce(`assets/gita.js?v=${DATA_VERSION}`);
  if (!isCurrentArticleLoad(token, mount)) return;
  await loadScriptOnce(`assets/sahasranama.js?v=${DATA_VERSION}`);
  if (!isCurrentArticleLoad(token, mount)) return;
  if (dpArticleHead) { dpArticleHead.innerHTML = ""; dpArticleHead.hidden = true; }
  if (!window.SahasranamaReader || !mount) throw new Error("Reader unavailable");
  if (window.SahasranamaReader && mount) {
    if (dpReaderMode) dpReaderMode.hidden = false;
    let completed = false;
    const ownsMount = () => mount.parentNode === dpArticleBody && panelState.open
      && (completed ? panelState.activeTab === "article" : isCurrentArticleLoad(token, mount));
    await window.SahasranamaReader.render(mount, {
      dataUrl: SAHASRANAMA_READING.dataUrl, detailsUrl: SAHASRANAMA_READING.detailsUrl,
      styleUrl: `assets/sahasranama.css?v=${DATA_VERSION}`, modeHost: modeMount,
      isCurrent: ownsMount,
      onThinker: (id) => openThinker(id),
      onGlossary: (term, anchor, opts) => openGlossary(term, anchor, opts),
      linkifyGlossary: linkifyGlossaryText, glossaryResolve: gitaGlossaryResolve,
    });
    completed = isCurrentArticleLoad(token, mount);
  }

}

// Article loading lifecycle: the panel owns the generation and interactive mounts.
// Delayed work may update only its own still-current element. Detaching an old
// interactive mount also isolates writes inside an asynchronous reader engine.
function invalidateArticleLoad() {
  panelState.articleLoadGeneration = (panelState.articleLoadGeneration || 0) + 1;
  panelNavigationVersion += 1;
  window.GitaReader?.clearWords?.();
  window.GitaReader?.stopAudio?.();
  window.SahasranamaReader?.stopAudio?.();
  // Completed tabs retain their content for a return visit. Pending engine
  // mounts must detach because their own awaited work can still write to them.
  if (!panelState.loaded.article) {
    if (panelState.articleMount) panelState.articleMount.remove();
    if (panelState.articleModeMount) panelState.articleModeMount.remove();
  }
  panelState.articleMount = null;
  panelState.articleModeMount = null;
  return panelState.articleLoadGeneration;
}

function isCurrentArticleLoad(token, element) {
  return token === panelState.articleLoadGeneration && panelState.open
    && (!element || element.parentNode === dpArticleBody);
}

function enrichArticleFootnotes(article, footnotes, token) {
  if (!isCurrentArticleLoad(token, article)) return;
  const footer = article.querySelector(".cite-fn-wrap");
  if (footer && document.activeElement && footer.contains(document.activeElement)) return;
  const selection = window.getSelection?.();
  if (footer && selection && !selection.isCollapsed) {
    for (let i = 0; i < selection.rangeCount; i++) {
      if (selection.getRangeAt(i).intersectsNode(footer)) return;
    }
  }
  // Keep reading paragraphs, equation nodes and citation anchors intact.
  for (const f of footnotes) {
    const row = article.querySelector(`#cite-fn-${f.idx}`);
    if (!row) continue;
    const anchor = row.querySelector(".cite-fn-rowlink");
    const title = anchor && anchor.querySelector("em");
    const attribution = row.querySelector(".cite-fn-attrib");
    const { workTitle, locus, thinkerName } = footnoteMetadata(f.key);
    if (title && title.textContent !== workTitle) title.textContent = workTitle;
    if (anchor && anchor.lastChild && anchor.lastChild.nodeValue !== ` ${locus}`) anchor.lastChild.nodeValue = ` ${locus}`;
    if (attribution && attribution.textContent !== ` — ${thinkerName}`) attribution.textContent = ` — ${thinkerName}`;
  }
}

async function openArticle(a) {
  const token = prepareArticle(a);
  try {
    if (a.interactive === SAHASRANAMA_READING.slug || (a.interactive && GITA_READINGS[a.interactive])) {
      const mount = document.createElement("div");
      mount.setAttribute("class", "article-interactive-mount");
      dpArticleBody.replaceChildren(mount);
      panelState.articleMount = mount;
      if (a.interactive === SAHASRANAMA_READING.slug) {
        const modeMount = document.createElement("div");
        modeMount.setAttribute("class", "article-mode-mount");
        if (dpReaderMode) dpReaderMode.replaceChildren(modeMount);
        panelState.articleModeMount = modeMount;
        await openSahasranamaReading(token, mount, modeMount);
      } else {
        await openGitaReading(a.interactive, token, mount);
      }
      if (!isCurrentArticleLoad(token, mount)) return;
      panelState.loaded.article = true;
      if (a.interactive.startsWith("gita-")) {
        dpArticleBody.scrollTop = 0;
        panelState.reading = trackReading(mount);
      }
      return;
    }

    if (a.slug === "shankara-aurobindo") {
      const [study, contents] = await Promise.all([
        import(`./shankara-study.js?v=${DATA_VERSION}`), loadJSON(a.source_doc)
      ]);
      if (!isCurrentArticleLoad(token)) return;
      const [view] = await Promise.all([
        study.prepare(contents, a.section, loadJSON),
        loadScriptOnce(`assets/gita.js?v=${DATA_VERSION}`),
        state.ensureSupport?.()
      ]);
      if (!isCurrentArticleLoad(token)) return;
      study.mount(dpArticleBody, view, renderMarkdownFull, escape, {
        linkifyGlossary: linkifyGlossaryText, glossaryResolve: gitaGlossaryResolve,
        onGlossary: openGlossary, onThinker: openThinker, onSource: openCitationPanel,
        closePreview: () => popoverManager.closeAll(),
      });
      panelState.loaded.article = true;
      panelState.reading = trackReading(dpArticleBody.firstElementChild);
      return;
    }
    const path = a.source_doc || (a.kind === "perspective"
      ? `data/perspectives/source/${a.slug}.md` : `data/articles/source/${a.slug}.md`);
    const r = await fetch(path);
    if (!isCurrentArticleLoad(token)) return;
    if (!r.ok) throw new Error("Article request failed");
    const text = await r.text();
    if (!isCurrentArticleLoad(token)) return;
    if (!dpArticleBody) return;
    // One parse and one numbering pass preserve article-wide repeated citations.
    const articleR = numberCitations(renderMarkdownFull(text), { n: 0 });
    const fnList = renderFootnoteList(articleR.footnotes);
    dpArticleBody.innerHTML = `<article data-article-slug="${escape(a.slug || "")}">${articleR.html}${fnList}</article>`;
    const article = dpArticleBody.firstElementChild;
    dpArticleBody.scrollTop = 0;
    panelState.loaded.article = true;
    // Metadata enriches the complete fallback list without gating readable text.
    if (articleR.footnotes.length && !state.citationIndex) {
      loadCitationIndex().then(() => enrichArticleFootnotes(article, articleR.footnotes, token)).catch(() => {});
    }
    if (a.passages_doc) {
      try {
        const pr = await fetch(a.passages_doc);
        if (!isCurrentArticleLoad(token, article)) return;
        if (!pr.ok) throw new Error("Could not load passages");
        const pd = await pr.json();
        if (!isCurrentArticleLoad(token, article)) return;
        if (!Array.isArray(pd?.passages)) throw new Error("Invalid passages");
        if (pd && Array.isArray(pd.passages)) {
          const included = Array.isArray(pd.includes) ? pd.includes : [];
          const includeData = await Promise.all(included.map(async (path) => {
            const rr = await fetch(path);
            if (!rr.ok) throw new Error("Could not load included passages");
            return rr.json();
          }));
          if (!isCurrentArticleLoad(token, article)) return;
          if (includeData.some((x) => !Array.isArray(x?.passages))) throw new Error("Invalid included passages");
          const allPassages = pd.passages.concat(...includeData.map((x) => x.passages));
          await loadScriptOnce(`assets/gita.js?v=${DATA_VERSION}`);
          if (!isCurrentArticleLoad(token, article)) return;
          if (!window.GitaReader) throw new Error("Reader unavailable");
          window.GitaReader.renderPassages(article, allPassages, {
            glossaryBase: "data/glossary/",
            onGlossary: (term, anchor, opts) => openGlossary(term, anchor, opts),
            onThinker: (id) => openThinker(id),
            linkifyGlossary: linkifyGlossaryText, glossaryResolve: gitaGlossaryResolve,
          });
        }
      } catch (_) {
        if (!isCurrentArticleLoad(token, article)) return;
        const notice = document.createElement("p");
        notice.setAttribute("role", "status");
        notice.textContent = "Some interactive passages could not be loaded. Reopen this reading to try again.";
        article.appendChild(notice);
      }
    }
  } catch (_) {
    showArticleLoadError(token, () => openArticle(a));
  }
}

// Markdown renderer for the article reader. Beyond standard inline markdown +
// GFM tables + fenced code, this renderer:
//  (1) parses the project-local `::: sanskrit-aside` block convention and
//      emits a side-by-side panel that collapses to stacked at <=720 px;
//  (2) tags glossary terms with <span class="term"> so the global delegation
//      handler can open the glossary popover (parity with thinker prose);
//  (3) preserves cite:// links so the citation popover / panel handler fires;
//  (4) typesets explicit \(...\) and \[...\] math with the pinned local KaTeX.
function renderArticleMath(tex, display) {
  const tag = display ? "div" : "span";
  const className = "article-math" + (display ? " article-math--display" : "");
  let content;
  try {
    if (typeof katex === "undefined") throw new Error("Math renderer unavailable");
    content = katex.renderToString(tex, {
      displayMode: display,
      output: "htmlAndMathml",
      throwOnError: false,
      trust: false,
    });
  } catch (_) {
    const literal = display ? `\\[${tex}\\]` : `\\(${tex}\\)`;
    content = `<code class="article-math-fallback">${escape(literal)}</code>`;
  }
  return `<!--article-math:start--><${tag} class="${className}">${content}</${tag}><!--article-math:end-->`;
}

// Code has already been removed. Only explicit, unescaped delimiter pairs
// introduce math: dollars remain prose, and unmatched openers remain visible.
function extractArticleMath(src, math) {
  const escaped = (at) => {
    let slashes = 0;
    for (let i = at - 1; i >= 0 && src[i] === "\\"; i--) slashes++;
    return slashes % 2 === 1;
  };
  let out = "", copied = 0;
  for (let start = 0; start < src.length - 1; start++) {
    if (src[start] !== "\\" || escaped(start)) continue;
    const opener = src[start + 1];
    if (opener !== "(" && opener !== "[") continue;
    const closer = opener === "(" ? ")" : "]";
    let end = start + 2;
    while (end < src.length - 1 && !(src[end] === "\\" && src[end + 1] === closer && !escaped(end))) end++;
    if (end >= src.length - 1) continue;
    const display = opener === "[";
    const token = `\u0001ARTICLEMATH${math.length}\u0001`;
    math.push({ display, html: renderArticleMath(src.slice(start + 2, end).trim(), display) });
    out += src.slice(copied, start) + (display ? `\n\n${token}\n\n` : token);
    copied = end + 2;
    start = copied - 1;
  }
  return out + src.slice(copied);
}

function renderMarkdownFull(src) {
  const esc = (s) => s.replace(/[&<>]/g, (c) => ({"&":"&amp;","<":"&lt;",">":"&gt;"}[c]));
  const gitaPassages = [];
  src = src.replace(/^::: gita-passage ([^\n]+)\n:::\s*$/gm, (_m, id) => {
    const marker = `GITAPASSAGE_${gitaPassages.length}_ENDGITAPASSAGE`;
    gitaPassages.push(id.trim());
    return marker;
  });
  // Sanskrit-aside blocks — extracted before any other processing so the inner
  // panes can be rendered recursively without any of the outer-pass regexes
  // touching them.
  const asides = [];
  // The convention accepts ":::: <lang>" as the label for the left pane.
  // Recognised lang tokens: Sanskrit, Bengali, German, French, Latin, Greek,
  // Pali, Tibetan, Arabic, Hebrew. Anything else is rendered as-is,
  // capitalised.
  src = src.replace(/^::: sanskrit-aside\s*\n([\s\S]*?)\n:::\s*$/gm, (_m, body) => {
    const langMatch = body.match(/^:::: (sanskrit|bengali|german|french|latin|greek|pali|tibetan|arabic|hebrew)\s*\n/i);
    const sourceLang = langMatch ? langMatch[1].toLowerCase() : "sanskrit";
    const skRe = new RegExp(":::: " + sourceLang + "\\s*\\n([\\s\\S]*?)(?=\\n:::: english|\\s*$)", "i");
    const skMatch = body.match(skRe);
    const enMatch = body.match(/:::: english\s*\n([\s\S]*?)$/i);
    const sk = skMatch ? skMatch[1].trim() : "";
    const en = enMatch ? enMatch[1].trim() : "";
    asides.push({ sk, en, sourceLang });
    return `SKASIDE${asides.length - 1}`;
  });
  // Pull out fenced code blocks (preserve verbatim).
  const blocks = [];
  src = src.replace(/```([\s\S]*?)```/g, (_, body) => {
    blocks.push(`<pre><code>${esc(body)}</code></pre>`);
    return `BLOCK${blocks.length-1}`;
  });
  // Inline code must be literal before math, emphasis, links or glossary work.
  // Unlike applyEmphasis's other callers, this source has not been escaped yet.
  const codeSpans = [];
  src = src.replace(/`([^`\n]+?)`/g, (_m, body) => {
    codeSpans.push(`<code>${esc(body)}</code>`);
    return `\u0001ARTICLECODE${codeSpans.length - 1}\u0001`;
  });
  const math = [];
  src = extractArticleMath(src, math);
  // Citation normalization applies to prose, never literal code or TeX.
  src = normalizeCitationSyntax(src);
  // Tables (simple GFM)
  src = src.replace(/((?:^\|.*\|\s*\n)+)/gm, (m) => {
    const rows = m.trim().split("\n").map((r) => r.trim().replace(/^\||\|$/g, "").split("|").map((c) => c.trim()));
    if (rows.length < 2) return m;
    const hasSep = rows[1].every((c) => /^:?-+:?$/.test(c));
    if (!hasSep) return m;
    const head = rows[0];
    const body = rows.slice(2);
    return `<div class="md-table-wrap"><table><thead><tr>${head.map((c) => `<th>${esc(c)}</th>`).join("")}</tr></thead><tbody>${body.map((r) => `<tr>${r.map((c) => `<td>${esc(c)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
  });
  // Thematic breaks and contiguous markdown list blocks.
  src = src.replace(/^(?:-{3,}|\*{3,}|_{3,})\s*$/gm, "<hr>");
  src = src.replace(/((?:^\s*(?:[-+*]|\d+\.)\s+.+(?:\n|$))+)/gm, (m) => renderMarkdownListBlock(m));
  // Stash citation + plain links *before* paragraph-splitting and glossary-
  // tagging, so the tagger cannot touch tokens inside an href or anchor text.
  const citeStash = [];
  src = src.replace(
    /\[([^\]]+?)\]\(cite:\/\/([^)\n]+)\)/g,
    (_m, visible, key) => {
      const i = citeStash.length;
      citeStash.push({ visible, key });
      return `CITESTASH${i}`;
    },
  );
  const linkStash = [];
  src = src.replace(
    /\[([^\]]+?)\]\(([^)\n]+)\)/g,
    (_m, visible, href) => {
      const i = linkStash.length;
      linkStash.push({ visible, href });
      return `LINKSTASH${i}`;
    },
  );
  // Standard markdown
  // A contiguous Markdown blockquote is one quotation, even when it has
  // several physical lines. Rendering every `>` line as its own `<blockquote>`
  // produced a stack of deeply indented strips on narrow screens.
  src = src.replace(/(?:^> .+(?:\n|$))+/gm, (block) => {
    const lines = block.trimEnd().split("\n").map((line) => line.replace(/^>\s?/, ""));
    return `<blockquote>${lines.join("<br>")}</blockquote>`;
  });
  let out = src
    .replace(/^### (.+)$/gm, "<h3>$1</h3>")
    .replace(/^## (.+)$/gm, "<h2>$1</h2>")
    .replace(/^# (.+)$/gm, "<h1>$1</h1>")
    .replace(/^&gt; (.+)$/gm, "<blockquote>$1</blockquote>");
  out = applyEmphasis(out);
  out = renderMarkdownParagraphs(out);
  // Glossary tagging — parity with the thinker-prose md() path. Done
  // after italics so we do not double-wrap inside <em>; before re-inflating
  // the citation/link placeholders so we do not tag inside href text.
  if (state.glossaryRegex) {
    out = out.replace(state.glossaryRegex, (m) => `<span class="term" data-term="${escape(m)}">${m}</span>`);
  }
  // Re-inflate citation + link placeholders.
  out = out.replace(/CITESTASH(\d+)/g, (_m, i) => {
    const c = citeStash[+i];
    return `<a href="cite://${c.key}" class="cite-link">${c.visible}</a>`;
  });
  out = out.replace(/LINKSTASH(\d+)/g, (_m, i) => {
    const l = linkStash[+i];
    return `<a href="${l.href}" target="_blank" rel="noopener">${l.visible}</a>`;
  });
  // Display expressions occupy a whole block. Remove only their temporary
  // paragraph wrapper; an inline expression on its own remains a paragraph.
  out = out.replace(/<p>\s*\u0001ARTICLEMATH(\d+)\u0001\s*<\/p>/g, (whole, i) => (
    math[+i].display ? math[+i].html : whole
  ));
  out = out.replace(/\u0001ARTICLEMATH(\d+)\u0001/g, (_m, i) => math[+i].html);
  out = out.replace(/\u0001ARTICLECODE(\d+)\u0001/g, (_m, i) => codeSpans[+i]);
  // restore code blocks and sanskrit-aside blocks
  out = out.replace(/BLOCK(\d+)/g, (_, i) => blocks[+i]);
  out = out.replace(/SKASIDE(\d+)/g, (_, i) => {
    const a = asides[+i];
    // Recursively render each pane so inline markdown / cite links / glossary
    // tagging work inside the panes.
    const langLabel = a.sourceLang ? a.sourceLang[0].toUpperCase() + a.sourceLang.slice(1) : "Sanskrit";
    return `<div class="sk-aside"><div class="sk-aside-pane sk-aside-sanskrit"><div class="sk-aside-label">${langLabel}</div>${renderMarkdownFull(a.sk)}</div><div class="sk-aside-pane sk-aside-english"><div class="sk-aside-label">English</div>${renderMarkdownFull(a.en)}</div></div>`;
  });
  out = out.replace(/GITAPASSAGE_(\d+)_ENDGITAPASSAGE/g, (_m, i) => `<div data-gita-passage="${escape(gitaPassages[+i])}"></div>`);
  // Don't wrap headings / blockquotes / tables / asides in <p>.
  out = out.replace(/<p>(\s*)(<h[123]|<blockquote|<div class="md-table-wrap"|<table|<pre|<ul|<ol|<div class="sk-aside|<div data-gita-passage|<hr)/g, "$1$2");
  out = out.replace(/(<\/h[123]>|<\/blockquote>|<\/div>|<\/table>|<\/pre>|<\/ul>|<\/ol>|<hr>)(\s*)<\/p>/g, "$1$2");
  return out;
}

// ---------- keyboard nav -----------
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") {
    if (document.querySelector(".wcard:not([hidden])") && window.GitaReader?.clearWords) {
      window.GitaReader.clearWords({returnFocus:true});
      e.preventDefault();
      e.stopImmediatePropagation();
      return;
    }
    if (popoverManager.closeTop()) {
      e.preventDefault();
      e.stopImmediatePropagation();
      return;
    }
    if (articlesModal.classList.contains("is-open")) {
      closeArticlesModal();
    } else if (aboutModal.classList.contains("is-open")) {
      closeAboutModal();
    } else if (document.body.classList.contains("is-reading-mode")) {
      setReadingMode(false);
    } else if (panelState.open) {
      closePanel();
    }
    return;
  }
  if (e.key === "r" && !e.metaKey && !e.ctrlKey && document.activeElement.tagName !== "INPUT" && document.activeElement.tagName !== "TEXTAREA") {
    setReadingMode(!document.body.classList.contains("is-reading-mode"));
    return;
  }
  if ((e.key === "ArrowLeft" || e.key === "ArrowRight") && state.activeId) {
    e.preventDefault();
    navigateByDate(e.key === "ArrowRight" ? 1 : -1);
  }
});

function navigateByDate(dir) {
  const sorted = [...state.thinkers].sort((a, b) => {
    const aChronology = resolveChronology(a);
    const bChronology = resolveChronology(b);
    return (aChronology.low + aChronology.highForLayout) / 2
      - (bChronology.low + bChronology.highForLayout) / 2;
  });
  const idx = sorted.findIndex((t) => t.id === state.activeId);
  if (idx < 0) return;
  const next = sorted[idx + dir];
  if (next) openThinker(next.id);
}

// ---------- responsive: re-render on viewport breakpoint changes -----------
let _lastLaneH = LANE_H;
let _lastRailW = LANE_RAIL_W;
let _resizeTimer = null;
window.addEventListener("resize", () => {
  clearTimeout(_resizeTimer);
  _resizeTimer = setTimeout(() => {
    refreshLayoutConstants();
    if (LANE_H !== _lastLaneH || LANE_RAIL_W !== _lastRailW) {
      _lastLaneH = LANE_H;
      _lastRailW = LANE_RAIL_W;
      renderAll();
    }
  }, 120);
});

// ---------- detail-pane resize handle -----------
// Lets the user drag the left edge of the right-side panel to widen or
// narrow it. The chosen width persists across reloads via localStorage.
// Bounds: [360, viewport - 320 minimum canvas]. The CSS grid template
// falls back to the original clamp when no width is set.
function wireDetailPaneResize() {
  if (!detailPane) return;
  let handle = detailPane.querySelector(".dp-resize-handle");
  if (!handle) {
    handle = document.createElement("div");
    handle.className = "dp-resize-handle";
    handle.setAttribute("role", "separator");
    handle.setAttribute("aria-orientation", "vertical");
    handle.setAttribute("aria-label", "Resize panel");
    handle.tabIndex = -1;
    detailPane.insertBefore(handle, detailPane.firstChild);
  }

  // Drag wiring uses window-level mouse/touch listeners (added only while
  // dragging). This is more robust than pointer-capture, which proved
  // unreliable here — the handle would highlight but never resize.
  let dragging = false;
  let startX = 0;
  let startW = 0;

  const coordX = (e) =>
    (e.clientX != null ? e.clientX
      : (e.touches && e.touches[0] ? e.touches[0].clientX
        : (e.changedTouches && e.changedTouches[0] ? e.changedTouches[0].clientX : 0)));

  // rAF-throttle the grid reflow: each mousemove records a target width, but the
  // costly grid-template-columns write (which reflows the full-width timeline
  // column) runs at most once per animation frame. On Gecko this turns a
  // per-event reflow storm (~60% dropped frames) into one reflow per frame.
  let resizeRaf = 0;
  function flushWidth() {
    resizeRaf = 0;
    applyDetailPaneWidth();
  }
  function onMove(e) {
    if (!dragging) return;
    // Pane grows to the LEFT as the handle moves left.
    detailPaneWidthPx = clampPaneWidth(startW + (startX - coordX(e)));
    if (!resizeRaf) resizeRaf = requestAnimationFrame(flushWidth);
    if (e.cancelable) e.preventDefault();
  }
  function onUp() {
    if (!dragging) return;
    dragging = false;
    if (resizeRaf) { cancelAnimationFrame(resizeRaf); resizeRaf = 0; }
    applyDetailPaneWidth();
    handle.classList.remove("is-dragging");
    document.body.classList.remove("is-resizing-pane");
    window.removeEventListener("mousemove", onMove);
    window.removeEventListener("mouseup", onUp);
    window.removeEventListener("touchmove", onMove);
    window.removeEventListener("touchend", onUp);
    window.removeEventListener("touchcancel", onUp);
    try { localStorage.setItem("dp-width-px", String(Math.round(detailPaneWidthPx))); } catch (_) {}
  }
  function onDown(e) {
    dragging = true;
    startX = coordX(e);
    startW = detailPane.getBoundingClientRect().width;
    handle.classList.add("is-dragging");
    document.body.classList.add("is-resizing-pane");
    window.addEventListener("mousemove", onMove);
    window.addEventListener("mouseup", onUp);
    window.addEventListener("touchmove", onMove, { passive: false });
    window.addEventListener("touchend", onUp);
    window.addEventListener("touchcancel", onUp);
    e.preventDefault();
    e.stopPropagation();
  }
  handle.addEventListener("mousedown", onDown);
  handle.addEventListener("touchstart", onDown, { passive: false });

  // Re-clamp the chosen width to the new viewport (the panel is only sized
  // while open; closed, the stylesheet governs the collapsed column).
  window.addEventListener("resize", () => {
    if (panelState.open) applyDetailPaneWidth();
  });
}

// ---------- boot -----------
restorePwaRoute();
loadAll().then(() => {
  refreshLayoutConstants();
  _lastLaneH = LANE_H;
  _lastRailW = LANE_RAIL_W;
  wirePanZoom();
  wireViewToggle();
  wireDetailPaneResize();
  // Deep-link / reload / share: apply any hash present at boot.
  const initialParsed = router.parse(location.hash);
  if (initialParsed) router.apply(initialParsed);
  applyUrlViewState();
});
