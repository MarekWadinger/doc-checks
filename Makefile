.PHONY: install test doc-check doc-check-make-refs doc-check-cd-refs doc-check-py-imports doc-check-trees doc-check-env-vars doc-check-endpoints doc-check-mermaid doc-check-links doc-check-code-refs doc-check-latex-cites doc-check-chktex doc-check-latex-log pre-commit build

install:
	uv sync --all-groups
	uv run pre-commit install

doc-check:
	uv run doc-check

doc-check-make-refs:
	uv run doc-check-make-refs

doc-check-cd-refs:
	uv run doc-check-cd-refs

doc-check-py-imports:
	uv run doc-check-py-imports

doc-check-trees:
	uv run doc-check-trees

doc-check-env-vars:
	uv run doc-check-env-vars

doc-check-endpoints:
	uv run doc-check-endpoints

doc-check-mermaid:
	uv run doc-check-mermaid

doc-check-latex-cites:
	uv run doc-check-latex-cites

doc-check-chktex:
	uv run doc-check-chktex

doc-check-latex-log:
	uv run doc-check-latex-log

doc-check-links:
	uv run doc-check-links

doc-check-code-refs:
	uv run doc-check-code-refs

test:
	uv run pytest

pre-commit:
	uv run pre-commit run --all-files

build:
	uv build
