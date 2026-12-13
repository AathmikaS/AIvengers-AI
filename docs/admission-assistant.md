# Admission assistant documents and operation

The admission assistant answers from a locally indexed set of approved documents. It supports PDF, UTF-8 TXT, and Markdown files. PDF page numbers are retained in citations; text files use line ranges. Documents are split into overlapping text chunks, and a scikit-learn TF-IDF index is built locally. The index and original documents are not publicly served.

## Add or update admission documents

1. Obtain and review the current official admission documents. Only add documents approved for this application and its students.
2. Place the PDF, TXT, or Markdown files in `data/admission_documents/approved/`. The directory is ignored by Git so local admission documents are not committed accidentally.
3. Rebuild the index after adding, replacing, or removing a file:

   ```powershell
   python scripts/ingest_admission_documents.py
   ```

   The script indexes the entire approved folder and writes `models/admission_rag_index.joblib` (also ignored by Git). It fails on malformed, empty, unsupported, or scanned PDFs rather than silently indexing partial content. Scanned PDFs need OCR before they can be used; OCR is not included.
4. Restart the API if needed. The assistant loads the current index when it answers each question.
5. To remove an outdated source, delete it from the approved folder and rebuild the index. The index is replaced with the remaining documents.

Keep the index and document directory in protected local storage. Do not put private student records in this collection. The assistant does not upload documents to create embeddings; retrieval is local. If policy permits sending retrieved excerpts to Gemini, configure `GEMINI_API_KEY` and `GEMINI_MODEL` in the ignored `.env` file and explicitly set both `GEMINI_ENABLED=true` and `ADMISSION_EXTERNAL_PROCESSING_ALLOWED=true`. Both switches default to false. Review privacy and provider terms before enabling external processing. With either switch off, a missing key, quota issue, or network/generation error, the API returns locally retrieved excerpts with citations or clearly abstains.

## Answer and retrieval behavior

The endpoint is `POST /admissions/ask`. It retrieves up to four lexical matches and provides those excerpts, their document names, and page/line locations to Gemini. The model is instructed to use only that evidence, preserve stated conditions and values, and abstain when a detail is not verified. Each generated answer cites its source, and the response also returns structured source excerpts. If retrieval finds no relevant passage, no model call is made and the response says the information could not be verified.

TF-IDF is a local lexical retrieval method, not a semantic understanding guarantee. It may miss paraphrases or retrieve similar but irrelevant passages. Keep source documents current and review important admission facts against the cited official page. The assistant is informational and should not be treated as an authoritative decision about eligibility.

## API example

```http
POST /admissions/ask
Content-Type: application/json

{"question":"When does the undergraduate application close?"}
```

The response contains `answer`, `answer_mode` (`gemini`, `local_evidence_fallback`, or `unverified`), `verified_from_documents`, and `sources` with `document_name`, `page_number` or line range, excerpt, and relevance score.
