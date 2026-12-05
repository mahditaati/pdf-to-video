.PHONY: help install run compact dry overwrite test

help:
	@echo "make install    create .venv and install dependencies"
	@echo "make run        convert all PDFs in input/ to output/"
	@echo "make dry        show what would be converted"
	@echo "make overwrite  convert again and replace existing videos"
	@echo "make test       run the tests"

install:
	python3 -m venv .venv
	.venv/bin/pip install -r requirements.txt

run:
	@./run.sh

compact:
	@./run.sh compact

dry:
	@./run.sh dry

overwrite:
	@./run.sh overwrite

test:
	@./run.sh test
