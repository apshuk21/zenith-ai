# 03 · During and after search

## Two decisions in one pipeline

A **candidate** is a possible match that still needs checking. Think of finding eight books in a catalogue, choosing three to open and highlighting two paragraphs. The catalogue search, choice of books and choice of sentences solve different problems.

1. Search the indexed text for possible matches.
2. Review those passages and put the most useful ones first. This is **reranking**.
3. Select the strongest passages and trim unrelated sentences if needed.
4. Give the original question and selected evidence to the model.

This is one possible combination. A basic retriever can hand its results straight to the answer model. Libraries sometimes package several operations inside one retriever, so identify each stage by what it does.

Start with the [course comparison](https://meridian-ai-course.netlify.app/module-4#20). Imagine the question asks about low-risk vendor payments. A first search returns the following illustrative ranking.

| Rank | Passage |
|---|---|
| 1 | Motor import duties |
| 2 | A general introduction to supplier onboarding |
| 3 | A near copy of the onboarding introduction |
| 4 | The credit-score threshold and Net-45 rule |

**Top k** means keeping the first k results. With k = 3 the answer is absent. A reranker given those three passages cannot rescue passage 4. Fetch a wider candidate set first. Increasing k can improve coverage while also adding distracting text.

## During search · Which passages should we collect?

- **Semantic similarity** compares query and passage embeddings. It can connect “when do we pay” to “payment terms.” A similarity score is not a probability that an answer is correct.
- **Hybrid search** combines a lexical ranking (often BM25, based on matching terms) with a semantic ranking. Exact identifiers such as tariff heading 8501 benefit from lexical matching. One merge method, reciprocal rank fusion, gives passages more credit for appearing near the top of either list. The course's small experiment also promoted an irrelevant tariff passage. Test your own queries.
- **Maximal marginal relevance (MMR)** chooses a relevant passage, then favors further passages that contribute different information. It can replace the duplicate at rank 3 with a useful new passage if available. Too much emphasis on variety can hurt relevance.
- **Parent retrieval** matches a small passage and returns its larger enclosing section or page. If a match says “These vendors receive Net-45,” the preceding sentence may identify who qualifies. Store a way to find the parent during indexing. Larger parents consume more prompt space.

### Hybrid search · Why two lists?

Imagine asking “What duty applies to heading 8501?” The exact digits matter. Now try “How much is charged when importing servo motors?” The meaning matters even when the heading is absent.

A **lexical** search works with words or terms, including numbers if the search system preserves them. **BM25** is a common way of ranking text. It gives useful weight to distinctive matching terms, accounts for document length and limits the benefit of repeating a term endlessly. A rare heading can be more informative than “the.”

You may hear the words **sparse** and **dense**. Imagine a column for every word in the collection. One passage uses very few columns, leaving most empty, hence sparse. A typical meaning embedding uses many values together, hence dense. You cannot usually point to one embedding value and call it the “motor” value.

| Search for servo motors under heading 8501 | First match | Second match | Third match |
|---|---|---|---|
| Match the exact terms | Tariff | Product catalogue | — |
| Match the meaning | Product catalogue | Tariff | Policy |

**Rank fusion** combines ordered lists. Reciprocal Rank Fusion rewards high positions across searches without assuming both systems' raw scores mean the same thing. In this example the first two passages swap places, so equal weighting can leave them tied. Both are candidates. A second check can distinguish a catalogue description from a duty rate.

### MMR · Watch the second choice

Suppose the question asks for the payment rules across risk groups. A search returns A (low risk), B (low risk again), C (moderate risk), D (high risk) and E (import VAT).

1. Select A because it matches the question well.
2. Compare each remaining passage with the question **and** with A. B repeats A. C adds a relevant missing group.
3. After selecting C, consider D. E is different, but it does not explain payment terms.

A setting often called **lambda** controls how much the selector favors direct relevance over variety. Favor relevance for a single precise fact. Favor variety when several aspects must be covered. Check the resulting passages, since diversity alone cannot guarantee completeness. The initial pool must contain C and D for MMR to select them.

### Parent retrieval · Follow the link back

Suppose the vendor policy section has the label P7. It contains three smaller pieces.

| Piece | Text or purpose |
|---|---|
| C1 | Defines which vendors have low risk. |
| C2 | “These vendors receive Net-45.” |
| C3 | States an exception. |

If search finds C2, its stored link to P7 lets the program read all three pieces together. Now “these vendors” has a clear meaning.

A **child** is a small searchable piece. Its **parent** is the larger text it came from. A parent ID is the stored label that connects them. Fetch P7 once if several children match. A filename alone identifies the entire PDF and may be too broad to locate a particular section.

## After search · What should the model read?

**Reranking** scores each candidate against the question again, often with a model that reads the two together. Retrieve eight, rescore them, then pass the best three forward. This helps when the right passage was found but ranked poorly.

**Contextual compression** keeps useful text inside passages and drops irrelevant passages. In [slide 17](https://meridian-ai-course.netlify.app/module-4#17), 844 characters become 193. Keeping only “Net-45” would lose the risk condition. Check every threshold, exception and negation against the original. A shorter prompt may still require more total model work.

**Corrective RAG** checks whether the evidence actually answers the question. If evidence is weak, rewrite and retry or consult another approved source. Limit retries and acknowledge missing evidence when necessary. This step can loop back to before search.

### What makes reranking different from the first search?

A **bi-encoder** represents question and passage separately. Document vectors can be prepared in advance and reused. A **cross-encoder** reads a question and one candidate together to judge how well that specific pair fits. Repeating that work for every passage in a library would be expensive. Using it on a shortlist is more manageable.

| Search stage | First | Second | Third | Fourth |
|---|---|---|---|---|
| Initial matches | Tariff | Introduction | Duplicate | Payment rule |
| After checking which passage answers the payment question | Payment rule | Introduction | Duplicate | Tariff |

This is an illustrative outcome. A reranker can make mistakes. If you change only the order, the words inside each passage remain unchanged.

### What can compression lose?

Suppose an extractor, a model asked to copy relevant sentences, receives the following simplified text.

| Version | Text | Effect |
|---|---|---|
| Input | Scores of 75 or above qualify for Net-45. New vendors undergo screening. | Contains two topics. |
| Useful extraction | Scores of 75 or above qualify for Net-45. | Keeps the rule and who qualifies. |
| Risky extraction | Net-45. | Could be misread as applying to everyone. |

Extraction aims to copy. Summarization rewrites. Even a model asked to copy can change words, so check critical conditions against the source. Compression can save space in the final prompt while spending additional tokens reading each candidate.

### When should the system try again?

| What did the search find? | Next step |
|---|---|
| Enough evidence for the question | Answer using the passages. |
| Evidence is missing and another attempt is allowed | Revise the wording, search again and check the new result. |
| Evidence is still missing after the allowed attempts | Explain which facts the documents do not establish. |

A **grader** is a rule or model that judges whether the evidence covers the request. For “What day was invoice 123 paid?” a policy gives expected terms, not the actual payment date. A second search could look for an invoice record if available. If the collection contains only policies, the correct response is that the date cannot be established.

**Choose by symptom.** Missing surroundings suggest parent retrieval. Excess surroundings suggest compression. Repeated candidates suggest MMR. A good candidate buried in the list suggests reranking.

[Previous · Before search](02-before-search.md) · [Next · Choosing a technique](05-choosing-a-technique.md) · [Optional · Beyond one search](04-beyond-one-search.md)
