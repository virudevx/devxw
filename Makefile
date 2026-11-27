STACK_NAME ?= yojana-saathi-dev
REGION ?= ap-south-1
ENV ?= dev
TEMPLATE := infra/template.yaml
SAMCONFIG := infra/samconfig.toml

.PHONY: test build validate deploy logs build-frontend deploy-frontend

test:
	PYTHONPATH=backend/src python -m pytest backend/tests -v

validate:
	sam validate -t $(TEMPLATE) --region $(REGION)

build:
	sam build -t $(TEMPLATE) --config-file $(SAMCONFIG)

deploy: build
	sam deploy --config-file $(SAMCONFIG) --stack-name $(STACK_NAME) --region $(REGION) --parameter-overrides EnvironmentName=$(ENV)

build-frontend:
	cd frontend && npm ci && npm run build

deploy-frontend: build-frontend
	@BUCKET=$$(aws cloudformation describe-stacks --stack-name $(STACK_NAME) --region $(REGION) --query "Stacks[0].Outputs[?OutputKey=='FrontendBucketName'].OutputValue" --output text) && \
	DIST_ID=$$(aws cloudformation describe-stacks --stack-name $(STACK_NAME) --region $(REGION) --query "Stacks[0].Outputs[?OutputKey=='CloudFrontDistributionId'].OutputValue" --output text) && \
	aws s3 sync frontend/dist s3://$$BUCKET --delete && \
	aws cloudfront create-invalidation --distribution-id $$DIST_ID --paths "/*"

logs:
	sam logs -n IdentityAccountFunction --stack-name $(STACK_NAME) --region $(REGION) --tail
