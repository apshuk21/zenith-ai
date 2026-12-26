# document_store.py

[Workflow](../02-workflow/02-document-ingestion.md) · [Module index](../README.md) · [Open document_store.py](../../../backend/rag/document_store.py) · [Concepts](../01-concepts/01-from-pdf-to-answer.md)

## Where does the policy live before indexing?

![Choose a PDF to save → Keep the original on disk or in the cloud → Provide a file path for the PDF reader](../diagrams/document_store-1.svg)

[Mermaid source](../diagrams/document_store-1.mmd)

Choose the policy file and save the original on disk or in cloud storage. When indexing begins, the reader needs a **path**, the address of a file it can open on the computer. A local file already has one. For a cloud file, the program downloads a temporary copy first.

The original can be saved without being indexed. A stored filename alone cannot answer the score-80 question.

| Function | Role |
|---|---|
| `location` | describes storage |
| `_bucket` | opens a cloud reference |
| `save` | keeps the original |
| `pdfs` | offers paths and labels |
| `_download` | fetches each cloud file |

This module keeps original PDFs. A **bucket** is a named cloud container, a **blob** is one stored object and a **prefix** is the shared beginning of object names. [data_ingestion.py](data_ingestion.py.md) consumes pairs of readable paths and source labels. The local default comes from [settings](../../../backend/config/settings.py).

## `def location() -> str:`

Called by ingest_stored_pdfs for log messages. This only constructs a label. It does not check whether files exist.

```text
IF settings.is_cloud
    RETURN "gs://" + settings.GCS_BUCKET_NAME + "/" + settings.GCS_PREFIX
RETURN settings.local_upload_dir
```

**Follow the data.** The local label ends in .zenith/uploads by default. Seeing a path in a log does not prove that the file exists.

## `def _bucket():`

Cloud-only helper called by save and the nested _download. It returns a bucket reference without listing files.

```text
IF settings.GCS_BUCKET_NAME is missing
    STOP with ConfigurationError naming GCS_BUCKET_NAME
Create a storage client with settings.GCP_PROJECT if present, otherwise its default
RETURN that client's reference to settings.GCS_BUCKET_NAME
```

**Follow the data.** A bucket reference lets save upload the policy. Obtaining a reference alone neither creates the bucket nor checks permissions.

## `def save(local_path: str, filename: str) -> str:`

An external caller supplies a readable local file and desired filename. This operation can replace an existing destination. It does not call ingest_pdf.

```text
filename ← final name after removing any folder components
IF settings.is_cloud
    blob_name ← settings.GCS_PREFIX followed by filename
    Upload local_path to _bucket() under blob_name as application/pdf
    stored_at ← cloud address for that bucket and blob_name
OTHERWISE
    Create settings.local_upload_dir if needed
    stored_at ← join settings.local_upload_dir and filename
    Copy local_path to stored_at
Log filename and stored_at
RETURN stored_at
```

**Follow the data.** A proposed name such as incoming/policy.pdf becomes policy.pdf. A later save with the same destination can replace the first copy.

## `def pdfs() -> Iterator[Iterator[tuple[str, str]]]:`

`@contextmanager` keeps the file-reading session open during use and runs cleanup on exit.

The bulk indexer opens this session and consumes one pair at a time. An iterator supplies its next item when asked. A source label can outlive a local working path.

```text
IF running locally
    folder ← settings.local_upload_dir
    Ensure folder exists
    Offer a sequence built from sorted names in folder
        Keep names ending in .pdf regardless of case
        Each item is (path in folder, "local://" + name)
    Finish after the caller leaves the session

tmp_dir ← create temporary folder
TRY
    Define the nested _download helper below
    Offer its sequence to the caller
FINALLY
    Attempt to remove tmp_dir and its contents, ignoring cleanup errors
```

**Follow the data.** During bulk indexing the caller reads the policy while this session is open. A folder containing only notes.txt produces no PDFs.

### `def _download() -> Iterator[tuple[str, str]]:`

Defined inside pdfs and used only in cloud mode. It can access tmp_dir from the surrounding function. Each item becomes available after its download.

```text
FOR EACH blob listed by _bucket() under settings.GCS_PREFIX
    IF blob.name does not end in .pdf regardless of case
        Continue to the next blob
    path ← tmp_dir joined with the final filename of blob.name
    Download blob to path
    OFFER (path, cloud address containing the full blob.name)
    Resume the loop when the caller requests another file
```

**Follow the data.** Once the temporary file is removed, its gs:// source label still identifies the original.

## Trace a concrete example

Saving “incoming/policy.pdf” locally keeps “policy.pdf” in .zenith/uploads by default. During bulk reading the label is local://policy.pdf. A cloud reader instead downloads a temporary copy and preserves the gs:// address. Read each path while the session is open. An empty folder yields no pairs.

[Previous · embeddings.py](embeddings.py.md) · [Next · vector_store.py](vector_store.py.md)
