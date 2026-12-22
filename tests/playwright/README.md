# Playwright API tests

This folder contains the Playwright tests for the Items API. The tests send HTTP requests with Playwright's `request` fixture and check the responses. They do not open a browser.

The settings are in `playwright.config.ts` at the repo root.

## Folder contents

```
tests/playwright/
├── fixtures.ts       # Shared test setup: the Item type and the createdItem fixture
├── smoke.spec.ts     # Fast checks that the API responds
├── crud.spec.ts      # Create, read, update and delete one item, in sequence
└── README.md
```

The data files are in `test-data/items/` at the repo root. The Bruno tests use the same files.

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

## Set BASE_URL

The tests get the API URL from the `BASE_URL` environment variable. Set it in each new terminal tab, from the repo root:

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
| `npx playwright test` | All tests | 7 passed |
| `npx playwright test smoke` | Only `smoke.spec.ts` | 2 passed |
| `npx playwright test --grep @smoke` | Tests with the `@smoke` tag | 2 passed |
| `npx playwright test --grep @regression` | The CRUD flow | 5 passed |
| `npx playwright test --repeat-each 3 --workers 4` | All tests 3 times, in parallel | 21 passed |

Use the `--repeat-each` run to make sure that the tests do not affect each other.

If a test fails, the command exits with code 1. CI uses this exit code to show a failure.

### Tags

Tags are part of the test name, for example `'GET /items returns 200 and a list @smoke'`. Select them with `--grep`.

| Tag | Tests |
|---|---|
| `@smoke` | Both tests in `smoke.spec.ts` |
| `@regression` | All tests in `crud.spec.ts` |
| `@negative` | Read after delete returns 404 |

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

### Useful checks

| Check | Use |
|---|---|
| `expect(res.status()).toBe(201)` | Status code |
| `expect(body).toMatchObject({ name })` | Only the listed fields. Other fields are ignored. |
| `expect(value).toBeTruthy()` | The value exists and is not empty, `0` or `false` |
| `expect(Array.isArray(body.items)).toBe(true)` | The value is a list |
| `expect(res.headers()['content-type']).toContain('application/json')` | A header. Use brackets for names with a hyphen. |

## Add a test

1. Add a `test(...)` to a spec file, or make a new file that ends in `.spec.ts` in this folder.
2. Import `test` and `expect` from `./fixtures`.
3. Add a tag to the test name.
4. If the test makes an item, delete it at the end, or use `createdItem`.
5. Run `npx playwright test`, then the `--repeat-each` run.

## Troubleshooting

| Problem | Cause | Fix |
|---|---|---|
| `BASE_URL is not set` | `BASE_URL` is not set in this terminal tab | Run `export BASE_URL=$(make url)` from the repo root |
| `No rule to make target 'url'` | You are not in the repo root | Go to the repo root (`cd ~/PROJECTS/api-automation-lab`) |
| `Invalid URL` on every test | You ran the tests inside `tests/playwright/`. Playwright did not find `playwright.config.ts`, so it has no `baseURL`. | Go to the repo root and run again |
| All requests return 403 | A path starts with `/` | Remove the leading slash |
| VS Code shows `BASE_URL is not set` in the config | VS Code cannot see the variable from your terminal | Close VS Code. In a terminal, set `BASE_URL`, then run `code .` |
| Connection refused | LocalStack is not running | Run `make up`, then `make url` |
| Tests pass alone but fail with `--repeat-each` | Tests share data | Give each test its own item, for example with `createdItem` |
