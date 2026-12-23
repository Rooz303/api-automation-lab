import { test, expect } from './fixtures';
import { validateItem, validateItemList, validateError } from './schemas';

test.describe('Response bodies match their schema @regression', () => {
  test('a created item matches the item schema', async ({ createdItem }) => {
    validateItem(createdItem);
    expect(validateItem.errors).toBeNull();
  });

  test('GET /items matches the list schema', async ({ createdItem, request }) => {
    const res = await request.get('items');
    const body = await res.json();
    expect(body.items.length).toBeGreaterThan(0);
    validateItemList(body);
    expect(validateItemList.errors).toBeNull();
  });

  test('a 404 matches the error schema @negative', async ({ request }) => {
    const res = await request.get('items/does-not-exist');
    expect(res.status()).toBe(404);
    validateError(await res.json());
    expect(validateError.errors).toBeNull();
  });
});