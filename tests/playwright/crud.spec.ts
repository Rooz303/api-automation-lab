import { test, expect } from './fixtures';

// One item goes through its whole life, in order.
// serial: the tests run one after another, and if one fails the rest are skipped.
test.describe.serial('CRUD flow @regression', () => {
  let itemId: string;
  const name = `Pen ${Date.now()}`;

  test('create returns 201 and the new item', async ({ request }) => {
    const res = await request.post('items', { data: { name, price: 1.5, quantity: 10 } });
    expect(res.status()).toBe(201);
    expect(res.headers()['content-type']).toContain('application/json');

    const item = await res.json();
    expect(item).toMatchObject({ name, price: 1.5, quantity: 10 });
    itemId = item.id;
  });

  test('read returns the same item', async ({ request }) => {
    const res = await request.get(`items/${itemId}`);
    expect(res.status()).toBe(200);
    expect(await res.json()).toMatchObject({ id: itemId, name });
  });

  test('update replaces the item', async ({ request }) => {
    const res = await request.put(`items/${itemId}`, {
      data: { name: 'Blue pen', price: 2, quantity: 5 },
    });
    expect(res.status()).toBe(200);
    expect(await res.json()).toMatchObject({ id: itemId, name: 'Blue pen', price: 2, quantity: 5 });
  });

  test('delete returns 204', async ({ request }) => {
    const res = await request.delete(`items/${itemId}`);
    expect(res.status()).toBe(204);
  });

  test('read after delete returns 404 @negative', async ({ request }) => {
    const res = await request.get(`items/${itemId}`);
    expect(res.status()).toBe(404);
    expect((await res.json()).message).toContain('not found');
  });

  // Safety net: if a test fails before "delete", remove the item anyway
  test.afterAll(async ({ request }) => {
    if (itemId) await request.delete(`items/${itemId}`);
  });
});