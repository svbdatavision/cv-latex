# Bilingual build for cv-modern (shared layout and job data; language + variant content).
#
# Current CVs (default):
#   ai        — AI Engineering, 2 pages   (content/*/ai/)
#   ds        — Data Science, 2 pages     (content/*/ds/)
#   integral  — Integral / ampliado, 4 pages (content/*/expanded/)
# Job facts (titles, companies, periods, projects, logos) live once per language in
# content/<lang>/jobs.tex; the contact line lives in content/contact.tex.
#
# Outputs:
#   build/en/CV_Sebastian_von_Bergen_AI_Engineering_EN.pdf
#   build/es/CV_Sebastian_von_Bergen_AI_Engineering_ES.pdf
#   build/en/CV_Sebastian_von_Bergen_Data_Science_EN.pdf
#   build/es/CV_Sebastian_von_Bergen_Data_Science_ES.pdf
#   build/en/CV_Sebastian_von_Bergen_Integral_EN.pdf
#   build/es/CV_Sebastian_von_Bergen_Integral_ES.pdf
#
# Legacy (original short CVs, frozen under content/*/short/):
#   build/en/CV_von_Bergen_Sebastian.pdf
#   build/es/CV_von_Bergen_Sebastian_es.pdf
#
# Usage:
#   make                 # the six current CVs
#   make ai / make ds / make integral
#   make en-ai es-ai en-ds es-ds en-integral es-integral
#   make legacy          # original short EN + ES
#   make everything      # six current CVs + legacy
#   make check           # regression guard for the six current CVs
#   make dist            # copy the six current CVs to dist/

TEX := pdflatex
TEXFLAGS := -interaction=nonstopmode -halt-on-error

OUTDIR_EN := build/en
OUTDIR_ES := build/es
DISTDIR := dist

JOB_EN_AI := CV_Sebastian_von_Bergen_AI_Engineering_EN
JOB_ES_AI := CV_Sebastian_von_Bergen_AI_Engineering_ES
JOB_EN_DS := CV_Sebastian_von_Bergen_Data_Science_EN
JOB_ES_DS := CV_Sebastian_von_Bergen_Data_Science_ES
JOB_EN_INTEGRAL := CV_Sebastian_von_Bergen_Integral_EN
JOB_ES_INTEGRAL := CV_Sebastian_von_Bergen_Integral_ES
JOB_EN_LEGACY := CV_von_Bergen_Sebastian
JOB_ES_LEGACY := CV_von_Bergen_Sebastian_es

LOGOS := $(wildcard assets/logos/*)
PHOTO := ../images/CV_photo_cv.jpg

SHARED_DEPS := preamble.tex layout.sty $(LOGOS) $(PHOTO)
CURRENT_DEPS := preamble.expanded.tex content/contact.tex $(SHARED_DEPS)

VARIANT_BASENAMES := 00-header.tex 10-summary.tex 20-skills.tex 30-experience.tex
LANG_SHARED = content/$(1)/jobs.tex content/$(1)/40-education.tex content/$(1)/50-languages.tex

EN_AI_CONTENT := $(addprefix content/en/ai/,$(VARIANT_BASENAMES)) content/en/short/45-certifications.tex $(call LANG_SHARED,en)
ES_AI_CONTENT := $(addprefix content/es/ai/,$(VARIANT_BASENAMES)) content/es/short/45-certifications.tex $(call LANG_SHARED,es)
EN_DS_CONTENT := $(addprefix content/en/ds/,$(VARIANT_BASENAMES)) content/en/short/45-certifications.tex $(call LANG_SHARED,en)
ES_DS_CONTENT := $(addprefix content/es/ds/,$(VARIANT_BASENAMES)) content/es/short/45-certifications.tex $(call LANG_SHARED,es)
EN_INTEGRAL_CONTENT := $(addprefix content/en/expanded/,$(VARIANT_BASENAMES)) content/en/expanded/45-certifications.tex \
	$(call LANG_SHARED,en) content/en/55-community.tex
ES_INTEGRAL_CONTENT := $(addprefix content/es/expanded/,$(VARIANT_BASENAMES)) content/es/expanded/45-certifications.tex \
	$(call LANG_SHARED,es) content/es/55-community.tex
EN_LEGACY_CONTENT := $(addprefix content/en/short/,$(VARIANT_BASENAMES) 45-certifications.tex) \
	content/en/40-education.tex content/en/50-languages.tex
ES_LEGACY_CONTENT := $(addprefix content/es/short/,$(VARIANT_BASENAMES) 45-certifications.tex) \
	content/es/40-education.tex content/es/50-languages.tex

PDF_EN_AI := $(OUTDIR_EN)/$(JOB_EN_AI).pdf
PDF_ES_AI := $(OUTDIR_ES)/$(JOB_ES_AI).pdf
PDF_EN_DS := $(OUTDIR_EN)/$(JOB_EN_DS).pdf
PDF_ES_DS := $(OUTDIR_ES)/$(JOB_ES_DS).pdf
PDF_EN_INTEGRAL := $(OUTDIR_EN)/$(JOB_EN_INTEGRAL).pdf
PDF_ES_INTEGRAL := $(OUTDIR_ES)/$(JOB_ES_INTEGRAL).pdf
PDF_EN_LEGACY := $(OUTDIR_EN)/$(JOB_EN_LEGACY).pdf
PDF_ES_LEGACY := $(OUTDIR_ES)/$(JOB_ES_LEGACY).pdf

CURRENT_PDFS := $(PDF_EN_AI) $(PDF_ES_AI) $(PDF_EN_DS) $(PDF_ES_DS) $(PDF_EN_INTEGRAL) $(PDF_ES_INTEGRAL)

.PHONY: all ai ds integral expanded en-ai es-ai en-ds es-ds en-integral es-integral \
	legacy en-legacy es-legacy everything check dist clean distclean

all: ai ds integral

ai: en-ai es-ai
ds: en-ds es-ds
integral: en-integral es-integral
expanded: integral

en-ai: $(PDF_EN_AI)
es-ai: $(PDF_ES_AI)
en-ds: $(PDF_EN_DS)
es-ds: $(PDF_ES_DS)
en-integral: $(PDF_EN_INTEGRAL)
es-integral: $(PDF_ES_INTEGRAL)

legacy: en-legacy es-legacy
en-legacy: $(PDF_EN_LEGACY)
es-legacy: $(PDF_ES_LEGACY)

everything: all legacy

$(PDF_EN_AI): main.en.ai.tex $(CURRENT_DEPS) $(EN_AI_CONTENT)
	@mkdir -p $(OUTDIR_EN)
	$(TEX) $(TEXFLAGS) -output-directory=$(OUTDIR_EN) -jobname=$(JOB_EN_AI) $<

$(PDF_ES_AI): main.es.ai.tex $(CURRENT_DEPS) $(ES_AI_CONTENT)
	@mkdir -p $(OUTDIR_ES)
	$(TEX) $(TEXFLAGS) -output-directory=$(OUTDIR_ES) -jobname=$(JOB_ES_AI) $<

$(PDF_EN_DS): main.en.ds.tex $(CURRENT_DEPS) $(EN_DS_CONTENT)
	@mkdir -p $(OUTDIR_EN)
	$(TEX) $(TEXFLAGS) -output-directory=$(OUTDIR_EN) -jobname=$(JOB_EN_DS) $<

$(PDF_ES_DS): main.es.ds.tex $(CURRENT_DEPS) $(ES_DS_CONTENT)
	@mkdir -p $(OUTDIR_ES)
	$(TEX) $(TEXFLAGS) -output-directory=$(OUTDIR_ES) -jobname=$(JOB_ES_DS) $<

$(PDF_EN_INTEGRAL): main.en.expanded.tex $(CURRENT_DEPS) $(EN_INTEGRAL_CONTENT)
	@mkdir -p $(OUTDIR_EN)
	$(TEX) $(TEXFLAGS) -output-directory=$(OUTDIR_EN) -jobname=$(JOB_EN_INTEGRAL) $<

$(PDF_ES_INTEGRAL): main.es.expanded.tex $(CURRENT_DEPS) $(ES_INTEGRAL_CONTENT)
	@mkdir -p $(OUTDIR_ES)
	$(TEX) $(TEXFLAGS) -output-directory=$(OUTDIR_ES) -jobname=$(JOB_ES_INTEGRAL) $<

$(PDF_EN_LEGACY): main.en.tex $(SHARED_DEPS) $(EN_LEGACY_CONTENT)
	@mkdir -p $(OUTDIR_EN)
	$(TEX) $(TEXFLAGS) -output-directory=$(OUTDIR_EN) -jobname=$(JOB_EN_LEGACY) $<

$(PDF_ES_LEGACY): main.es.tex $(SHARED_DEPS) $(ES_LEGACY_CONTENT)
	@mkdir -p $(OUTDIR_ES)
	$(TEX) $(TEXFLAGS) -output-directory=$(OUTDIR_ES) -jobname=$(JOB_ES_LEGACY) $<

check: all
	@python3 scripts/check_variants.py

dist: all
	@mkdir -p $(DISTDIR)
	cp $(CURRENT_PDFS) $(DISTDIR)/

clean:
	rm -f $(foreach d,$(OUTDIR_EN) $(OUTDIR_ES),$(foreach e,pdf aux log out,$(d)/*.$(e)))

distclean:
	rm -rf build $(DISTDIR)
