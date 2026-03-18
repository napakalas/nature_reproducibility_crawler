# ---------------------------------------------------------------------------
# Shared search configuration used by crawler.py and reporter.py
# ---------------------------------------------------------------------------

# Keywords used to search OpenAlex for relevant papers
KEYWORDS = ["organ"]

# Papers containing any of these terms (in title or abstract) are excluded
EXCLUDE_KEYWORDS = ["genomic", "proteomic"]

# Target journal for crawling
SOURCE_NAME = "Scientific Data"

# Maximum number of papers to fetch per crawl run
MAX_RESULTS = 150

# OpenAlex concept ID to filter by domain (optional, set to None to disable)
# C2909438 = Anatomy  (https://openalex.org/C2909438)
CONCEPT_ID = "C2909438"
