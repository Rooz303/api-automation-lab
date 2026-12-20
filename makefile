STACK ?= apilab-local
BRUNO_ENV ?= bruno/environments/local.yml

# Asks LocalStack for the stack's ApiUrl output (used by url and bruno-env)
URL_CMD = lstk aws cloudformation describe-stacks --stack-name $(STACK) \
  --query "Stacks[0].Outputs[?OutputKey=='ApiUrl'].OutputValue" --output text

.PHONY: docker up deploy url bruno-env down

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
