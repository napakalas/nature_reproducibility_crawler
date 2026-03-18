import re
import time
import requests
from database import init_db, get_session, Paper

class LinkExtractor:
    def __init__(self, db_path='data/database.sqlite'):
        self.engine = init_db(db_path)
        self.session = get_session(self.engine)

        # Regular expressions to match repository and dataset URLs
        # Matches: github.com, gitlab.com, github.io, and other .io domains for code repos
        self.repo_pattern = re.compile(
            r'(https?://(?:www\.)?(?:(?:github|gitlab)\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+|[A-Za-z0-9_.-]+\.(?:github\.io|io|dev)/[^\s\)\<\"]*?))',
            re.IGNORECASE
        )
        # Matches common data repositories: Zenodo, Figshare, OSF, Dryad, Mendeley Data,
        # Harvard Dataverse, GitHub raw/releases, and other dataverse instances
        self.data_pattern = re.compile(
            r'(https?://(?:www\.)?(?:'
            r'zenodo\.org/(?:record|records)|'
            r'figshare\.com/articles|'
            r'osf\.io|'
            r'datadryad\.org|'
            r'data\.mendeley\.com|'
            r'dataverse\.harvard\.edu|'
            r'(?:[\w.-]+\.)?dataverse\.(?:org|edu)|'
            r'github\.com/[\w.-]+/[\w.-]+/(?:releases|raw)|'
            r'github\.com/[\w.-]+/[\w.-]+/blob|'
            r'github\.com/[\w.-]+/[\w.-]+/tree'
            r')/[^\s\)\<\"]+)',
            re.IGNORECASE
        )

    def get_full_text(self, doi):
        """
        Attempts to fetch full text XML from Europe PMC using a DOI.
        """
        if not doi:
            return None

        # 1. Search Europe PMC for the DOI to get the PMCID
        doi_clean = doi.replace("https://doi.org/", "")
        search_url = f"https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=DOI:{doi_clean}&resultType=core&format=json"

        try:
            r = requests.get(search_url, timeout=10)
            if r.status_code != 200:
                return None

            data = r.json()
            results = data.get('resultList', {}).get('result', [])
            if not results:
                return None

            pmcid = results[0].get('pmcid')
            if not pmcid:
                return None

            # 2. Fetch the full text XML using PMCID
            xml_url = f"https://www.ebi.ac.uk/europepmc/webservices/rest/{pmcid}/fullTextXML"
            r_xml = requests.get(xml_url, timeout=10)
            if r_xml.status_code == 200:
                return r_xml.text
        except requests.exceptions.RequestException:
            pass

        return None

    def extract_links(self):
        """
        Processes new papers and extracts github/gitlab and data repository URLs
        by retrieving the full text from Europe PMC.
        """
        papers = self.session.query(Paper).filter(Paper.status == 'new').all()

        total_papers = len(papers)
        if total_papers == 0:
            print("No papers with status 'new' found. Nothing to extract.")
            return

        updated = 0
        fetched_full_text = 0
        found_code_links = 0
        found_dataset_links = 0

        for idx, p in enumerate(papers, start=1):
            pct = (idx / total_papers) * 100
            print(f"[{idx}/{total_papers} | {pct:5.1f}%] Processing: {p.title or p.id}")
            text_to_search = p.abstract or ""

            # Try to get full text
            full_text = self.get_full_text(p.doi)
            if full_text:
                fetched_full_text += 1
                text_to_search += " " + full_text

            # Search for code
            code_match = self.repo_pattern.search(text_to_search)
            if code_match:
                p.repo_url = code_match.group(1).rstrip('.<>"')
                found_code_links += 1

            # Search for dataset
            data_match = self.data_pattern.search(text_to_search)
            if data_match:
                p.dataset_url = data_match.group(1).rstrip('.<>"')
                found_dataset_links += 1

            if p.repo_url or p.dataset_url:
                updated += 1

            p.status = 'extracted'

            # Be polite to the API
            time.sleep(0.5)

        self.session.commit()
        print(f"Processed {total_papers} papers.")
        print(f"Successfully fetched full text for {fetched_full_text} papers via Europe PMC.")
        print(f"Found code/data links in {updated} papers.")
        print(f"Code links found: {found_code_links}")
        print(f"Dataset links found: {found_dataset_links}")

if __name__ == '__main__':
    print("Starting extractor...")
    extractor = LinkExtractor()
    extractor.extract_links()
