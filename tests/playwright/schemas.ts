import Ajv from 'ajv';

const ajv = new Ajv({ allErrors: true });

// What one item must look like
const itemSchema = {
  type: 'object',
  required: ['id', 'name', 'price', 'quantity', 'createdAt', 'updatedAt'],
  properties: {
    id: { type: 'string', minLength: 1 },
    name: { type: 'string', minLength: 1, maxLength: 100 },
    price: { type: 'number', minimum: 0 },
    quantity: { type: 'integer', minimum: 0 },
    createdAt: { type: 'string' },
    updatedAt: { type: 'string' },
  },
  additionalProperties: false,
};

// What GET /items must look like
const itemListSchema = {
  type: 'object',
  required: ['items'],
  properties: { items: { type: 'array', items: itemSchema } },
  additionalProperties: false,
};

// What every error response must look like
const errorSchema = {
  type: 'object',
  required: ['message'],
  properties: {
    message: { type: 'string' },
    details: { type: 'array', items: { type: 'string' } },
  },
};

export const validateItem = ajv.compile(itemSchema);
export const validateItemList = ajv.compile(itemListSchema);
export const validateError = ajv.compile(errorSchema);