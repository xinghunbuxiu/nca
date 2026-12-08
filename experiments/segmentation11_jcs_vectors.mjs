import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import canonicalize from "canonicalize";
import { parseTree } from "jsonc-parser";

function parseStrictJson(text) {
  const errors = [];
  const tree = parseTree(text, errors, { disallowComments: true, allowTrailingComma: false, allowEmptyContent: false });
  if (!tree || errors.length) throw new Error("invalid JSON syntax");

  function inspectTree(node) {
    if (node.type === "object") {
      const keys = new Set();
      for (const property of node.children ?? []) {
        const keyNode = property.children?.[0];
        const key = keyNode?.value;
        if (keys.has(key)) throw new Error("duplicate object key: " + key);
        keys.add(key);
        if (property.children?.[1]) inspectTree(property.children[1]);
      }
    } else if (node.type === "array") {
      for (const child of node.children ?? []) inspectTree(child);
    }
  }
  inspectTree(tree);

  const value = JSON.parse(text);
  function inspectValue(item) {
    if (typeof item === "string") {
      for (let i = 0; i < item.length; i++) {
        const code = item.charCodeAt(i);
        if (code >= 0xD800 && code <= 0xDBFF) {
          const next = item.charCodeAt(i + 1);
          if (!(next >= 0xDC00 && next <= 0xDFFF)) throw new Error("lone high surrogate");
          i++;
        } else if (code >= 0xDC00 && code <= 0xDFFF) {
          throw new Error("lone low surrogate");
        }
      }
    } else if (typeof item === "number" && Number.isInteger(item) && !Number.isSafeInteger(item)) {
      throw new Error("integer outside IEEE-754 safe range");
    } else if (Array.isArray(item)) {
      for (const child of item) inspectValue(child);
    } else if (item && typeof item === "object") {
      for (const [key, child] of Object.entries(item)) {
        inspectValue(key);
        inspectValue(child);
      }
    }
  }
  inspectValue(value);
  return value;
}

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

for (const item of fixture.invalid_inputs) {
  assert.throws(() => parseStrictJson(item.json_text), undefined, item.id + " strict JSON rejection");
}
console.log(JSON.stringify({
  strictNegativeInputsRejected: fixture.invalid_inputs.length
}, null, 2));
