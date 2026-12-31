# Playwright API tests

This folder contains the Playwright tests for the Items API. The tests send HTTP requests with Playwright's `request` fixture and check the responses. They do not open a browser.

The settings are in `playwright.config.ts` at the repo root.

## Folder contents

```
tests/playwright/
├── fixtures.ts           # The Item type and the createdItem fixture
├── data.ts               # Loads the shared data files and builds the faker items
├── schemas.ts            # JSON schemas for an item, the list and an error (ajv)
├── smoke.spec.ts         # Fast checks that the API responds
├── crud.spec.ts          # Create, read, update and delete one item, in sequence
├── schema.spec.ts        # Response bodies match their JSON schema
├── backend.spec.ts       # Reads DynamoDB directly to check what the API stored
├── data-driven.spec.ts   # One test per data row, plus 20 generated items
├── edge-cases.spec.ts    # Unknown routes, wrong methods, bad request bodies
└── README.md
```

Only files that end in `.spec.ts` are run as tests. The other `.ts` files hold shared code that the specs import.

The data files are in `test-data/items/` at the repo root. The Bruno tests use the same files.

| Spec file | Tests | What it checks |
|---|---|---|
| `smoke.spec.ts` | 2 | List returns 200 and a list. Create returns 201 and the item can be read |
| `crud.spec.ts` | 5 | One item: create 201, read 200, update 200, delete 204, read again 404 |
| `schema.spec.ts` | 3 | A created item, the list and a 404 body match their schemas |
| `backend.spec.ts` | 2 | A created item is in DynamoDB. A deleted item is gone from DynamoDB |
| `data-driven.spec.ts` | 36 | 7 rows of `invalid-items.json` (400 and the error text), 9 rows of `valid-items.csv` (201), 20 faker items (201) |
| `edge-cases.spec.ts` | 7 | Unknown routes and wrong methods (403), malformed JSON, a JSON array and an empty body (400) |

## Before you start

You must have these items on your computer:

- Docker Desktop
- LocalStack CLI (`lstk`) and AWS SAM CLI
- Node.js and npm

Install the packages. Do this one time, from the repo root:

```bash
npm ci
npx playwright --version
```

The tests do not need browsers. Do not run `npx playwright install`.

## Start the API

Do these steps from the repo root:

```bash
make up        # Starts Docker Desktop if necessary, then LocalStack
make deploy    # Builds and deploys the API to LocalStack
make url       # Shows the API URL
```

If `make url` shows a URL, the API is ready.

## Run with make (easiest)

From the repo root:

```bash
make pw                              # all tests
make pw ARGS="--grep @smoke"         # extra Playwright options go in ARGS
make test-all                        # Bruno, Bruno data-driven, then Playwright
```

`make pw` looks up the API URL itself, so you don't need to set `BASE_URL`. If the stack isn't running, it stops with `No API URL found. Run: make up && make deploy`.

## Set BASE_URL (to run npx directly)

To run `npx playwright test` yourself, the tests get the API URL from the `BASE_URL` environment variable. Set it in each new terminal tab, from the repo root:

```bash
export BASE_URL=$(make url)
echo $BASE_URL
```

The URL changes each time you deploy the API again. After a new deploy, set `BASE_URL` again.

If `BASE_URL` is not set, the config stops with `BASE_URL is not set`.

## Run the tests

Run all commands from the repo root. Do not run them inside `tests/playwright/`.

| Command | What it runs | Expected result |
|---|---|---|
| `npx playwright test` | All tests | 55 passed |
| `npx playwright test smoke` | Only `smoke.spec.ts` (any part of a file name works) | 2 passed |
| `npx playwright test --grep @smoke` | Tests with the `@smoke` tag | 2 passed |
| `npx playwright test --grep @regression` | Tests with the `@regression` tag | 39 passed |
| `npx playwright test --grep @negative` | Tests with the `@negative` tag | 16 passed |
| `npx playwright test -g "negative price →"` | One test, by part of its title | 1 passed |
| `npx playwright test -g generated` | The 20 faker items | 20 passed |
| `npx playwright test --list` | Lists the tests without running them | 55 tests |
| `npx playwright test --repeat-each 3 --workers 4` | All tests 3 times, in parallel | 165 passed |

The counts are from 2026-12-27. They change when you add rows to the data files.

`-g` searches the whole title, including the describe name and its tag. `-g "negative price"` also matches `@negative price is a string`, so add the `→` to match one test.

Use the `--repeat-each` run to make sure that the tests do not affect each other.

If a test fails, the command exits with code 1. CI uses this exit code to show a failure.

### Tags

Tags are part of the test name, for example `'GET /items returns 200 and a list @smoke'`. Select them with `--grep`.

| Tag | Tests |
|---|---|
| `@smoke` | Both tests in `smoke.spec.ts` |
| `@regression` | `crud.spec.ts`, `schema.spec.ts`, `backend.spec.ts`, and the valid and generated items in `data-driven.spec.ts` |
| `@negative` | The invalid rows, `edge-cases.spec.ts`, read after delete (CRUD) and the 404 schema check |

A tag on a `test.describe` title applies to every test inside it. A test can have more than one tag.

### Reports

Each run writes two reports. Git ignores the `reports/` folder.

- `reports/playwright-report/`: an HTML report.
- `reports/playwright-junit.xml`: for CI.

```bash
npx playwright show-report reports/playwright-report
```

To see each request and response of a failed test, run with a trace:

```bash
npx playwright test --trace on
npx playwright show-report reports/playwright-report
```

Open the test in the report, then open its trace.

## How the tests work

### URLs

`baseURL` in the config always ends with `/`. The config adds the slash if it is not there.

In a test, write paths without a leading slash:

```ts
await request.get('items');          // Correct: .../Prod/items
await request.get('/items');         // Wrong: drops /Prod, returns 403
```

### The createdItem fixture

`fixtures.ts` adds a fixture named `createdItem`. A test that asks for `createdItem` gets a new item. After the test, the fixture deletes the item, also if the test failed.

```ts
import { test, expect } from './fixtures';

test('my test', async ({ createdItem, request }) => {
  const res = await request.get(`items/${createdItem.id}`);
  expect(res.status()).toBe(200);
});
```

Import `test` and `expect` from `./fixtures`, not from `@playwright/test`. If you import from `@playwright/test`, `createdItem` is not available.

In the fixture, the code before `await use(item)` is setup. The code after it is teardown.

### The CRUD flow

`crud.spec.ts` uses `test.describe.serial`. The five tests run in order and share one item. If one test fails, Playwright skips the tests after it.

The item id is kept in `let itemId`. This does the same work as `bru.setVar` in Bruno.

`test.afterAll` deletes the item if a test failed before the delete step.

### JSON schema checks

`schemas.ts` describes what each body must look like: which fields, their types and limits. `ajv.compile` turns each schema into a function.

```ts
validateItem(createdItem);
expect(validateItem.errors).toBeNull();
```

`errors` is `null` when the body matches. When it fails, the errors say which field broke and why, for example `/price must be >= 5`. `additionalProperties: false` fails if the API sends a field the schema doesn't list.

### Backend checks

`backend.spec.ts` skips the API and reads DynamoDB in LocalStack with the AWS SDK:

- `endpoint: 'http://localhost:4566'` sends the SDK to LocalStack, not real AWS. Region `us-east-1`, table `apilab-local-items`.
- The `test`/`test` keys are dummies. LocalStack accepts them.
- `DynamoDBDocumentClient` returns plain values (`price: 1.5`) instead of DynamoDB's raw format.
- `GetCommand({ TableName, Key: { id } })` reads one row. `Item` is `undefined` when the row doesn't exist.

### Data-driven tests

`data.ts` loads the shared files when Playwright collects the tests. `data-driven.spec.ts` loops over the rows and calls `test(...)` once per row, so each row is its own named test.

- **Invalid rows:** the title is `${row.case} → ${row.expectedStatus}`. The test checks the status, and that `details` contains `expectedError`.
- **CSV rows:** `csv-parse` with `columns: true`. The `cast` function only turns `price` and `quantity` into numbers, so a name like `693645873465` stays text. Titles include the CSV row number (`basic (csv row 2) → 201`), because two tests in one describe can't have the same title and several rows share a case name.
- **Generated items:** `faker.seed(2026)` makes the same 20 items every run. The seed is required: each worker loads `data.ts` separately, and without a seed the titles wouldn't match across workers.

The paths in `data.ts` are relative to the repo root. Run from anywhere else and you get `ENOENT: no such file or directory`.

To see the generated items: `npx playwright test --list -g generated`, or add `console.table(generatedItems);` at the bottom of `data.ts` for one run.

### Edge cases

`edge-cases.spec.ts` keeps a small table of cases inside the spec and uses `request.fetch`, which can send any method.

- Routes and methods that aren't in `template.yaml` get **403 from API Gateway**. The Lambda never runs. The message changes with the `Accept` header (`Forbidden` or `Missing Authentication Token`), so those rows only check the status.
- Bodies are sent with `Buffer.from(text)`. A plain string with a JSON content type is turned into JSON first, so a malformed body would arrive valid.

### Useful checks

| Check | Use |
|---|---|
| `expect(res.status()).toBe(201)` | Status code |
| `expect(body).toMatchObject({ name })` | Only the listed fields. Other fields are ignored. |
| `expect(value).toBeTruthy()` | The value exists and is not empty, `0` or `false` |
| `expect(Array.isArray(body.items)).toBe(true)` | The value is a list |
| `expect(res.headers()['content-type']).toContain('application/json')` | A header. Use brackets for names with a hyphen. |
| `expect(Item).toBeDefined()` / `toBeUndefined()` | Something exists, or doesn't |
| `expect(validate.errors).toBeNull()` | A body matches its JSON schema |

## Add a test

To add a data case, add a row to `test-data/items/invalid-items.json` or `valid-items.csv`. Bruno and Playwright both pick it up. No code change is needed.

To add a test:

1. Add a `test(...)` to a spec file, or make a new file that ends in `.spec.ts` in this folder.
2. Import `test` and `expect` from `./fixtures`.
3. Add a tag to the test name.
4. If the test makes an item, delete it at the end, or use `createdItem`.
5. Run `npx playwright test`, then the `--repeat-each` run.

## Troubleshooting

| Problem | Cause | Fix |
|---|---|---|
| `BASE_URL is not set` | `BASE_URL` is not set in this terminal tab | Run `export BASE_URL=$(make url)` from the repo root |
| `No rule to make target ...` | You are not in the repo root | Go to the repo root (`cd ../..` from here) |
| `ENOENT: no such file or directory, open 'test-data/...'` | You ran the tests inside `tests/playwright/` | Go to the repo root (`cd ../..`) |
| `Cannot find module './schemas'` | The import doesn't match the file name | The file must be `schemas.ts` (with an s) |
| Fewer tests than expected | A new file doesn't end in `.spec.ts` | Rename it, for example `edge-cases.spec.ts` |
| `duplicate test title` | Two tests in one describe have the same title | Make titles unique, for example add the row number |
| `Invalid URL` on every test | You ran the tests inside `tests/playwright/`. Playwright did not find `playwright.config.ts`, so it has no `baseURL`. | Go to the repo root and run again |
| All requests return 403 | A path starts with `/` | Remove the leading slash |
| One route returns 403 | It isn't in `template.yaml`, so API Gateway refuses it | Expected for unknown routes. See Edge cases |
| VS Code shows `BASE_URL is not set` in the config | VS Code cannot see the variable from your terminal | Close VS Code. In a terminal, set `BASE_URL`, then run `code .` |
| Connection refused | LocalStack is not running | Run `make up`, then `make url` |
| Tests pass alone but fail with `--repeat-each` | Tests share data | Give each test its own item, for example with `createdItem` |
