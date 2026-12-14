import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {rulesFor, validPolicy} from './extension/policy.mjs';

const manifest = JSON.parse(readFileSync(new URL('./extension/manifest.json', import.meta.url)));
const id = createHash('sha256').update(Buffer.from(manifest.key, 'base64')).digest('hex')
  .slice(0, 32).replace(/./g, digit => String.fromCharCode(97 + parseInt(digit, 16)));
assert.equal(id, 'idokbmainmehagmbmafmpgodegeecpmm');
assert.equal(manifest.host_permissions, undefined);
const now = Date.now();
const policy = {version: 1, revision: now, expires: now+45000, reason: 'Focus', targets: ['youtube.com']};
assert(validPolicy(policy, now));
assert(!validPolicy(policy, now+45000));
assert(!validPolicy(policy, now, now+1));
assert(validPolicy({...policy, targets:['example.com']}, now));
for (const site of ['*.com','*','file://x','xx.com/','a.*.com','127.0.0.1','bad@x.org','a.com|b.org']) {
  assert(!validPolicy({...policy, targets:[site]}, now));
}
assert(!validPolicy({...policy, requested:['example.net']}, now));
const custom = new RegExp(rulesFor(['*.example.net'])[0].condition.regexFilter);
assert(custom.test('https://a.b.example.net/path'));
assert(!custom.test('https://example.net.attacker.net/'));
const [exact] = rulesFor(['youtube.com','youtube.com']);
assert.equal(rulesFor(['youtube.com','youtube.com']).length,1);
assert.deepEqual(exact.condition.resourceTypes,['main_frame']);
const exactRegex = new RegExp(exact.condition.regexFilter,'i');
assert(exactRegex.test('https://youtube.com/watch?v=test'));
for (const url of ['https://www.youtube.com/', 'https://youtube.com.example.com/', 'https://example.com/youtube.com/', 'https://youtu.be/abc']) assert(!exactRegex.test(url));
const subdomain = new RegExp(rulesFor(['*.youtube.com'])[0].condition.regexFilter,'i');
assert(subdomain.test('https://music.youtube.com/'));
assert(!subdomain.test('https://youtube.com/'));
assert(!subdomain.test('https://youtube.com.example.com/'));
console.log('Chrome policy tests passed.');
