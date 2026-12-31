# cv-modern

Bilingual CV (EN + ES) in three profiles, with a shared `layout.sty` / `preamble.tex` and **one source of job facts per language**.

| Dimension | Values |
|-----------|--------|
| `language` | `en`, `es` |
| `variant` | `ai` (AI Engineering, 2 pages), `ds` (Data Science, 2 pages), `integral` (ampliado, 4 pages) |

Each variant has its own header, summary, skills and experience wording. Job titles (as on LinkedIn), companies, periods, project labels and logos live once per language in `content/<lang>/jobs.tex`; the contact line lives in `content/contact.tex`. Editing a variant cannot change another variant's text, and changing a job fact updates all three profiles. Spanish CVs show job titles and headlines in Spanish (for example *Científico de Datos Senior*), while company, product and certification names stay in English; compound titles use `\textbar` as separator (`Senior Data Scientist \textbar\ Project Lead`).

## Layout

```text
content/
├── contact.tex             # e-mail, LinkedIn, GitHub, city (all CVs)
├── en/
│   ├── jobs.tex            # 18 jobs: \jobKey{period}{title}{company}{project}{logo} + group headers
│   ├── ai/                 # AI Engineering EN (header, summary, skills, experience)
│   ├── ds/                 # Data Science EN
│   ├── expanded/           # Integral EN (also holds the integral certifications block)
│   ├── short/              # original short EN (legacy, frozen; its certifications block is reused by ai/ds)
│   ├── 40-education.tex
│   ├── 50-languages.tex
│   └── 55-community.tex    # integral CVs only
└── es/                     # same structure in Spanish
```

`*/30-experience.tex` lists the 18 entries in two groups: the consulting block (`\cvconsultingheader`: Senior AI Engineer & Solutions Architect · AI & Data Science Consulting · Independent Professional, 01/2025 – Present, 11 client engagements) and previous professional experience (`\cvpreviousheader`). Each entry is written as `\jobKey\style{bullets}`, where the style is `\cventry`, `\cventrycompact` or `\cventrylegacy` (with bullets), `\cvprojectline` (one-line consulting project) or `\cvoneline` (early-career role). The integral CVs keep a tech stack per entry. Spanish CVs show the photo; English CVs do not.

Skills use `\cvskillrow{Category}{items}` in the AI Engineering and Data Science CVs and `\cvskillgroup{Category}{items}` (category column on the left, items on the right) in the integral CVs. The Data Science mains widen line and entry spacing so their content spreads over both pages.

`make check` validates, for all six PDFs: job titles, companies, periods and order against the registry in `scripts/check_variants.py` (Spanish titles must match the English ones through its `ROLE_ES` table, and *Project Lead* may appear only in the AB InBev and Mercado Libre titles); the consulting grouping; headlines per profile; EN/ES bullet parity; page counts (2/2/4); file size; clickable contact and Databricks links; fonts; the photo only in Spanish; education and language wording; integral-only detail (tech stacks, test results, community projects); and forbidden wording.

## Build

```bash
make              # the six current CVs
make ai           # AI Engineering EN + ES
make ds           # Data Science EN + ES
make integral     # Integral EN + ES (alias: make expanded)
make en-ai es-ai en-ds es-ds en-integral es-integral
make legacy       # original short EN + ES
make everything   # six current CVs + legacy
make check        # build the six CVs + regression guard
make dist         # copy the six CVs to dist/
make clean
make distclean
```

`make check` only needs Python. If `pdftotext` (poppler-utils) is installed it also validates PDF text, with `pypdf` it checks page counts and links, with `pdffonts` fonts, and with `pdfimages` the photo.

## Outputs

| Profile | English | Spanish |
|---------|---------|---------|
| AI Engineering | `build/en/CV_Sebastian_von_Bergen_AI_Engineering_EN.pdf` | `build/es/CV_Sebastian_von_Bergen_AI_Engineering_ES.pdf` |
| Data Science | `build/en/CV_Sebastian_von_Bergen_Data_Science_EN.pdf` | `build/es/CV_Sebastian_von_Bergen_Data_Science_ES.pdf` |
| Integral | `build/en/CV_Sebastian_von_Bergen_Integral_EN.pdf` | `build/es/CV_Sebastian_von_Bergen_Integral_ES.pdf` |
| Legacy short | `build/en/CV_von_Bergen_Sebastian.pdf` | `build/es/CV_von_Bergen_Sebastian_es.pdf` |

Photo: `../images/CV_photo_cv.jpg`, a 600×600 JPEG derived from the original `../images/CV_photo.png` (kept unchanged) so each PDF stays under 1.5 MB.

## Workiva one-shot (EN only, archived)

`build/` is gitignored, so Workiva PDFs are not in git. Its content predates the current CVs and is not kept in sync with them. Generate them locally:

```bash
bash scripts/generate_workiva_en.sh
# → build/en/CV_von_Bergen_Sebastian_Workiva_AI_ML_Security.pdf
# → build/en/CV_von_Bergen_Sebastian_expanded_Workiva_AI_ML_Security.pdf
```

This does not modify permanent sources. Requires `pdflatex` (TeX Live).
