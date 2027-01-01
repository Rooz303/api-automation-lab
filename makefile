STACK ?= apilab-local
BRUNO_ENV ?= bruno/environments/local.yml

# Asks LocalStack for the stack's ApiUrl output (used by url and bruno-env)
URL_CMD = lstk aws cloudformation describe-stacks --stack-name $(STACK) \
  --query "Stacks[0].Outputs[?OutputKey=='ApiUrl'].OutputValue" --output text

.PHONY: docker up deploy url bruno-env down bruno bruno-data check-url pw test-all

# Start Docker Desktop if it isn't running, then wait up to 2 minutes for it
docker:
	@docker info >/dev/null 2>&1 || { \
	  echo "Docker isn't running, starting Docker Desktop..."; \
	  open -a Docker; \
	  for i in $$(seq 1 60); do \
	    docker info >/dev/null 2>&1 && break; \
	    sleep 2; \
	  done; \
	  docker info >/dev/null 2>&1 || { echo "Docker didn't start within 2 minutes"; exit 1; }; \
	}
	@echo "Docker is running"

up: docker
	lstk start

deploy:
	sam build && lstk sam deploy --config-env local

url:
	@$(URL_CMD)

# Write the current ApiUrl into baseUrl in the Bruno local environment
bruno-env:
	@URL="$$($(URL_CMD))"; \
	if [ -z "$$URL" ] || [ "$$URL" = "None" ]; then \
	  echo "No ApiUrl found. Is LocalStack up and the stack deployed?"; exit 1; \
	fi; \
	URL="$$URL" perl -i -pe 'if (/name: baseUrl/) { $$f = 1 } elsif ($$f && s/^(\s*value:).*/$$1 $$ENV{URL}/) { $$f = 0 }' $(BRUNO_ENV); \
	echo "baseUrl in $(BRUNO_ENV) is now $$URL"

down:
	lstk stop

	
# Bruno runs. The API URL is looked up once per make run, or pass your own:
#   make bruno BASE_URL=https://...
API_URL = $(or $(BASE_URL),$(shell $(URL_CMD)))
BRU = cd bruno && npx bru run --env local --env-var "baseUrl=$(API_URL)"

# Whole collection (smoke + CRUD flow) with JUnit and HTML reports
bruno: check-url
	$(BRU) --exclude-tags data-driven \
	  --reporter-junit ../reports/bruno-junit.xml \
	  --reporter-html ../reports/bruno-report.html

# Both data-driven runs: every row of both data files
bruno-data: check-url
	$(BRU) "Data-Driven/POST invalid item.yml" \
	  --json-file-path ../test-data/items/invalid-items.json \
	  --reporter-junit ../reports/bruno-data-invalid-junit.xml
	$(BRU) "Data-Driven/POST valid item.yml" \
	  --csv-file-path ../test-data/items/valid-items.csv \
	  --reporter-junit ../reports/bruno-data-valid-junit.xml

check-url:
	@URL="$(API_URL)"; \
	if [ -z "$$URL" ] || [ "$$URL" = "None" ]; then \
	  echo "No API URL found. Run: make up && make deploy"; exit 1; \
	fi; \
	echo "Testing $$URL"

# Playwright: every spec in tests/playwright, with list, JUnit and HTML reports.
# Pass extra options with ARGS, e.g. make pw ARGS="--grep @smoke"
pw: check-url
	BASE_URL="$(API_URL)" npx playwright test $(ARGS)

# Everything: Bruno collection, Bruno data-driven, then Playwright
test-all: bruno bruno-data pw