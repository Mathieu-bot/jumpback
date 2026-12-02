PY ?= .venv/bin/python

check:
	$(PY) -m pytest -q

run:
	$(PY) -m jumpback

.PHONY: check run
