import { test, expect } from './fixtures';
import { DynamoDBClient } from '@aws-sdk/client-dynamodb';
import { DynamoDBDocumentClient, GetCommand } from '@aws-sdk/lib-dynamodb';

// Talk to DynamoDB inside LocalStack, not real AWS
const db = DynamoDBDocumentClient.from(
  new DynamoDBClient({
    endpoint: 'http://localhost:4566',
    region: 'us-east-1',
    credentials: { accessKeyId: 'test', secretAccessKey: 'test' },
  }),
);
const TABLE = 'apilab-local-items';

test.describe('Backend checks @regression', () => {
  test('a created item is really in DynamoDB', async ({ createdItem }) => {
    const { Item } = await db.send(
      new GetCommand({ TableName: TABLE, Key: { id: createdItem.id } }),
    );
    expect(Item).toBeDefined();
    expect(Item).toMatchObject({
      id: createdItem.id,
      name: createdItem.name,
      price: createdItem.price,
      quantity: createdItem.quantity,
    });
  });

  test('a deleted item is gone from DynamoDB', async ({ request }) => {
    const res = await request.post('items', { data: { name: 'Temp', price: 1, quantity: 1 } });
    const { id } = await res.json();
    expect((await request.delete(`items/${id}`)).status()).toBe(204);

    const { Item } = await db.send(new GetCommand({ TableName: TABLE, Key: { id } }));
    expect(Item).toBeUndefined();
  });
});