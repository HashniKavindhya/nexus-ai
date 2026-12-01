import os

from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import URL


BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


DATABASE_URL = URL.create(
    drivername="postgresql+psycopg",
    username=os.environ["DB_USER"],
    password=os.environ["DB_PASSWORD"],
    host=os.environ["DB_HOST"],
    port=int(os.environ["DB_PORT"]),
    database=os.environ["DB_NAME"]
)
# Document storage settings

UPLOAD_DIR = BASE_DIR / "uploads"

MAX_FILE_SIZE = 20 * 1024 * 1024

MAX_PDF_PAGES = 500

ALLOWED_EXTENSIONS = {".pdf"}

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)