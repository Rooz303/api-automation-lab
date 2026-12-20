# api-automation-lab

A serverless Items API (API Gateway + Lambda + DynamoDB, defined in `template.yaml`) run locally on LocalStack, with unit tests (pytest + moto) and API tests (Bruno).

## Prerequisites

- Python 3.12 (matches the Lambda runtime)
- Node.js and npm (for the Bruno CLI)
- Docker (running - "open -a Docker")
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

# 3. Node dependencies (Bruno CLI), installed from the lockfile
npm ci

# 4. Environment variables
cp .env.example .env               # then fill in LOCALSTACK_AUTH_TOKEN
```

`.env` is git-ignored. Never commit real tokens.

## Every session

```bash
source .venv/bin/activate
set -a; source .env; set +a        # export the .env values into this shell
```

Run `deactivate` when you are done.

## Make targets

| Command       | What it runs                                      | What it does                                                         |
| ------------- | ------------------------------------------------- | -------------------------------------------------------------------- |
| `make docker` | `docker info` (and `open -a Docker` if needed)    | Checks Docker is running; if not, opens Docker Desktop and waits up to 2 minutes |
| `make up`     | `make docker`, then `lstk start`                  | Makes sure Docker is running, then starts LocalStack (pinned to `2026.12.0` in `.lstk/config.toml`) |
| `make deploy` | `sam build && lstk sam deploy --config-env local` | Builds the Lambda and deploys the stack using `[local]` in `samconfig.toml` |
| `make url`    | `lstk aws cloudformation describe-stacks ...`     | Prints the `ApiUrl` output of the stack (default `apilab-local`)     |
| `make bruno-env` | Same lookup as `make url`, then edits `bruno/environments/local.yml` | Writes the current API URL into Bruno's `local` `baseUrl` (run it after each fresh deploy) |
| `make down`   | `lstk stop`                                       | Stops LocalStack                                                     |

Use another stack name with `make url STACK=<name>`.

## Start the local stack

Run these in order from the repo root:

```bash
make up          # opens Docker Desktop if it isn't running, then starts LocalStack
make deploy      # build and deploy (confirm the changeset when asked)
make bruno-env   # write the new API URL into Bruno's local environment
```

Or do the whole sequence in one line:

```bash
make up deploy bruno-env
```

Each fresh deploy gives the API a new id, so its URL changes. Run `make bruno-env` after every deploy, or Bruno will call the old URL. `make url` prints the current URL if you need it.

Quick check that the API answers:

```bash
curl "$(make url)/items"
```

## Run the tests

### Unit tests (pytest + moto)

No LocalStack needed: moto fakes DynamoDB in memory.

```bash
pytest                                  # all tests (config in pytest.ini)
pytest -v tests/unit/test_app.py        # one file, verbose
pytest -k create                        # tests whose name matches "create"
pytest --html=reports/unit.html --self-contained-html   # HTML report
```

### API tests (Bruno)

Needs the stack running and `baseUrl` up to date (`make up deploy bruno-env`). The Bruno CLI must be run from inside the `bruno/` folder.

```bash
cd bruno

npx bru run --env local              # whole collection
npx bru run Smoke --env local        # one folder
npx bru run CRUD-Flow --env local

# Reports (reports/ is git-ignored)
mkdir -p ../reports
npx bru run --env local \
  --reporter-html ../reports/bruno.html --reporter-junit ../reports/bruno.xml

cd ..
```

In the Bruno app, the `local` environment picks up the new `baseUrl` from the file. Reopen the collection if it still shows the old one.

Folders: `Smoke`, `CRUD-Flow`, `Data-Driven`. Environments: `local` and `aws` (the `aws` one expects `--env-var baseUrl=...`).

### Lint

```bash
ruff check .
ruff format --check .
```

## Shut down

```bash
make down
deactivate
```

## Typical loop

```bash
source .venv/bin/activate && set -a && source .env && set +a
make up deploy bruno-env
pytest
(cd bruno && npx bru run --env local)
make down
```
