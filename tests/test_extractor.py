from extractor import LinkExtractor


def test_repo_pattern_matches_common_code_links(tmp_path):
    ex = LinkExtractor(db_path=str(tmp_path / "repo.sqlite"))

    samples = [
        "Code: https://github.com/org/repo",
        "Mirror: https://gitlab.com/team/project",
        "Site: https://owner.github.io/project",
        "File: https://github.com/org/repo/blob/main/script.py",
    ]

    for text in samples:
        assert ex.repo_pattern.search(text), f"Expected repo match for: {text}"


def test_data_pattern_matches_expanded_dataset_sources(tmp_path):
    ex = LinkExtractor(db_path=str(tmp_path / "data.sqlite"))

    samples = [
        "https://zenodo.org/records/12345",
        "https://figshare.com/articles/dataset/example/111",
        "https://osf.io/abcd1/",
        "https://datadryad.org/stash/dataset/doi:10.5061/dryad.x",
        "https://data.mendeley.com/datasets/abcd/1",
        "https://dataverse.harvard.edu/dataset.xhtml?persistentId=doi:10.7910/DVN/XXXX",
        "https://demo.dataverse.org/dataset.xhtml?persistentId=doi:10.5072/FK2/XXX",
        "https://github.com/org/repo/raw/main/data.csv",
    ]

    for text in samples:
        assert ex.data_pattern.search(text), f"Expected dataset match for: {text}"
