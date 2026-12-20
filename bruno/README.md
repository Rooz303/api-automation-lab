# Bruno API tests

This folder contains the Bruno collection for the Items API. The tests send HTTP requests to the API and check the responses.

You can run the tests in two ways:

- From the command line, with the Bruno CLI (`bru`). Use this method for normal runs and for CI.
- In the Bruno desktop app. Use this method to examine or change a request.

## Folder contents

```
bruno/
├── opencollection.yml      # Collection settings (YAML format)
├── environments/
│   ├── local.yml           # baseUrl for LocalStack
│   └── aws.yml             # baseUrl is empty. CI supplies it.
├── Smoke/                  # Fast check that the API responds
│   └── List items
├── CRUD-Flow/              # Create, read, update and delete one item, in sequence
│   ├── Create item
│   ├── Get item
│   ├── Update item
│   ├── Delete item
│   └── Get deleted item    # Expects 404
├── Data-Driven/            # One request, many data rows
│   ├── POST invalid item   # Rows from ../test-data/items/invalid-items.json
│   └── POST valid item     # Rows from ../test-data/items/valid-items.csv
└── tools/                  # Helper tools. Not tests.
```

The data files are in `test-data/items/` at the repo root. The Playwright tests use the same files.

## Before you start

You must have these items on your computer:

- Docker Desktop
- LocalStack CLI (`lstk`) and AWS SAM CLI
- Node.js and npm

Install the Bruno CLI. Do this one time, from the repo root:

```bash
npm ci
npx bru --version
```

The version must agree with `package.json` (4.4.0 at the time of writing).

## Start the API

Do these steps from the repo root:

```bash
make up        # Starts Docker Desktop if necessary, then LocalStack
make deploy    # Builds and deploys the API to LocalStack
make url       # Shows the API URL
```

If `make url` shows a URL, the API is ready.

## Run the tests

Run all commands from the repo root. Do not run `make` inside `bruno/`.

| Command | What it runs | Expected result |
|---|---|---|
| `make bruno` | Smoke and CRUD-Flow. Writes reports. | 6 requests, all pass |
| `make bruno-data` | Both data-driven requests, one iteration per data row | 7 invalid rows and 4 valid rows, all pass |

The make targets get the API URL from LocalStack. You do not need to edit `local.yml`.

To test a different API, set `BASE_URL`:

```bash
make bruno BASE_URL=https://example.execute-api.eu-west-2.amazonaws.com/Prod
```

If a test fails, `make` stops with `Error 1`. CI uses this exit code to show a failure.

### Reports

`make bruno` writes two reports. Git ignores the `reports/` folder.

- `reports/bruno-report.html`: open this file in a browser.
- `reports/bruno-junit.xml`: for CI.

```bash
open reports/bruno-report.html
```

Look at the number of checks for each request. If a request shows **0/0**, it does not check anything. Examine that request.

## Run the CLI directly

Use the CLI directly to run one folder, one request or one tag. Start `bru run` from inside `bruno/`. Paths to the data files start with `../`.

```bash
cd bruno
URL=$(make -s -C .. url)

# One folder
npx bru run Smoke --env local --env-var "baseUrl=$URL"

# One request
npx bru run "CRUD-Flow/Create item.yml" --env local --env-var "baseUrl=$URL"

# By tag
npx bru run --env local --env-var "baseUrl=$URL" --tags smoke
npx bru run --env local --env-var "baseUrl=$URL" --tags regression

# Stop at the first failure
npx bru run --env local --env-var "baseUrl=$URL" --exclude-tags data-driven --bail

# One data-driven request with its data file
npx bru run "Data-Driven/POST invalid item.yml" --env local --env-var "baseUrl=$URL" \
  --json-file-path ../test-data/items/invalid-items.json
```

### Tags

| Tag | Requests |
|---|---|
| `smoke` | List items |
| `regression` | All CRUD-Flow requests |
| `negative` | Get deleted item |
| `data-driven` | Both Data-Driven requests |

When you run the full collection, always use `--exclude-tags data-driven`. The data-driven requests fail without a data file.

## Data-driven tests

One request runs one time for each row in a data file.

- `invalid-items.json`: each row has a `case` name, a `payload`, an `expectedStatus` and an `expectedError`. The request sends the payload. The test checks the status and the error text.
- `valid-items.csv`: each row has `case`, `name`, `price` and `quantity`. The request creates the item, checks the response, then deletes the item.

The output shows each test by its case name, for example `negative price → 400`. Thus you can find the failed row without the report.

To add an invalid case, use the generator: open `bruno/tools/invalid-items-generator.html` in a browser. Refer to `tools/README.md`.

To add a valid case, add a row to `valid-items.csv`. All columns must have a value.

## Use the Bruno app

1. Open Bruno.
2. Select **Open Collection** and select the `bruno/` folder.
3. Select the **local** environment (top right).
4. If the API was deployed again, its URL changed. Run `make bruno-env` from the repo root. This writes the new URL into `local.yml`.
5. Open a request and select **Send**.

Do not use **Send** on the Data-Driven requests. They need a data row, and only the CLI supplies one.

Use collection environments only. Global environments are not in the repo, and the CLI cannot see them.

## Change or add a request

Each request is one YAML file. The app saves your changes to that file.

| What | Where in the app | Where in the YAML file |
|---|---|---|
| Checks without code | **Assert** tab | `runtime.assertions` |
| JavaScript tests | **Tests** tab | `runtime.scripts`, `type: tests` |
| Script before the request | **Script > Pre Request** | `runtime.scripts`, `type: before-request` |
| Script after the request | **Script > Post Response** | `runtime.scripts`, `type: after-response` |
| Tags | **Settings > Tags** | `info.tags` |

Rules:

- Use `{{baseUrl}}` in every URL. Do not write the host.
- Put checks in the **Assert** tab, not the **Params** tab. Both tabs look the same. Params adds the values to the URL.
- For a header with a hyphen, use brackets: `res.headers["content-type"]`.
- Do not put secrets in an environment file. Put them in `bruno/.env`, which Git ignores.

**Important:** sometimes the app does not save tags or Tests tab code to the YAML file. After you save, do a check:

```bash
git diff bruno/
grep -rl "type: tests" bruno/
```

If your change is not there, add it to the YAML file directly. Close the request tab in the app first.

## Troubleshooting

| Problem | Cause | Fix |
|---|---|---|
| `No API URL found. Run: make up && make deploy` | LocalStack is not running, or the API is not deployed | Run `make up` and `make deploy` |
| `Docker is not available` | Docker Desktop is not running | Run `make up`. It starts Docker. |
| `No rule to make target 'bruno'` | You are inside `bruno/` | Go to the repo root (`cd ..`) |
| `{{baseUrl}}` is red in the app | No environment is selected | Select **local** |
| App requests fail, CLI passes | `local.yml` has an old URL | Run `make bruno-env` |
| `--tags` runs 0 requests | The tags are not in the YAML files | Add them under `info.tags` |
| Tests column shows `0/0` | The Tests code is not in the YAML file | Check `runtime.scripts` for `type: tests` |
| `Skipping invalid file` but status is PASS | A YAML file has an error. The CLI skipped it. | Repair the file. A skipped file does not fail the run. |
| Create item fails with 400 | `{{itemName}}` has no quotes in the JSON body | Use `"name": "{{itemName}}"` |
