# vector_store.py

[Workflow](../02-workflow/02-document-ingestion.md) · [Module index](../README.md) · [Open vector_store.py](../../../backend/rag/vector_store.py) · [Concepts](../01-concepts/01-from-pdf-to-answer.md)

## What connects indexing to later search?

![Save policy passages / Search for a payment rule → Use the same database connection → Write searchable records / Read matching passages](../diagrams/vector_store-1.svg)

[Mermaid source](../diagrams/vector_store-1.mmd)

Choose one task at a time. When saving, the application writes each passage and the numbers representing its meaning. When searching, it reads matching passages. Both operations use a **store client**, the software that communicates with the database.

Writing the payment rule and searching for score 80 both use this connection. Reusing a connection still requires a new search for each query.

| Function | Role |
|---|---|
| `_local_store` | opens Chroma |
| `_cloud_store` | connects to Vertex AI |
| `get_vector_store` | selects and reuses a client |

The **vector store** indexes passages and retrieves possible matches. [data_ingestion.py](data_ingestion.py.md) calls add_documents. [retrieval.py](retrieval.py.md) calls similarity_search. Both use the same factory, a function that chooses and returns a configured object.

## `def _local_store() -> VectorStore:`

Called by get_vector_store in local mode. Chroma is the disk-backed database. A collection groups related records.

```text
Load the local Chroma library and log settings.chroma_dir
RETURN a Chroma store configured with
    collection_name ← settings.chroma_collection
    embedding_function ← get_embeddings()
    persist_directory ← settings.chroma_dir
```

**Follow the data.** Local indexing opens a named collection, a group of related passages. The default collection is zenith_docs.

## `def _cloud_store() -> VectorStore:`

Called by get_vector_store in cloud mode. The index holds searchable representations. The endpoint is the addressable service that handles searches. The project expects existing resources.

```text
missing ← settings.missing_cloud_settings()
IF missing has any names
    STOP with ConfigurationError listing them
Load cloud libraries and log the index ID
Initialize aiplatform with settings.GCP_PROJECT and settings.GCP_REGION
RETURN VectorSearchVectorStore.from_components configured with
    project_id and region ← the same project and region
    embedding ← get_embeddings()
    index_id ← settings.vector_search_index_id
    endpoint_id ← settings.vector_search_index_endpoint_id
    gcs_bucket_name ← settings.GCS_BUCKET_NAME
    stream_update ← enabled for incremental writes
```

**Follow the data.** A missing endpoint ID prevents setup. The endpoint tells the client where to send searches.

## `def get_vector_store() -> VectorStore:`

`@lru_cache(maxsize=1)` reuses this function’s last successful client in the current process. On a cache hit the body below is skipped. [How the cache works](../side-notes/side-note-lru-cache.md).

No arguments. Selects the implementation on first use. Both branches depend on [get_embeddings](embeddings.py.md).

```text
IF settings.is_cloud
    RETURN _cloud_store()
RETURN _local_store()
```

**Follow the data.** When a later score-80 question arrives in the same process, the client can be reused even though the question is new.

## Trace a concrete example

The first local ingestion opens the zenith_docs collection in .zenith/chroma by default. A later search in the same process can reuse its client. Restarting loses the cached client, while the disk records can remain. In cloud mode [settings](../../../backend/config/settings.py) checks project, bucket, index and endpoint names. Those checks cannot guarantee permissions.

[Previous · document_store.py](document_store.py.md) · [Next · data_ingestion.py](data_ingestion.py.md)
