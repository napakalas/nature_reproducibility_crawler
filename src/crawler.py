import os
from datetime import datetime
from dotenv import load_dotenv

from database import init_db, get_session, Paper
from config import KEYWORDS, EXCLUDE_KEYWORDS, SOURCE_NAME, MAX_RESULTS, CONCEPT_ID
import pyalex
from pyalex import Works

load_dotenv()

class NatureCrawler:
    def __init__(self, db_path='data/database.sqlite', email=None):
        self.engine = init_db(db_path)
        self.session = get_session(self.engine)

        # Etiquette for OpenAlex (using polite pool)
        if not email:
            email = os.environ.get("OPENALEX_EMAIL")

        if email:
            print(f"Using OpenAlex polite pool with email: {email}")
            pyalex.config.email = email
        else:
            print("Warning: No OPENALEX_EMAIL provided. API calls will be slower. Please set it in .env file.")

    def fetch_papers(self, keywords, exclude_keywords=None, source_name="Scientific Data", max_results=100, concept_id=None):
        """
        Fetch papers from OpenAlex matching keywords and source, using pyalex, and filtering out exclude_keywords.
        Optionally filters by an OpenAlex concept ID (e.g. C2909438 for Anatomy).
        """
        search_query = " ".join(keywords)
        concept_label = f", concept '{concept_id}'" if concept_id else ""
        print(f"Searching OpenAlex for '{search_query}' in journal '{source_name}'{concept_label}...")

        # S137773608 = Nature, S2607323502 = Scientific Data
        source_mapping = {
            "nature": "S137773608",
            "scientific data": "S2607323502"
        }
        source_filter = source_mapping.get(source_name.lower(), source_name)

        filters = {
            'primary_location': {'source': {'id': source_filter}},
            'has_doi': True
        }
        if concept_id:
            filters['concepts'] = {'id': concept_id}

        query = Works().search(search_query).filter(**filters)

        papers_added = 0

        # Paginate through results using pyalex's built-in generator
        for page in query.paginate(per_page=50, n_max=max_results):
            for work in page:
                openalex_id = work.get("id")

                # Check if it already exists in DB
                existing = self.session.query(Paper).filter_by(id=openalex_id).first()
                if existing:
                    continue

                doi = work.get("doi")
                title = work.get("title")
                publication_date_str = work.get("publication_date")

                pub_date = None
                if publication_date_str:
                    try:
                        pub_date = datetime.strptime(publication_date_str, "%Y-%m-%d")
                    except ValueError:
                        pass

                abstract = None
                abstract_inverted_index = work.get("abstract_inverted_index")
                if abstract_inverted_index:
                    word_positions = []
                    for word, positions in abstract_inverted_index.items():
                        for pos in positions:
                            word_positions.append((pos, word))
                    word_positions.sort()
                    abstract = " ".join([word for _, word in word_positions])

                # Exclude papers containing any of the exclude_keywords in title or abstract
                skip_paper = False
                if exclude_keywords:
                    text_to_check = ((title or "") + " " + (abstract or "")).lower()
                    for term in exclude_keywords:
                        if term.lower() in text_to_check:
                            skip_paper = True
                            # print(f"Skipping paper due to excluded term '{term}': {title}")
                            break
                if skip_paper:
                    continue

                display_name = source_name.capitalize()
                primary_location = work.get("primary_location", {})
                if primary_location:
                    source = primary_location.get("source", {})
                    if source:
                        display_name = source.get("display_name", display_name)

                new_paper = Paper(
                    id=openalex_id,
                    doi=doi,
                    title=title,
                    abstract=abstract,
                    publication_date=pub_date,
                    source_display_name=display_name
                )
                self.session.add(new_paper)
                papers_added += 1

                if papers_added >= max_results:
                    break

            self.session.commit()
            if papers_added >= max_results:
                break

        print(f"Finished crawling. Added {papers_added} new papers to the database.")
        return papers_added

if __name__ == "__main__":
    crawler = NatureCrawler()
    crawler.fetch_papers(KEYWORDS, exclude_keywords=EXCLUDE_KEYWORDS, source_name=SOURCE_NAME, max_results=MAX_RESULTS, concept_id=CONCEPT_ID)
