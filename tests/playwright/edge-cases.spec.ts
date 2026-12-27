import { test, expect } from './fixtures';

// Requests the API should refuse, and what we expect back.
// API Gateway refuses routes it doesn't know with 403 before the Lambda runs,
// and its message varies, so those rows only check the status.
const cases = [
  { name: 'wrong method on /items', method: 'PATCH', path: 'items', status: 403 },
  { name: 'DELETE without an id', method: 'DELETE', path: 'items', status: 403 },
  { name: 'unknown path', method: 'GET', path: 'nope', status: 403 },
  { name: 'path too deep', method: 'GET', path: 'items/abc/extra', status: 403 },
  { name: 'malformed JSON', method: 'POST', path: 'items', body: '{"name": "x",', status: 400, message: 'must be valid JSON' },
  { name: 'JSON that is not an object', method: 'POST', path: 'items', body: '[1, 2]', status: 400, message: 'must be a JSON object' },
  { name: 'empty body', method: 'POST', path: 'items', body: '', status: 400, message: 'body is required' },
];

test.describe('Requests the API refuses @negative', () => {
  for (const c of cases) {
    test(`${c.name} → ${c.status}`, async ({ request }) => {
      const res = await request.fetch(c.path, {
        method: c.method,
        headers: { 'Content-Type': 'application/json' },
        // Buffer sends the text exactly as written. A plain string would be
        // turned into JSON first, so the malformed body would arrive valid.
        data: c.body === undefined ? undefined : Buffer.from(c.body),
      });
      expect(res.status()).toBe(c.status);
      if (c.message) {
        expect((await res.json()).message).toContain(c.message);
      }
    });
  }
});