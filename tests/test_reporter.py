import pandas as pd

from database import init_db, get_session, Paper
from reporter import Reporter


def test_reporter_exports_only_records_with_links_and_applies_exclude_keywords(tmp_path):
    db_path = tmp_path / "report.sqlite"
    output_file = tmp_path / "out" / "extracted.csv"

    engine = init_db(str(db_path))
    session = get_session(engine)

    session.add_all([
        Paper(id="W1", title="Keep", abstract="clean abstract", repo_url="https://github.com/a/b"),
        Paper(id="W2", title="Drop by keyword", abstract="contains genomic marker", dataset_url="https://zenodo.org/records/1"),
        Paper(id="W3", title="Drop no links", abstract="clean but no links"),
    ])
    session.commit()

    reporter = Reporter(db_path=str(db_path))
    reporter.export_extracted_papers(output_file=str(output_file), exclude_keywords=["genomic"])

    assert output_file.exists()

    df = pd.read_csv(output_file)
    assert len(df) == 1
    assert df.iloc[0]["id"] == "W1"
