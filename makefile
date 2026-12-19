STACK ?= apilab-local

.PHONY: up deploy url down

up:
	lstk start

deploy:
	sam build && lstk sam deploy --config-env local

url:
	@lstk aws cloudformation describe-stacks --stack-name $(STACK) \
	  --query "Stacks[0].Outputs[?OutputKey=='ApiUrl'].OutputValue" --output text

down:
	lstk stop
