"""
Interactive CLI for the Nature Reproducibility Crawler pipeline.
Run from the project root:  python src/cli.py
"""
import sys
import os

# Allow imports from src/
sys.path.insert(0, os.path.dirname(__file__))

from database import init_db, get_session, Paper
from config import KEYWORDS, EXCLUDE_KEYWORDS, SOURCE_NAME, MAX_RESULTS, CONCEPT_ID

# ── Helpers ────────────────────────────────────────────────────────────────────

def hr():
    print("\n" + "─" * 60)

def header(text):
    hr()
    print(f"  {text}")
    hr()

def ask(prompt, default=None):
    """Prompt the user; return default on empty input."""
    suffix = f" [{default}]" if default is not None else ""
    value = input(f"  {prompt}{suffix}: ").strip()
    return value if value else default

def ask_yn(prompt, default="y"):
    """Ask a yes/no question. Returns True for yes."""
    suffix = " [Y/n]" if default == "y" else " [y/N]"
    value = input(f"  {prompt}{suffix}: ").strip().lower()
    if not value:
        return default == "y"
    return value in ("y", "yes")

def db_counts(session):
    total      = session.query(Paper).count()
    pending    = session.query(Paper).filter(Paper.status == 'new').count()
    extracted  = session.query(Paper).filter(Paper.status == 'extracted').count()
    with_links = session.query(Paper).filter(
        (Paper.repo_url.isnot(None)) | (Paper.dataset_url.isnot(None))
    ).count()
    return total, pending, extracted, with_links

# ── Steps ──────────────────────────────────────────────────────────────────────

def step_crawler(session):
    header("STEP 1 — Crawler")

    total, pending, _, _ = db_counts(session)
    if total > 0:
        print(f"  Database already contains {total} paper(s) ({pending} pending extraction).")

    skip = ask_yn("Skip crawler and go straight to extractor?", default="n")
    if skip:
        total, pending, _, _ = db_counts(session)
        print(f"\n  Skipped. Papers in DB: {total} total, {pending} pending extraction.")
        return

    # ── Keywords ──
    print(f"\n  Current keywords : {KEYWORDS}")
    change_kw = ask_yn("Change keywords?", default="n")
    if change_kw:
        raw = ask("Enter keywords separated by commas")
        keywords = [k.strip() for k in raw.split(",") if k.strip()] if raw else KEYWORDS
    else:
        keywords = KEYWORDS

    # ── Concept filter ──
    print(f"\n  Current concept ID : {CONCEPT_ID or 'None (disabled)'}")
    print("  Tip: browse concepts at https://openalex.org/concepts")
    print("       search e.g. 'anatomy', copy the ID (e.g. C2909438)")
    change_concept = ask_yn("Change concept filter?", default="n")
    if change_concept:
        raw = ask("Enter concept ID (leave blank to disable)", default="")
        concept_id = raw if raw else None
    else:
        concept_id = CONCEPT_ID

    # ── Max results ──
    print(f"\n  Current max results: {MAX_RESULTS}")
    print("  Options: enter a number, or 'all' to retrieve everything (may be slow)")
    raw_max = ask("Max results", default=str(MAX_RESULTS))
    if raw_max.lower() == "all":
        max_results = None   # pyalex paginate with n_max=None = no limit
        print("  Warning: fetching all results — this may take a while.")
    else:
        try:
            max_results = int(raw_max)
        except ValueError:
            print(f"  Invalid input, using default ({MAX_RESULTS}).")
            max_results = MAX_RESULTS

    # ── Confirm ──
    print(f"\n  Ready to crawl:")
    print(f"    Journal     : {SOURCE_NAME}")
    print(f"    Keywords    : {keywords}")
    print(f"    Concept ID  : {concept_id or 'None'}")
    print(f"    Max results : {max_results or 'all'}")
    print(f"    Excluded    : {EXCLUDE_KEYWORDS}")

    if not ask_yn("\n  Start crawling?", default="y"):
        print("  Crawl cancelled.")
        return

    from crawler import NatureCrawler
    cr = NatureCrawler()
    added = cr.fetch_papers(
        keywords,
        exclude_keywords=EXCLUDE_KEYWORDS,
        source_name=SOURCE_NAME,
        max_results=max_results or 10_000,
        concept_id=concept_id
    )

    total, pending, _, _ = db_counts(session)
    print(f"\n  Done. Added {added} new paper(s). DB total: {total} ({pending} pending extraction).")


def step_extractor(session):
    header("STEP 2 — Extractor")

    _, pending, extracted, _ = db_counts(session)
    print(f"  Papers pending extraction : {pending}")
    print(f"  Papers already extracted  : {extracted}")

    if pending == 0:
        print("  Nothing to extract.")
        return

    if not ask_yn(f"Run extractor on {pending} pending paper(s)?", default="y"):
        print("  Extraction skipped.")
        return

    from extractor import LinkExtractor
    ex = LinkExtractor()
    ex.extract_links()

    _, _, _, with_links = db_counts(session)
    print(f"\n  Papers with at least one link found: {with_links}")


def step_reporter(session):
    header("STEP 3 — Report Generator")

    _, _, _, with_links = db_counts(session)
    print(f"  Papers with extracted links: {with_links}")

    if with_links == 0:
        print("  No papers with links to export.")
        return

    if not ask_yn("Generate CSV report?", default="y"):
        print("  Report skipped.")
        return

    output_file = ask("Output file path", default="data/extracted_papers.csv")

    from reporter import Reporter
    rep = Reporter()
    rep.export_extracted_papers(output_file=output_file, exclude_keywords=EXCLUDE_KEYWORDS)


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    print("\n" + "=" * 60)
    print("   Nature Reproducibility Crawler — Interactive Pipeline")
    print("=" * 60)

    engine  = init_db()
    session = get_session(engine)

    try:
        step_crawler(session)
        step_extractor(session)
        step_reporter(session)
    except KeyboardInterrupt:
        print("\n\n  Interrupted. Goodbye.")
        sys.exit(0)

    header("Pipeline complete")


if __name__ == "__main__":
    main()
