# 06 · The tools behind RAG

[Module index](../README.md) · [Full workflow](../WORKFLOW.md) · [Course slides 25–33](https://meridian-ai-course.netlify.app/module-4#25)

> What payment terms apply to a vendor with a credit score of 80?

You already know the [fictional procurement policy](../../../sample_docs/aldermoor_procurement_policy.pdf) contains the answer. Now imagine building the application yourself. Who reads the PDF? Who finds the right sentence? Who decides that 80 meets the condition?

A **tool** is a piece of software that performs a job. The set of tools an application uses together is its **stack**. Start with the job. Once you can describe its input and output, the product names become easier to remember.

## 1. Eight jobs, two different moments

The [course overview](https://meridian-ai-course.netlify.app/module-4#26) identifies eight jobs. The first four prepare documents. The next three help answer questions. The eighth checks quality. A project can perform several jobs with one library, and some steps are optional.

### When the policy arrives

![PyPDFLoader reads text, the splitter creates chunks, an embedding model creates vectors and Chroma saves the records.](../diagrams/tools-prepare.svg)

[Mermaid source](../diagrams/tools-prepare.mmd)

| Job | What goes in | What comes out in Zenith AI’s local mode |
|---|---|---|
| 1. Parse | A PDF file | PyPDFLoader uses pypdf to read the text on each page. |
| 2. Chunk | Text from one page | RecursiveCharacterTextSplitter makes smaller pieces when necessary. Each piece keeps its source and page details. |
| 3. Embed | The text of each piece | The embedding model returns a list of numbers called a vector. This represents the text for comparison. |
| 4. Store | Text, vector, identifying label and source details | Chroma keeps these together as a searchable record. |

The arrows show what each tool supplies to the next. The application keeps the original text and source details when it obtains a vector. The [document store](../03-code-walkthroughs/document_store.py.md) separately keeps the original PDF so it can be read again later.

### When someone asks about score 80

![The question becomes a search vector. Chroma finds passages. A LangChain template combines them with the question, and Gemini writes a reply.](../diagrams/tools-answer.svg)

[Mermaid source](../diagrams/tools-answer.mmd)

The first two boxes show why the embedding model is needed again. The application keeps the user's words and makes a numerical version for search. The gold box is where the question meets the saved records. The final two boxes show how the application uses the returned text.

| Job | What it means | In this example |
|---|---|---|
| 5. Retrieve | Select passages that may help answer the question. | Chroma compares the question vector with stored vectors. The default search requests up to three passages. |
| 6. Rerank, optionally | Read the question alongside each candidate and reconsider the order. | A payment rule could move ahead of an unrelated screening rule. Zenith skips this step, so it is absent from the diagram. |
| 7. Generate | Give a language model instructions, the original question and the evidence. | A LangChain template assembles the message. Gemini can explain that a score of 80 meets the threshold of 75 for Net-45 terms. |
| 8. Evaluate | Compare what the system found and said with what the policy supports. | Check whether it found the threshold, applied it correctly and avoided inventing a payment date. This is a separate test here. |

**The key distinction.** Finding a passage about credit scores and deciding which rule applies are different jobs. The database finds related text. The chat model reads the numbers in that text and applies the rule. The evaluation step checks whether it succeeded.

### Where do the strategies from earlier lessons fit?

A **strategy** is a decision about how to find useful evidence. A **tool** does a job needed by that strategy. For example, multi-query asks the chat model for alternative wording and uses the same vector database several times. You can change the strategy without replacing the database.

The stages describe **when work happens**. The three settings in [retrieval.py](../../../backend/rag/retrieval.py) select **which steps run together**. Read one row at a time.

| Setting | Before search | During search | After search, before the final prompt |
|---|---|---|---|
| `similarity` | Keep the score-80 question. | Look for up to three matches by meaning. | Pass the matches to `format_docs` in their original order. |
| `multiquery` | Ask Gemini for three other ways to phrase it. Keep the original too. | Repeat similarity search for each wording. | Combine the lists. Keep the first copy of each exact text. |
| `contextual` | Keep the original wording. | Find up to ten matches by meaning. | Ask Gemini to extract useful sentences from each. Drop blank replies and those marked NO_OUTPUT. |

**Which part would you change if these three options were insufficient?** The following techniques are taught as alternatives. They are not additional values accepted by this checkout’s strategy selector.

| Stage and earlier lesson | Technique | What the application would need |
|---|---|---|
| [Before search](02-before-search.md) | HyDE | Draft a possible answer, embed it and search with that vector. Never use the draft as evidence. |
| Before search | Query decomposition | Split a payment and tariff question, search each part and keep track of which source answers which part. |
| Before search | Follow-up rewriting | Supply chat history so “And at 74?” becomes a complete payment question. |
| [During search](03-retrieval-and-refinement.md) | Hybrid search | Run keyword and meaning searches, then combine the rankings. |
| During search | Maximal marginal relevance (MMR) | Compare candidates with previously selected passages to reduce repeated information. |
| During search | Parent retrieval | Save a link from each small chunk to its larger section during indexing. Follow that link after a match. |
| [After search](03-retrieval-and-refinement.md) | Reranking | Score each candidate with the question and reorder the list before selecting evidence. |
| After search | Corrective RAG | Check whether the passages answer the question. Retry within a limit or acknowledge missing evidence. |
| [Across the system](04-beyond-one-search.md) | Agentic, graph and multimodal RAG | Respectively, choose the next tool, follow relationships, or preserve evidence in images and tables. |

**A useful trap to recognize.** Passing `hybrid` to `build_retriever` produces a warning and falls back to similarity. Getting an answer does not establish which search method ran. Verify the selected function before comparing results.

## 2. Reading the PDF and choosing chunk boundaries

A **parser** converts the file's contents into a form the program can use. A **loader** opens the file and returns the result in a convenient form. Here PyPDFLoader wraps pypdf and produces page objects containing text and metadata, meaning details such as source and page number.

Try selecting a sentence in a PDF viewer. A digital PDF may already contain the characters. A scanned sheet may contain only a picture. **Optical character recognition (OCR)** reads characters from an image. Tables present another problem. Even when every word is extracted, the payment term must stay associated with the correct risk group.

The [tool explorer on slide 29](https://meridian-ai-course.netlify.app/module-4#29) groups alternatives by the problem they address.

| If you encounter… | Tools the course illustrates | What to inspect |
|---|---|---|
| Ordinary digital PDF text | pypdf or PyMuPDF | Do words and paragraphs come out in reading order? |
| Columns or tables | PyMuPDF for positioning, Docling for layout and table structure | Does the value stay with its row heading? |
| Several file formats | Unstructured | Can you identify headings, paragraphs and tables across files? |
| Files you want a provider to process | LlamaParse or Google Document AI | Check extraction quality, OCR or form support, and where the file will be sent. |

After parsing, the **splitter** decides where each searchable piece starts and ends.

- **Recursive splitting** tries larger breaks such as paragraphs first, then smaller ones if a piece is still too long. The project targets up to 1,000 characters with up to 100 shared characters between adjacent chunks.
- **Semantic splitting** looks for a change in subject. It might separate payment rules from sanctions screening.
- **Layout-based splitting** follows document structure, such as a heading or a table. It can help keep a row with its column labels.

The sample has 844 extracted characters, so it fits in one default chunk. The [earlier three-chunk exercise](01-from-pdf-to-answer.md) used 400 characters for illustration. If the middle chunk loses the words “or a confirmed letter of credit,” inspect extraction and splitting before changing the answering model.

[Open the ingestion walkthrough](../03-code-walkthroughs/data_ingestion.py.md) · [Python source](../../../backend/rag/data_ingestion.py)

## 3. Choosing an embedding model

An embedding model takes text and returns numbers. A chat model takes messages and returns language. Both can carry the Gemini name. The quickest way to tell them apart is to ask what comes back.

| Call | Illustrative input | Expected output |
|---|---|---|
| Embed a document | The policy chunk about payment terms | One vector of 768 numbers |
| Embed a question | “What terms apply at 80?” | Another compatible vector of 768 numbers |
| Generate an answer | Question plus retrieved policy text and instructions | An answer in words |

The course's [embedding checklist](https://meridian-ai-course.netlify.app/module-4#27) becomes five practical questions.

1. **How many numbers represent each text?** Each position in the vector is a dimension. Three chunks at the project setting produce three lists of 768 numbers. More dimensions use more storage and can increase search work. More dimensions alone do not guarantee better results.
2. **Which languages must match?** If users ask in Hindi and policies are in English, test whether a Hindi question finds the English rule. Supporting each language separately does not by itself prove that cross-language search works well.
3. **How much text fits in one request?** Models often count tokens, small units such as words or parts of words. The project's splitter counts characters. A limit of 1,000 characters does not mean 1,000 tokens. Check whether the whole passage reaches the model.
4. **Who runs the model?** A hosted API lets your program send text to a provider and receive vectors. An API is an agreed way for two programs to exchange requests and replies. With open weights you can obtain the learned model parameters and run them on suitable hardware under the model's licence. Running it yourself means taking responsibility for memory, speed and maintenance.
5. **Can new questions be compared with old records?** Use the same compatible embedding setup for documents and queries. Two maps can both have two coordinates while using different origins. Likewise, two models can both produce 768 numbers with different meanings. If you switch models, prepare a matching index by embedding the documents again.

**Examples from the course.** Hosted options include Gemini embeddings, Vertex AI text embeddings, OpenAI text-embedding-3, Cohere Embed and Voyage AI. The course also shows BGE-M3, Qwen3-Embedding, Nomic Embed and E5 as models you can run yourself. Sentence Transformers is a library that helps run many such models. Open weights describe access to the model. A hosted service describes where it runs. These can overlap.

**How to compare them.** MTEB stands for Massive Text Embedding Benchmark. A benchmark is a shared set of tests for comparing models. Use it to identify candidates, then ask your own policy questions. A model that works well on general text may still miss your product codes or languages.

[Embedding walkthrough](../03-code-walkthroughs/embeddings.py.md) · [Python source](../../../backend/rag/embeddings.py)

## 4. What a vector database actually does

Imagine the three chunks from the earlier exercise. Chunk 0 contains Net-45, chunk 1 covers deposits and screening, and chunk 2 includes approval limits. Each has an ID, text, a vector and metadata.

| Operation | Example |
|---|---|
| Store | Save the three records so later questions can reuse them. |
| Find neighbours | Look for vectors close to the question vector. A neighbour here means a similar representation. It might come from a completely different page. |
| Filter | Limit the eligible records to the procurement PDF before choosing the matches. This needs a stored source field. The current basic search passes no such filter. |
| Maintain | Add a new policy, replace a changed record or remove an obsolete one. Replacing an ID does not remove other old IDs automatically. |

### Exact and approximate search

[Slide 28](https://meridian-ai-course.netlify.app/module-4#28) asks how the database can search quickly as the collection grows.

**Exact search** compares the question with every eligible vector. With three chunks that is easy to picture. It finds the closest vectors according to the chosen comparison rule. The closest text can still be about the wrong risk group.

**Approximate nearest-neighbour search (ANN)** uses an index, a structure built to help locate likely matches without checking every record. It can save time on large collections and occasionally miss a closer match.

One example is **HNSW**, short for Hierarchical Navigable Small World. Imagine a map with express routes between distant areas and local streets between nearby locations. The search follows broad connections to reach a promising area, then follows shorter connections to refine the result. Here the locations are vectors and the connections link nearby vectors. This is an intuition for the algorithm. The project's retrieval function does not explicitly choose HNSW.

### Which store would you choose?

Use the [five questions on slide 30](https://meridian-ai-course.netlify.app/module-4#30) as a shortlist exercise. The sizes below illustrate possibilities rather than fixed product limits.

| Decision | How it narrows the options |
|---|---|
| How many chunks? | For a laptop experiment with thousands, consider Chroma or FAISS. FAISS is a search library, so the application must arrange any missing text storage and persistence. For millions compare Qdrant, Weaviate, pgvector or a managed service. For very large collections the course also discusses Milvus. |
| What already runs? | PostgreSQL is a database for tables of records. Its pgvector extension adds vector search. Existing Elasticsearch or OpenSearch installations may already serve both keyword and vector searches. |
| Who maintains the servers? | Self-hosting means your team runs the software. A managed service such as Pinecone or Vertex AI Vector Search puts more infrastructure work with the provider. Some products offer both choices. |
| Which searches matter? | Try a filename filter and an exact code such as 8501 alongside a meaning-based question. Compare options such as Qdrant, Weaviate, Elasticsearch and OpenSearch on those actual searches. |
| Where may the data go? | Check where the PDF, extracted passages, model requests and stored vectors travel. A local database alone does not keep every step on the laptop. |

[Vector store walkthrough](../03-code-walkthroughs/vector_store.py.md) · [Python source](../../../backend/rag/vector_store.py)

## 5. What does a framework add?

A **library** supplies reusable functions. A **framework** also provides a consistent way to connect components. LangChain is the framework here. Its common **interface** means the rest of the application can request the same operation from different database implementations.

[Slide 31](https://meridian-ai-course.netlify.app/module-4#31) illustrates this design. Follow these two requests in the project.

| Request from the application | What the framework and integration handle |
|---|---|
| During indexing, `get_vector_store().add_documents(chunks, ids=ids)` | Accept the text, metadata and IDs, use the configured embedding client and write the records to the selected store. |
| During retrieval, `get_vector_store().similarity_search(question, k=k)` | Represent the question for search and return up to k matching Documents. Here k defaults to three. |

A **Document** in LangChain is a container for text and metadata. At this point it usually represents one chunk. A **client** is software that contacts another service. A **prompt template** is a message with blanks for the question and evidence. The pipe symbol `|` in [retrieval.py](../../../backend/rag/retrieval.py) connects steps so the output of one becomes input to the next.

For example, `build_retriever` prepares the selected search method. When the chain runs, the retriever returns Documents. `format_docs` turns those into source-labelled text. `ANSWER_PROMPT` combines it with the original question. `ChatGoogleGenerativeAI` contacts Gemini. `StrOutputParser` turns the reply into plain text.

**Other choices in the explorer.** LlamaIndex emphasizes document indexing and querying. Haystack connects components with declared input and output types, making them easier to test separately. DSPy can tune instructions and component behavior against scored examples. For a small application, you can also connect a model provider's SDK (software development kit) and a database client yourself. You then own the conversion between their input and output formats.

## 6. Rerank, generate and evaluate

These jobs can all involve a model, so it helps to distinguish the questions each one answers.

| Job | Question it answers | Course examples |
|---|---|---|
| Rerank | Which retrieved passage best answers this question? | Cohere Rerank, BGE rerankers, a cross-encoder that reads the question and passage together, or a language model asked to score each pair |
| Generate | What answer does the evidence support? | Gemini, GPT, Claude or a model you host |
| Evaluate | Did the system retrieve and use the right evidence? | A question list, RAGAS, DeepEval, TruLens or LangSmith |

**Reranking versus compression.** If screening is first and payment terms are third, reranking can move the payment rule up. Zenith's `contextual` option instead extracts useful sentences from the matches. Its other choices are `similarity` and `multiquery`. See [the three actual strategies](../02-workflow/04-retrieval-strategies.md). Hybrid search combines keyword and meaning rankings. MMR reduces repeated information. Neither is a selectable strategy here.

**Try evaluating one answer.** Suppose the model says “Every supplier receives Net-45.” It found a relevant topic, yet dropped the qualifying condition. Check these separately.

- **Context recall** asks whether the necessary evidence was retrieved. Did the passages include the threshold and the payment term?
- **Context precision** asks whether the useful passages were prioritized. Did unrelated passages dominate the top results?
- **Faithfulness** asks whether the evidence supports the claims. The word “every” fails this check.
- **Answer relevance** asks whether the reply addresses what the user asked. A correct explanation of sanctions screening still fails the payment question.

RAGAS supplies evaluation measures. DeepEval helps write repeatable tests. TruLens and LangSmith help inspect and evaluate runs. A **trace** is a record of intermediate steps, such as which passages reached the prompt. The [course explorer](https://meridian-ai-course.netlify.app/module-4#29) also suggests starting with ten real questions with known answers. The [existing practice set](05-choosing-a-technique.md) gives you a starting point. Repeat the same questions after a change so the comparison is meaningful.

## 7. Which tools does Zenith actually use?

[Slide 32](https://meridian-ai-course.netlify.app/module-4#32) describes Meridian. The table below uses the defaults in this checkout's [settings.py](../../../backend/config/settings.py). The course uses .meridian as its folder name. Zenith uses .zenith.

| Responsibility | Local mode | Cloud mode |
|---|---|---|
| Read and split | PyPDFLoader and RecursiveCharacterTextSplitter, 1,000 characters with up to 100 shared | Same |
| Create embeddings | `gemini-embedding-001` through the Gemini API, 768 numbers | `text-embedding-005` through Vertex AI, 768 numbers |
| Keep searchable records | Chroma, collection `zenith_docs` under `.zenith/chroma` | Vertex AI Vector Search |
| Keep original files | `.zenith/uploads` | A Google Cloud Storage bucket, a named container for files |
| Write the answer | `gemini-3.8-flash` through the Gemini API | Same configured chat model and API |
| Connect the steps | LangChain | LangChain |

**What changes when you switch APP_MODE?** The project selects different clients for embeddings and storage. It does not copy your PDFs, move existing records or create missing cloud infrastructure. Cloud mode needs configured resources and credentials, which establish permission to use them. The course describes supplying the chat API key through Secret Manager, a service for storing secrets. The [chat function](../../../backend/rag/llm.py) reads the configured key in either mode.

## 8. Check your understanding

1. The search found the right rule, but Gemini says a score of 74 qualifies for Net-45. Which output would you inspect first?
2. A teammate wants to replace the embedding model but keep the existing vectors because both models output 768 numbers. What could go wrong?
3. A PDF looks perfect on screen, but its extracted page text is empty. Would switching from Chroma to a different database help?
4. You want to compare two search methods. What should stay the same?

<details>
<summary>Check your answers</summary>

1. Inspect the exact context sent to the answering model. If the threshold survived, check how the model applied it. Otherwise trace the missing sentence back through formatting and extraction.
2. The two models can represent meaning differently. Re-embed the documents with the new model and test queries against the matching index.
3. Start with the parser. The PDF may need OCR. A database cannot search words it never received.
4. Keep the documents, questions, expected evidence and answering setup fixed. Change only the search method, then compare evidence quality, answers and waiting time.

</details>

[Previous · Choosing a technique](05-choosing-a-technique.md) · [Next · Follow the tools through the workflow](../WORKFLOW.md) · [Course recap, slide 33](https://meridian-ai-course.netlify.app/module-4#33)
