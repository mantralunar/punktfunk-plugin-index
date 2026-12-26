import { readFileSync, writeFileSync } from 'node:fs';
import { createPrivateKey, createPublicKey, sign, verify } from 'node:crypto';
import { fileURLToPath } from 'node:url';

const keyPath = fileURLToPath(new URL('../public-key.txt', import.meta.url));
const pin = readFileSync(keyPath, 'utf8').trim();
const prefix = Buffer.from('302a300506032b6570032100', 'hex');
function publicKey(value) {
  if (!/^ed25519:[A-Za-z0-9+/]{43}=$/.test(value)) throw Error('Invalid public key format');
  const raw = Buffer.from(value.slice(8), 'base64');
  if (raw.length !== 32 || raw.toString('base64') !== value.slice(8)) throw Error('Invalid public key bytes');
  return createPublicKey({ key: Buffer.concat([prefix, raw]), format: 'der', type: 'spki' });
}
function encode(raw, format) {
  if (format === 'raw') return raw;
  if (format === 'base64') return Buffer.from(raw.toString('base64') + '\n');
  if (format === 'hex') return Buffer.from(raw.toString('hex') + '\n');
  if (format === 'prefixed-base64') return Buffer.from('ed25519:' + raw.toString('base64') + '\n');
  throw Error('Unknown signature format');
}
function decode(bytes) {
  if (bytes.length === 64) return { format: 'raw', raw: bytes };
  const text = bytes.toString('utf8').trim();
  const format = text.startsWith('ed25519:') ? 'prefixed-base64' :
    /^[0-9a-fA-F]{128}$/.test(text) ? 'hex' : 'base64';
  const value = format === 'prefixed-base64' ? text.slice(8) : text;
  if (format !== 'hex' && !/^[A-Za-z0-9+/]{86}==$/.test(value)) throw Error('Unrecognised signature encoding');
  const raw = Buffer.from(value, format === 'hex' ? 'hex' : 'base64');
  if (raw.length !== 64 || (format !== 'hex' && raw.toString('base64') !== value)) throw Error('Invalid signature');
  return { format, raw };
}
async function get(url) {
  const response = await fetch(url, { signal: AbortSignal.timeout(25000) });
  if (!response.ok) throw Error('HTTP ' + response.status);
  return Buffer.from(await response.arrayBuffer());
}
function check(data, sig, key) {
  if (!verify(null, data, key, decode(sig).raw)) throw Error('Catalogue signature verification failed');
}
function signFile(file, format) {
  const secret = process.env.INDEX_SIGNING_KEY;
  if (!secret) throw Error('Missing INDEX_SIGNING_KEY repository secret');
  let privateKey;
  try { privateKey = createPrivateKey(secret); } catch { throw Error('Invalid signing key PEM'); }
  const pub = publicKey(pin);
  if (privateKey.asymmetricKeyType !== 'ed25519' ||
      !createPublicKey(privateKey).export({format:'der',type:'spki'}).equals(pub.export({format:'der',type:'spki'}))) {
    throw Error('Private key does not match public-key.txt');
  }
  const data = readFileSync(file);
  const sig = encode(sign(null, data, privateKey), format);
  check(data, sig, pub);
  writeFileSync(file + '.sig', sig);
  console.log('Signed and verified catalogue (' + format + ')');
}
async function main() {
  const [mode, value, format] = process.argv.slice(2);
  if (mode === 'detect') {
    // The official public artefact selects encoding only, never signing code or keys.
    const override = process.env.INDEX_SIGNATURE_FORMAT;
    if (override) {
      encode(Buffer.alloc(64), override);
      console.log(override);
    } else {
      const official = 'https://git.unom.io/unom/punktfunk-plugin-index/raw/branch/main/v1/index.json.sig';
      console.log(decode(await get(official)).format);
    }
  } else if (mode === 'sign') {
    signFile(value, format);
  } else if (mode === 'verify') {
    check(readFileSync(value), readFileSync(value + '.sig'), publicKey(pin));
    console.log('Local catalogue signature verified');
  } else if (mode === 'verify-live') {
    const url = value.replace(/\/$/, '') + '/v1/index.json';
    const [data, sig] = await Promise.all([get(url), get(url + '.sig')]);
    check(data, sig, publicKey(pin));
    console.log('Published HTTPS catalogue signature verified');
  } else throw Error('Usage: sign.mjs detect | sign FILE FORMAT | verify FILE | verify-live BASE_URL');
}
main().catch(err => { console.error(err.message); process.exitCode = 1; });
