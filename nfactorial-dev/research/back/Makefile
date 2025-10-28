POETRY=poetry

requirements:
	$(POETRY) export --without-hashes --no-interaction --no-ansi --only main -f requirements.txt -o requirements.txt

install:
	$(POETRY) install

code:
	$(POETRY) run autoflake src -r --remove-all-unused-imports --remove-duplicate-keys --remove-unused-variables --in-place
	$(POETRY) run pyupgrade --py311-plus `find src -name "*.py"`
	$(POETRY) run black src
	$(POETRY) run isort src

	$(POETRY) run mypy --strict src

	$(POETRY) run pylint --extension-pkg-whitelist='pydantic' --min-similarity-lines=15 src

	$(POETRY) run flake8 src

	$(POETRY) run bandit src -r --configfile bandit.yaml

test:
	$(POETRY) run pytest src -vv

test-cov:
	$(POETRY) run pytest --cov=back src
