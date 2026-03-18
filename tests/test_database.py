import sqlite3

from database import init_db, get_session, Paper


def test_init_db_creates_sqlite_and_table(tmp_path):
    db_path = tmp_path / "test.sqlite"

    engine = init_db(str(db_path))

    assert db_path.exists()

    conn = sqlite3.connect(str(db_path))
    try:
        row = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='papers'"
        ).fetchone()
        assert row is not None
    finally:
        conn.close()
        engine.dispose()


def test_paper_defaults_status_and_timestamps(tmp_path):
    db_path = tmp_path / "defaults.sqlite"
    engine = init_db(str(db_path))
    session = get_session(engine)

    paper = Paper(id="W1", title="Test Paper")
    session.add(paper)
    session.commit()

    saved = session.query(Paper).filter_by(id="W1").first()
    assert saved is not None
    assert saved.status == "new"
    assert saved.created_at is not None
    assert saved.updated_at is not None
