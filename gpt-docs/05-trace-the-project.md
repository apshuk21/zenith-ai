# 05 · Where the stages fit in Zenith AI

[Back to the index](README.md) · [Course comparison, slide 23](https://meridian-ai-course.netlify.app/module-4#23)

## Read the code as a map

A **function** is a named operation. Its **arguments** are the values you pass in. Its **return value** is what you get back. A **strategy** here is simply a choice of function for finding evidence. All three accept a question and return a list of passages, so the rest of the application can use any of them.

```text
Preparation
  document_store.py → data_ingestion.py → vector_store.py
                       pages and chunks     uses embeddings.py
                                                   │
Question time                                      │
  retrieval.py → selected strategy ─── searches ───┘
       │               │
       │               └─ retrieved Document objects → format_docs
       └─ original question ──────────────────────────────┤
                                                         ↓
                                                 ANSWER_PROMPT
                                                         ↓
                                             model from llm.py → text
```

A LangChain **Document** is an object, a value with named fields. Here `page_content` holds the passage text and `metadata` holds source details. A single PDF can produce many such objects. LangChain is the library the project uses to connect model calls, prompts and retrieval steps.

### Before asking a question

1. [document_store.py](../backend/rag/document_store.py) manages original PDFs. [data_ingestion.py](../backend/rag/data_ingestion.py) loads each PDF as pages and sets the source name.
2. `split_into_chunks` divides pages into smaller Document objects. `_chunk_id` uses source, page and position to produce a repeatable identifier. Reprocessing identical input can reuse those IDs. An edited file with fewer chunks may leave old IDs behind unless obsolete entries are removed.
3. `add_documents` passes chunks and IDs into the store. [embeddings.py](../backend/rag/embeddings.py) configures the model used to represent text for search. [llm.py](../backend/rag/llm.py) configures the language model used for text tasks.

Notice the two model roles. One produces lists of numbers for comparison. The other can write a new question, extract sentences or compose a response.

## Trace a question from the caller to the answer

Open [retrieval.py](../backend/rag/retrieval.py). Start at the bottom with this example call, assuming the policy has already been indexed.

```python
ask_question("When do we pay low-risk servo motor suppliers?", "multiquery")
```

1. `ask_question` builds the chain and invokes it with the question.
2. `build_rag_chain` sends the question down two paths. The context path retrieves evidence. The input path uses `RunnablePassthrough()` to preserve the original wording.
3. `build_retriever` looks up the selected function in `STRATEGIES`. An unknown name logs a warning and falls back to similarity.
4. `_multiquery` asks Gemini for three rewrites. It searches the original and each returned rewrite. It keeps the first occurrence of each distinct passage text. Similar wording can survive, and identical text from two files keeps only the first source.
5. `format_docs` puts the source filename above each passage. The prompt combines this context with the original question. The answer model is instructed to admit when evidence is insufficient. That instruction alone does not guarantee a grounded answer.
6. `StrOutputParser` returns answer text. The caller does not receive a separate ranked list of passages.

### Read the chain one line at a time

This is the central expression in `build_rag_chain`, with spacing expanded.

```python
(
    {
        "context": build_retriever(retriever_type) | format_docs,
        "input": RunnablePassthrough(),
    }
    | ANSWER_PROMPT
    | get_llm()
    | StrOutputParser()
)
```

A **runnable** is a component that can be given input to do a job. `RunnableLambda` wraps an ordinary Python function so it can participate in a chain. In this LangChain expression, `|` connects the output on the left to the next operation. Building the chain describes the work. Calling `.invoke(question)` runs it for one question.

The braces group two results under names. Here is a shortened illustration of what reaches the prompt template, a reusable message with blanks to fill.

```text
input     "When do we pay low-risk servo motor suppliers?"
context   "[aldermoor_procurement_policy.pdf]
           Vendors with a credit score of 75 or higher are low risk ..."
```

The **system message** contains instructions and evidence. The **human message** contains the user's question. `StrOutputParser` turns the model's response into plain answer text. It does not check whether the answer is accurate. A source label in the prompt also does not guarantee a citation in the answer.

## Compare the three actual paths

| Mode | Before search | During search | After search |
|---|---|---|---|
| `similarity` | Keep the question | Request up to three matches | Pass them to formatting |
| `multiquery` | Request three paraphrases | Request up to three matches per wording | Merge and remove exact text duplicates |
| `contextual` | Keep the question | Request up to ten matches | Ask Gemini to extract relevant sentences per match and discard empty or NO_OUTPUT results |

All three call `_similarity`. The line below marks the search boundary.

```python
return get_vector_store().similarity_search(question, k=k)
```

[vector_store.py](../backend/rag/vector_store.py) selects local Chroma or cloud Vertex AI Vector Search. The store handles query embedding. The [document store](../backend/rag/document_store.py) keeps the original PDFs. Keeping a PDF and indexing its passages are separate operations.

### Walk through the three strategies with the same question

Imagine three passages, P (payment terms), T (tariff) and S (screening). These labels are teaching examples, not captured model output.

```text
similarity   question → [P, T, S] → format all three

multiquery   original → [P, T, S] ┐
             rewrite 1 → [P, S]   │
             rewrite 2 → [S, P]   ├─ merge → [P, T, S]
             rewrite 3 → [P]      ┘

contextual   question → candidates → P: payment sentence retained
                                     T: NO_OUTPUT
                                     S: NO_OUTPUT
                                   → format the retained sentence
```

Here multi-query did more work without finding new evidence. In a different collection a rewrite might find a missing exception. The code requests three rewrites using **structured output**, meaning the reply should have a named field holding a list of strings. The list declaration itself does not enforce an exact length of three.

In `_contextual`, `batch` submits a collection of extraction requests, one per returned passage. `NO_OUTPUT` is a special response indicating that no useful sentence was found. The code pairs each retained extract with the original metadata. If all candidates are discarded, the context is empty. There is no automatic second search in this strategy.

## Why can an LLM appear before the final answer?

The same model can have different jobs. A rewriter produces search text. An extractor reads retrieved passages. The answering model receives the original question and evidence. The pipe operator in the chain passes one component's output into the next.

This pseudocode combines techniques to show the boundaries. The local selector runs one strategy per request.

```python
queries = [question, *rewrite(question)]             # before
groups = [search(q, k=5) for q in queries]          # during
candidates = deduplicate(groups)                     # merge
best = rerank(question, candidates)[:3]              # after
evidence = compress(question, best)                  # after
answer = generate(question, evidence)                # generation
```

## What did the course measure?

| Mode | First run | Second run |
|---|---:|---:|
| Similarity | 7.1 s | 5.0 s |
| Multi-query | 12.0 s | 9.8 s |
| Contextual | 9.7 s | 5.8 s |

These are full-answer timings from the course's four sample PDFs. They illustrate extra work and run-to-run variation. They do not measure this checkout or establish which mode answers most accurately.

**Reading check.** Where would you inspect the evidence before the answer model sees it? Look at the list returned by the selected strategy, then the string produced by `format_docs`. For contextual retrieval, also inspect the original list before extraction. Comparing these points tells you whether the search missed a condition or the compressor removed it.

**Common confusion.** The course's multi-query, hybrid and reranking examples can be combined conceptually. Passing `"hybrid"` to this checkout's strategy selector would trigger its similarity fallback. A successful answer would not prove that hybrid search ran.

[Next · Choosing a technique](06-choosing-a-technique.md)
