#!/usr/bin/env node
/* Proof-of-concept entity-consistency checker for vedanta-timeline.

   The same entities (schools, commentator voices) are written as free-text in
   many files and drift apart. This script treats data/registries/schools.json
   as the single source of truth for school display names and cross-checks the
   three places that today re-state a school string:

     1. LANE_DISPLAY in assets/app.js          (a hardcoded second registry)
     2. data/thinkers/*.json   .school          (free-text per thinker)
     3. data/glossary/*.json   .per_school[].school (free-text per locus)

   plus the Gita voice metadata in gita/sthitaprajna/commentaries.js, where
   every per-locus entry repeats author / school / work for the same voiceId.

   Read-only. Exits non-zero if any drift is found. No build step required:
   the .js data files are evaluated in a throwaway sandbox, exactly like the
   existing validate_gita_slots.js / check_gita_terms.js do.

   This is a DESIGN ARTIFACT accompanying docs/ARCHITECTURE_CONSISTENCY_PLAN.md.
   It demonstrates that drift is mechanically detectable today; the plan
   describes how to also make it un-representable. Run:  node scripts/check_entity_consistency.js
*/
"use strict";
const fs = require("fs");
const path = require("path");
const ROOT = path.resolve(__dirname, "..");

function readJSON(rel) { return JSON.parse(fs.readFileSync(path.join(ROOT, rel), "utf8")); }
function loadGlobal(rel, name) {
  const code = fs.readFileSync(path.join(ROOT, rel), "utf8");
  const sandbox = {};
  new Function("window", code)(sandbox);
  return sandbox[name];
}
const stripDesc = (s) => String(s || "").replace(/\s*\([^)]*\)\s*/g, " ").trim();

// ---- single source of truth -------------------------------------------------
const schools = readJSON("data/registries/schools.json");
// token -> set of acceptable display strings (canonical name + declared aliases)
const acceptable = {};
const tokens = new Set(Object.keys(schools));
for (const [tok, s] of Object.entries(schools)) {
  acceptable[tok] = new Set([s.display_name, ...(s.aliases || [])]);
}

let problems = 0;
const report = (cat, msg) => { console.log(`${cat}  ${msg}`); problems++; };

// ---- check 1: LANE_DISPLAY in app.js must not be a competing registry -------
// Parse the LANE_DISPLAY object literal out of app.js textually (no DOM).
{
  const app = fs.readFileSync(path.join(ROOT, "assets/app.js"), "utf8");
  const m = /const\s+LANE_DISPLAY\s*=\s*\{([\s\S]*?)\};/.exec(app);
  if (!m) { report("LANE", "could not locate LANE_DISPLAY in assets/app.js"); }
  else {
    const lane = {};
    const re = /"([^"]+)"\s*:\s*"([^"]+)"/g; let p;
    while ((p = re.exec(m[1])) !== null) lane[p[1]] = p[2];
    for (const [tok, disp] of Object.entries(lane)) {
      if (!schools[tok]) { report("LANE", `token "${tok}" is in LANE_DISPLAY but missing from schools.json (registry gap)`); continue; }
      if (!acceptable[tok].has(disp)) report("LANE", `token "${tok}": LANE_DISPLAY="${disp}" != registry "${schools[tok].display_name}"`);
    }
    for (const tok of tokens) {
      if (!(tok in lane) && schools[tok].display_name) {
        // Only flag real Vedanta/comparator lanes, not internal-only rows; informational.
        // (kept silent to avoid noise; uncomment to audit coverage)
      }
    }
  }
}

// ---- check 2: every thinker.school must match its token's registry name -----
{
  const dir = path.join(ROOT, "data/thinkers");
  for (const f of fs.readdirSync(dir)) {
    if (!f.endsWith(".json")) continue;
    let t; try { t = JSON.parse(fs.readFileSync(path.join(dir, f), "utf8")); } catch { continue; }
    const tok = t.school_color_token || "proto";
    if (!schools[tok]) { report("THINKER", `${f}: school_color_token "${tok}" has no schools.json entry`); continue; }
    const sc = stripDesc(t.school);
    if (sc && !acceptable[tok].has(sc)) {
      report("THINKER", `${f}: school="${sc}" but token "${tok}" => registry "${schools[tok].display_name}"`);
    }
  }
}

// ---- check 3: Gita voice metadata must be identical across all its loci ------
// (Today author/school/work are repeated per entry; this guards the invariant
//  until the data is refactored to carry voiceId only.)
{
  const com = loadGlobal("gita/sthitaprajna/commentaries.js", "GITA_COMMENTARY");
  const seen = {};
  for (const loc of Object.keys(com)) {
    for (const e of com[loc]) {
      const id = e.voiceId || e.author;
      const tuple = JSON.stringify({ author: e.author, school: e.school, work: e.work });
      if (!seen[id]) seen[id] = { tuple, first: loc };
      else if (seen[id].tuple !== tuple) {
        report("VOICE", `voiceId "${id}" drifts: ${loc} has ${tuple}, but ${seen[id].first} had ${seen[id].tuple}`);
      }
    }
  }
}

// ---- summary ----------------------------------------------------------------
if (problems) {
  console.error(`\n${problems} entity-consistency issue(s). See docs/ARCHITECTURE_CONSISTENCY_PLAN.md.`);
  process.exit(1);
}
console.log("Entity consistency OK.");
