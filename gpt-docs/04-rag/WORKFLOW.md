# The full RAG workflow · From a policy PDF to an answer

[Module index](README.md) · [Which tool does each job?](01-concepts/06-the-tools-behind-rag.md) · [Basic vocabulary](01-concepts/01-from-pdf-to-answer.md)

> What payment terms apply to a vendor with a credit score of 80?

A **pipeline** is a sequence of steps. Each step uses something produced earlier. In this project, one pipeline prepares documents for search. The other runs when someone asks a question. They can run hours or days apart.

The diagrams follow the [fictional procurement policy](../../sample_docs/aldermoor_procurement_policy.pdf) and the default search method. The example answer is illustrative. Blue boxes show steps, gold marks the shared database and green shows the result.

## 1. Ingestion · Make the PDF searchable

**Input:** a PDF file. **What stays after this finishes:** searchable pieces of the policy. **What the calling program gets back:** counts of the pages and pieces processed.

![Read the policy, split its pages, label and embed each piece, save the records and return counts.](diagrams/full-ingestion.svg)

[Mermaid source](diagrams/full-ingestion.mmd)

| Step | What happens to the policy |
|---|---|
| 1 · Choose files | If you already know the file path, pass it to `ingest_pdf`. To process every saved PDF, `ingest_stored_pdfs` finds them and calls `ingest_pdf` for each. Saving the original is a separate operation. |
| 2 · Read pages | The PDF reader extracts text from each page. An image of a printed page may contain no extractable text. |
| 3 · Remember the source | Keep the filename or source label and page number. These details are **metadata**. They tell us where the payment rule came from. |
| 4 · Split text | A **chunk** is one piece of text the system can search. The policy has 844 extracted characters. It fits in one chunk with the project's 1,000-character limit. The [smaller-chunk exercise](01-concepts/01-from-pdf-to-answer.md) uses 400 and produces three. |
| 5 · Assign an ID | Each chunk gets a label based on source, page and position. Two pieces on one page can now be stored separately. |
| 6 · Represent meaning | An embedding model turns each chunk into a **vector**, a list of numbers for comparing meanings. The configured model produces 768 numbers per chunk. |
| 7 · Save the record | The vector database keeps the ID, original text, metadata and vector together. It uses the numbers for search and returns the text for reading. |
| 8 · Report counts | With default settings, the example file contributes one page and one chunk. The all-files function also counts files. The searchable records stay in the database. |

**Where this happens in the code.** [data_ingestion.py](03-code-walkthroughs/data_ingestion.py.md) hands chunks and IDs to the store through `add_documents`. The [store](03-code-walkthroughs/vector_store.py.md) uses the [embedding client](03-code-walkthroughs/embeddings.py.md) internally for steps 6–7. With no chunks, the write is skipped. A file-loading error interrupts ingestion.

## 2. Retrieval and answering · Use the stored policy

**Retrieval** means finding passages that may answer the question. **Generation** means writing the answer from those passages. Look for the end of retrieval at step 5.

![The question is used twice. One path finds matching passages and the other keeps the original words for Gemini.](diagrams/full-retrieval.svg)

[Mermaid source](diagrams/full-retrieval.mmd)

| Step | What happens when you ask about a score of 80 |
|---|---|
| 1 · Receive the question | `ask_question` receives the original wording. The arrow on the right shows that those words are kept for step 7. |
| 2 · Choose how to search | The program prepares the steps for answering. With no strategy specified, it searches once for text with a similar meaning. A **strategy** is simply the method used to find evidence. |
| 3 · Represent the question | The embedding model creates a list of numbers for the question. This is a temporary search input. It does not become another policy record. |
| 4 · Compare | The database compares that list with the saved lists for chunks. This can connect “score of 80” with “credit score of 75 or higher.” Search alone does not decide whether the vendor qualifies. |
| 5 · Retrieve | The default method requests up to three matching passages. With just the one default policy chunk in the database, only one is available. |
| 6 · Label evidence | `format_docs` places the source name above each passage. This text is the **context**, the evidence the model will read. |
| 7 · Build the prompt | A **prompt** is the complete request sent to Gemini. It combines instructions, the evidence and your original question. This is where the right-hand arrow rejoins the main path. |
| 8 · Write an answer | Gemini can use the rule “75 or higher” to decide that 80 qualifies. It reads the policy text rather than the stored lists of numbers. |
| 9 · Return text | The program extracts the reply as plain text. A possible answer is “The vendor qualifies for low-risk Net-45 payment terms.” |

**What if search finds nothing useful?** The [current chain](03-code-walkthroughs/retrieval.py.md) still sends a prompt. It asks Gemini to acknowledge missing evidence. There is no separate verification step. [Other search methods](02-workflow/04-retrieval-strategies.md) change how passages are selected before step 6.

## 3. Full RAG system · Where the two pipelines meet

![The stored policy and the new question meet at similarity search. Retrieved text and the original question go to Gemini for an answer.](diagrams/full-rag.svg)

[Mermaid source](diagrams/full-rag.mmd)

**Read down the left column first.** The program reads the PDF, splits the pages and assigns IDs. It converts each chunk into numbers and saves them alongside the text and source. Stop at the gold database box. The application can wait here until someone asks a question.

**Now start at the top right.** The user asks about a score of 80. The program keeps the original words, selects a search method and converts the question into numbers. It does not reopen the PDF or recreate all the document vectors.

**Follow the arrows into the middle.** Search needs two inputs, the question vector and the stored chunk vectors. Comparing them finds passages. The application then takes the passage text and source labels, adds the unchanged question and instructions, and asks Gemini to answer.

**Read the green box with its condition.** Net-45 means payment is due within 45 days of the applicable starting event. The example vendor qualifies because 80 meets the policy threshold of 75. The policy excerpt alone does not specify an exact payment date.

**Try another question.** Ask “Who approves a purchase above EUR 1,000,000?” The left side stays in place. The right side runs again with a new question. With the smaller-chunk exercise, the relevant approval rule is in chunk 2.

The backend defines separate functions for saving, indexing and asking questions. The combined view shows how their data connects. It does not imply that a single function runs all three operations automatically.

[Architecture](02-workflow/01-architecture.md) · [Ingestion functions](02-workflow/02-document-ingestion.md) · [Answering functions](02-workflow/03-question-answering.md) · [Module index](README.md) · [Which tool does each job?](01-concepts/06-the-tools-behind-rag.md)
