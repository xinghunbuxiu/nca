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

const upstreamFixturePath = new URL("./NCA-3.0-LEXICON-02/fixtures/segmentation11/NCA-SEG11-UPSTREAM-CORPUS-01.json", import.meta.url);
const upstream = JSON.parse(readFileSync(upstreamFixturePath, "utf8"));
assert.equal(upstream.upstream_commit, "32a48195b9b20fe67b1795e39e4509f14d860b45");
for (const item of upstream.cases) {
  const value = JSON.parse(item.input_json);
  const actual = canonicalize(value);
  assert.equal(actual, item.canonical_json, item.id + " upstream canonical output");
}

const appendixFixturePath = new URL("./NCA-3.0-LEXICON-02/fixtures/segmentation11/NCA-SEG11-RFC8785-APPENDIX-B-01.json", import.meta.url);
const appendix = JSON.parse(readFileSync(appendixFixturePath, "utf8"));
for (const sample of appendix.samples) {
  const bytes = Buffer.from(sample.ieee754, "hex");
  const value = bytes.readDoubleBE(0);
  if (sample.expected_error) {
    assert.throws(() => canonicalize(value), undefined, sample.comment);
  } else {
    assert.equal(canonicalize(value), sample.expected, sample.comment);
  }
}

console.log(JSON.stringify({
  upstreamCorpusCasesPassed: upstream.cases.length,
  rfc8785AppendixBSamplesPassed: appendix.samples.length,
  runtime: process.version
}, null, 2));
