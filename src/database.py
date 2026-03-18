from sqlalchemy import create_engine, Column, String, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime
import os

Base = declarative_base()

class Paper(Base):
    __tablename__ = 'papers'
    
    id = Column(String, primary_key=True)  # OpenAlex ID
    doi = Column(String, nullable=True)
    title = Column(String, nullable=False)
    abstract = Column(String, nullable=True)
    publication_date = Column(DateTime, nullable=True)
    source_display_name = Column(String, nullable=True)
    
    # Tracking status
    status = Column(String, default="new") # new, repo_extracted, data_extracted, replicated, failed
    
    # Extracted info
    repo_url = Column(String, nullable=True)
    dataset_url = Column(String, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<Paper(title='{self.title}', doi='{self.doi}', status='{self.status}')>"

def get_engine(db_path='data/database.sqlite'):
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    return create_engine(f"sqlite:///{db_path}")

def init_db(db_path='data/database.sqlite'):
    engine = get_engine(db_path)
    Base.metadata.create_all(engine)
    return engine

def get_session(engine):
    Session = sessionmaker(bind=engine)
    return Session()
