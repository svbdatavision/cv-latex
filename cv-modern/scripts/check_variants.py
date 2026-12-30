#!/usr/bin/env python3
"""Regression guard: four distinct short/expanded CV PDFs must coexist.

Requires only Python + built PDFs. Optional content-text checks run when
``pdftotext`` (poppler-utils) is available; otherwise source .tex markers
are validated instead so ``make check`` works without Poppler. Link checks
run when ``pypdf`` is importable; font checks run when ``pdffonts`` is available.
"""

from __future__ import annotations

import hashlib
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PDFS = {
    "en_short": ROOT / "build/en/CV_von_Bergen_Sebastian.pdf",
    "es_short": ROOT / "build/es/CV_von_Bergen_Sebastian_es.pdf",
    "en_expanded": ROOT / "build/en/CV_von_Bergen_Sebastian_expanded.pdf",
    "es_expanded": ROOT / "build/es/CV_von_Bergen_Sebastian_es_ampliado.pdf",
}

SOURCES = {
    "en_short": ROOT / "content/en/short",
    "es_short": ROOT / "content/es/short",
    "en_expanded": ROOT / "content/en/expanded",
    "es_expanded": ROOT / "content/es/expanded",
}

MAINS = {
    "en_short": ROOT / "main.en.tex",
    "es_short": ROOT / "main.es.tex",
    "en_expanded": ROOT / "main.en.expanded.tex",
    "es_expanded": ROOT / "main.es.expanded.tex",
}

EXPECTED_PAGES = {"en_short": 2, "es_short": 2, "en_expanded": 4, "es_expanded": 4}

# Markers that belong only to the expanded variant (must NOT appear in short).
EXPANDED_ONLY = (
    "Brighterion",
    "Cybersource",
    "HDBSCAN",
    "QUALIFY",
    "Tech Stack:",
    "Tecnologías:",
)

# Markers that should remain in short skills/summary after the integral update.
SHORT_MARKERS = {
    "en_short": ("FastAPI", "LLM-as-a-Judge", "Microsoft Fabric"),
    "es_short": ("FastAPI", "LLM-as-a-Judge", "Microsoft Fabric"),
}

HEADLINE = (
    "Senior Data Scientist | AI Engineer | Generative AI & Agentic AI",
    "AI Solution Architecture | Technical Leadership",
)

# (company as written in .tex, period EN, period ES); first 11 = consulting block.
EXPERIENCE = (
    ("SierraCol Energy", "Since 10/2026", "Desde 10/2026"),
    ("Arcos Dorados", "Since 09/2026", "Desde 09/2026"),
    ("Aurora / HeliOS", "09/2026", "09/2026"),
    ("Colcomercio", "08/2026 -- 10/2026", None),
    ("Colsubsidio", "07/2026 -- 09/2026", None),
    ("Tiendas D1", "06/2026 -- 07/2026", None),
    ("Agrosuper", "05/2026 -- 06/2026", None),
    ("Accenture", "03/2026 -- 04/2026", None),
    ("Isapre Colmena", "12/2025 -- 03/2026", None),
    ("Unilever", "05/2025 -- 11/2025", None),
    ("Megatronix", "01/2025 -- 04/2025", None),
    ("Banco Galicia", "02/2024 -- 12/2024", None),
    ("AB InBev", "08/2023 -- 01/2024", None),
    ("Mercado Libre", "04/2021 -- 07/2023", None),
    ("Ixpandit -- Fintech Factory", "08/2019 -- 03/2021", None),
    ("Inworx", "09/2018 -- 07/2019", None),
    ("QBE Insurance", "10/2015 -- 08/2018", None),
    ("Rosa Ban Plásticos", "03/2013 -- 09/2015", None),
)
CONSULTING_COUNT = 11
GROUP_HEADERS = {
    "en": ("Data Science & AI Consulting", "Previous Professional Experience"),
    "es": ("Consultoría en Data Science e Inteligencia Artificial", "Experiencia profesional anterior"),
}

EDUCATION = {
    "en": ("Coursework in Actuarial Science", "University of Buenos Aires (UBA) – Faculty of Economic Sciences"),
    "es": ("Estudios en Ciencias Actuariales (sin finalizar)", "Universidad de Buenos Aires (UBA) – Facultad de Ciencias Económicas"),
}
LANGUAGES = {
    "en": ("Spanish – Native", "English – Upper-Intermediate (B2)"),
    "es": ("Español – Nativo", "Inglés – Intermedio alto (B2)"),
}

# Test-suite results (Arcos Dorados DEV invoices and unit tests, Colsubsidio tests): expanded CVs only.
TEST_METRICS = ("58", "213", "411")
# Scope metrics kept in every CV (Isapre Colmena workloads, Tiendas D1 NDA types).
SCOPE_METRICS = {
    "en": ("four production Machine Learning and SQL workloads", "six NDA contract types"),
    "es": ("cuatro cargas de trabajo productivas", "seis tipologías de contratos NDA"),
}

# Expanded technical skills: six categories, no repeats, same count per category in EN and ES.
SKILL_CATEGORIES = 6
# Official tool/technique names that both expanded CVs must list verbatim.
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
    "CRISP-DM", "TDSP",
)
# Skills awaiting confirmation: must not be listed as competencies until confirmed.
PENDING_SKILLS = (
    "Vector Search", "Vector Databases", "LLM Observability", "Context Engineering", "Guardrails",
    "Reranking", "Chunking", "Cross-Validation", "Explainability", "SHAP", "A/B Testing", "LightGBM",
    "Asynchronous", "Azure OpenAI", "Unity Catalog", "PostgreSQL", "MySQL", "Model Serving", "Pydantic",
)

FORBIDDEN_PATTERNS = (
    r"Selected Client Projects",
    r"Proyectos (de cliente|seleccionados)",
    r"\b28\s+(of|de)\s+34\b",
    r"courses completed|materias aprobadas",
    r"\b(Degree|Bachelor|Graduated|Licenciad[oa]|Egresad[oa]|Título)\b",
    r"\b(Advanced(?! SQL\b)|Fluent|C1)\b",
    r"[Nn]ivel avanzado|Avanzado|Fluido",
    r"\bContractor\b|\bcontractor\b",
)

DATABRICKS_URIS = (
    "https://credentials.databricks.com/208351a4-7c42-4c8c-a444-e2648bf7d2d0#acc.zuXAP2Jw",
    "https://credentials.databricks.com/654cbc79-a20a-43ae-85cf-0bfe663a28bd#acc.9UvQAf4b",
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_sources(variant_dir: Path) -> str:
    parts = []
    for name in (
        "00-header.tex",
        "10-summary.tex",
        "20-skills.tex",
        "30-experience.tex",
        "45-certifications.tex",
    ):
        path = variant_dir / name
        if path.exists():
            parts.append(path.read_text(encoding="utf-8"))
    return "\n".join(parts)


def pdf_text(path: Path) -> str:
    return subprocess.check_output(
        ["pdftotext", "-layout", str(path), "-"],
        text=True,
        errors="replace",
    )


def lang_of(key: str) -> str:
    return key.split("_", 1)[0]


def validate_markers(label: str, texts: dict[str, str]) -> None:
    for key, markers in SHORT_MARKERS.items():
        for marker in markers:
            if marker not in texts[key]:
                raise AssertionError(f"{label}: short {key} missing original marker {marker!r}")

    for key in ("en_short", "es_short"):
        for marker in EXPANDED_ONLY:
            if marker in texts[key]:
                raise AssertionError(
                    f"{label}: short {key} unexpectedly contains expanded marker {marker!r}"
                )

    for key in ("en_expanded", "es_expanded"):
        hits = [m for m in EXPANDED_ONLY if m in texts[key]]
        if len(hits) < 3:
            raise AssertionError(
                f"{label}: expanded {key} looks too thin on expanded markers: {hits}"
            )


ENTRY_RE = re.compile(
    r"\\cventry(?:compact|legacy)?\{(?P<period>[^{}]*)\}\{(?P<role>[^{}]*)\}\{(?P<company>[^{}]*)\}"
    r"|\\cventryoneline\{(?P<period1>[^{}]*)\}\{(?P<role1>[^{}]*)\}\{(?P<company1>[^{}]*)\}"
)


def validate_experience_sources() -> None:
    for key, src in SOURCES.items():
        tex = (src / "30-experience.tex").read_text(encoding="utf-8")
        entries = [
            (m.group("period") or m.group("period1"), m.group("company") or m.group("company1"))
            for m in ENTRY_RE.finditer(tex)
        ]
        companies = [c for _, c in entries]
        expected = [c for c, _, _ in EXPERIENCE]
        if companies != expected:
            raise AssertionError(f"sources: {key} experience order/count mismatch: {companies}")
        es = lang_of(key) == "es"
        for (period, company), (_, en_period, es_period) in zip(entries, EXPERIENCE):
            want = (es_period or en_period) if es else en_period
            if period != want:
                raise AssertionError(f"sources: {key} {company} period {period!r} != {want!r}")
        consulting_hdr = tex.find("\\cvgroupheader{")
        previous_hdr = tex.find("\\cvgroupheader{", consulting_hdr + 1)
        if consulting_hdr < 0 or previous_hdr < 0:
            raise AssertionError(f"sources: {key} missing consulting/previous group headers")
        first_previous = tex.find("{" + EXPERIENCE[CONSULTING_COUNT][0] + "}")
        last_consulting = tex.find("{" + EXPERIENCE[CONSULTING_COUNT - 1][0] + "}")
        if not (consulting_hdr < last_consulting < previous_hdr < first_previous):
            raise AssertionError(f"sources: {key} consulting block boundaries are wrong")

    for key, main in MAINS.items():
        has_community = "55-community" in main.read_text(encoding="utf-8")
        if has_community != key.endswith("expanded"):
            raise AssertionError(f"sources: {key} community section presence is wrong")


SKILL_FLOW_RE = re.compile(r"\\cvskillcategory\{(?P<cat>[^{}]*)\}\s*\\cvskillflow\{(?P<items>(?:[^{}]|\{[^{}]*\})*)\}")


def expanded_skills(lang: str) -> list[tuple[str, list[str]]]:
    tex = (SOURCES[f"{lang}_expanded"] / "20-skills.tex").read_text(encoding="utf-8")
    cats = []
    for m in SKILL_FLOW_RE.finditer(tex):
        items = re.findall(r"\{[^{}]*\}|[^,]+", m.group("items"))
        cats.append((m.group("cat"), [i.strip().strip("{}").strip() for i in items if i.strip()]))
    return cats


def validate_expanded_skills() -> None:
    by_lang = {lang: expanded_skills(lang) for lang in ("en", "es")}
    for lang, cats in by_lang.items():
        if len(cats) != SKILL_CATEGORIES:
            raise AssertionError(f"sources: {lang}_expanded has {len(cats)} skill categories, expected {SKILL_CATEGORIES}")
        seen: dict[str, str] = {}
        for cat, items in cats:
            for item in items:
                norm = item.lower()
                if norm in seen:
                    raise AssertionError(f"sources: {lang}_expanded skill {item!r} repeated in {seen[norm]!r} and {cat!r}")
                seen[norm] = cat
        flat = " · ".join(i for _, items in cats for i in items)
        for skill in EXPANDED_SKILLS_COMMON:
            if skill not in flat:
                raise AssertionError(f"sources: {lang}_expanded skills missing {skill!r}")
        for skill in PENDING_SKILLS:
            if skill.lower() in flat.lower():
                raise AssertionError(f"sources: {lang}_expanded lists unconfirmed skill {skill!r}")
    for (en_cat, en_items), (es_cat, es_items) in zip(by_lang["en"], by_lang["es"]):
        if len(en_items) != len(es_items):
            raise AssertionError(
                f"sources: skill category {en_cat!r}/{es_cat!r} has {len(en_items)} EN vs {len(es_items)} ES items"
            )


def pdf_company(company: str) -> str:
    return company.replace(" -- ", " – ")


def validate_pdf_text(key: str, text: str) -> None:
    lang = lang_of(key)
    flat = re.sub(r"\s+", " ", text)
    for line in HEADLINE:
        if line not in flat:
            raise AssertionError(f"pdfs: {key} missing headline line {line!r}")

    positions = []
    for company, _, _ in EXPERIENCE:
        needle = "— " + pdf_company(company)
        count = flat.count(needle)
        if count != 1:
            raise AssertionError(f"pdfs: {key} expected {needle!r} once, found {count}")
        positions.append(flat.index(needle))
    if positions != sorted(positions):
        raise AssertionError(f"pdfs: {key} experience entries are out of order")

    consulting, previous = GROUP_HEADERS[lang]
    c_pos, p_pos = flat.find(consulting), flat.find(previous)
    if c_pos < 0 or p_pos < 0:
        raise AssertionError(f"pdfs: {key} missing experience group headers")
    if not (c_pos < positions[0] and positions[CONSULTING_COUNT - 1] < p_pos < positions[CONSULTING_COUNT]):
        raise AssertionError(f"pdfs: {key} consulting block does not hold the 11 consulting entries")

    for pattern in FORBIDDEN_PATTERNS:
        match = re.search(pattern, flat)
        if match:
            raise AssertionError(f"pdfs: {key} contains forbidden text {match.group(0)!r}")

    for snippet in EDUCATION[lang] + LANGUAGES[lang]:
        if snippet not in flat:
            raise AssertionError(f"pdfs: {key} missing {snippet!r}")

    has_community = "Prendiendo Empat" in flat
    if has_community != key.endswith("expanded"):
        raise AssertionError(f"pdfs: {key} community section presence is wrong")

    if "LLM-as-a-Judge" not in flat:
        raise AssertionError(f"pdfs: {key} missing Arcos Dorados marker 'LLM-as-a-Judge'")

    for metric in TEST_METRICS:
        present = re.search(rf"\b{metric}\b", flat) is not None
        if present != key.endswith("expanded"):
            raise AssertionError(
                f"pdfs: {key} test metric {metric!r} must appear only in expanded CVs"
            )

    for marker in SCOPE_METRICS[lang]:
        if marker not in flat:
            raise AssertionError(f"pdfs: {key} missing scope metric {marker!r}")

    if key.endswith("expanded"):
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
BAD_CHARS = re.compile(r"[\x00-\x08\x0b\x0e-\x1f\ufffd\ufb00-\ufb06]")


def validate_extraction(key: str, text: str) -> None:
    flat = re.sub(r"\s+", " ", text)
    for word in EXTRACTION_WORDS[lang_of(key)]:
        if key.endswith("short") and word == "Empatía":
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


def validate_pdf_structure(key: str, path: Path) -> str:
    try:
        from pypdf import PdfReader
    except ImportError:
        return "skipped (pypdf not installed)"
    reader = PdfReader(str(path))
    pages = len(reader.pages)
    if pages != EXPECTED_PAGES[key]:
        raise AssertionError(f"pdfs: {key} has {pages} pages, expected {EXPECTED_PAGES[key]}")
    uris = set()
    for page in reader.pages:
        for annot in page.get("/Annots") or []:
            action = annot.get_object().get("/A")
            if action and action.get("/URI"):
                uris.add(str(action["/URI"]))
    for uri in DATABRICKS_URIS:
        if uri not in uris:
            raise AssertionError(f"pdfs: {key} missing clickable Databricks link {uri}")
    meta = " ".join(str(v) for v in (reader.metadata or {}).values())
    for pattern in FORBIDDEN_PATTERNS[2:5]:
        if re.search(pattern, meta):
            raise AssertionError(f"pdfs: {key} metadata contains forbidden text")
    return "on"


def main() -> int:
    missing = [k for k, p in PDFS.items() if not p.exists()]
    if missing:
        print(f"FAIL: missing PDFs: {missing}", file=sys.stderr)
        return 1

    hashes = {k: sha256(p) for k, p in PDFS.items()}
    if len(set(hashes.values())) != 4:
        print(f"FAIL: PDF hashes are not all distinct: {hashes}", file=sys.stderr)
        return 1

    names = [p.name for p in PDFS.values()]
    if len(set(names)) != 4:
        print(f"FAIL: PDF filenames collide: {names}", file=sys.stderr)
        return 1

    # Always validate separated source trees (no external tools required).
    short_exp = ROOT / "content/en/short/30-experience.tex"
    expanded_exp = ROOT / "content/en/expanded/30-experience.tex"
    if short_exp.read_text(encoding="utf-8") == expanded_exp.read_text(encoding="utf-8"):
        print("FAIL: short and expanded experience sources are identical", file=sys.stderr)
        return 1

    source_texts = {k: read_sources(p) for k, p in SOURCES.items()}
    try:
        validate_markers("sources", source_texts)
        validate_experience_sources()
        validate_expanded_skills()
    except AssertionError as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1

    if shutil.which("pdftotext"):
        try:
            pdf_texts = {k: pdf_text(p) for k, p in PDFS.items()}
            validate_markers("pdfs", pdf_texts)
            for key, text in pdf_texts.items():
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

    try:
        struct_notes = {k: validate_pdf_structure(k, p) for k, p in PDFS.items()}
    except AssertionError as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    struct_note = f"page-count/link checks: {set(struct_notes.values()).pop()}"

    print("OK: four distinct short/expanded CV PDFs validated")
    print(f"  {pdf_note}")
    print(f"  {struct_note}")
    print(f"  {font_note}")
    for k, p in PDFS.items():
        print(f"  {k}: {p.relative_to(ROOT)} ({p.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
