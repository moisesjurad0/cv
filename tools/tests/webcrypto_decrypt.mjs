// Runs the REAL viewer decrypt code (tools/viewer.js) under Node's WebCrypto.
import { createRequire } from "node:module";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import path from "node:path";

const here = path.dirname(fileURLToPath(import.meta.url));
const require = createRequire(import.meta.url);
const { decryptPayload } = require(path.join(here, "..", "viewer.js"));
const c = JSON.parse(readFileSync(process.argv[2], "utf8"));

try {
  const out = await decryptPayload(c.payload, c.key);
  if (c.expect_fail) { console.error("expected failure but decrypted"); process.exit(1); }
  if (out !== c.expected) { console.error("mismatch", out); process.exit(1); }
} catch (e) {
  if (!c.expect_fail) { console.error("unexpected failure", e); process.exit(1); }
}
