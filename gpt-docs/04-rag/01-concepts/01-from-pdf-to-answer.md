# 01 · From PDF to answer

**Retrieval-augmented generation (RAG)** gives a language model evidence to read when answering. In this project, “search” means looking up passages in an index of uploaded documents.

## Start with an open-book question

Imagine someone hands you four PDFs and asks when a supplier gets paid. You would find the policy, mark the relevant sentences and write an answer. Those actions explain the name.

- **Retrieval** means finding evidence in a collection of documents (the **corpus**). A **retriever** is the part of the software that accepts a search request and returns possible matches.
- **Augmentation** means adding that evidence to the model's instructions and question. Together these form the **prompt**, or input sent to the model. The evidence included in it is the **context**.
- **Generation** means composing the answer. A **large language model (LLM)** is software trained on text to produce language. Running a trained model on new input is called **inference**.

The model can produce convincing text without knowing this company's rules. A plausible claim without supporting evidence is often called a **hallucination**. With RAG you can inspect what the model received and compare its answer with the policy. Indexing a new policy changes what can be retrieved without retraining the answering model.

A **pipeline** is a sequence of operations where one step's output becomes another's input. The table below separates work done when a document arrives from work repeated for each question.

## Two different moments

| Moment | What the application does |
|---|---|
| When indexing a PDF | Reads pages, splits text into chunks and saves searchable records. |
| When answering | Finds useful chunks and gives the question and evidence to the language model. |

[See both steps in the architecture diagrams](../02-workflow/01-architecture.md).

## Page, passage and chunk · What is the difference?

Imagine opening the [procurement policy](../../../sample_docs/aldermoor_procurement_policy.pdf) and highlighting the sentence about Net-45.

| Term | What it means | In this example |
|---|---|---|
| **Page** | A page that already exists in the PDF. | The entire first page, including payment terms and screening rules. |
| **Passage** | A stretch of text you want to refer to. It can be a sentence, a paragraph or more. | The sentence you highlighted about low-risk vendors. |
| **Chunk** | A piece of page text the application creates for indexing and retrieval. | The searchable piece that contains your highlighted sentence. It may include other rules too. |

**A passage is a way to talk about text.** There is no separate step that creates passage records or passage IDs here. When these lessons say “retrieve a passage,” the search usually returns a whole chunk. When they say “keep the relevant passage,” that might mean just one sentence inside it.

### What happened to our actual sample PDF?

I checked the sample with the project's PDF reader and splitter settings. It has **one page, 844 extracted characters and one chunk**. The splitter allows up to 1,000 characters, so all the text fits together. Searching for payment terms can therefore return screening rules too.

A longer PDF helps show why page numbers and chunk IDs are different. Suppose the first page of an **illustrative** file called policy.pdf produces two chunks and the next page produces one.

![policy.pdf → First page / Second page → Chunk 0 · Payments / Chunk 1 · Screening / Chunk 2 · Approvals](../diagrams/01-from-pdf-to-answer-1.svg)

[Mermaid source](../diagrams/01-from-pdf-to-answer-1.mmd)

**Read the branches.** The top box is one source file. The middle boxes are its two PDF pages. The bottom boxes are three searchable records. The topic names are shorthand for the example. The splitter uses text boundaries and length, so it may split a topic or combine several topics.

## Which number identifies what?

An **ID** is a label used to distinguish one item from others. **Metadata** is information about the text, such as which file and page it came from.

| Page you see | Stored page index | Chunk position in the PDF | Input used to make the chunk ID |
|---|---|---|---|
| First | 0 | 0 | `local://policy.pdf\|0\|0` |
| First | 0 | 1 | `local://policy.pdf\|0\|1` |
| Second | 1 | 2 | `local://policy.pdf\|1\|2` |

Read the three parts from left to right as **source file, page index, chunk position**. The vertical bars separate the values.

- **Source** is the label supplied to ingestion. In this example, `local://policy.pdf` identifies the original file.
- **Page index** counts from zero, so the first page is stored as `page = 0`. The PDF's display label can be different. This project creates no separate page ID. To locate a page, use the source and page index together.
- **Chunk position** also starts at zero. It counts across the entire file and restarts for the next file. That is why the first chunk on the second page has position 2. The code uses this counter to create the ID without adding a separate position field to the metadata.
- **Chunk ID** is the final label for one searchable record. In [data_ingestion.py](../../../backend/rag/data_ingestion.py), `_chunk_id` converts the three-part input into a repeatable string of 40 letters and digits using a function called SHA-1. The table shows the inputs, before that conversion.

**Why isn't the page number enough?** Both payment and screening chunks come from the same page. They share the same source and page index, so the chunk position distinguishes them. The earlier example used `P1` as an invented nickname. The application never assigns that label.

## What actually gets stored?

The **document store** keeps the original PDF. The **vector store** keeps searchable records. An **embedding** is a vector, or list of numbers representing the text's meaning. Search compares these numbers to find likely matches. The language model reads the matched text.

Here is the first chunk of the actual sample, assuming the local bulk reader supplies its usual source label. The ID is calculated from that label. The text is shortened and the embedding is described rather than generated.

| Part of the record | Example | Purpose |
|---|---|---|
| Source metadata | `local://aldermoor_procurement_policy.pdf` | Which PDF supplied the text? |
| Page metadata | `page = 0`, `page_label = "1"` | Where in the PDF can I read it? |
| Chunk ID | `88be33b2f9020e499a04b3a489cdacbfb4333d3c` | Which record should the store write or update? |
| Chunk text | Vendors with a credit score of 75 or higher … Net-45 … | What evidence can the model read? |
| Embedding | A list of numbers representing the full chunk | How can search find related wording? |

**Quick check.** If someone edits the payment rule but the source, page and chunk position stay the same, what changes? The ID stays the same because the text is not part of the ID. When the file is indexed again, the new text gets embedded for that record.

[Follow the exact steps in the ingestion walkthrough](../03-code-walkthroughs/data_ingestion.py.md).

### How can different words match?

“Payment deadline” and “when must we pay?” have few words in common. A model trained to capture meaning may place their vectors close together. This is **semantic search**. Imagine a library grouping books by subject even when their titles have different words.

One common comparison, **cosine similarity**, looks at how closely the directions of two vectors align. You do not need to calculate it to understand the outcome. The store uses a comparison to put likely matches in order, called a **ranking**. The exact comparison depends on the store. A high match can still describe the wrong vendor. Use compatible document and query embeddings so the two representations can be meaningfully compared.

### Why split a page at all?

A whole handbook mixes payments, sanctions and approvals. One representation may blur those subjects. A tiny fragment like “75 or higher” loses what the number measures. Splitting is a compromise between precise matching and sufficient context.

```text
Chunk A     [ definition of low risk | payment rule ]
Chunk B                              [ payment rule | exception ]
                                       shared text
```

That shared text is **overlap**. The project targets 100 characters of overlap between neighboring chunks on a page. The exact amount depends on where the splitter finds a break. One passage can therefore appear in two chunks with distinct IDs. It protects some boundaries at the cost of storing repeated words. A **token** is a piece of text processed by a model, sometimes part of a word. A model's **context window** is its limited working space for tokens. Long passages use more of that space and leave less room for other evidence.

## Worked example · Split the same page into three real chunks

Keep the [same procurement PDF](../../../sample_docs/aldermoor_procurement_policy.pdf) open alongside this example. I ran the same PDF reader and text splitter in memory. Only the maximum chunk size changed for this demonstration. No records were written to the vector store.

| Setting or result | Project default | Demonstration |
|---|---:|---:|
| Maximum chunk size | 1,000 characters | 400 characters |
| Target overlap | 100 characters | 100 characters |
| Extracted page length | 844 characters | 844 characters |
| Chunks produced | 1 | 3 |

### 1. Locate the chunks on the page

For readability, character positions below start at **1** and include both ends. The code counts chunk positions from **0**. Spaces and line breaks count as characters.

| Chunk position | Characters on the original page | Length | Shared with previous chunk |
|---|---|---:|---:|
| 0 | 1–364 | 364 | None |
| 1 | 268–613 | 346 | 97 |
| 2 | 525–844 | 320 | 89 |

Notice that chunk 1 starts at character **268**, even though chunk 0 ends at **364**. The splitter went back and kept the last 97 characters of chunk 0. It prefers natural breaks such as newlines, so neither the maximum size nor the target overlap needs to be reached exactly.

### 2. Read the exact text returned by the splitter

The blocks preserve the extracted line breaks, including words that carry over from a previous line. Compare the last line of one block with the first line of the next.

**Chunk 0 · 364 characters**

```text
Aldermoor Industries - Procurement Policy
 (fictional)
Payment terms by vendor risk
Vendors with a credit score of 75 or higher are low risk and receive standard Net-45 payment
terms. This applies to servo motor suppliers, PLC suppliers and other strategic component
suppliers. Vendors scoring 50 to 74 are moderate risk and require a 25 to 50 percent deposit or a
```

**Chunk 1 · 346 characters**

```text
suppliers. Vendors scoring 50 to 74 are moderate risk and require a 25 to 50 percent deposit or a
confirmed letter of credit. Vendors scoring below 50 are high risk and require full prepayment plus a
bank guarantee, or must be rejected.
Sanctions screening
Every new vendor must be screened against EU, US OFAC, UN and German export-control lists
```

**Chunk 2 · 320 characters**

```text
Every new vendor must be screened against EU, US OFAC, UN and German export-control lists
before a purchase order is released. A sanctions match means immediate rejection.
Approval thresholds
Purchases above EUR 250,000 need Department Head sign-off. Purchases above EUR 1,000,000
need CFO and Management Board approval.
```

### 3. Isolate the overlap

These are the exact repeated portions. Each appears once on the original page and twice in the chunk list.

**Chunk 0 and chunk 1 share 97 characters**

```text
suppliers. Vendors scoring 50 to 74 are moderate risk and require a 25 to 50 percent deposit or a
```

**Chunk 1 and chunk 2 share 89 characters**

```text
Every new vendor must be screened against EU, US OFAC, UN and German export-control lists
```

**Why does this matter?** Chunk 0 ends with “deposit or a”. The answer continues in chunk 1 with “confirmed letter of credit.” Because the previous line is repeated, chunk 1 contains both the score range and the two payment options. Without that overlap, the second option could be separated from the vendors it applies to.

The three blocks contain 1,030 characters in total. The extra 186 characters are the two repeated portions. The original PDF has not grown.

### 4. Inspect the metadata

The local bulk reader supplies the source label below. After applying that label as `ingest_pdf` does, I checked that all three chunks inherited identical page metadata. Here are the fields most useful for tracing a result.

```text
source       = 'local://aldermoor_procurement_policy.pdf'
title        = 'Aldermoor Industries - Procurement Policy (fictional)'
total_pages  = 1
page         = 0
page_label   = '1'
```

The reader counts pages from zero, while the printed label is “1”. All three chunks came from that one page. The character ranges above were measured for this lesson. Neither those ranges nor the chunk position is added to the metadata by this splitter configuration.

### 5. Compare the actual chunk IDs

The project's [_chunk_id helper](../../../backend/rag/data_ingestion.py) uses the source, page index and chunk position. Match each input line to the ID directly beneath it. Only the final number in the input changes.

```text
Chunk 0
Input  local://aldermoor_procurement_policy.pdf|0|0
ID     88be33b2f9020e499a04b3a489cdacbfb4333d3c
```

```text
Chunk 1
Input  local://aldermoor_procurement_policy.pdf|0|1
ID     41c97bde53b9e44fd65d5e8b2fc0dcc3d8802c5b
```

```text
Chunk 2
Input  local://aldermoor_procurement_policy.pdf|0|2
ID     ae9545679b6ea771c377b2201714f4276a065a08
```

**Why does chunk 0 have the same ID as the earlier 844-character record?** It still has the same source, page index and position. The ID calculation does not include the text or chunk size. The first record now represents only 364 characters, so its text has changed even though its ID has stayed the same. No embeddings were generated for this exercise.

**Try tracing a question.** Which chunk contains the full approval requirement for purchases above EUR 1,000,000? Read chunk 2. Its metadata points you back to the first page, while its ID distinguishes it from the other two records on that page.

### 6. Turn those three chunks into embeddings

We now have **three pieces of text, three IDs and the same page metadata on each piece**. We still need a way to find the right piece when someone asks a question using different words.

Imagine asking “Who must approve a purchase of EUR 1,200,000?” The policy uses the phrase “above EUR 1,000,000.” Searching by meaning can help locate the approval rule even though the amounts differ. The answer model will still need the exact wording to check the threshold.

This is a dry run of the project's **local Chroma** path. The text, lengths and IDs come from the experiment above. The vectors below are labels for expected outputs. No API request or database write was made.

![Start with three chunks → Take the text from each chunk → Convert each text into numbers → Keep one list of numbers per chunk](../diagrams/01-from-pdf-to-answer-2.svg)

[Mermaid source](../diagrams/01-from-pdf-to-answer-2.mmd)

| Step | What happens to our example |
|---|---|
| Three chunks | Each Document contains one chunk's text and metadata. The IDs travel alongside the Documents in a separate list. |
| Extract each chunk's text | The integration takes the full `page_content` of each chunk. The ID and page metadata stay separate. |
| Embedding model | The model processes each text in context and produces numbers that represent its meaning. The local default is `gemini-embedding-001`. |
| Three vectors | Each input gets its own list of 768 numbers. Below, V0, V1 and V2 are convenient names for those lists. |

**Why 768 numbers for all three?** The [project settings](../../../backend/config/settings.py) request a fixed vector length. Each position is called a *dimension*. A longer chunk does not get more dimensions. The numbers work together. There is no designated number for “vendor” or “approval.”

| Input to the model | Content, shortened for this table | Output |
|---|---|---|
| All 364 characters of chunk 0 | Low-risk vendors and Net-45 | V0 · 768 numbers |
| All 346 characters of chunk 1 | Deposits, guarantees and screening | V1 · 768 numbers |
| All 320 characters of chunk 2 | Screening and purchase approvals | V2 · 768 numbers |

The 89 characters shared by chunks 1 and 2 enter the model twice, once in each surrounding passage. They do not get a fourth vector. Each vector represents its entire chunk.

### 7. Find the embedding step in the code

Open [data_ingestion.py](../../../backend/rag/data_ingestion.py) and look near the end of `ingest_pdf`. The line that hands over the work is `get_vector_store().add_documents(chunks, ids=ids)`. There is no separate embedding loop here because the store was given an embedding client when it was set up.

| Who does the work? | What happens |
|---|---|
| [vector_store.py](../../../backend/rag/vector_store.py) | On first use, `get_vector_store` selects `_local_store` in local mode. It opens Chroma and gives it the client returned by `get_embeddings()`. |
| [embeddings.py](../../../backend/rag/embeddings.py) | `get_embeddings` prepares the client with the model name, API key and vector length. Preparing the client does not yet embed the PDF. |
| LangChain's Chroma integration | `add_documents` separates text and metadata. The integration calls `embed_documents` with the texts and receives a vector for each one. |
| Chroma | `upsert` writes the matching IDs, texts, metadata and embeddings into the collection. |

A **collection** is a named group of records. The project's local defaults are the collection `zenith_docs` and the storage folder `.zenith/chroma`. Even in local mode, the embedding client sends the chunk texts to the Gemini API. Only the database in this example runs locally.

### 8. See how Chroma keeps everything together

Imagine laying out four lists side by side. **Items at the same position belong together.** The table shows the logical records you would get after a successful write. IDs are shortened here for readability. The full values are in step 5.

| Record ID | Stored document text | Stored metadata | Stored embedding |
|---|---|---|---|
| `88be33b2…` | Chunk 0, all 364 characters | Policy PDF, page 0 | V0 |
| `41c97bde…` | Chunk 1, all 346 characters | Policy PDF, page 0 | V1 |
| `ae954567…` | Chunk 2, all 320 characters | Policy PDF, page 0 | V2 |

Expand the last row. This is a teaching view of the associated fields, with text and metadata shortened. Chroma uses the word `document` here for the stored text of **one chunk**.

```text
id          ae9545679b6ea771c377b2201714f4276a065a08
document    Every new vendor must be screened ... Approval thresholds ...
            need CFO and Management Board approval.
metadata    source = local://aldermoor_procurement_policy.pdf
            page = 0
            page_label = "1"
            total_pages = 1
embedding   V2, the 768 numbers generated from the full chunk 2 text
```

**Why keep both text and numbers?** The vector helps find a match. The original text gives Gemini the exact amount and approvers to read. Metadata tells you where the evidence came from. The ID lets the database address that particular record even though all three records share the same source and page.

**What if the original 844-character chunk was already stored?** An *upsert* updates a matching ID or inserts a new one. With the same source label and collection, chunk 0 would replace the old text and vector under `88be33b2…`. Chunks 1 and 2 would be inserted if their IDs were absent. The result for this example would be three records, not four. This is why the exercise stops before writing to the project database.

### 9. Use the stored vectors to answer the purchase question

1. **Embed the question.** The basic retriever calls `similarity_search`. The integration uses `embed_query` to turn the question into a compatible 768-number vector. This lookup does not add a fourth document to the collection.
2. **Find related records.** Chroma compares the question vector with the stored vectors. Chunk 2 contains the approval rule we need. Its exact rank would require a real search. If these are the only three records, the default limit of three can bring back all of them.
3. **Read the evidence.** [retrieval.py](../../../backend/rag/retrieval.py) uses `format_docs` to send source labels and chunk text to Gemini alongside the question. The prompt does not include the 768 numbers, the record ID or every metadata field.
4. **Apply the rule.** EUR 1,200,000 is above EUR 1,000,000. The fictional policy requires CFO and Management Board approval at that threshold. The same chunk also mentions Department Head sign-off above EUR 250,000.

**Quick check.** All three records say `page = 0`. How can search tell them apart? The vectors represent different text. The IDs keep the records distinct. The page metadata simply tells you that all three came from the same page.

## Follow one question

Suppose you ask “When do we pay low-risk servo motor vendors?”

| Stage | What goes in | What comes out |
|---|---|---|
| Before search | Your question | The original wording or a prepared query |
| During search | Query and index | Candidate passages, perhaps a payment policy and a tariff paragraph |
| After search | Candidates and question | Selected evidence, ideally the risk condition and payment term together |
| Generation | Original question and evidence | “Low-risk vendors with scores of at least 75 receive Net-45 terms.” |

The [sample policy](../../../sample_docs/aldermoor_procurement_policy.pdf) supports that answer. A passage mentioning motors might concern duties instead. Similarity alone cannot establish that a passage answers the question.

**Where does embedding happen?** Document embeddings are built during indexing. A semantic query needs a compatible embedding at question time. The local code passes text to `similarity_search`, which handles query embedding internally. The conceptual stages need not correspond to separate functions.

Basic RAG can pass the original question straight to search and the top results straight to the prompt. Both optional transformation stages can be empty.

**Check yourself.** If the PDF text extractor skipped the policy table, would rewriting the question recover it? No. Inspect the extracted text and fix ingestion first. Then rebuild the affected index entries.

## Look inside the final request

```text
Instruction   Answer from the evidence. Say when it is insufficient.
Evidence      Policy, page 1. Score ≥75 qualifies as low risk.
              Low-risk suppliers receive Net-45 payment terms.
Question      When do we pay low-risk servo motor vendors?
Answer        They receive Net-45 terms.
```

Net-45 means payment is due within 45 days of the applicable starting event. The excerpt does not specify that event. Giving a calendar date would require additional information. An answer is **grounded** when its factual claims are supported by the supplied evidence.

**Quick check.** If an updated PDF is saved but search still returns the old terms, which path would you inspect? Start with ingestion. Check whether the replacement text reached the index and whether obsolete passages remain. Rephrasing the question cannot update the stored policy.

[Next · Architecture](../02-workflow/01-architecture.md) · [Optional · Before search](02-before-search.md)
