# 2 · Follow the policy into the index

[Module 4](../README.md) · [Full pipelines](../WORKFLOW.md) · [Ingestion source](../../../backend/rag/data_ingestion.py)

**Ingestion** means reading a PDF and preparing its text so a later question can find it. Imagine you have the [procurement policy](../../../sample_docs/aldermoor_procurement_policy.pdf) and a tariff schedule. Do you want to process just the policy, or every PDF saved in the application?

## Which function should run first?

An **entry point** is the first function another part of the program calls to start a task. That part of the program is called the **caller**. It chooses the task. The application does not count the files and automatically pick a branch.

![Index one specific PDF by calling ingest_pdf directly, or index all saved PDFs by calling ingest_stored_pdfs, which calls ingest_pdf once per file.](../diagrams/02-document-ingestion-1.svg)

[Mermaid source](../diagrams/02-document-ingestion-1.mmd)

**Follow one branch at a time.** Both branches end at the same green box because the work of processing a single PDF is always the same.

| Your task | What the program does |
|---|---|
| **Index one specific PDF** | Call `ingest_pdf(local_path, source)` with the policy file you chose. It returns the number of pages and chunks in that file. |
| **Index all saved PDFs** | Call `ingest_stored_pdfs()` without supplying filenames. It finds the saved PDFs, calls `ingest_pdf` once for each and returns totals for files, pages and chunks. |

### One specific PDF · What does “readable” mean?

“One” counts **files**, not pages. A 50-page policy is still one PDF. “Readable” meant the program can locate and open the file. There is no special kind of PDF called a readable PDF.

Opening a PDF and extracting useful text are separate steps. You might see a scanned page clearly because you can read the picture. The PDF loader may find no text characters in that picture. This ingestion function does not perform optical character recognition (OCR), the process of turning images of words into text. If no chunks are produced, the code skips the database write.

The single-file function needs two pieces of information. Suppose the local document store has already saved the policy under its original name.

| Input | Example value | Why the function needs it |
|---|---|---|
| `local_path` | `.zenith/uploads/aldermoor_procurement_policy.pdf` | **Where can I open the file now?** The PDF loader reads from this location on the computer running the application. The example shows the path relative to the project root. |
| `source` | `local://aldermoor_procurement_policy.pdf` | **Which document did this text come from?** The application copies this label into each page’s metadata, the details kept alongside its text. The label also contributes to each chunk ID. |

The path and label have different jobs. In cloud mode the program downloads a temporary copy to read, but keeps the original cloud address as the source. That address still identifies the document after the temporary copy is removed.

### All saved PDFs · Which files are included?

The **document store** is where the application keeps original files. Locally, the default folder is `.zenith/uploads/`. In cloud mode, it is a configured area of cloud storage. A PDF in the project’s `sample_docs/` folder is **not automatically included**. You can pass its path directly to `ingest_pdf` or save it to the document store first.

Suppose the uploads folder contains the policy, a tariff PDF and a text file.

1. `ingest_stored_pdfs()` asks [document_store.pdfs()](../03-code-walkthroughs/document_store.py.md) for the saved PDF files. It skips the text file.
2. For the policy, it receives a path and source label like the pair above and calls `ingest_pdf` once.
3. It receives a different pair for the tariff PDF and calls the same function again.
4. It adds up both results. Two PDFs mean two calls to `ingest_pdf`, regardless of how many pages each contains.

With only the policy saved, the all-files operation would call the single-file function once. With no PDFs, it logs a warning and returns zero counts. Saving a PDF with `save()` and indexing it are separate operations.

## Inside ingest_pdf

![Read the text on each page → Split long pages into smaller pieces → Give each piece an ID → Connect to the search database → Store text, IDs, sources and vectors](../diagrams/02-document-ingestion-2.svg)

[Mermaid source](../diagrams/02-document-ingestion-2.mmd)

| Step | What changes hands |
|---|---|
| Load pages | The library's PyPDFLoader reads the file. The project attaches its source label to each page. |
| split_into_chunks | Divides pages into passages, retaining the page and source information. |
| _chunk_id | Gives each passage a repeatable label based on source, page and position. |
| get_vector_store | Connects to the local or cloud database. It also prepares the software that asks the embedding model to turn text into numbers. |
| add_documents | For each piece, the library stores the text, its ID, its source details and a list of numbers called a vector. Those numbers let the database compare meanings. |

**Dry run.** Suppose one chunk includes “75 or higher” and “Net-45.” Its ID identifies the record. Its embedding allows a search for related wording. Its text is what the answer model can eventually read. These three values serve different purposes.

The single-file caller gets page and chunk counts. The bulk caller adds file counts. If there are no chunks, the write is skipped. A PDF loading failure raises IngestionError and stops the bulk loop. Earlier writes may remain.

[Previous · Architecture](01-architecture.md) · [Next · Ask about score 80](03-question-answering.md) · [Ingestion walkthrough](../03-code-walkthroughs/data_ingestion.py.md)
