import os
from pathlib import Path


BASE_DIR = Path(__file__).parent
PDF_STORAGE_DIR = BASE_DIR / "pdfs"
CHROMA_DB_DIR = BASE_DIR / "chroma_db"


PDF_STORAGE_DIR.mkdir(exist_ok=True)
CHROMA_DB_DIR.mkdir(exist_ok=True)


EMBEDDING_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

CHUNK_SIZE = 500
CHUNK_OVERLAP = 50


COLLECTION_NAME = "research_papers"
DISTANCE_METRIC = "cosine"


TOP_K_RESULTS = 10


DOWNLOAD_TIMEOUT = 30  # seconds
MAX_RETRIES = 3


DEBUG = True