from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import os
from dotenv import load_dotenv

load_dotenv()

# Use a writable SQLite path on AWS Lambda (/tmp). Fall back to local file when not on Lambda.
_env_db_url = os.getenv("DATABASE_URL")
if _env_db_url:
    DATABASE_URL = _env_db_url
else:
    if os.getenv("AWS_LAMBDA_FUNCTION_NAME"):
        DATABASE_URL = "sqlite:////tmp/bible_app.db"
    else:
        DATABASE_URL = "sqlite:///./bible_app.db"

# Ensure directory exists for SQLite database file
if DATABASE_URL.startswith("sqlite:"):
    try:
        # Extract filesystem path from URL (handles sqlite:////tmp/x.db and sqlite:///relative.db)
        path_part = DATABASE_URL.split("sqlite:///")[-1]
        fs_path = "/" + path_part if DATABASE_URL.startswith("sqlite:////") else path_part
        dir_path = os.path.dirname(fs_path) or "."
        if dir_path and not os.path.exists(dir_path):
            os.makedirs(dir_path, exist_ok=True)
    except Exception:
        pass

engine = create_engine(
    DATABASE_URL, connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
