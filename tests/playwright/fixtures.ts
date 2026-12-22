import { test as base, expect } from '@playwright/test';

export type Item = {
  id: string;
  name: string;
  price: number;
  quantity: number;
  createdAt: string;
  updatedAt: string;
};

type Fixtures = {
  createdItem: Item;
};

export const test = base.extend<Fixtures>({
  createdItem: async ({ request }, use) => {
    // Setup: create a fresh item for this test only
    const res = await request.post('items', {
      data: { name: `Pen ${Date.now()}`, price: 1.5, quantity: 10 },
    });
    expect(res.status()).toBe(201);
    const item: Item = await res.json();

    // Hand the item to the test
    await use(item);

    // Teardown: runs after the test, even if it failed
    await request.delete(`items/${item.id}`);
  },
});

export { expect };