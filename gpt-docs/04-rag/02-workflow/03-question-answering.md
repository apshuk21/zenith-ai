# 3 · Follow the question through basic RAG

[Module 4](../README.md) · [Full pipelines](../WORKFLOW.md) · [retrieval.py source](../../../backend/rag/retrieval.py)

Start at `ask_question` near the bottom of the file. The part of the program that starts this task is the **caller**. It supplies “What payment terms apply to a vendor scoring 80?” With no search method specified the application uses similarity search, which looks for passages close in meaning.

## First, prepare the steps

![Receive the question → Prepare the steps for answering → Choose how to search / Prepare the Gemini client](../diagrams/03-question-answering-1.svg)

[Mermaid source](../diagrams/03-question-answering-1.mmd)

| Box | Responsibility |
|---|---|
| ask_question | Receives the question, builds the chain, runs it and returns answer text. |
| build_rag_chain | Assembles a chain, meaning connected steps ready to run. |
| build_retriever | Selects the search function. The default is _similarity. A retriever is the step that finds possible evidence. No passages have been retrieved yet. |
| get_llm | Supplies a client, the software that sends messages to Gemini. Preparing it does not generate a reply. |

## Then run the chain

![Run the prepared steps → Find up to three matching passages → Add the source name to each passage → Combine question and evidence → Ask Gemini to write an answer → Return the reply as plain text](../diagrams/03-question-answering-2.svg)

[Mermaid source](../diagrams/03-question-answering-2.mmd)

| Box | Example input or output |
|---|---|
| invoke | Starts the chain with the score-80 question. |
| _similarity | Gets the vector store and requests up to three matches. The library turns the question into numbers and compares them with the numbers saved for each passage. |
| format_docs | Combines each matching passage with its source label to make one block of text called context. |
| ANSWER_PROMPT | Fills a message template with that context and the unchanged question. The side arrow shows how RunnablePassthrough keeps a copy of the original question. |
| Gemini | Reads the messages and composes a reply using the policy. |
| StrOutputParser | Converts the reply to plain text for ask_question to log and return. It does not check the facts. |

## What does the model actually see?

| Part of the request | Shortened illustration |
|---|---|
| Instructions | Use the evidence. Admit when it is insufficient. |
| Evidence | [local://aldermoor_procurement_policy.pdf] Vendors scoring at least 75 qualify for Net-45. |
| Original question | What payment terms apply to a vendor scoring 80? |
| Possible answer | The vendor qualifies for Net-45 because 80 meets the threshold of 75. |

If the retriever returns nothing, the prompt still goes to Gemini with empty context. The instruction to admit uncertainty is the only safeguard in this chain. The separate `extract_text` helper in llm.py is not called here.

[Previous · Ingestion](02-document-ingestion.md) · [Next · Begin the code walkthroughs](../03-code-walkthroughs/llm.py.md) · [Compare strategies](04-retrieval-strategies.md)
