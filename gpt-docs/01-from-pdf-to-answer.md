# 01 · From PDF to answer

**Retrieval-augmented generation (RAG)** gives a language model evidence to read when answering. In this project, “search” means looking up passages in an index of uploaded documents.

## Start with an open-book question

Imagine someone hands you four PDFs and asks when a supplier gets paid. You would find the policy, mark the relevant sentences and write an answer. Those actions explain the name.

- **Retrieval** means finding evidence in a collection of documents (the **corpus**). A **retriever** is the part of the software that accepts a search request and returns possible matches.
- **Augmentation** means adding that evidence to the model's instructions and question. Together these form the **prompt**, or input sent to the model. The evidence included in it is the **context**.
- **Generation** means composing the answer. A **large language model (LLM)** is software trained on text to produce language. Running a trained model on new input is called **inference**.

The model can produce convincing text without knowing this company's rules. A plausible claim without supporting evidence is often called a **hallucination**. With RAG you can inspect what the model received and compare its answer with the policy. Indexing a new policy changes what can be retrieved without retraining the answering model.

A **pipeline** is a sequence of operations where one step's output becomes another's input. The diagram below separates work done when a document arrives from work repeated for each question.

## Two different moments

```text
When a document is indexed
PDF → pages → chunks → embeddings + text + metadata → searchable index
                                                           │
When someone asks a question                               │
question → prepare query → search the index ◄──────────────┘
                                   ↓
                            candidate chunks
                                   ↓
                       select or trim evidence
                                   ↓
                  original question + evidence → LLM → answer
```

A **chunk** is a passage. Its **embedding** is a list of numbers representing meaning for comparison. **Metadata** stores details such as the source file and page. The index helps find passages quickly. The answer model reads their text.

In [data_ingestion.py](../backend/rag/data_ingestion.py), the splitter targets chunks of up to 1,000 characters with 100 characters of overlap. These are characters, not model tokens. Overlap can keep a sentence near a boundary visible in both chunks, but it can also produce repeated results. It cannot guarantee that every exception stays with its rule.

## What actually gets stored?

A PDF is a file laid out for people to read. **Ingestion** means preparing that file for the application. First a loader extracts page text. A splitter divides it into passages. An embedding model converts each passage into a **vector**, an ordered list of numbers that the computer can compare with other lists. An **index** is a structure designed to locate likely matches without rereading every PDF for every question.

Here is a simplified record, with invented identifiers and shortened text.

```text
Original PDF in document storage
  └─ Procurement policy, first page
      ├─ ID          P1     (a label for this particular passage)
      ├─ Text        Vendors scoring 75 or higher ... Net-45 ...
      ├─ Metadata    source = procurement policy, page = first page
      └─ Embedding   [many numbers representing the passage]
```

The **document store** keeps the original file for later access or reprocessing. The **vector store** supports finding passages by comparing vectors. An application needs a way to get back from a match to its text and source. File storage alone does not make a document searchable.

### How can different words match?

“Payment deadline” and “when must we pay?” have few words in common. A model trained to capture meaning may place their vectors close together. This is **semantic search**. Imagine a library grouping books by subject even when their titles have different words.

One common comparison, **cosine similarity**, looks at how closely the directions of two vectors align. You do not need to calculate it to understand the outcome. The store uses a comparison to put likely matches in order, called a **ranking**. The exact comparison depends on the store. A high match can still describe the wrong vendor. Use compatible document and query embeddings so the two representations can be meaningfully compared.

### Why split a page at all?

A whole handbook mixes payments, sanctions and approvals. One representation may blur those subjects. A tiny fragment like “75 or higher” loses what the number measures. Splitting is a compromise between precise matching and sufficient context.

```text
Passage A   [ definition of low risk | payment rule ]
Passage B                            [ payment rule | exception ]
                                       shared text
```

That shared text is **overlap**. It protects some boundaries at the cost of storing repeated words. A **token** is a piece of text processed by a model, sometimes part of a word. A model's **context window** is its limited working space for tokens. Long passages use more of that space and leave less room for other evidence.

## Follow one question

Suppose you ask “When do we pay low-risk servo motor vendors?”

| Stage | What goes in | What comes out |
|---|---|---|
| Before search | Your question | The original wording or a prepared query |
| During search | Query and index | Candidate passages, perhaps a payment policy and a tariff paragraph |
| After search | Candidates and question | Selected evidence, ideally the risk condition and payment term together |
| Generation | Original question and evidence | “Low-risk vendors with scores of at least 75 receive Net-45 terms.” |

The [sample policy](../sample_docs/aldermoor_procurement_policy.pdf) supports that answer. A passage mentioning motors might concern duties instead. Similarity alone cannot establish that a passage answers the question.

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

[Next · Before search](02-before-search.md)
