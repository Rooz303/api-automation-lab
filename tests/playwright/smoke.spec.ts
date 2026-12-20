import { test, expect } from '@playwright/test';

test('GET /items returns 200 and a list @smoke', async ({ request }) => {
  const res = await request.get('items');
  expect(res.status()).toBe(200);

  const body = await res.json();
  expect(Array.isArray(body.items)).toBe(true);
});