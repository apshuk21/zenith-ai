# Side note · lru_cache

[Module index](../README.md) · [llm.py](../../../backend/rag/llm.py) · [embeddings.py](../../../backend/rag/embeddings.py) · [vector_store.py](../../../backend/rag/vector_store.py)

## Why does the same setup appear only once?

A **cache** is a small memory of previous results. Python's `lru_cache` remembers a function's return value for a given combination of inputs. **LRU** means *least recently used*. When a full cache needs room for a new entry, it discards the entry unused for the longest time.

The line `@lru_cache(maxsize=1)` above a function is a **decorator**. It wraps the function with an extra behavior. Here the wrapper checks memory before running setup. The number 1 allows one saved result per decorated function.

![Is a client already saved in memory? → Reuse the saved client / Create a client → Return the existing client / Save and return it if setup succeeds](../diagrams/side-note-lru-cache-1.svg)

[Mermaid source](../diagrams/side-note-lru-cache-1.mmd)

A **client** is software used to contact a model or database. **Yes** means a client already exists in memory, so the function returns it immediately. **No** means the function creates one and saves it only if setup succeeds. A later question still needs a new search and a new answer.

## What the wrapper does in this project

```text
WHEN one of the three setup functions is called
    Check that function's own memory
    IF it already has a result for these inputs
        RETURN that result immediately
    Run the setup instructions
    IF setup succeeds
        Save the result in this function's memory
        RETURN it
    OTHERWISE let the error reach the caller
```

The three functions take no explicit arguments. Each therefore normally sees the same empty input combination every time. There is no rotation among many keys here. Think of three separate labeled hooks, each holding one reusable tool.

| Function | What it remembers | What still happens on each use |
|---|---|---|
| [get_llm](../03-code-walkthroughs/llm.py.md) | Chat client | Sending a prompt still requires inference. |
| [get_embeddings](../03-code-walkthroughs/embeddings.py.md) | Embedding client | New text still needs embedding. |
| [get_vector_store](../03-code-walkthroughs/vector_store.py.md) | Store client | Searches and writes still run. |

## Dry run in one running application

1. Indexing asks for a vector store for the first time. This is a **miss**. Store setup asks for an embedding client, another miss. Each remembers its own successful result.
2. The first basic question builds an answer chain. Chat setup is a miss. Search asks for the store, a **hit**. The existing store already has its embedding client.
3. Ask the same question again. Setup can reuse both clients. The search and answer generation still run. This cache does not remember the previous answer.
4. Restart the application. In-memory results disappear. The saved PDF and persistent vector database can remain.

This is **lazy initialization**. Setup waits until something actually needs the component. A running process is one instance of the application in memory. Separate processes have separate caches. Settings read inside these functions are not inputs to the cache, so changing a setting does not automatically replace a remembered client. Restarting with the intended configuration gives the process a fresh start.

**Quick check.** Why can a second request still take several seconds? Reuse saves client setup work. It does not remove the work of embedding, searching or generating text.

---

[Return to the module](../README.md)
