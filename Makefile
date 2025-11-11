.PHONY: up down deps sam-build sam-deploy test seed clean dev-install

up:
	docker compose up -d

down:
	docker compose down -v

deps:
	python3 -m venv .venv && . .venv/bin/activate && pip install -U pip && pip install -r requirements.txt

dev-install:
	. .venv/bin/activate && pip install -e .

sam-build:
	sam build --use-container

sam-deploy:
	sam deploy --stack-name image-service --resolve-s3 --no-confirm-changeset --capabilities CAPABILITY_IAM --config-env local

test:
	. .venv/bin/activate && pip install -e . && pytest -q

seed:
	bash scripts/bootstrap_localstack.sh

clean:
	rm -rf .aws-sam .venv .pytest_cache dist build
