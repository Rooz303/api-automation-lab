# api-automation-lab

[![CI](https://github.com/Rooz303/api-automation-lab/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Rooz303/api-automation-lab/actions/workflows/ci.yml)

A serverless Items API (API Gateway + Lambda + DynamoDB, defined in `template.yaml`) that runs locally on LocalStack. The repo has three test suites:

- **Unit tests** (pytest + moto): test the Lambda code with a fake DynamoDB. No LocalStack needed.
- **Bruno API tests**: a request collection, run with the Bruno CLI or the Bruno app.
- **Playwright API tests** (TypeScript): code-based API tests with fixtures, schema checks, database checks and data-driven tests. No browser.

Bruno and Playwright read the same data files in `test-data/items/`.

## Repo layout

```
api-automation-lab/
├── src/app.py                  # Lambda handler: routes, validation, DynamoDB calls
├── template.yaml               # SAM template: API Gateway routes, Lambda, DynamoDB table
├── samconfig.toml              # SAM deploy settings ([local] for LocalStack)
├── Makefile                    # Start, deploy and test commands (see below)
├── playwright.config.ts        # Playwright settings: BASE_URL, reporters
├── pytest.ini                  # pytest settings
├── tests/
│   ├── unit/                   # pytest + moto unit tests
│   └── playwright/             # Playwright API tests (see tests/playwright/README.md)
├── bruno/                      # Bruno collection (see bruno/README.md)
│   └── tools/                  # invalid-items generator (see bruno/tools/README.md)
├── test-data/items/            # Shared by Bruno and Playwright
│   ├── invalid-items.json      # Bad payloads, each with its expected status and error
│   └── valid-items.csv         # Good items, one per row
└── reports/                    # Test reports (git-ignored)
```

## Prerequisites

- Python 3.12 (matches the Lambda runtime)
- Node.js and npm (for the Bruno CLI and Playwright)
- Docker Desktop
- AWS SAM CLI (`sam`)
- LocalStack CLI (`lstk`) and a LocalStack auth token

## First-time setup

Run everything from the repo root.

```bash
# 1. Python virtual environment
python3.12 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 2. Python dev dependencies
python -m pip install --upgrade pip
pip install -r requirements-dev.txt

# 3. Node dependencies (Bruno CLI, Playwright, ajv, csv-parse, faker, AWS SDK), from the lockfile
npm ci

# 4. Environment variables
cp .env.example .env               # then fill in LOCALSTACK_AUTH_TOKEN
```

The Playwright tests do not need browsers. Do not run `npx playwright install`.

`.env` is git-ignored. Never commit real tokens.

## Every session

```bash
source .venv/bin/activate
set -a; source .env; set +a        # export the .env values into this shell
make up deploy                     # start LocalStack and deploy the API
```

Run `make down` and `deactivate` when you are done.

**Always run commands from the repo root.** The Makefile, `playwright.config.ts` and the `test-data/` paths are all relative to it. From `tests/playwright`, use `cd ../..` to get back.

## Make targets

| Command | What it does |
|---|---|
| `make docker` | Checks Docker is running. If not, opens Docker Desktop and waits up to 2 minutes |
| `make up` | Runs `make docker`, then starts LocalStack (pinned to `2026.12.0` in `.lstk/config.toml`) |
| `make deploy` | `sam build`, then deploys the stack to LocalStack with `[local]` in `samconfig.toml` |
| `make url` | Prints the API URL (the stack's `ApiUrl` output, default stack `apilab-local`) |
| `make bruno-env` | Writes the current API URL into Bruno's `local` environment, for the Bruno app |
| `make bruno` | Bruno collection (Smoke and CRUD-Flow), with JUnit and HTML reports |
| `make bruno-data` | Bruno data-driven requests: every row of both data files |
| `make pw` | All Playwright tests, with list, JUnit and HTML reports |
| `make pw ARGS="..."` | Playwright with extra options, for example `make pw ARGS="--grep @smoke"` |
| `make test-all` | `make bruno`, `make bruno-data`, then `make pw`. Stops at the first failure |
| `make down` | Stops LocalStack |

The test targets look up the API URL themselves, so you don't need to set `BASE_URL`. To test a different API, pass it: `make pw BASE_URL=https://...`. Use another stack name with `make url STACK=<name>`.

If the stack isn't running, the test targets stop with `No API URL found. Run: make up && make deploy`.

## Start the local stack

```bash
make up          # opens Docker Desktop if it isn't running, then starts LocalStack
make deploy      # build and deploy (confirm the changeset when asked)
```

Or in one line: `make up deploy`.

Each fresh deploy gives the API a new id, so its URL changes, and the DynamoDB table starts empty. The `make` test targets always use the current URL. If you use the Bruno app, run `make bruno-env` after each deploy. If you run Playwright directly, set `BASE_URL` again.

### Check the stack

```bash
lstk status                                                       # LocalStack running?
make url                                                          # stack deployed? (prints the URL)
curl -s -o /dev/null -w '%{http_code}\n' "$(make -s url)/items"   # API answering? (200)
```

To look at the data, open the LocalStack web app: **Resource Browser > DynamoDB > `apilab-local-items`** (region `us-east-1`). It's usually empty after a test run, because the tests delete the items they create.

## Run the tests

### Everything

```bash
pytest           # unit tests
make test-all    # Bruno, Bruno data-driven, then Playwright
```

### Unit tests (pytest + moto)

No LocalStack needed: moto fakes DynamoDB in memory.

```bash
pytest                                  # all tests (config in pytest.ini), 27 at the time of writing
pytest -v tests/unit/test_app.py        # one file, verbose
pytest -k create                        # tests whose name matches "create"
pytest --html=reports/unit.html --self-contained-html   # HTML report
```

### Bruno API tests

```bash
make bruno        # Smoke and CRUD-Flow: 6 requests
make bruno-data   # one iteration per row: 7 invalid rows, 9 valid rows
```

Details, tags, running single requests and using the Bruno app: [bruno/README.md](bruno/README.md).

### Playwright API tests

```bash
make pw                              # all tests: 55 at the time of writing
make pw ARGS="--grep @smoke"         # by tag: @smoke, @regression, @negative
make pw ARGS="-g 'negative price →'" # one test by name
```

| Spec file | What it tests |
|---|---|
| `smoke.spec.ts` | The API answers: list returns 200, create returns 201 |
| `crud.spec.ts` | One item through create, read, update, delete, then 404 |
| `schema.spec.ts` | Item, list and error bodies match JSON schemas (`schemas.ts`, `ajv`) |
| `backend.spec.ts` | Reads DynamoDB directly with the AWS SDK: created items are stored, deleted items are gone |
| `data-driven.spec.ts` | One test per row of `invalid-items.json` and `valid-items.csv`, plus 20 faker items (fixed seed) |
| `edge-cases.spec.ts` | Unknown routes and wrong methods (403 from API Gateway), malformed and empty bodies (400) |

Shared code: `fixtures.ts` (the `createdItem` fixture, which deletes its item after the test), `data.ts` (loads the data files and builds the faker items) and `schemas.ts`.

Open the HTML report:

```bash
npx playwright show-report reports/playwright-report
```

Details, running without `make`, traces and troubleshooting: [tests/playwright/README.md](tests/playwright/README.md).

### Reports

All reports go to `reports/`, which Git ignores.

| Report | Written by |
|---|---|
| `reports/bruno-report.html`, `reports/bruno-junit.xml` | `make bruno` |
| `reports/playwright-report/`, `reports/playwright-junit.xml` | `make pw` |
| `reports/unit.html` | `pytest --html=...` |

### Test data

`test-data/items/` is shared by Bruno and Playwright, so a new row is tested by both.

- `invalid-items.json`: each row has `case`, `payload`, `expectedStatus` and `expectedError`. To add rows, use `bruno/tools/invalid-items-generator.html` (see [bruno/tools/README.md](bruno/tools/README.md)).
- `valid-items.csv`: columns `case`, `name`, `price`, `quantity`. Every column needs a value.

### Lint

```bash
ruff check .
ruff format --check .
```

## API behaviour worth knowing

- Routes: `GET /items`, `POST /items`, `GET /items/{id}`, `PUT /items/{id}`, `DELETE /items/{id}`.
- Status codes: 201 create, 200 read and update, 204 delete, 400 bad input, 404 item not found.
- A route or method that isn't in `template.yaml` (for example `PATCH /items` or `GET /nope`) gets **403 from API Gateway**. The Lambda never runs, so its own 404 and 405 replies are not reachable from outside.
- Errors have a `message`. Validation errors (400 from bad fields) also have a `details` list, one line per problem.
- The API URL has a stage path (`/Prod`). In Playwright, call paths without a leading slash (`'items'`, not `'/items'`), or the stage is dropped and you get 403.

## Shut down

```bash
make down
deactivate
```

## Typical loop

```bash
source .venv/bin/activate && set -a && source .env && set +a
make up deploy
pytest
make test-all
make down
```

## Troubleshooting

| Problem | Cause | Fix |
|---|---|---|
| `No rule to make target ...` | You're not in the repo root | `cd` to the repo root (from `tests/playwright`: `cd ../..`) |
| `No API URL found. Run: make up && make deploy` | LocalStack isn't running, or the stack isn't deployed | `make up deploy` |
| `Docker is not available` | Docker Desktop isn't running | `make up` starts it |
| Playwright: `Invalid URL` on every test | Run from inside `tests/playwright/`, so `playwright.config.ts` wasn't found | Run from the repo root |
| Playwright: `BASE_URL is not set` | Ran `npx playwright test` without `BASE_URL` | Use `make pw`, or `export BASE_URL=$(make url)` first |
| Playwright: `ENOENT ... test-data/items/...` | Run from inside `tests/playwright/` | Run from the repo root |
| VS Code shows `BASE_URL is not set` in the config | VS Code can't see your terminal's variables | Set `BASE_URL` in a terminal, then open VS Code from it with `code .` |
| Bruno app calls an old URL | The API was deployed again | `make bruno-env` |
