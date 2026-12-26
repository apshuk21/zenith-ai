# retrieval.py

[Workflow](../02-workflow/03-question-answering.md) · [Module index](../README.md) · [Open retrieval.py](../../../backend/rag/retrieval.py) · [Concepts](../01-concepts/01-from-pdf-to-answer.md)

## Where does the original question go?

![Ask about a vendor scoring 80 → Find the payment rule → Ask Gemini to answer using that rule](../diagrams/retrieval-1.svg)

[Mermaid source](../diagrams/retrieval-1.mmd)

The user asks about a vendor with a credit score of 80. A **retriever** searches for relevant policy text, such as the rule for scores of 75 or above. The application gives the original question and that evidence to Gemini so it can explain why 80 qualifies.

On your first pass follow ask_question, build_rag_chain, build_retriever, _similarity and format_docs. Read the two alternatives after the basic path.

| Function | Role |
|---|---|
| `_similarity` | runs basic search |
| `_multiquery` | varies wording |
| `_contextual` | trims passages |
| `build_retriever` | chooses a function |
| `format_docs` | labels evidence |
| `build_rag_chain` | prepares the steps |
| `ask_question` | runs them |

Read from **ask_question** at the bottom for execution order. The headings follow the source file so you can read side by side. A Document carries passage text and metadata. All three search strategies return a list of Documents.

## Prompt templates

A template is a message with blanks filled at run time. `SYSTEM_PROMPT` asks for a concise answer based on {context} and an admission of uncertainty if evidence is insufficient. `ANSWER_PROMPT` pairs that system message with the human question {input}. `EXTRACT_PROMPT` gives a separate task, copying sentences relevant to {question} from one {context} or returning NO_OUTPUT.

## `class AlternativeQuestions(BaseModel):`

This describes the model reply expected by _multiquery. Its `questions: list[str]` field holds text strings. The instructions request three phrasings. The field itself does not enforce exactly three.

## `def _similarity(question: str, k: int = 3) -> list[Document]:`

The basic retriever also serves as the search step inside both alternatives. k limits the number of returned matches.

```text
store ← get_vector_store()
RETURN store.similarity_search using question and limit k
    The library embeds the question and finds matching Documents
```

**Follow the data.** The payment rule may arrive alongside unrelated screening text. The default limit of three is a maximum, not a guarantee that all three passages help.

## `def _multiquery(question: str) -> list[Document]:`

Selected for multiquery. The [chat client](llm.py.md) rewrites the question before searching. A set supports checking whether a passage was already encountered.

```text
rewriter ← get_llm() configured for AlternativeQuestions
rewrites ← ask rewriter for three phrasings of question
queries ← original question followed by rewrites.questions
Log queries
seen ← empty set of text values
merged ← empty ordered list
FOR EACH query in queries
    FOR EACH doc returned by _similarity(query)
        IF doc.page_content is absent from seen
            Add doc.page_content to seen
            Append the full doc to merged
RETURN merged
```

**Follow the data.** One wording finds screening and a second finds the rule. Both are kept. The code does not rank the rule first or cap the merged list at three.

## `def _contextual(question: str) -> list[Document]:`

Selected for contextual. A batch submits several extraction requests as a group. Each request contains the question and one passage. The extractor uses the same client as generation, with different instructions.

```text
docs ← _similarity(question, k=10)
extractor ← connect EXTRACT_PROMPT, get_llm() and StrOutputParser()
FOR EACH d in docs
    Prepare one request with question and context equal to d.page_content
extracts ← run extractor.batch on those requests
Start an empty output list
FOR EACH matching pair (doc, text) from docs and extracts
    IF text contains non-whitespace AND does not contain NO_OUTPUT
        Append a new Document containing trimmed text and doc.metadata
RETURN the output list
```

**Follow the data.** A useful extraction keeps both “75 or higher” and “Net-45.” If every passage yields NO_OUTPUT, the next step receives an empty list.

## `def build_retriever(retriever_type: str = "similarity") -> RunnableLambda:`

Called while building the chain. STRATEGIES maps similarity to _similarity, multiquery to _multiquery and contextual to _contextual. RunnableLambda wraps a function as a step that can be run later.

```text
IF retriever_type is not in STRATEGIES
    Log a warning including the unknown name
    retriever_type ← "similarity"
RETURN a RunnableLambda wrapping STRATEGIES[retriever_type]
    Name the step by appending "_retriever" to retriever_type
```

**Follow the data.** A strategy is a method for selecting evidence. An unrecognized name such as hybrid triggers the similarity fallback. No search has run yet.

## `def format_docs(docs: list[Document]) -> str:`

The context path calls this after retrieval. Only the source field and passage text go into the formatted prompt.

```text
FOR EACH d in docs, in order
    Read d.metadata's source field, using ? when absent
    Create a section with the source in square brackets
    Put d.page_content on the following line
RETURN the sections joined with a blank line, or empty text if none
```

**Follow the data.** A section begins with [local://policy.pdf] and continues with the policy text. The original question arrives separately.

## `def build_rag_chain(retriever_type: str = "similarity"):`

Called by ask_question. A chain connects operations into a single runnable. The two input paths receive the same question. LangChain executes them when the caller invokes the chain.

```text
Prepare the retriever with build_retriever(retriever_type)
Obtain the answer client with get_llm()
RETURN a chain describing these future steps
    context ← pass the question through the retriever and then format_docs
    input ← keep the original question through RunnablePassthrough
    Fill ANSWER_PROMPT with context and input
    Send the resulting messages to the answer client
    Read the reply as plain text with StrOutputParser
```

**Follow the data.** Building the chain prepares the two paths. When invoked, one supplies the rule and the other preserves “What terms apply at score 80?”

## `def ask_question(query: str, retriever_type: str = "similarity") -> str:`

Public entry point. A caller supplies query and optionally retriever_type. The backend currently defines this operation without an enclosing request handler.

```text
Log query and retriever_type
answer ← build_rag_chain(retriever_type).invoke(query)
Log answer
RETURN answer
```

**Follow the data.** The caller receives answer text such as “A score of 80 qualifies for Net-45.” It receives no separate list of search results.

## Trace a concrete example

Suppose query is “What terms apply at score 80?” and P is the payment rule, S the screening rule and T the tariff passage.

| Mode | Illustrative intermediate values | Passed to format_docs |
|---|---|---|
| similarity | One search returns P, S, T | P, S, T |
| multiquery | First search gives P, S. Another yields P, T. Remaining searches repeat P. | P, S, T in first-seen order |
| contextual | P yields the qualifying sentence. S and T yield NO_OUTPUT. | One shortened P with its metadata |

In all cases the original question survives. With sufficient evidence the reply could be “A score of 80 qualifies for Net-45.” Empty context still triggers generation. No second search is triggered automatically. Exact duplicate text keeps only the first source in multiquery. Contextual extraction can lose important conditions.

## What should you verify before sharing this application?

**How much work does one question trigger?** Count the steps requested by this code. The table assumes three rewrites and ten available candidates. It excludes retries. A batch groups requests, so the count alone does not predict elapsed time or the provider’s bill.

| Strategy | Searches | Chat tasks before answering | Final answer |
|---|---|---|---|
| similarity | 1 | None | 1 |
| multiquery | 4, performed in a loop | 1 rewrite request | 1 |
| contextual | 1 | 10 extraction tasks submitted together | 1 |

**Can you trace the answer to a source?** Two PDFs can contain the same sentence. Multi-query keeps only the first matching text and its source. Then `format_docs` passes the source label but omits page numbers and chunk IDs. The final reply is plain text. A filename in the prompt does not guarantee a verifiable citation. For a source-sensitive application, preserve all matching references separately and check quoted evidence against the original page.

**What happens when information is missing?** An empty search, a failed database request and a document that genuinely lacks the answer are different outcomes. Empty results can reach the model with no context. A failed search can raise an error before generation. Neither outcome proves a policy is silent. A useful test is to simulate each case and check that users can distinguish an unavailable search from an unsupported answer.

**Who can see the text?** The search here supplies a question and result limit without a per-user document restriction. This module also sends questions, generated rewrites and answers to the logger. Before using private files across teams, verify that permissions limit the records searched, restrict access to logs and avoid logging sensitive text. Treat retrieved text as evidence, even if it contains instructions. The current code does not enforce these protections by itself.

[How the search works](vector_store.py.md) · [Practice diagnosing the answer](../01-concepts/05-choosing-a-technique.md)

[Previous · data_ingestion.py](data_ingestion.py.md) · [Next · Compare strategies](../02-workflow/04-retrieval-strategies.md)
