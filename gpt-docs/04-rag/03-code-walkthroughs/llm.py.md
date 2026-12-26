# llm.py

[Workflow](../02-workflow/03-question-answering.md) · [Module index](../README.md) · [Open llm.py](../../../backend/rag/llm.py) · [Concepts](../01-concepts/01-from-pdf-to-answer.md)

## How will the model answer the score-80 question?

![Combine instructions, question and policy text → Send the message to Gemini → Read the answer](../diagrams/llm-1.svg)

[Mermaid source](../diagrams/llm-1.mmd)

Combine the instructions, the question about score 80 and the policy rule. Together these form the **prompt**. The chat client, the software that contacts Gemini, sends it. Gemini writes the reply that the application reads.

Preparing a client is like finding a phone number. Sending the prompt places the call. Only the second action asks for an answer.

| Function | Role |
|---|---|
| `get_llm` | returns a ready connection to the model |
| `extract_text` | reads response blocks when called separately |

The **chat client** is the object that sends messages to Gemini. Preparing it and asking a question are separate actions. [retrieval.py](retrieval.py.md) requests it when assembling the answer chain and when rewriting or extracting text.

## `def get_llm() -> ChatGoogleGenerativeAI:`

`@lru_cache(maxsize=1)` reuses this function’s last successful client in the current process. On a cache hit the body below is skipped. [How the cache works](../side-notes/side-note-lru-cache.md).

No arguments. Reads [settings](../../../backend/config/settings.py) in both local and cloud modes. The API key authorizes model requests. Temperature controls variation in generated wording.

```text
IF settings.GOOGLE_API_KEY is empty
    STOP with ConfigurationError explaining that the key is required
RETURN a new ChatGoogleGenerativeAI client configured with
    model          ← settings.llm_model_name
    google_api_key ← settings.GOOGLE_API_KEY
    temperature    ← settings.llm_temperature
```

**Follow the data.** When the score-80 question arrives, the chain gets a client. An absent API key stops setup before the model can answer.

## `def extract_text(content) -> str:`

A standalone helper for callers with raw response content. The answer chain instead uses StrOutputParser. A block is a labeled piece of a response.

```text
IF content is a list
    Start an empty collection of lines
    FOR EACH block in content
        IF block is a record with type equal to "text"
            Append block's text field, or an empty string if absent
    RETURN the lines separated by newline characters
RETURN content unchanged
```

**Follow the data.** A text block saying “Net-45” survives. An image block is skipped. The answer chain uses its own parser instead.

## Trace a concrete example

A list with text “Low risk”, an image and text “Net-45” produces two text lines. A list containing only images gives an empty string. Plain text passes through unchanged. No new model call occurs during extraction.

[Previous · Question answering](../02-workflow/03-question-answering.md) · [Next · embeddings.py](embeddings.py.md)
