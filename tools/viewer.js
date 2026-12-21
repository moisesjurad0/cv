(function () {
  function b64ToBytes(s) {
    s = s.replace(/-/g, "+").replace(/_/g, "/");
    while (s.length % 4) s += "=";
    var bin = atob(s), out = new Uint8Array(bin.length);
    for (var i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
    return out;
  }

  // payload = base64(nonce[12] || ciphertext || tag), AES-256-GCM, no AAD
  async function decryptPayload(payloadB64, keyB64u) {
    var raw = b64ToBytes(payloadB64.trim());
    var keyBytes = b64ToBytes(keyB64u);
    if (keyBytes.length !== 32) throw new Error("bad key");
    var key = await crypto.subtle.importKey("raw", keyBytes, "AES-GCM", false, ["decrypt"]);
    var plain = await crypto.subtle.decrypt({ name: "AES-GCM", iv: raw.slice(0, 12) }, key, raw.slice(12));
    return new TextDecoder().decode(plain);
  }

  async function run() {
    var m = /(?:^|&)k=([A-Za-z0-9_-]+)/.exec(location.hash.slice(1));
    try {
      if (!m) throw new Error("no key");
      var html = await decryptPayload(document.getElementById("payload").textContent, m[1]);
      document.getElementById("doc").innerHTML = html;
      document.getElementById("loading").hidden = true;
      document.getElementById("toolbar").hidden = false;
    } catch (e) {
      document.getElementById("loading").hidden = true;
      window.cvDeadLink.show();
    }
  }

  if (typeof module !== "undefined" && module.exports) {
    module.exports = { decryptPayload: decryptPayload };
  } else {
    run();
  }
})();
