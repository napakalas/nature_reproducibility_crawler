# Nature Reproducibility Crawler

A pipeline that fetches scientific papers from [OpenAlex](https://openalex.org/), extracts code repository and dataset URLs from their full text (via Europe PMC), stores results in a local SQLite database, and exports them to CSV.

## Quick Start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python src/cli.py
```

Create a `.env` file in the project root before running:

```bash
OPENALEX_EMAIL=your@email.com
```

Non-interactive run (without prompts):

```bash
python src/crawler.py && python src/extractor.py && python src/reporter.py
```

## Project Structure

```
nature-reproducibility-crawler/
├── src/
│   ├── cli.py          # Interactive pipeline runner (recommended)
│   ├── config.py       # Shared crawl/report configuration
│   ├── crawler.py      # Fetch papers from OpenAlex
│   ├── extractor.py    # Extract repo/dataset URLs from full text
│   ├── reporter.py     # Export results to CSV
│   └── database.py     # SQLAlchemy models and DB helpers
├── data/
│   └── extracted_papers.csv   # Output CSV (generated)
├── tests/
├── requirements.txt
└── .env                        # API config (create manually)
```

---

## Installation

### 1. Prerequisites

- Python 3.9+

### 2. Clone the repository

```bash
git clone <repo-url>
cd nature-reproducibility-crawler
```

### 3. Create and activate a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate   # macOS / Linux
# .venv\Scripts\activate    # Windows
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure environment variables

Create a `.env` file in the project root:

```bash
OPENALEX_EMAIL=your@email.com
```

> The email is used for OpenAlex's [polite pool](https://docs.openalex.org/how-to-use-the-api/rate-limits-and-authentication), which provides faster and more reliable API access. It is optional but strongly recommended.

---

## Running the Scripts

Run all commands from the project root.

## Recommended: Interactive CLI

Use the CLI to run the full workflow with prompts.

```bash
python src/cli.py
```

The CLI supports:
- Skipping crawler and going straight to extractor
- Changing keywords at runtime
- Changing concept filter ID at runtime (with OpenAlex concept lookup tip)
- Choosing max results (`default`, custom number, or `all`)
- Showing paper counts from SQLite before/after each step
- Confirming crawler/extractor/report steps interactively

---

## Configuration

Shared defaults for crawler and reporter are in `src/config.py`:

```python
KEYWORDS = ["organ"]
EXCLUDE_KEYWORDS = ["genomic", "proteomic"]
SOURCE_NAME = "Scientific Data"
MAX_RESULTS = 150
CONCEPT_ID = "C2909438"  # Anatomy
```

Set `CONCEPT_ID = None` to disable concept filtering.

---

## Running Individual Scripts (Manual)

If you do not use the CLI, run each script directly:

```bash
python src/crawler.py
python src/extractor.py
python src/reporter.py
```

### Step 1 — Crawl papers from OpenAlex

Fetches papers using values from `src/config.py` and stores results in SQLite.

```bash
python src/crawler.py
```

Supported `source_name` values: `"Scientific Data"`, `"Nature"`.

---

### Step 2 — Extract repository and dataset URLs

For each paper with status `new`, fetches the full-text XML from Europe PMC and extracts:
- **Code repositories**: GitHub, GitLab, and `.github.io`/`.io`/`.dev` code links
- **Datasets**: Zenodo, Figshare, OSF, Dryad, Mendeley Data, Dataverse, and GitHub data paths (`raw`, `releases`, `blob`, `tree`)

```bash
python src/extractor.py
```

---

### Step 3 — Export results to CSV

Exports papers with at least one extracted URL to `data/extracted_papers.csv`, applying `EXCLUDE_KEYWORDS` from `src/config.py`.

```bash
python src/reporter.py
```

The output CSV contains: `id`, `doi`, `title`, `abstract`, `publication_date`, `source`, `repo_url`, `dataset_url`, `status`.

---

## Running Tests

```bash
pytest tests/
```

---

## Database

The SQLite database is created automatically at `data/database.sqlite` on first run. Paper records track a `status` field:

| Status | Meaning |
|---|---|
| `new` | Fetched, not yet processed |
| `extracted` | Extraction step completed |

Note: the `Paper` model includes additional status labels (`repo_extracted`, `data_extracted`, `replicated`, `failed`) for future workflow extensions.
