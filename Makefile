PYTHON ?= python

.PHONY: pipeline models report report-pdf

pipeline:
	$(PYTHON) scripts/run_pipeline.py

models: pipeline
	$(PYTHON) scripts/run_models.py

report: models
	@test -f outputs/report.html || (echo "Missing outputs/report.html" && exit 1)
	@echo "Standalone HTML report generated at outputs/report.html"

report-pdf: models
	$(PYTHON) scripts/build_latex_tables.py
	mkdir -p report/figures
	cp -f outputs/figures/turnout_distribution_by_year.png report/figures/
	cp -f outputs/figures/trend_turnout_by_country.png report/figures/
	cp -f outputs/figures/turnout_vs_key_covariates_scatter.png report/figures/
	cp -f outputs/figures/coefficient_plot_model_bc.png report/figures/
	cp -f outputs/figures/partial_relationship_unemployment.png report/figures/
	cd report && pdflatex -interaction=nonstopmode report.tex
	cd report && bibtex report
	cd report && pdflatex -interaction=nonstopmode report.tex
	cd report && pdflatex -interaction=nonstopmode report.tex
	@test -f report/report.pdf || (echo "Missing report/report.pdf" && exit 1)
	@echo "PDF report generated at report/report.pdf"
