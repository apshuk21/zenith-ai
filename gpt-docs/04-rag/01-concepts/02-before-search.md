# 02 · Before search

[Slides 16–19](https://meridian-ai-course.netlify.app/module-4#16) illustrate four ways to prepare a query. At this point the system has yet to retrieve evidence for the question.

## The question and the search request can differ

A **query** is whatever you give the search system to find evidence. **Intent** is what the user actually wants to know. A rewrite changes the query while aiming to preserve intent. Keep the original question available for the final answer.

| What happens to the question? | Why? |
|---|---|
| Keep the original words. | The answer model needs to know exactly what the user asked. |
| Prepare a version for search. | Different words may find the right policy. The passages found go to the answer model alongside the original question. |

Imagine asking a librarian for a book about paying suppliers. The librarian might search for “vendor settlement” as well. That phrase is a way to locate the rule. It tells you nothing yet about how many days you have to pay.

## One intent, several phrasings — multi-query

Ask “When do we pay servo motor suppliers?” A model might propose “What settlement period applies to servo motor vendors?” and “Which supplier payment conditions cover servo motors?”

Search each wording, including the original. If the first search finds passages A and B and the next finds B and C, the merged set is A, B, C. This helps only if C adds useful information. More searches cost time and may introduce distractions. Check that the rewrites preserve important constraints such as *low risk*.

### Trace the merge

Here P is a policy passage, S a supplier list, T a tariff excerpt and E an exception. The labels and rankings are illustrative.

| Wording used for search | Passages found | Passages kept so far |
|---|---|---|
| Original question | P, S | P, S |
| Rewrite about terms | P, E | P, S, E |
| Rewrite about vendors | S, T | P, S, E, T |
| Rewrite about payment | P, S | P, S, E, T |

**Deduplication** removes repeated results. It does not automatically judge relevance. E may be essential, while T is a distraction. In Zenith AI exact passage text determines duplicates. Two paraphrases can both survive.

**Query drift** occurs when “low-risk supplier payments” becomes “all supplier payments.” Inspect rewrites for dropped conditions, names, dates and words like *except*. When one precise search reliably finds the rule, extra rewrites may add only delay.

## One short question, a document-like search — HyDE

**Hypothetical Document Embeddings** uses a model to draft a plausible passage. Embed the draft and search for real passages with similar language. A policy-style paragraph can be easier to match than a short conversational question.

In the [course example](https://meridian-ai-course.netlify.app/module-4#18), the draft guesses 30 days. The real policy gives qualifying vendors Net-45. Discard the draft after retrieval. Only the retrieved policy supports the answer. A bad guess can also steer the search away from the right policy.

### Why would an invented answer help?

1. Start with “When do we pay?” Ask the model to draft a possible policy paragraph.
2. Convert the draft to numbers and search the index for similar passages.
3. Set the draft aside. Give the original question and the real policy passages to the answering model.

A draft may introduce vocabulary such as “vendor,” “payment period” and “contract terms” commonly used in policy passages. This makes the comparison more like matching one passage against another. A **hypothetical** passage is just a guess. If it invents a specific supplier or amount, the search may favor unrelated documents. For an exact identifier already present in the question, try direct lookup first.

## Two information needs — decomposition

“What terms apply to low-risk servo motor vendors, and what duty applies to servo motors?” needs two lookups.

1. Search the procurement policy for low-risk vendor terms.
2. Search the tariff excerpt for the motor duty.
3. Answer each part using its own source. If one lookup fails, say which part remains unresolved.

Multi-query seeks alternative wording for one fact. Decomposition seeks independently answerable facts. Try counting how many distinct answers the user expects.

| Part of the question | Document to search | Evidence to keep |
|---|---|---|
| When are qualifying suppliers paid? | Procurement policy | Net-45 for low-risk vendors |
| What duty applies to servo motors? | Tariff excerpt | 2.7% in this fictional example |

Keep “servo motor” in both queries and “low-risk” in the payment query. If the split loses those details, each individual answer can sound correct while answering a broader question. When one part depends on the other, resolve the first fact before forming the second query.

## An incomplete question — follow-up rewriting

After discussing low-risk vendor payment terms, the user asks “And moderate risk?” Combine the conversation with that fragment to produce “What payment terms apply to moderate-risk vendors?” Search using the complete question.

If the previous turn discussed both payment and screening, ask which topic the user means. A rewrite that guesses the wrong topic can be fluent and useless.

**Check yourself.** “And for sensors?” follows a discussion of motor import duties. First restore the missing topic, then search for sensor import duties. Generating five versions of the fragment would still leave the topic unclear.

## Predict the input to search

| Conversation | Useful search input | Why |
|---|---|---|
| “What terms apply to low-risk vendors?” | The complete question | Try the simplest path first. |
| “And suppliers scoring 65?” | “What payment terms apply to vendors scoring 65?” | Recover the missing topic without guessing the answer. |
| “And which sanctions checks apply?” | A separate vendor screening query | The user changed topics. Carrying over payment terms could distract retrieval. |

**Conversation history** means previous messages available to the application. Storing messages alone does not give the retriever their meaning. The rewrite step must actually receive the relevant turns. The local question-answering function accepts a single question and a strategy. It does not perform this history-aware step itself.

[Previous · Implemented strategies](../02-workflow/04-retrieval-strategies.md) · [Next · During and after search](03-retrieval-and-refinement.md)
