"""Build a private local index from approved admission PDFs and text documents."""

import json

from backend.services.admission_rag_service import ingest_approved_documents


if __name__ == "__main__":
    print(json.dumps(ingest_approved_documents(), indent=2))
