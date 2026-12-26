# 4 · What changes when you select a strategy?

[Module 4](../README.md) · [Full pipelines](../WORKFLOW.md) · [retrieval.py](../03-code-walkthroughs/retrieval.py.md)

A **strategy** is the method the application uses to find and select evidence. The part of the program asking the question is the **caller**. It chooses the method through `retriever_type`. The model does not decide which branch to take.

![Which search method did the caller select? → Search the question once / Search several versions of the question / Search once, then keep relevant sentences → Pass the selected text to the answer step](../diagrams/04-retrieval-strategies-1.svg)

[Mermaid source](../diagrams/04-retrieval-strategies-1.mmd)

| Box | What the code does |
|---|---|
| Which method? | build_retriever looks up the supplied name in STRATEGIES. A missing argument defaults to similarity. An unknown name also logs a warning. |
| Search once | _similarity returns up to three passages for the question. |
| Search several versions | _multiquery searches the original and its rewrites, keeping the first copy of each distinct passage text. |
| Keep relevant sentences | _contextual retrieves up to ten passages and asks the model to copy only relevant sentences from each. |
| Pass the selected text | Each branch returns a list of Documents, each holding text and source details. The same format_docs and answer generation steps follow. |

Only one branch runs per request. Both alternative functions reuse _similarity internally.

## Multi-query · Can another wording find the policy?

![Keep the question and add rewrites → Search once for each version → Combine passages and remove repeats](../diagrams/04-retrieval-strategies-2.svg)

[Mermaid source](../diagrams/04-retrieval-strategies-2.mmd)

**Keep the question and add rewrites.** Gemini suggests three other ways to ask about score 80, such as “Which vendor terms cover a credit score of 80?” **Search each version.** Request up to three passages for each question. **Combine the results.** Keep only the first copy of any exact text.

Suppose the first wording finds only a screening passage. A rewrite adds the payment rule. Both survive. Merging improves coverage here but does not rank the rule first. Losing “80” in a rewrite could bring in unrelated policies.

## Contextual compression · Can we keep just the relevant sentences?

![Find up to ten passages → Ask Gemini to copy relevant sentences → Drop empty or irrelevant replies](../diagrams/04-retrieval-strategies-3.svg)

[Mermaid source](../diagrams/04-retrieval-strategies-3.mmd)

**Find up to ten passages.** These are possible matches. **Copy relevant sentences.** The program sends each passage with the question to Gemini. It groups the requests into a batch. **Drop unusable replies.** The code skips empty replies and those containing NO_OUTPUT, a marker Gemini is asked to use when nothing helps. Kept text retains its original source information.

For the score-80 question, keep both the threshold and Net-45. If extraction keeps only “Net-45,” the reader cannot verify who qualifies. The original PDF and index are unchanged.

## How much time did each strategy take?

The [course experiment](https://meridian-ai-course.netlify.app/module-4#23) measured two runs.

| Mode | First run | Second run |
|---|---:|---:|
| Similarity | 7.1 s | 5.0 s |
| Multi-query | 12.0 s | 9.8 s |
| Contextual | 9.7 s | 5.8 s |

These are full-answer timings from the course's four sample PDFs. They illustrate extra work and run-to-run variation. They do not measure this checkout or establish which mode answers most accurately.

**Debugging tip.** Compare the passages before extraction, the passages returned by the strategy and the text from `format_docs`. This shows where a missing condition disappeared.

[Previous · Retrieval walkthrough](../03-code-walkthroughs/retrieval.py.md) · [Next · Before search](../01-concepts/02-before-search.md) · [Diagnose a wrong answer](../01-concepts/05-choosing-a-technique.md)
