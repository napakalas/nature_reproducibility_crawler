import os
import pandas as pd
from database import init_db, get_session, Paper
from config import EXCLUDE_KEYWORDS

class Reporter:
    def __init__(self, db_path='data/database.sqlite'):
        self.engine = init_db(db_path)
        self.session = get_session(self.engine)

    def export_extracted_papers(self, output_file='data/extracted_papers.csv', exclude_keywords=None):
        """
        Exports papers that have at least a repository URL or a dataset URL to a CSV file.
        Papers whose abstract contains any term in exclude_keywords are skipped.
        """
        # Query papers that have at least a repo URL or a dataset URL
        papers = self.session.query(Paper).filter(
            (Paper.repo_url.isnot(None)) | (Paper.dataset_url.isnot(None))
        ).all()

        if not papers:
            print("No papers with extracted links found in the database.")
            return

        data = []
        skipped = 0
        for p in papers:
            # Exclude papers whose abstract contains any of the exclude_keywords
            if exclude_keywords:
                abstract_lower = (p.abstract or "").lower()
                if any(kw.lower() in abstract_lower for kw in exclude_keywords):
                    skipped += 1
                    continue

            data.append({
                'id': p.id,
                'doi': p.doi,
                'title': p.title,
                'publication_date': p.publication_date,
                'source': p.source_display_name,
                'repo_url': p.repo_url,
                'dataset_url': p.dataset_url,
                'status': p.status,
                'abstract': p.abstract
            })

        if not data:
            print("No papers remaining after applying filters.")
            return

        df = pd.DataFrame(data)

        # Ensure data directory exists
        os.makedirs(os.path.dirname(output_file), exist_ok=True)

        df.to_csv(output_file, index=False)
        print(f"Exported {len(df)} papers to {output_file}"
              + (f" ({skipped} skipped due to exclude_keywords)" if skipped else ""))

if __name__ == '__main__':
    reporter = Reporter()
    reporter.export_extracted_papers(exclude_keywords=EXCLUDE_KEYWORDS)
