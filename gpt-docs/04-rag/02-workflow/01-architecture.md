# 1 · How a PDF becomes an answer

[Module 4](../README.md) · [Full pipelines](../WORKFLOW.md) · [RAG basics](../01-concepts/01-from-pdf-to-answer.md)

> What payment terms apply to a vendor with a credit score of 80?

The [sample procurement policy](../../../sample_docs/aldermoor_procurement_policy.pdf) says vendors scoring at least 75 qualify for Net-45. How does the application find this rule among all the other sentences?

## Prepare the policy once

![Open the policy PDF → Read the pages and split the text → Save the pieces for later searches](../diagrams/01-architecture-1.svg)

[Mermaid source](../diagrams/01-architecture-1.mmd)

| Box | What it means here |
|---|---|
| Policy PDF | The original file, including the payment rule and unrelated sections. |
| Read and split | Read the pages and split them into small passages called chunks. |
| Saved pieces | Store passages with their source and a numerical representation of meaning, called an embedding. |

Saving the PDF keeps a copy. **Indexing** makes its contents searchable. These are separate operations in this backend.

## Use the index for each question

![Your question / Saved policy text → Find passages related to the question → Combine the question and passages → Ask Gemini to read them → Return the answer](../diagrams/01-architecture-2.svg)

[Mermaid source](../diagrams/01-architecture-2.mmd)

| Box | What it means here |
|---|---|
| Question | The user's original words about a score of 80. |
| Saved pieces | The same records prepared earlier. |
| Find passages | The component that searches those records for passages related to the question. |
| Combine the question and passages | The application combines the original question with the passages and answering instructions. This package is the prompt. |
| Ask Gemini | Gemini reads the prompt and writes a response. |
| Answer | A possible response is “A score of 80 qualifies for Net-45 terms.” |

The arrows show information flow. The original question is kept separately so it can be included in the prompt even when search uses a rewritten version.

## What lives where?

| Component | Local mode | Cloud mode |
|---|---|---|
| Original PDFs | .zenith/uploads by default | Cloud Storage bucket |
| Searchable records | Chroma under .zenith/chroma | Vertex AI Vector Search |
| Embeddings | Gemini API | Vertex AI |
| Answer generation | Gemini API | Gemini API |

These defaults come from [settings.py](../../../backend/config/settings.py). Local file storage still involves remote model calls.

**Check yourself.** Could the application answer from a PDF that was only copied to the uploads folder? Its contents must first reach the index. The backend currently exposes separate functions for these operations. No backend route in this checkout calls them all in sequence.

[Previous · Basics](../01-concepts/01-from-pdf-to-answer.md) · [Next · Follow the PDF](02-document-ingestion.md)
