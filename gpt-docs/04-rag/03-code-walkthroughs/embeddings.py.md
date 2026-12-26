# embeddings.py

[Workflow](../02-workflow/02-document-ingestion.md) · [Module index](../README.md) · [Open embeddings.py](../../../backend/rag/embeddings.py) · [Concepts](../01-concepts/01-from-pdf-to-answer.md)

## How can “score 80” match “75 or higher”?

![Start with a passage or a question → Ask the embedding model to represent its meaning → Receive a list of numbers](../diagrams/embeddings-1.svg)

[Mermaid source](../diagrams/embeddings-1.mmd)

The input can be policy text or a user question. An **embedding model** converts that input into a list of numbers called a vector. The search database compares lists to find text with related meaning. The original words remain available for the answer.

Search compares meanings. It may find the payment rule but cannot guarantee that 80 meets the threshold. The answer model needs the actual rule to explain that conclusion.

| Function | Role |
|---|---|
| `get_embeddings` | selects and prepares the embedding client |

An **embedding** is a list of numbers used to compare meanings. Both constructors in [vector_store.py](vector_store.py.md) ask for this client. The library uses it later to embed passages and questions. [Settings](../../../backend/config/settings.py) control the service and vector length.

## `def get_embeddings() -> GoogleGenerativeAIEmbeddings:`

`@lru_cache(maxsize=1)` reuses this function’s last successful client in the current process. On a cache hit the body below is skipped. [How the cache works](../side-notes/side-note-lru-cache.md).

No arguments. A cloud project groups resources, and a region identifies the service location. A missing required setting stops setup before a usable client is returned.

```text
IF settings.is_cloud
    IF settings.GCP_PROJECT is empty
        STOP with ConfigurationError naming GCP_PROJECT_ID
    RETURN a GoogleGenerativeAIEmbeddings client using
        model ← settings.embedding_model_name
        vertexai ← enabled
        project ← settings.GCP_PROJECT
        location ← settings.GCP_REGION
        output_dimensionality ← settings.embedding_dimensions

IF settings.GOOGLE_API_KEY is empty
    STOP with ConfigurationError naming GOOGLE_API_KEY
RETURN a GoogleGenerativeAIEmbeddings client using
    model ← settings.local_embedding_model_name
    google_api_key ← settings.GOOGLE_API_KEY
    output_dimensionality ← settings.embedding_dimensions
```

**Follow the data.** The store can now represent both the policy and the score-80 question. It still has to call this client for each embedding task.

## Trace a concrete example

Local defaults select gemini-embedding-001. Cloud defaults select text-embedding-005. Both request 768 numbers per text. Equal length alone does not make model outputs compatible. Search the documents with the model used for that index. The function returns the configured client before any passage is submitted.

[Previous · llm.py](llm.py.md) · [Next · document_store.py](document_store.py.md)
