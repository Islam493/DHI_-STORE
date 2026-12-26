// بديل لـ web-push بـ WebCrypto (RFC 8291 + VAPID): خفيف ويخدم فـ Cloudflare
type Sub = { endpoint: string; keys: { p256dh: string; auth: string } };
type Opts = { vapidDetails: { subject: string; publicKey: string; privateKey: string }; TTL?: number; urgency?: string };
type Bytes = Uint8Array<ArrayBuffer>;

const enc = new TextEncoder();
const utf8 = (s: string) => enc.encode(s) as Bytes;
const b64 = (b: ArrayBuffer | Uint8Array) => btoa(String.fromCharCode(...new Uint8Array(b as ArrayBuffer))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const unb64 = (s: string): Bytes => Uint8Array.from(atob(s.replace(/-/g, "+").replace(/_/g, "/")), (c) => c.charCodeAt(0));
const cat = (...a: Uint8Array[]): Bytes => { const o = new Uint8Array(a.reduce((n, x) => n + x.length, 0)); let i = 0; for (const x of a) { o.set(x, i); i += x.length; } return o; };
const EC = { name: "ECDH", namedCurve: "P-256" };

async function hkdf(salt: Bytes, ikm: Bytes, info: Bytes, len: number): Promise<Bytes> {
  const k = await crypto.subtle.importKey("raw", ikm, "HKDF", false, ["deriveBits"]);
  return new Uint8Array(await crypto.subtle.deriveBits({ name: "HKDF", hash: "SHA-256", salt, info }, k, len * 8));
}

export async function encrypt(sub: Sub, payload: string): Promise<Bytes> {
  const client = unb64(sub.keys.p256dh), auth = unb64(sub.keys.auth);
  const pair = (await crypto.subtle.generateKey(EC, true, ["deriveBits"])) as CryptoKeyPair;
  const mine = new Uint8Array(await crypto.subtle.exportKey("raw", pair.publicKey));
  const peer = await crypto.subtle.importKey("raw", client, EC, false, []);
  const shared = new Uint8Array(await crypto.subtle.deriveBits({ name: "ECDH", public: peer }, pair.privateKey, 256));
  const ikm = await hkdf(auth, shared, cat(utf8("WebPush: info\0"), client, mine), 32);
  const salt = crypto.getRandomValues(new Uint8Array(16));
  const cek = await hkdf(salt, ikm, utf8("Content-Encoding: aes128gcm\0"), 16);
  const nonce = await hkdf(salt, ikm, utf8("Content-Encoding: nonce\0"), 12);
  const key = await crypto.subtle.importKey("raw", cek, "AES-GCM", false, ["encrypt"]);
  const body = new Uint8Array(await crypto.subtle.encrypt({ name: "AES-GCM", iv: nonce }, key, cat(utf8(payload), new Uint8Array([2]))));
  return cat(salt, new Uint8Array([0, 0, 16, 0, mine.length]), mine, body);
}

async function vapid(endpoint: string, v: Opts["vapidDetails"]) {
  const pub = unb64(v.publicKey);
  const key = await crypto.subtle.importKey("jwk", { kty: "EC", crv: "P-256", d: v.privateKey, x: b64(pub.slice(1, 33)), y: b64(pub.slice(33, 65)) }, { name: "ECDSA", namedCurve: "P-256" }, false, ["sign"]);
  const head = b64(utf8(JSON.stringify({ typ: "JWT", alg: "ES256" })));
  const claims = b64(utf8(JSON.stringify({ aud: new URL(endpoint).origin, exp: Math.floor(Date.now() / 1000) + 12 * 3600, sub: v.subject })));
  const sig = await crypto.subtle.sign({ name: "ECDSA", hash: "SHA-256" }, key, utf8(`${head}.${claims}`));
  return `vapid t=${head}.${claims}.${b64(sig)}, k=${v.publicKey}`;
}

const webpush = {
  async generateVAPIDKeys() {
    const p = (await crypto.subtle.generateKey({ name: "ECDSA", namedCurve: "P-256" }, true, ["sign", "verify"])) as CryptoKeyPair;
    const jwk = (await crypto.subtle.exportKey("jwk", p.privateKey)) as JsonWebKey;
    return { publicKey: b64(await crypto.subtle.exportKey("raw", p.publicKey)), privateKey: jwk.d! };
  },
  async sendNotification(sub: Sub, payload: string, o: Opts) {
    const [body, authorization] = await Promise.all([encrypt(sub, payload), vapid(sub.endpoint, o.vapidDetails)]);
    const res = await fetch(sub.endpoint, {
      method: "POST", body,
      headers: { Authorization: authorization, "Content-Encoding": "aes128gcm", "Content-Type": "application/octet-stream", TTL: String(o.TTL ?? 86400), Urgency: o.urgency || "normal" },
    });
    if (!res.ok) throw Object.assign(new Error(`push ${res.status}`), { statusCode: res.status });
    return { statusCode: res.status };
  },
};
export default webpush;
