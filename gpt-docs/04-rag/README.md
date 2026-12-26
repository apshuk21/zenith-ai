# Module 4 · Retrieval-augmented generation (RAG)

[Learning index](../README.md) · [Start with the illustrated workflow](WORKFLOW.md)

> What payment terms apply to a vendor with a credit score of 80?

Follow this question from the [fictional procurement policy](../../sample_docs/aldermoor_procurement_policy.pdf) to an answer backed by the policy. By the end, you should be able to explain how a PDF becomes searchable, trace a question through the Python functions, and diagnose why an answer went wrong.

## 1. Follow the course in order

| Course section | Read in this project | What to learn |
|---|---|---|
| [RAG basics · 1–11](https://meridian-ai-course.netlify.app/module-4#1) | [From PDF to answer](01-concepts/01-from-pdf-to-answer.md) | Distinguish pages, chunks, IDs, metadata and embeddings using one real PDF. |
| [Types of RAG · 12–24](https://meridian-ai-course.netlify.app/module-4#12) | [Compare the three implemented methods](02-workflow/04-retrieval-strategies.md) and [choose a technique](01-concepts/05-choosing-a-technique.md) | Identify which stage needs improvement. |
| [The tools behind RAG · 25–33](https://meridian-ai-course.netlify.app/module-4#25) | [Eight jobs and their tools](01-concepts/06-the-tools-behind-rag.md) | Explain what Gemini, Chroma and LangChain each contribute and what changes in cloud mode. |

## 2. Trace the workflow

Read the [complete walkthrough](WORKFLOW.md) first. Use the diagram links below for a quick visual review.

| Diagram | Detailed explanation |
|---|---|
| [Ingestion](diagrams/full-ingestion.svg) | [How the program reads a PDF and stores searchable passages](02-workflow/02-document-ingestion.md) |
| [Retrieval and answering](diagrams/full-retrieval.svg) | [How a question finds evidence and becomes an answer](02-workflow/03-question-answering.md) |
| [Combined RAG system](diagrams/full-rag.svg) | [Where the two paths meet and what gets reused](02-workflow/01-architecture.md) |

**Viewing diagrams in VS Code on Mac.** Open a Markdown lesson and press **Shift + Command + V**. The preview displays the saved SVG image. The “Mermaid source” link opens the editable text instructions in a matching `.mmd` file. Editing those instructions requires regenerating the SVG to refresh the picture.

## 3. Read the pseudocode beside the Python

On the first pass, follow the default similarity search. Each walkthrough keeps the functions in source order. In retrieval.py, begin at `ask_question` near the bottom to follow execution order.

| Walkthrough | Question | Source |
|---|---|---|
| [1 · Language model](03-code-walkthroughs/llm.py.md) | When is Gemini actually called? | [llm.py](../../backend/rag/llm.py) |
| [2 · Embeddings](03-code-walkthroughs/embeddings.py.md) | How can different words match? | [embeddings.py](../../backend/rag/embeddings.py) |
| [3 · Document store](03-code-walkthroughs/document_store.py.md) | Where does the original PDF live? | [document_store.py](../../backend/rag/document_store.py) |
| [4 · Vector store](03-code-walkthroughs/vector_store.py.md) | How do indexing and search share records? | [vector_store.py](../../backend/rag/vector_store.py) |
| [5 · Data ingestion](03-code-walkthroughs/data_ingestion.py.md) | What happens to the policy page? | [data_ingestion.py](../../backend/rag/data_ingestion.py) |
| [6 · Retrieval](03-code-walkthroughs/retrieval.py.md) | Which passages reach the answer model? | [retrieval.py](../../backend/rag/retrieval.py) |

<details>
<summary>How to read function signatures and pseudocode</summary>

**Reading signatures.** After def comes a function name. Parentheses contain its inputs. A colon introduces a type. str means text, int a whole number, list a sequence and dict a record of named values. An equals sign gives a default. The arrow describes the expected result. A leading underscore usually marks an internal helper.

**Reading pseudocode.** Indented lines belong to the step above. IF chooses a branch. FOR EACH repeats an operation. A left arrow assigns a value to the name on its left. RETURN hands the result back to the caller.

</details>

[Side note · Why the same client can be reused while each search still runs](side-notes/side-note-lru-cache.md)

## 4. Locate each strategy in the pipeline

The settings below select complete methods. A single method can change several stages. For example, multi-query rewrites the question before search and removes duplicates afterward.

| Stage | What Zenith implements | Other techniques covered in the lessons |
|---|---|---|
| [Before search](01-concepts/02-before-search.md) | `multiquery` asks for alternative wording. | HyDE, query decomposition and follow-up rewriting |
| [During search](01-concepts/03-retrieval-and-refinement.md) | All three methods use similarity search. `similarity` is the default. | Hybrid search, maximal marginal relevance (MMR) and parent retrieval |
| [After search](01-concepts/03-retrieval-and-refinement.md) | `multiquery` removes exact duplicates. `contextual` extracts relevant sentences. | Reranking and corrective RAG |
| [Across the system](01-concepts/04-beyond-one-search.md) | The current pipeline follows predefined steps. | Agentic, graph and multimodal RAG |

Only `similarity`, `multiquery` and `contextual` are selectable here. An unknown name triggers a warning and falls back to similarity.

## 5. Think like a Principal Engineer

- **Data freshness.** [What happens when three chunks become one?](03-code-walkthroughs/data_ingestion.py.md) Check whether outdated passages can still appear.
- **Reliability and privacy.** [Inspect retrieval and logging](03-code-walkthroughs/retrieval.py.md). Distinguish an empty result from a failed request and check who can read the evidence.
- **Speed and cost.** [Compare search and model calls](02-workflow/04-retrieval-strategies.md). Check whether the extra work fixes a specific problem.
- **Quality.** [Test competing documents](01-concepts/05-choosing-a-technique.md). A single indexed chunk cannot tell you whether search ranks the right evidence first.

## 6. Check your understanding

- [ ] Can I explain why saving the PDF alone does not make it searchable?
- [ ] Can I trace the score-80 question and explain what each model receives and returns?
- [ ] Can I explain why the answers for scores 74 and 75 differ?
- [ ] Can I tell whether a missing condition was lost during search, extraction or answer generation?
- [ ] Can I choose a strategy, explain its cost and design a fair test?

[Practice with the policy and check your answers](01-concepts/05-choosing-a-technique.md)
