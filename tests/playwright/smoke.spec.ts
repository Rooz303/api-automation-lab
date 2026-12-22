import { test, expect } from './fixtures';

test('GET /items returns 200 and a list @smoke', async ({ request }) => {
  const res = await request.get('items');
  expect(res.status()).toBe(200);

  const body = await res.json();
  expect(Array.isArray(body.items)).toBe(true);
});

test('POST /items creates an item @smoke', async ({ createdItem, request }) => {
  expect(createdItem.id).toBeTruthy();
  expect(createdItem.name).toMatch(/^Pen /);

  const res = await request.get(`items/${createdItem.id}`);
  expect(res.status()).toBe(200);
});