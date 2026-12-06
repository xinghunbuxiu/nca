#!/usr/bin/env node
// Independent Node verifier for the synthetic P1 fixture corpus.
// JavaScript string indices are UTF-16; offsets are converted to Unicode code points.
import fs from "node:fs";
import crypto from "node:crypto";

const path = process.argv[2] ?? "experiments/NCA-3.0-LEXICON-02/fixtures/segmentation11/NCA-SEG11-P1-SYNTHETIC-01.json";
const fail = message => { throw new Error(message); };
const digest = value => crypto.createHash("sha256").update(value, "utf8").digest("hex");
const cpOffset = (text, utf16Index) => Array.from(text.slice(0, utf16Index)).length;
const allOccurrences = (source, excerpt) => {
  const out = [];
  let from = 0;
  while (true) {
    const at = source.indexOf(excerpt, from);
    if (at < 0) return out;
    out.push(cpOffset(source, at));
    from = at + 1;
  }
};
const data = JSON.parse(fs.readFileSync(path, "utf8"));
if (data.evidence_class !== "SYNTHETIC_FIXTURE") fail("wrong evidence class");
if (data.offset_unit !== "UNICODE_CODE_POINT") fail("wrong offset unit");
for (const item of data.items) {
  const raw = Buffer.from(item.source_text, "utf8");
  if (digest(raw.toString("utf8")) !== item.raw_source_sha256) fail(item.item_id + ": raw digest mismatch");
  if (digest(item.source_text) !== item.decoded_text_sha256) fail(item.item_id + ": decoded digest mismatch");
  if (digest(item.excerpt_text) !== item.excerpt_sha256) fail(item.item_id + ": excerpt digest mismatch");
  const offsets = allOccurrences(item.source_text, item.excerpt_text);
  if (JSON.stringify(offsets) !== JSON.stringify(item.expected_codepoint_offsets)) fail(item.item_id + ": offsets mismatch");
  const cls = offsets.length === 0 ? "absent" : offsets.length === 1 ? "unique" : "repeated";
  if (cls !== item.occurrence_class) fail(item.item_id + ": class mismatch");
  for (const start of offsets) {
    const points = Array.from(item.source_text);
    const excerpt = points.slice(start, start + Array.from(item.excerpt_text).length).join("");
    if (excerpt !== item.excerpt_text) fail(item.item_id + ": span slice mismatch");
  }
}
console.log(JSON.stringify({status:"PASS",items:data.items.length,validator:"independent-node-codepoint",claim_scope:data.claim_scope}));
