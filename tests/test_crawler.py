from crawler import NatureCrawler
from database import Paper


class FakeWorks:
    captured_filters = None
    fake_pages = []

    def search(self, query):
        self.query = query
        return self

    def filter(self, **kwargs):
        FakeWorks.captured_filters = kwargs
        return self

    def paginate(self, per_page=50, n_max=100):
        for page in FakeWorks.fake_pages:
            yield page


def test_crawler_applies_source_and_concept_filters(tmp_path, monkeypatch):
    import crawler as crawler_module

    FakeWorks.fake_pages = [[]]
    FakeWorks.captured_filters = None
    monkeypatch.setattr(crawler_module, "Works", FakeWorks)

    crawler = NatureCrawler(db_path=str(tmp_path / "filters.sqlite"), email="test@example.com")
    added = crawler.fetch_papers(
        keywords=["organ"],
        exclude_keywords=["genomic"],
        source_name="Scientific Data",
        max_results=10,
        concept_id="C2909438",
    )

    assert added == 0
    assert FakeWorks.captured_filters is not None
    assert FakeWorks.captured_filters["primary_location"]["source"]["id"] == "S2607323502"
    assert FakeWorks.captured_filters["has_doi"] is True
    assert FakeWorks.captured_filters["concepts"]["id"] == "C2909438"


def test_crawler_excludes_keywords_and_skips_duplicates(tmp_path, monkeypatch):
    import crawler as crawler_module

    page = [
        {
            "id": "W_keep",
            "doi": "https://doi.org/10.1000/keep",
            "title": "Useful paper",
            "publication_date": "2024-01-01",
            "abstract_inverted_index": {"clean": [0], "text": [1]},
            "primary_location": {"source": {"display_name": "Scientific Data"}},
        },
        {
            "id": "W_exclude",
            "doi": "https://doi.org/10.1000/exclude",
            "title": "Genomic study",
            "publication_date": "2024-01-02",
            "abstract_inverted_index": {"genomic": [0]},
            "primary_location": {"source": {"display_name": "Scientific Data"}},
        },
        {
            "id": "W_dup",
            "doi": "https://doi.org/10.1000/dup",
            "title": "Duplicate should skip",
            "publication_date": "2024-01-03",
            "abstract_inverted_index": {"clean": [0]},
            "primary_location": {"source": {"display_name": "Scientific Data"}},
        },
    ]

    FakeWorks.fake_pages = [page]
    monkeypatch.setattr(crawler_module, "Works", FakeWorks)

    crawler = NatureCrawler(db_path=str(tmp_path / "crawl.sqlite"), email="test@example.com")
    crawler.session.add(Paper(id="W_dup", title="already there"))
    crawler.session.commit()

    added = crawler.fetch_papers(
        keywords=["organ"],
        exclude_keywords=["genomic", "proteomic"],
        source_name="Scientific Data",
        max_results=10,
    )

    assert added == 1

    all_ids = {p.id for p in crawler.session.query(Paper).all()}
    assert "W_keep" in all_ids
    assert "W_exclude" not in all_ids
    assert len([p for p in crawler.session.query(Paper).filter_by(id="W_dup").all()]) == 1
