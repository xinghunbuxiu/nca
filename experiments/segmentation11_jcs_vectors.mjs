import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import canonicalize from "canonicalize";

const fixturePath = new URL("./NCA-3.0-LEXICON-02/fixtures/segmentation11/NCA-JCS-SEG11-GOLDEN-VECTORS-01.json", import.meta.url);
const fixture = JSON.parse(readFileSync(fixturePath, "utf8"));

let positiveCount = 0;
for (const vector of fixture.vectors) {
  const value = JSON.parse(vector.input_json);
  const actual = canonicalize(value);
  assert.equal(actual, vector.canonical_json, vector.id + " canonical bytes");
  const digest = createHash("sha256").update(Buffer.from(actual, "utf8")).digest("hex");
  assert.equal(digest, vector.sha256, vector.id + " SHA-256");
  positiveCount++;
}

let rawCount = 0;
for (const item of fixture.raw_source_digest_cases) {
  const bytes = Buffer.from(item.text, "utf8");
  assert.equal(bytes.toString("hex"), item.utf8_hex, item.id + " UTF-8 bytes");
  const digest = createHash("sha256").update(bytes).digest("hex");
  assert.equal(digest, item.sha256, item.id + " SHA-256");
  rawCount++;
}

console.log(JSON.stringify({
  runtime: process.version,
  canonicalizeVersion: "5.1.0",
  positiveVectorsPassed: positiveCount,
  rawSourceCasesPassed: rawCount,
  negativeInputCases: "NOT_TESTED_IN_NODE_HARNESS"
}, null, 2));
