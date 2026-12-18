import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";
import path from "node:path";
import assert from "node:assert/strict";

const here = path.dirname(fileURLToPath(import.meta.url));
const require = createRequire(import.meta.url);
const { isDocPath } = require(path.join(here, "..", "..", "assets", "cv", "deadlink.js"));

assert.equal(isDocPath("/cv/d/abc123/"), true);
assert.equal(isDocPath("/cv/d/abc123"), true);
assert.equal(isDocPath("/cv/d/"), true);
assert.equal(isDocPath("/cv/full/missing"), false);
assert.equal(isDocPath("/cv/linkedin-version/missing"), false);
assert.equal(isDocPath("/cv/"), false);
assert.equal(isDocPath("/cv/dd/x"), false);
assert.equal(isDocPath("/other/d/x"), false);
