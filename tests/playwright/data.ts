import fs from 'node:fs';
import { parse } from 'csv-parse/sync';
import { faker } from '@faker-js/faker';

// One row of test-data/items/invalid-items.json
export type InvalidItemCase = {
  case: string;
  payload: Record<string, unknown>;
  expectedStatus: number;
  expectedError: string;
};

// Paths are relative to the repo root, where you run npx playwright test
export const invalidItems: InvalidItemCase[] = JSON.parse(
  fs.readFileSync('test-data/items/invalid-items.json', 'utf8'),
);

// One row of test-data/items/valid-items.csv
export type ValidItemCase = { case: string; name: string; price: number; quantity: number };

// Only price and quantity become numbers. Everything else stays text,
// so a name like 693645873465 is still sent as a string.
export const validItems: ValidItemCase[] = parse(
  fs.readFileSync('test-data/items/valid-items.csv', 'utf8'),
  {
    columns: true,
    skip_empty_lines: true,
    cast: (value, context) =>
      context.column === 'price' || context.column === 'quantity' ? Number(value) : value,
  },
);

// 20 random valid items. The fixed seed means the same 20 items every run,
// so if one fails you can run it again and get the same data.
faker.seed(2026);
export const generatedItems = Array.from({ length: 20 }, () => ({
  name: faker.commerce.productName(),
  price: faker.number.float({ min: 0, max: 500, fractionDigits: 2 }),
  quantity: faker.number.int({ min: 0, max: 100 }),
}));