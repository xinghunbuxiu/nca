#!/usr/bin/env node
// Reproduction of the deterministic ES6 number corpus generator documented
// by cyberphone/json-canonicalization/testdata/README.md.
// Upstream sequence: static binary64 cases, 2,000 consecutive subnormals,
// then SHA-256 chained 32-byte blocks interpreted as little-endian uint64s.
import { createHash } from "node:crypto";
import { closeSync, openSync, writeSync } from "node:fs";

const STATIC_HEX = `
0000000000000000 8000000000000000 0000000000000001 8000000000000001
c46696695dbd1cc3 c43211ede4974a35 c3fce97ca0f21056 c3c7213080c1a6ac
c39280f39a348556 c35d9b1f5d20d557 c327af4c4a80aaac c2f2f2a36ecd5556
c2be51057e155558 c28840d131aaaaac c253670dc1555557 c21f0b4935555557
c1e8d5d42aaaaaac c1b3de4355555556 c17fca0555555556 c1496e6aaaaaaaab
c114585555555555 c0e046aaaaaaaaab c0aa0aaaaaaaaaaa c074d55555555555
c040aaaaaaaaaaab c00aaaaaaaaaaaab bfd5555555555555 bfa1111111111111
bf6b4e81b4e81b4f bf35d867c3ece2a5 bf0179ec9cbd821e becbf647612f3696
be965e9f80f29212 be61e54c672874db be2ca213d840baf8 bdf6e80fe033c8c6
bdc2533fe68fd3d2 bd8d51ffd74c861c bd5774ccac3d3817 bd22c3d6f030f9ac
bcee0624b3818f79 bcb804ea293472c7 bc833721ba905bd3 bc4ebe9c5db3c61e
bc18987d17c304e5 bbe3ad30dfcf371d bbaf7b816618582f bb792f9ab81379bf
bb442615600f9499 bb101e77800c76e1 bad9ca58cce0be35 baa4a1e0a3e6fe90
ba708180831f320d ba3a68cd9e985016 446696695dbd1cc3 443211ede4974a35
43fce97ca0f21056 43c7213080c1a6ac 439280f39a348556 435d9b1f5d20d557
4327af4c4a80aaac 42f2f2a36ecd5556 42be51057e155558 428840d131aaaaac
4253670dc1555557 421f0b4935555557 41e8d5d42aaaaaac 41b3de4355555556
417fca0555555556 41496e6aaaaaaaab 4114585555555555 40e046aaaaaaaaab
40aa0aaaaaaaaaaa 4074d55555555555 4040aaaaaaaaaaab 400aaaaaaaaaaaab
3fd5555555555555 3fa1111111111111 3f6b4e81b4e81b4f 3f35d867c3ece2a5
3f0179ec9cbd821e 3ecbf647612f3696 3e965e9f80f29212 3e61e54c672874db
3e2ca213d840baf8 3df6e80fe033c8c6 3dc2533fe68fd3d2 3d8d51ffd74c861c
3d5774ccac3d3817 3d22c3d6f030f9ac 3cee0624b3818f79 3cb804ea293472c7
3c833721ba905bd3 3c4ebe9c5db3c61e 3c18987d17c304e5 3be3ad30dfcf371d
3baf7b816618582f 3b792f9ab81379bf 3b442615600f9499 3b101e77800c76e1
3ad9ca58cce0be35 3aa4a1e0a3e6fe90 3a708180831f320d 3a3a68cd9e985016
4024000000000000 4014000000000000 3fe0000000000000 3fa999999999999a
3f747ae147ae147b 3f40624dd2f1a9fc 3f0a36e2eb1c432d 3ed4f8b588e368f1
3ea0c6f7a0b5ed8d 3e6ad7f29abcaf48 3e35798ee2308c3a 3ed539223589fa95
3ed4ff26cd5a7781 3ed4f95a762283ff 3ed4f8c60703520c 3ed4f8b72f19cd0d
3ed4f8b5b31c0c8d 3ed4f8b58d1c461a 3ed4f8b5894f7f0e 3ed4f8b588ee37f3
3ed4f8b588e47da4 3ed4f8b588e3849c 3ed4f8b588e36bb5 3ed4f8b588e36937
3ed4f8b588e368f8 3ed4f8b588e368f1 3ff0000000000000 bff0000000000000
bfeffffffffffffa bfeffffffffffffb 3feffffffffffffa 3feffffffffffffb
3feffffffffffffc 3feffffffffffffe bfefffffffffffff bfefffffffffffff
3fefffffffffffff 3fefffffffffffff 3fd3333333333332 3fd3333333333333
3fd3333333333334 0010000000000000 000ffffffffffffd 000fffffffffffff
7fefffffffffffff ffefffffffffffff 4340000000000000 c340000000000000
4430000000000000 44b52d02c7e14af5 44b52d02c7e14af6 44b52d02c7e14af7
444b1ae4d6e2ef4e 444b1ae4d6e2ef4f 444b1ae4d6e2ef50 3eb0c6f7a0b5ed8c
3eb0c6f7a0b5ed8d 41b3de4355555553 41b3de4355555554 41b3de4355555555
41b3de4355555556 41b3de4355555557 becbf647612f3696 43143ff3c1cb0959
`.trim().split(/\s+/);

const count = Number(process.argv[2] ?? 100000);
const outputPath = process.argv[3] ?? "/tmp/nca-es6-number-corpus.txt";
if (!Number.isSafeInteger(count) || count < 1 || count > 100000000) {
  throw new Error("count must be an integer from 1 to 100000000");
}

const staticBits = STATIC_HEX.map((hex) => BigInt("0x" + hex));
const serialStart = 0x0010000000000000n;
const serialCount = 2000;
let index = 0;
let block = Buffer.alloc(32);
let blockWords = [];
let blockOffset = 0;

function nextBits() {
  if (index < staticBits.length) return staticBits[index++];
  if (index < staticBits.length + serialCount) {
    const bits = serialStart + BigInt(index - staticBits.length);
    index++;
    return bits;
  }
  while (true) {
    if (blockOffset >= blockWords.length) {
      block = createHash("sha256").update(block).digest();
      blockWords = [];
      for (let offset = 0; offset < 32; offset += 8) {
        blockWords.push(block.readBigUInt64LE(offset));
      }
      blockOffset = 0;
    }
    const bits = blockWords[blockOffset++];
    const exponent = (bits >> 52n) & 0x7ffn;
    const fraction = bits & 0xfffffffffffffn;
    if (exponent === 0x7ffn) continue;
    if ((bits & 0x7fffffffffffffffn) === 0n) continue;
    // Any finite non-zero IEEE-754 value is accepted.
    return bits;
  }
}

function formatJcsNumber(value) {
  if (Object.is(value, -0)) value = 0;
  return JSON.stringify(value);
}

const hash = createHash("sha256");
// Use "-" to verify the upstream digest without writing a multi-gigabyte file.
const writeOutput = outputPath !== "-";
const outputFd = writeOutput ? openSync(outputPath, "w") : null;
const chunks = [];
let bytes = 0;
const checkpoints = new Map([
  [1000, "be18b62b6f69cdab33a7e0dae0d9cfa869fda80ddc712221570f9f40a5878687"],
  [10000, "b9f7a8e75ef22a835685a52ccba7f7d6bdc99e34b010992cbc5864cd12be6892"],
  [100000, "22776e6d4b49fa294a0d0f349268e5c28808fe7e0cb2bcbe28f63894e494d4c7"],
  [1000000, "49415fee2c56c77864931bd3624faad425c3c577d6d74e89a83bc725506dad16"],
]);
const checkpointSizes = new Map([[1000,37967],[10000,399022],[100000,4031728],[1000000,40357417]]);
for (let line = 1; line <= count; line++) {
  const bits = nextBits();
  const buf = Buffer.allocUnsafe(8);
  buf.writeBigUInt64BE(bits);
  const value = buf.readDoubleBE(0);
  const hex = bits.toString(16);
  const record = hex + "," + formatJcsNumber(value) + "\n";
  const encoded = Buffer.from(record, "ascii");
  hash.update(encoded);
  chunks.push(encoded);
  bytes += encoded.length;
  if (chunks.length >= 4096) {
    if (outputFd !== null) writeSync(outputFd, Buffer.concat(chunks));
    chunks.length = 0;
  }
  if (checkpoints.has(line)) {
    const digest = hash.copy().digest("hex");
    const expected = checkpoints.get(line);
    const expectedBytes = checkpointSizes.get(line);
    if (digest !== expected || bytes !== expectedBytes) {
      throw new Error("upstream checkpoint mismatch at " + line +
        ": sha256=" + digest + " bytes=" + bytes);
    }
    process.stderr.write(JSON.stringify({lines:line,sha256:digest,bytes,verified:true}) + "\n");
  }
}
if (chunks.length > 0) if (outputFd !== null) writeSync(outputFd, Buffer.concat(chunks));
if (outputFd !== null) closeSync(outputFd);
process.stderr.write(JSON.stringify({generated:count,outputPath:writeOutput ? outputPath : null,outputWritten:writeOutput,sha256:hash.digest("hex"),bytes}) + "\n");
