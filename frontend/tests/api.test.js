import test from 'node:test';
import assert from 'node:assert/strict';
import { post } from '../src/api.js';

const reply = (status, body, type = 'application/json') => async () => new Response(body, { status, headers: { 'Content-Type': type } });
const send = options => post('/x', {}, { fallback: 'Could not do it.', ...options });

for (const [name, answer, message] of [
  ['an HTML error page', reply(502, '<!DOCTYPE html>', 'text/html'), /busy or waking up/],
  ['a readable reason', reply(422, '{"detail":"Too long."}'), /^Error: Too long\.$/],
  ['a list of technical reasons', reply(422, '{"detail":[{"msg":"x"}]}'), /^Error: Could not do it\.$/],
  ['no connection', async () => { throw new TypeError('Failed to fetch'); }, /Can't reach the server/],
]) test(`errors are readable: ${name}`, async () => {
  globalThis.fetch = answer;
  await assert.rejects(send(), message);
});

test('returns the answer', async () => {
  globalThis.fetch = reply(200, '{"a":1}');
  assert.deepEqual(await send(), { a: 1 });
});

test('an answer that arrives after Reset is never delivered', async () => {
  const controller = new AbortController();
  globalThis.fetch = (_, { signal }) => new Promise((_, reject) => signal.addEventListener('abort', () => reject(signal.reason)));
  let settled = false;
  send({ signal: controller.signal }).finally(() => { settled = true; });
  controller.abort();
  await new Promise(resolve => setTimeout(resolve, 20));
  assert.equal(settled, false);
});
