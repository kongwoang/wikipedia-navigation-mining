PYTHON ?= python3
export PYTHONPATH := src
export OPENBLAS_NUM_THREADS := 1
export VECLIB_MAXIMUM_THREADS := 1
.PHONY: check test budget replay example report

check:
	"$(PYTHON)" scripts/verify_release.py
	"$(PYTHON)" -m unittest discover -s tests -p test_budgets.py

test: check
	"$(PYTHON)" -m unittest discover -s tests -v

budget:
	"$(PYTHON)" -m wikinav $(ARGS)

replay: check
	"$(PYTHON)" scripts/reproduce_vi_full.py

example:
	"$(PYTHON)" scripts/verify_method_example.py

report:
	cd reports/submission/tex && latexmk -pdf -halt-on-error -jobname=Group01_Finalreport main.tex
	cp reports/submission/tex/Group01_Finalreport.pdf reports/submission/
