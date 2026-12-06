# Run `just` to list the recipes.
default:
    @just --list

# Rewrite the code in ruff's format
format:
    uv run ruff format .

# Static checks: ruff lint rules and mypy types
lint:
    uv run ruff check .
    uv run mypy .

# Run the tests
test *args:
    uv run pytest {{ args }}

# Fetch factory_models/ from Git LFS. Sets up the LFS filter in this clone first: without it git sees a fetched model as changed and commits it as a plain file.
fetch-models:
    git lfs install --local
    git lfs pull

# Everything a change has to pass: format, static checks, tests. Changes no file.
check:
    uv run ruff format --check .
    just lint
    just test
