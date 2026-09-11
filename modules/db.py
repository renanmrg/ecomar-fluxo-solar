import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine

env_path = Path(__file__).parent.parent / '.env'
load_dotenv(dotenv_path=env_path)

_engine = None


def get_engine():
    """Engine SQLAlchemy única para o banco `fluxo-solar`, criada sob demanda."""
    global _engine
    if _engine is None:
        host = os.getenv("MYSQL_HOST", "localhost")
        port = os.getenv("MYSQL_PORT", "3306")
        user = os.getenv("MYSQL_USER")
        password = os.getenv("MYSQL_PASSWORD")
        database = os.getenv("MYSQL_DATABASE", "fluxo-solar")

        url = f"mysql+pymysql://{user}:{password}@{host}:{port}/{database}"
        _engine = create_engine(url, pool_pre_ping=True)
    return _engine
