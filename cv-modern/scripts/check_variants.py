#!/usr/bin/env python3
"""Regression guard for the six current CVs (AI Engineering, Data Science, Integral; EN + ES).

Requires only Python + built PDFs. Optional content-text checks run when
``pdftotext`` (poppler-utils) is available; otherwise only source checks run so
``make check`` works without Poppler. Link checks run when ``pypdf`` is importable;
font checks run when ``pdffonts`` is available; photo checks when ``pdfimages`` is.
"""

from __future__ import annotations

import hashlib
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VARIANTS = ("ai", "ds", "integral")
LANGS = ("en", "es")
KEYS = tuple(f"{lang}_{variant}" for variant in VARIANTS for lang in LANGS)

PDF_NAMES = {"ai": "AI_Engineering", "ds": "Data_Science", "integral": "Integral"}
PDFS = {
    f"{lang}_{v}": ROOT / f"build/{lang}/CV_Sebastian_von_Bergen_{PDF_NAMES[v]}_{lang.upper()}.pdf"
    for v in VARIANTS
    for lang in LANGS
}
SOURCE_DIRS = {"ai": "ai", "ds": "ds", "integral": "expanded"}
SOURCES = {f"{lang}_{v}": ROOT / f"content/{lang}/{SOURCE_DIRS[v]}" for v in VARIANTS for lang in LANGS}
MAINS = {
    f"{lang}_{v}": ROOT / (f"main.{lang}.expanded.tex" if v == "integral" else f"main.{lang}.{v}.tex")
    for v in VARIANTS
    for lang in LANGS
}

EXPECTED_PAGES = {"ai": 2, "ds": 2, "integral": 4}
MAX_PDF_BYTES = 1_500_000

# Spanish equivalent of every English role used in titles and headlines (Spanish CVs show roles in Spanish).
# Compound titles are split on " / " and " | " and translated part by part.
ROLE_ES = {
    "Senior AI Engineer & Solutions Architect": "Ingeniero de IA Senior y Arquitecto de Soluciones",
    "Senior AI Engineer": "Ingeniero de IA Senior",
    "AI Solutions Architect": "Arquitecto de Soluciones de IA",
    "AI Engineer": "Ingeniero de IA",
    "Technical Architect": "Arquitecto Técnico",
    "Data Architect": "Arquitecto de Datos",
    "Generative AI Engineer": "Ingeniero de IA Generativa",
    "Senior Data Scientist": "Científico de Datos Senior",
    "Data Scientist": "Científico de Datos",
    "Project Lead": "Líder de Proyecto",
    "AI & Automation Engineer": "Ingeniero de IA y Automatización",
    "AI Automation Developer": "Desarrollador de Automatizaciones con IA",
    "Management Control Analyst": "Analista de Control de Gestión",
    "Risk Management Analyst": "Analista de Gestión de Riesgos",
    "Administrative & Accounting Analyst": "Analista Administrativo Contable",
    "Generative AI & Agentic AI": "IA Generativa e IA Agéntica",
    "AI Solution Architecture": "Arquitectura de Soluciones de IA",
    "Technical Leadership": "Liderazgo Técnico",
}


def role_es(title: str) -> str:
    """Spanish equivalent of an English title, translating each ' / ' or ' | ' part via ROLE_ES."""
    parts = re.split(r"( / | \| )", title)
    try:
        return "".join(p if p in (" / ", " | ") else ROLE_ES[p] for p in parts)
    except KeyError as exc:
        raise AssertionError(f"checks: no Spanish equivalent registered for role {exc.args[0]!r}") from None


HEADLINES_EN = {
    "ai": ("Senior AI Engineer | Data Scientist",
           "Generative AI · Agentic AI · Solution Architecture · Technical Leadership"),
    "ds": ("Senior Data Scientist | AI Engineer",
           "Machine Learning · Predictive Modeling · Fraud & Risk Analytics"),
    "integral": ("Senior Data Scientist | AI Engineer | Generative AI & Agentic AI",
                 "AI Solution Architecture | Technical Leadership"),
}
HEADLINES_ES_SECOND = {
    "ai": "IA Generativa · IA Agéntica · Arquitectura de Soluciones · Liderazgo Técnico",
    "ds": "Machine Learning · Modelado Predictivo · Analítica de Fraude y Riesgo",
    "integral": role_es(HEADLINES_EN["integral"][1]),
}
HEADLINES = {
    "en": HEADLINES_EN,
    "es": {v: (role_es(first), HEADLINES_ES_SECOND[v]) for v, (first, _) in HEADLINES_EN.items()},
}

# Job facts as on LinkedIn: (macro key, company, EN title, EN period, ES period). First 11 = consulting block.
# The Spanish title is role_es(EN title).
EXPERIENCE = (
    ("SierraCol", "SierraCol Energy", "AI Solutions Architect", "Since 10/2026", "Desde 10/2026"),
    ("Arcos", "Arcos Dorados", "AI Engineer / Technical Architect", "Since 09/2026", "Desde 09/2026"),
    ("Aurora", "Aurora / HeliOS", "Data Architect / AI Engineer", "09/2026", "09/2026"),
    ("Colcomercio", "Colcomercio", "AI Engineer", "08/2026 -- 10/2026", None),
    ("Colsubsidio", "Colsubsidio", "AI Engineer", "07/2026 -- 09/2026", None),
    ("DOne", "Tiendas D1", "Generative AI Engineer", "06/2026 -- 07/2026", None),
    ("Agrosuper", "Agrosuper", "AI Engineer", "05/2026 -- 06/2026", None),
    ("Accenture", "Accenture", "AI Engineer", "03/2026 -- 04/2026", None),
    ("Colmena", "Isapre Colmena", "Data Scientist", "12/2025 -- 03/2026", None),
    ("Unilever", "Unilever", "AI \\& Automation Engineer", "05/2025 -- 11/2025", None),
    ("Megatronix", "Megatronix", "AI Automation Developer", "01/2025 -- 04/2025", None),
    ("Galicia", "Banco Galicia", "Senior Data Scientist", "02/2024 -- 12/2024", None),
    ("ABInBev", "AB InBev", "Senior Data Scientist \\textbar\\ Project Lead", "08/2023 -- 01/2024", None),
    ("Meli", "Mercado Libre", "Data Scientist \\textbar\\ Project Lead", "04/2021 -- 07/2023", None),
    ("Ixpandit", "Ixpandit -- Fintech Factory", "Data Scientist", "08/2019 -- 03/2021", None),
    ("Inworx", "Inworx", "Management Control Analyst", "09/2018 -- 07/2019", None),
    ("QBE", "QBE Insurance", "Risk Management Analyst", "10/2015 -- 08/2018", None),
    ("RosaBan", "Rosa Ban Plásticos", "Administrative \\& Accounting Analyst", "03/2013 -- 09/2015", None),
)
CONSULTING_COUNT = 11
# "Project Lead" belongs only to these two LinkedIn titles.
PROJECT_LEAD = {"en": "Project Lead", "es": "Líder de Proyecto"}
PROJECT_LEAD_COMPANIES = ("AB InBev", "Mercado Libre")
CONSULTING_GROUP = {
    "en": ("Senior AI Engineer & Solutions Architect", "AI & Data Science Consulting",
           "Independent Professional", "01/2025 – Present"),
    "es": (role_es("Senior AI Engineer & Solutions Architect"), "AI & Data Science Consulting",
           "Profesional independiente", "01/2025 – Actualidad"),
}
PREVIOUS_GROUP = {"en": "Previous Professional Experience", "es": "Experiencia profesional anterior"}

EDUCATION = {
    "en": ("Coursework in Actuarial Science", "University of Buenos Aires (UBA) – Faculty of Economic Sciences"),
    "es": ("Estudios en Ciencias Actuariales (sin finalizar)", "Universidad de Buenos Aires (UBA) – Facultad de Ciencias Económicas"),
}
LANGUAGES = {
    "en": ("Spanish – Native", "English – Upper-Intermediate (B2)"),
    "es": ("Español – Nativo", "Inglés – Intermedio alto (B2)"),
}

# Integral-only detail: per-entry tech stacks, SQL detail and the test-suite results.
INTEGRAL_ONLY = {"en": ("Tech Stack:", "QUALIFY"), "es": ("Tecnologías:", "QUALIFY")}
TEST_METRICS = ("58", "213", "411")

# Profile markers each focused CV must keep.
PROFILE_MARKERS = {
    "ai": ("LangGraph", "LLM-as-a-Judge", "FastAPI", "Databricks Asset Bundles", "Microsoft Fabric"),
    "ds": ("Brighterion", "Cybersource", "HDBSCAN", "SageMaker", "LLM-as-a-Judge"),
    "integral": ("LangGraph", "LLM-as-a-Judge", "FastAPI", "Brighterion", "HDBSCAN"),
}
SCOPE_METRICS = {
    "en_ai": ("four production Machine Learning and SQL workloads", "six NDA contract types"),
    "es_ai": ("cuatro procesos productivos de Machine Learning y SQL", "seis tipologías de contratos NDA"),
    "en_ds": ("four production Machine Learning and SQL workloads",),
    "es_ds": ("cuatro procesos productivos de Machine Learning y SQL",),
    "en_integral": ("four production Machine Learning and SQL workloads", "six NDA contract types"),
    "es_integral": ("cuatro cargas de trabajo productivas", "seis tipologías de contratos NDA"),
}

# Integral technical skills: six categories, no repeats, same count per category in EN and ES.
SKILL_CATEGORIES = 6
# Official tool/technique names that both integral CVs must list verbatim.
EXPANDED_SKILLS_COMMON = (
    "LLMs", "RAG", "Embeddings", "NLP", "OCR", "Document AI", "LLM-as-a-Judge", "LangChain", "LangGraph",
    "Structured Outputs", "XGBoost", "Random Forest", "SVM", "PCA", "K-Means", "DBSCAN", "HDBSCAN",
    "ARIMA", "SARIMA", "CNN", "RNN", "Scikit-learn", "Pandas", "NumPy", "OpenCV", "Python", "JavaScript",
    "PySpark", "Apache Spark", "Spark SQL", "ETL/ELT", "Delta Lake", "Azure Databricks", "Microsoft Fabric",
    "Fabric Data Agents", "Azure AI Foundry", "Azure AI Search", "Azure Functions", "Azure Cosmos DB",
    "Azure Key Vault", "Microsoft Entra ID", "Lakehouse", "Direct Lake", "Amazon SageMaker",
    "Google Cloud Platform (GCP)", "BigQuery", "Snowflake", "MongoDB", "SAP HANA", "Power BI", "Tableau",
    "MLflow", "GitHub", "Azure DevOps", "Docker", "CI/CD", "Databricks Asset Bundles", "Databricks Jobs",
    "FastAPI", "REST APIs", "Pytest", "n8n", "Webhooks", "Production Readiness", "Scrum", "Kanban",
    "CRISP-DM", "TDSP", "Vector Search", "Guardrails", "A/B Testing", "SHAP", "LightGBM", "Azure OpenAI",
    "Unity Catalog", "PostgreSQL", "MySQL",
)
# Two-page CVs keep a curated skills block: a few rows, a bounded number of items.
SKILL_ROWS = 6
SKILL_ITEMS_RANGE = (25, 55)

FORBIDDEN_PATTERNS = (
    r"Selected Client Projects",
    r"Proyectos (de cliente|seleccionados)",
    r"\b28\s+(of|de)\s+34\b",
    r"courses completed|materias aprobadas",
    r"\b(Degree|Bachelor|Graduated|Licenciad[oa]|Egresad[oa]|Título)\b",
    r"\b(Advanced(?! SQL\b)|Fluent|C1)\b",
    r"[Nn]ivel avanzado|Avanzado|Fluido",
    r"\bContractor\b|\bcontractor\b",
    r"\bFounder\b|\bFundador\b",
    r"DataVision",
    r"Puerto Rico",
    r"Workiva",
    r"Solutions Architect Consulting",
    r"(7\+ years|más de 7 años)( of experience)? (in|en|de) (Generative AI|IA generativa|GenAI)",
)
METADATA_PATTERNS = FORBIDDEN_PATTERNS[2:5]
# Spanish CVs name every role in Spanish; English role names may only survive inside certification names.
ES_ENGLISH_ROLES = (
    r"\bData Scientist\b",
    r"(?<!Generative )\bAI Engineer\b(?! Associate)",
    r"\b(Solutions|Technical|Data) Architect\b",
    r"\bProject Lead\b",
    r"\b(Developer|Analyst)\b",
)

DATABRICKS_URIS = (
    "https://credentials.databricks.com/208351a4-7c42-4c8c-a444-e2648bf7d2d0#acc.zuXAP2Jw",
    "https://credentials.databricks.com/654cbc79-a20a-43ae-85cf-0bfe663a28bd#acc.9UvQAf4b",
)
CONTACT_URIS = (
    "mailto:sebastianvonbergen@gmail.com",
    "https://www.linkedin.com/in/sebastian-von-bergen",
    "https://www.github.com/svbdatavision",
)
PHOTO_SIZE = "600x600"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def lang_of(key: str) -> str:
    return key.split("_", 1)[0]


def variant_of(key: str) -> str:
    return key.split("_", 1)[1]


def tex_to_text(value: str) -> str:
    return value.replace("\\&", "&").replace(" -- ", " – ").replace("\\textbar\\ ", "| ")


def title_for(lang: str, en_title: str) -> str:
    """Expected title as rendered text in the given language."""
    text = tex_to_text(en_title)
    return role_es(text) if lang == "es" else text


def read_sources(key: str) -> str:
    names = ("00-header.tex", "10-summary.tex", "20-skills.tex", "30-experience.tex")
    return "\n".join((SOURCES[key] / n).read_text(encoding="utf-8") for n in names)


def pdf_text(path: Path) -> str:
    return subprocess.check_output(["pdftotext", "-layout", str(path), "-"], text=True, errors="replace")


# --- Source checks -----------------------------------------------------------------------------

JOB_DEF_RE = re.compile(
    r"^\\newcommand\{\\job(?P<key>\w+)\}\[1\]\{#1\{(?P<period>[^{}]*)\}\{(?P<title>[^{}]*)\}"
    r"\{(?P<company>[^{}]*)\}\{(?P<project>[^{}]*)\}\{(?P<logo>[^{}]*)\}\}$",
    re.M,
)
JOB_USE_RE = re.compile(r"\\job(?P<key>\w+)\\(?P<style>cventry|cventrycompact|cventrylegacy|cvprojectline|cvoneline)\b")


def job_defs(lang: str) -> dict[str, dict[str, str]]:
    tex = (ROOT / f"content/{lang}/jobs.tex").read_text(encoding="utf-8")
    return {m.group("key"): m.groupdict() for m in JOB_DEF_RE.finditer(tex)}


def validate_job_data() -> None:
    defs = {lang: job_defs(lang) for lang in LANGS}
    for lang, jobs in defs.items():
        if list(jobs) != [k for k, *_ in EXPERIENCE]:
            raise AssertionError(f"sources: {lang}/jobs.tex keys/order mismatch: {list(jobs)}")
        for key, company, title, en_period, es_period in EXPERIENCE:
            job = jobs[key]
            want_period = (es_period or en_period) if lang == "es" else en_period
            if job["company"] != company:
                raise AssertionError(f"sources: {lang}/jobs.tex {key} company {job['company']!r} != {company!r}")
            want_title = title_for(lang, title)
            if tex_to_text(job["title"]) != want_title:
                raise AssertionError(f"sources: {lang}/jobs.tex {key} title {job['title']!r} != {want_title!r}")
            if (PROJECT_LEAD[lang] in job["title"]) != (company in PROJECT_LEAD_COMPANIES):
                raise AssertionError(f"sources: {lang}/jobs.tex {key} {PROJECT_LEAD[lang]!r} only belongs to AB InBev and Mercado Libre")
            if job["period"] != want_period:
                raise AssertionError(f"sources: {lang}/jobs.tex {key} period {job['period']!r} != {want_period!r}")
    for key, *_ in EXPERIENCE:
        if defs["en"][key]["logo"] != defs["es"][key]["logo"]:
            raise AssertionError(f"sources: {key} logo differs between EN and ES")
        if bool(defs["en"][key]["project"]) != bool(defs["es"][key]["project"]):
            raise AssertionError(f"sources: {key} project label present in only one language")


def job_blocks(tex: str) -> list[tuple[str, str, str]]:
    """(key, style, body) for every job invocation, in order."""
    uses = list(JOB_USE_RE.finditer(tex))
    blocks = []
    for i, m in enumerate(uses):
        end = uses[i + 1].start() if i + 1 < len(uses) else len(tex)
        body = tex[m.end():end].split("\\cvpreviousheader")[0]
        blocks.append((m.group("key"), m.group("style"), body))
    return blocks


def validate_experience_sources() -> None:
    expected = [k for k, *_ in EXPERIENCE]
    bullets: dict[str, list[tuple[str, str, int]]] = {}
    for key in KEYS:
        tex = (SOURCES[key] / "30-experience.tex").read_text(encoding="utf-8")
        if re.search(r"(?m)^\s*\\cventry(?:compact|legacy|oneline)?\{", tex) or "\\cvgroupheader{" in tex:
            raise AssertionError(f"sources: {key} bypasses content/{lang_of(key)}/jobs.tex with a literal entry")
        blocks = job_blocks(tex)
        if [b[0] for b in blocks] != expected:
            raise AssertionError(f"sources: {key} experience order/count mismatch: {[b[0] for b in blocks]}")
        consulting = tex.find("\\cvconsultingheader")
        previous = tex.find("\\cvpreviousheader")
        first = tex.find("\\job" + expected[0] + "\\")
        last_consulting = tex.find("\\job" + expected[CONSULTING_COUNT - 1] + "\\")
        first_previous = tex.find("\\job" + expected[CONSULTING_COUNT] + "\\")
        if not (0 <= consulting < first <= last_consulting < previous < first_previous):
            raise AssertionError(f"sources: {key} consulting block boundaries are wrong")
        bullets[key] = [(k, style, body.count("\\item")) for k, style, body in blocks]
    for variant in VARIANTS:
        en, es = bullets[f"en_{variant}"], bullets[f"es_{variant}"]
        for (job, en_style, en_n), (_, es_style, es_n) in zip(en, es):
            if en_style != es_style or en_n != es_n:
                raise AssertionError(
                    f"sources: {variant} {job}: EN {en_style}/{en_n} bullets vs ES {es_style}/{es_n}"
                )

    for key, main in MAINS.items():
        text = main.read_text(encoding="utf-8")
        if f"\\input{{content/{lang_of(key)}/jobs}}" not in text:
            raise AssertionError(f"sources: {key} main does not load content/{lang_of(key)}/jobs")
        if ("55-community" in text) != (variant_of(key) == "integral"):
            raise AssertionError(f"sources: {key} community section presence is wrong")

    texts = {k: (SOURCES[k] / "30-experience.tex").read_text(encoding="utf-8") for k in KEYS}
    if len({texts[f"en_{v}"] for v in VARIANTS}) != len(VARIANTS):
        raise AssertionError("sources: two EN variants share the same experience section")


SKILL_GROUP_RE = re.compile(r"\\cvskillgroup\{(?P<cat>[^{}]*)\}\{(?P<items>(?:[^{}]|\{[^{}]*\})*)\}")
SKILL_ROW_RE = re.compile(r"\\cvskillrow\{(?P<cat>[^{}]*)\}\{(?P<items>(?:[^{}]|\{[^{}]*\})*)\}")


def split_items(raw: str) -> list[str]:
    items = re.findall(r"\{[^{}]*\}|[^,]+", raw)
    return [i.strip().strip("{}").strip() for i in items if i.strip()]


def skills(key: str) -> list[tuple[str, list[str]]]:
    tex = (SOURCES[key] / "20-skills.tex").read_text(encoding="utf-8")
    rx = SKILL_GROUP_RE if variant_of(key) == "integral" else SKILL_ROW_RE
    return [(m.group("cat"), split_items(m.group("items"))) for m in rx.finditer(tex)]


def validate_skills() -> None:
    by_key = {key: skills(key) for key in KEYS}
    for key, cats in by_key.items():
        integral = variant_of(key) == "integral"
        want_rows = SKILL_CATEGORIES if integral else SKILL_ROWS
        if len(cats) != want_rows:
            raise AssertionError(f"sources: {key} has {len(cats)} skill categories, expected {want_rows}")
        seen: dict[str, str] = {}
        for cat, items in cats:
            for item in items:
                norm = item.lower()
                if norm in seen:
                    raise AssertionError(f"sources: {key} skill {item!r} repeated in {seen[norm]!r} and {cat!r}")
                seen[norm] = cat
        total = sum(len(items) for _, items in cats)
        if integral:
            flat = " · ".join(i for _, items in cats for i in items)
            for skill in EXPANDED_SKILLS_COMMON:
                if skill not in flat:
                    raise AssertionError(f"sources: {key} skills missing {skill!r}")
        elif not SKILL_ITEMS_RANGE[0] <= total <= SKILL_ITEMS_RANGE[1]:
            raise AssertionError(f"sources: {key} lists {total} skills, expected {SKILL_ITEMS_RANGE}")
    for variant in VARIANTS:
        for (en_cat, en_items), (es_cat, es_items) in zip(by_key[f"en_{variant}"], by_key[f"es_{variant}"]):
            if len(en_items) != len(es_items):
                raise AssertionError(
                    f"sources: {variant} skill category {en_cat!r}/{es_cat!r} has {len(en_items)} EN vs {len(es_items)} ES items"
                )


# --- PDF checks ----------------------------------------------------------------------------------

def validate_pdf_text(key: str, text: str) -> None:
    lang, variant = lang_of(key), variant_of(key)
    flat = re.sub(r"\s+", " ", text)
    integral = variant == "integral"

    for line in HEADLINES[lang][variant]:
        if line not in flat:
            raise AssertionError(f"pdfs: {key} missing headline line {line!r}")

    positions = []
    for _, company, title, en_period, es_period in EXPERIENCE:
        needle = "— " + tex_to_text(company)
        count = flat.count(needle)
        if count != 1:
            raise AssertionError(f"pdfs: {key} expected {needle!r} once, found {count}")
        positions.append(flat.index(needle))
        shown = title_for(lang, title)
        title_re = rf"(?m)^\s*{re.escape(shown)} — {re.escape(tex_to_text(company))}(\s|$)"
        if not re.search(title_re, text):
            raise AssertionError(f"pdfs: {key} {company} is not shown with its LinkedIn title {shown!r}")
        period = tex_to_text((es_period or en_period) if lang == "es" else en_period)
        if period not in flat:
            raise AssertionError(f"pdfs: {key} {company} period {period!r} missing")
    if positions != sorted(positions):
        raise AssertionError(f"pdfs: {key} experience entries are out of order")

    for part in CONSULTING_GROUP[lang]:
        if part not in flat:
            raise AssertionError(f"pdfs: {key} consulting header lacks {part!r}")
    c_pos, p_pos = flat.find(CONSULTING_GROUP[lang][0]), flat.find(PREVIOUS_GROUP[lang])
    if c_pos < 0 or p_pos < 0:
        raise AssertionError(f"pdfs: {key} missing experience group headers")
    if not (c_pos < positions[0] and positions[CONSULTING_COUNT - 1] < p_pos < positions[CONSULTING_COUNT]):
        raise AssertionError(f"pdfs: {key} consulting block does not hold the 11 consulting entries")

    lead = PROJECT_LEAD[lang]
    lead_lines = [line for line in text.splitlines() if lead in line]
    if len(lead_lines) != len(PROJECT_LEAD_COMPANIES) or flat.count(lead) != len(PROJECT_LEAD_COMPANIES) or not all(
        any(f"— {c}" in line for c in PROJECT_LEAD_COMPANIES) for line in lead_lines
    ):
        raise AssertionError(f"pdfs: {key} {lead!r} must appear only in the AB InBev and Mercado Libre titles")

    for pattern in FORBIDDEN_PATTERNS + (ES_ENGLISH_ROLES if lang == "es" else ()):
        match = re.search(pattern, flat)
        if match:
            raise AssertionError(f"pdfs: {key} contains forbidden text {match.group(0)!r}")

    for snippet in EDUCATION[lang] + LANGUAGES[lang]:
        if snippet not in flat:
            raise AssertionError(f"pdfs: {key} missing {snippet!r}")

    if ("Prendiendo Empat" in flat) != integral:
        raise AssertionError(f"pdfs: {key} community section presence is wrong")

    for marker in INTEGRAL_ONLY[lang]:
        if (marker in flat) != integral:
            raise AssertionError(f"pdfs: {key} marker {marker!r} must appear only in the integral CV")

    for metric in TEST_METRICS:
        if (re.search(rf"\b{metric}\b", flat) is not None) != integral:
            raise AssertionError(f"pdfs: {key} test metric {metric!r} must appear only in the integral CV")

    for marker in PROFILE_MARKERS[variant] + SCOPE_METRICS[key]:
        if marker not in flat:
            raise AssertionError(f"pdfs: {key} missing marker {marker!r}")

    if integral:
        for skill in EXPANDED_SKILLS_COMMON:
            if skill not in flat:
                raise AssertionError(f"pdfs: {key} skills section lost {skill!r}")


# Words with fi/fl/ff ligatures and accents that ATS parsers must extract verbatim.
EXTRACTION_WORDS = {
    "en": ("Certified", "flows", "MLflow", "Databricks Certified Generative AI Engineer Associate",
           "Databricks Certified Machine Learning Engineer Associate", "Plásticos", "Empatía"),
    "es": ("Certified", "finalizar", "flujos", "MLflow", "Databricks Certified Generative AI Engineer Associate",
           "Databricks Certified Machine Learning Engineer Associate", "Económicas", "Diseñé",
           "Inglés", "FORMACIÓN ACADÉMICA"),
}
INTEGRAL_ONLY_WORDS = {"Empatía"}
BAD_CHARS = re.compile(r"[\x00-\x08\x0b\x0e-\x1f\ufffd\ufb00-\ufb06]")


def validate_extraction(key: str, text: str) -> None:
    flat = re.sub(r"\s+", " ", text)
    for word in EXTRACTION_WORDS[lang_of(key)]:
        if variant_of(key) != "integral" and word in INTEGRAL_ONLY_WORDS:
            continue
        if word not in flat:
            raise AssertionError(f"pdfs: {key} text extraction lost {word!r}")
    bad = BAD_CHARS.search(text)
    if bad:
        raise AssertionError(f"pdfs: {key} extracted text has unexpected character {bad.group(0)!r}")


def validate_fonts(key: str, path: Path) -> None:
    out = subprocess.check_output(["pdffonts", str(path)], text=True, errors="replace")
    for line in out.splitlines()[2:]:
        if "Type 3" in line:
            raise AssertionError(f"pdfs: {key} uses a Type 3 font: {line.split()[0]}")
        cols = line.split()
        if len(cols) >= 4 and cols[-3] != "yes":
            raise AssertionError(f"pdfs: {key} font without Unicode map: {cols[0]}")


def validate_photo(key: str, path: Path) -> None:
    out = subprocess.check_output(["pdfimages", "-list", str(path)], text=True, errors="replace")
    sizes = {f"{c[3]}x{c[4]}" for c in (line.split() for line in out.splitlines()[2:]) if len(c) > 4}
    if (PHOTO_SIZE in sizes) != (lang_of(key) == "es"):
        raise AssertionError(f"pdfs: {key} photo must appear only in the Spanish CVs")


def validate_pdf_structure(key: str, path: Path) -> str:
    if path.stat().st_size > MAX_PDF_BYTES:
        raise AssertionError(f"pdfs: {key} is {path.stat().st_size} bytes, limit {MAX_PDF_BYTES}")
    try:
        from pypdf import PdfReader
    except ImportError:
        return "skipped (pypdf not installed)"
    reader = PdfReader(str(path))
    pages = len(reader.pages)
    if pages != EXPECTED_PAGES[variant_of(key)]:
        raise AssertionError(f"pdfs: {key} has {pages} pages, expected {EXPECTED_PAGES[variant_of(key)]}")
    uris = set()
    for page in reader.pages:
        for annot in page.get("/Annots") or []:
            action = annot.get_object().get("/A")
            if action and action.get("/URI"):
                uris.add(str(action["/URI"]))
    for uri in DATABRICKS_URIS + CONTACT_URIS:
        if uri not in uris:
            raise AssertionError(f"pdfs: {key} missing clickable link {uri}")
    meta = " ".join(str(v) for v in (reader.metadata or {}).values())
    for pattern in METADATA_PATTERNS:
        if re.search(pattern, meta):
            raise AssertionError(f"pdfs: {key} metadata contains forbidden text")
    return "on"


def main() -> int:
    missing = [k for k, p in PDFS.items() if not p.exists()]
    if missing:
        print(f"FAIL: missing PDFs: {missing}", file=sys.stderr)
        return 1

    hashes = {k: sha256(p) for k, p in PDFS.items()}
    if len(set(hashes.values())) != len(PDFS):
        print(f"FAIL: PDF hashes are not all distinct: {hashes}", file=sys.stderr)
        return 1
    names = [p.name for p in PDFS.values()]
    if len(set(names)) != len(PDFS):
        print(f"FAIL: PDF filenames collide: {names}", file=sys.stderr)
        return 1

    try:
        validate_job_data()
        validate_experience_sources()
        validate_skills()
        for key in KEYS:
            read_sources(key)
    except AssertionError as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1

    if shutil.which("pdftotext"):
        try:
            for key, path in PDFS.items():
                text = pdf_text(path)
                validate_pdf_text(key, text)
                validate_extraction(key, text)
        except AssertionError as exc:
            print(f"FAIL: {exc}", file=sys.stderr)
            return 1
        pdf_note = "pdf text checks: on"
    else:
        pdf_note = "pdf text checks: skipped (pdftotext not installed; source checks used)"

    if shutil.which("pdffonts"):
        try:
            for key, path in PDFS.items():
                validate_fonts(key, path)
        except AssertionError as exc:
            print(f"FAIL: {exc}", file=sys.stderr)
            return 1
        font_note = "font checks: on (no Type 3, Unicode maps present)"
    else:
        font_note = "font checks: skipped (pdffonts not installed)"

    if shutil.which("pdfimages"):
        try:
            for key, path in PDFS.items():
                validate_photo(key, path)
        except AssertionError as exc:
            print(f"FAIL: {exc}", file=sys.stderr)
            return 1
        photo_note = "photo checks: on (Spanish CVs only)"
    else:
        photo_note = "photo checks: skipped (pdfimages not installed)"

    try:
        struct_notes = {k: validate_pdf_structure(k, p) for k, p in PDFS.items()}
    except AssertionError as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    struct_note = f"page-count/link/size checks: {set(struct_notes.values()).pop()}"

    print(f"OK: {len(PDFS)} distinct CV PDFs validated (AI Engineering, Data Science, Integral; EN + ES)")
    print(f"  {pdf_note}")
    print(f"  {struct_note}")
    print(f"  {font_note}")
    print(f"  {photo_note}")
    for k, p in PDFS.items():
        print(f"  {k}: {p.relative_to(ROOT)} ({p.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
