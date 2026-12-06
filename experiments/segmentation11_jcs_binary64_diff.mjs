import { readFileSync } from "node:fs";
import canonicalize from "canonicalize";

// Input is one 16-character IEEE-754 binary64 hex word per line.
// Output is a JSON array of exact JCS number tokens in matching order.
const words = readFileSync(0, "utf8").trim().split(/\r?\n/).filter(Boolean);
const outputs = words.map((word) => {
  if (!/^[0-9a-f]{16}$/i.test(word)) throw new Error("invalid binary64 hex word");
  const value = Buffer.from(word, "hex").readDoubleBE(0);
  if (!Number.isFinite(value)) throw new Error("non-finite value in positive corpus: " + word);
  return canonicalize(value);
});
process.stdout.write(JSON.stringify(outputs));
