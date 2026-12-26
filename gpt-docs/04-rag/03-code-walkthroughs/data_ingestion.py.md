# data_ingestion.py

[Workflow](../02-workflow/02-document-ingestion.md) · [Module index](../README.md) · [Open data_ingestion.py](../../../backend/rag/data_ingestion.py) · [Concepts](../01-concepts/01-from-pdf-to-answer.md)

## How does the payment rule become a search result?

![Read the policy page by page → Split text and label each piece → Save the pieces for search](../diagrams/data_ingestion-1.svg)

[Mermaid source](../diagrams/data_ingestion-1.mmd)

The PDF reader extracts the words on each page. The splitter divides long pages into shorter pieces called chunks. Each piece gets an ID so the database can distinguish it from others on the same page. The database saves the text and a list of numbers for finding it by meaning.

Look for the threshold and Net-45 together. Overlap can help preserve a boundary, but an isolated “Net-45” can lose who qualifies.

| Function | Role |
|---|---|
| `split_into_chunks` | divides pages |
| `_chunk_id` | labels a passage |
| `ingest_pdf` | handles a file |
| `ingest_stored_pdfs` | loops over stored PDFs |

**Ingestion** turns readable PDFs into searchable passages. A Document pairs text with metadata such as source and page. CHUNK_SIZE is 1,000 characters and CHUNK_OVERLAP is 100 characters. The single-file entry point is ingest_pdf. The bulk entry point is ingest_stored_pdfs.

## `def split_into_chunks(pages: list[Document]) -> list[Document]:`

Called by ingest_pdf after source labels are attached. The library favors natural text boundaries. Actual overlap can vary.

```text
splitter ← RecursiveCharacterTextSplitter with
    chunk_size ← CHUNK_SIZE
    chunk_overlap ← CHUNK_OVERLAP
RETURN splitter.split_documents(pages), keeping each passage's metadata
```

**Follow the data.** An 800-character page may fit in one chunk. A longer page can yield several. The calling function now has passages ready for IDs.

## `def _chunk_id(chunk: Document, position: int) -> str:`

Called once per chunk by ingest_pdf. An ID labels a record so the same source, page and position can be recognized on a later run.

```text
key ← chunk.metadata's source, page and position joined by vertical bars
Convert key into bytes
RETURN its SHA-1 fingerprint written as hexadecimal text
```

**Follow the data.** Position zero on page zero yields a different key from position one. A changed rule at the same position can reuse the same ID.

## `def ingest_pdf(local_path: str, source: str) -> dict:`

Receives local_path for reading and source for future attribution. A caller can invoke it directly, or the bulk loop below can supply both arguments.

```text
TRY
    pages ← load local_path with PyPDFLoader
IF loading fails with error exc
    STOP with IngestionError including source and exc

FOR EACH page in pages
    Set page.metadata["source"] to source
chunks ← split_into_chunks(pages)
IF chunks is not empty
    Log source and chunk count
    ids ← an empty list
    FOR EACH chunk c with position i beginning at zero across the file
        Append _chunk_id(c, i) to ids
    Call get_vector_store().add_documents with chunks and matching ids
RETURN a record containing pages count and chunks count
```

**Follow the data.** For an illustrative two-page policy with three chunks, the result records 2 pages and 3 chunks. It does not return the passages themselves.

## `def ingest_stored_pdfs() -> dict:`

Bulk entry point. Uses [document_store.py](document_store.py.md) for paths and [vector_store.py](vector_store.py.md) indirectly through ingest_pdf. No outer handler skips failed files.

```text
Log document_store.location()
totals ← files 0, pages 0, chunks 0
OPEN document_store.pdfs() as files
    FOR EACH (local_path, source) in files
        result ← ingest_pdf(local_path, source)
        Log source and result
        Increment totals.files
        Add result.pages to totals.pages and result.chunks to totals.chunks
Close the reading session even if an error interrupts the loop
IF totals.files is zero
    Log a warning with document_store.location()
Log totals
RETURN totals
```

**Follow the data.** Add a one-page tariff file with one chunk. Totals become 2 files, 3 pages and 4 chunks. A warning replaces normal file activity if the collection is empty.

## Trace a concrete example

Suppose the first page of local://policy.pdf is numbered 0. Its first chunk uses the key `local://policy.pdf|0|0`. A second file starts its own positions at zero. A readable page yielding zero chunks counts toward pages but triggers no write. Reusing an ID can replace a record. This module does not delete obsolete positions when a replacement PDF is shorter. Earlier writes may remain if a later file fails.

## What happens when the policy changes?

Use the [three-chunk demonstration](../01-concepts/01-from-pdf-to-answer.md) in reverse. Imagine the old index contains positions 0, 1 and 2. A revised policy now fits into position 0 alone. With the same source and page, writing position 0 can replace that record. Positions 1 and 2 are never mentioned in the new write. They can still appear in search, even though the new ingestion reports one chunk.

**Current behavior.** The count describes this run. It does not prove that the database contains exactly the current policy. The code has no step to remove earlier positions. Deleting a PDF from the originals folder also does not remove its stored chunks.

**How to check a replacement.** Compare the records for that source against the expected IDs. Ask about a rule removed in the revision and verify the old text cannot be retrieved. For a shared system, one option is to build and verify a separate replacement index before directing searches to it. That would require additional implementation.

[Previous · vector_store.py](vector_store.py.md) · [Next · retrieval.py](retrieval.py.md)
