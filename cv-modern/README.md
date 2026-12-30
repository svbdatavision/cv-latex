# cv-modern

Bilingual CV (EN + ES) with shared `layout.sty` / `preamble.tex` and **separate content per variant**.

| Dimension | Values |
|-----------|--------|
| `language` | `en`, `es` |
| `variant` | `short` (default/resumido), `expanded` (ampliado) |

Short and expanded content are independent directories. Editing `content/*/expanded/` cannot change the short CV.

## Layout

```text
content/
├── en/
│   ├── short/              # short EN (header, summary, skills, experience, certs)
│   ├── expanded/           # expanded EN
│   ├── 40-education.tex    # shared EN education
│   ├── 50-languages.tex
│   └── 55-community.tex    # expanded CVs only
└── es/
    ├── short/              # short ES
    ├── expanded/           # ampliado ES
    ├── 40-education.tex
    ├── 50-languages.tex
    └── 55-community.tex
```

`*/30-experience.tex` holds the 18 experience entries in two groups: the Data Science & AI consulting block (`\cvgroupheader`, 11 client engagements since 01/2025) and previous professional experience. Short CVs list early-career roles with `\cventryoneline`; expanded CVs add bullets and a tech stack per entry. Databricks certifications live in `*/45-certifications.tex`. Community projects are only included by the expanded mains.

`make check` validates the entry order, dates and consulting grouping, page counts (2 short / 4 expanded), clickable Databricks links, education and language wording, and that community projects appear only in expanded CVs.

## Build

```bash
make              # short EN + ES (default; same as before)
make en           # short English
make es           # short Spanish
make expanded     # expanded EN + ES
make en-expanded  # Expanded CV (English)
make es-expanded  # CV ampliado (Spanish)
make everything   # all four PDFs
make check        # build everything + regression guard
make clean
make distclean
```

`make check` only needs Python. If `pdftotext` (poppler-utils) is installed it also validates PDF text, and with `pypdf` it checks page counts and links; otherwise it validates the separated `.tex` sources.

## Outputs

| Language | Variant | Path |
|----------|---------|------|
| English | Short | `build/en/CV_von_Bergen_Sebastian.pdf` |
| Spanish | Short | `build/es/CV_von_Bergen_Sebastian_es.pdf` |
| English | Expanded | `build/en/CV_von_Bergen_Sebastian_expanded.pdf` |
| Spanish | Ampliado | `build/es/CV_von_Bergen_Sebastian_es_ampliado.pdf` |

Photo: `../images/CV_photo_cv.jpg`, a 600×600 JPEG derived from the original `../images/CV_photo.png` (kept unchanged) so each PDF stays under 1.5 MB.

## Workiva one-shot (EN only)

`build/` is gitignored, so Workiva PDFs are not in git. Generate them locally:

```bash
bash scripts/generate_workiva_en.sh
# → build/en/CV_von_Bergen_Sebastian_Workiva_AI_ML_Security.pdf
# → build/en/CV_von_Bergen_Sebastian_expanded_Workiva_AI_ML_Security.pdf
```

This does not modify permanent short/expanded sources. Requires `pdflatex` (TeX Live).
