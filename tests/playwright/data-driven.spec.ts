import { test, expect } from './fixtures';
//import { invalidItems, validItems } from './data';
import { invalidItems, validItems, generatedItems } from './data';

// One test per row in invalid-items.json
test.describe('POST /items rejects bad input @negative', () => {
  for (const row of invalidItems) {
    test(`${row.case} → ${row.expectedStatus}`, async ({ request }) => {
      const res = await request.post('items', { data: row.payload });
      expect(res.status()).toBe(row.expectedStatus);

      const body = await res.json();
      expect(body.details.join(' ')).toContain(row.expectedError);
    });
  }
});

// One test per row in valid-items.csv
test.describe('POST /items accepts good input @regression', () => {
  validItems.forEach((row, i) => {
    // Row 1 of the file is the header, so the first data row is row 2
    test(`${row.case} (csv row ${i + 2}) → 201`, async ({ request }) => {
      const res = await request.post('items', {
        data: { name: row.name, price: row.price, quantity: row.quantity },
      });
      expect(res.status()).toBe(201);

      const item = await res.json();
      expect(item).toMatchObject({ name: row.name.trim(), price: row.price, quantity: row.quantity });

      await request.delete(`items/${item.id}`);
    });
  });
});

// 20 generated items with faker
test.describe('POST /items accepts generated items @regression', () => {
  generatedItems.forEach((item, i) => {
    test(`generated item ${i + 1}: ${item.name} → 201`, async ({ request }) => {
      const res = await request.post('items', { data: item });
      expect(res.status()).toBe(201);

      const created = await res.json();
      expect(created).toMatchObject(item);

      await request.delete(`items/${created.id}`);
    });
  });
});