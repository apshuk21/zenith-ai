# 06 · Choosing a technique

[Back to the index](README.md) · [Course diagnostic, slide 22](https://meridian-ai-course.netlify.app/module-4#22)

## Locate the first place where the answer became impossible

```text
Can you find the answer in the original source?
  no  → explain the missing evidence
  yes → did the relevant passage reach the index?
          no  → inspect loading and splitting
          yes → was it retrieved?
                  no  → inspect query and search
                  yes → did the final prompt keep it?
                          no  → inspect ranking, filtering and trimming
                          yes → compare the generated claims with the passage
```

**Filtering** means removing candidates that fail a condition. For example, the contextual strategy drops passages the extractor marked irrelevant. When a condition disappears, compare the input and output at that boundary before making changes.

Start with basic similarity search. Inspect the retrieved text and the final prompt before changing the model.

| What went wrong? | What to try first |
|---|---|
| The user and document use different terminology | Multi-query |
| A short question matches formal policy language poorly | HyDE |
| Only one part of a compound question gets answered | Query decomposition |
| “And moderate risk?” loses its topic | Follow-up rewriting |
| A product code or exact name is missed | Hybrid search |
| Results repeat the same fact | MMR |
| A key condition is in the preceding paragraph | Parent retrieval |
| The right passage is in the candidate set but ranks too low | Reranking |
| A useful passage contains many unrelated sentences | Contextual compression |
| The system answers despite weak evidence | Corrective retrieval with an option to decline |
| The next tool depends on the previous result | Agentic RAG |
| The answer depends on several relationships | Graph RAG |
| Key facts are in charts or scans | Multimodal retrieval or improved extraction |

## Worked example · The right answer for the wrong vendor

Suppose the question is “What terms apply to a supplier with a score of 65?” and the answer says Net-45.

The [fictional policy, page 1](../sample_docs/aldermoor_procurement_policy.pdf) places 65 in the 50–74 band. It requires a 25–50% deposit or a confirmed letter of credit. Net-45 applies at 75 or above.

Trace where the correct condition disappeared.

- **Absent from the indexed text?** Inspect PDF extraction and chunk boundaries.
- **Indexed but absent from the search results?** Inspect the query and candidate count.
- **Retrieved but missing from the prompt?** Inspect selection and compression.
- **Present in the prompt but applied incorrectly?** Inspect answer generation. More searches may just repeat the same evidence.

For a two-part question, check each fact independently. Low-risk servo motor supplier terms come from the procurement policy. The illustrative 2.7% duty for heading 8501 comes from the [fictional tariff excerpt, page 1](../sample_docs/eu_tariff_schedule_excerpt.pdf). Finding one document does not establish both facts.

The key distinction is whether the system found the evidence, retained it and used it correctly.

## Evaluate a change without formulas

**Evaluation** means asking whether a change solves the original problem. Make a small set of questions where you can point to the expected evidence yourself. Keep the same PDFs, questions and answer instructions when comparing two strategies. Change one thing at a time.

| Question | Evidence to look for | What a good answer preserves |
|---|---|---|
| What happens at score 75? | Procurement policy, low-risk rule | Exactly 75 qualifies for Net-45. |
| What happens at score 74? | Moderate-risk rule | A 25–50% deposit **or** a confirmed letter of credit. |
| What happens below 50? | High-risk rule | Full prepayment plus a bank guarantee, or rejection. |
| What terms apply at 75 and what duty applies to servo motors? | Procurement policy and tariff excerpt | Both facts, with each attributed to its own source. |
| When was invoice 123 actually paid? | A dated payment record would be required. | With only these two policy and tariff excerpts, acknowledge that the date is unknown. |

### Read the results like a developer

Suppose the two-part question has two essential passages, P for payment and T for tariff. S is an unrelated screening passage. These are hypothetical retrieval results.

| Search | Returned passages | Interpretation |
|---|---|---|
| A | P | Every result helps, but half the question remains unanswered. |
| B | P, T, S | Both required facts are available, alongside a distraction. |
| C | P, T | Both facts are available and neither result is wasted. |

- **Precision** asks how much of what came back was relevant. A looks good on this measure despite missing T.
- **Recall** asks how much of the needed evidence came back. B and C both cover the two required passages. You need to know what should have been found to judge this.
- **Faithfulness** asks whether the answer sticks to the actual evidence. Even C can produce an unfaithful answer if the model invents a payment date.
- **Completeness** asks whether the answer addresses every requested part. A model could faithfully explain the payment rule while omitting the duty.
- **Latency** is elapsed waiting time. Measure the time to retrieve passages separately from the time to receive a full answer. A faster search may still lead to a slower overall response if the prompt is much longer.
- **Cost** includes the work needed to embed queries, run searches and process model inputs and outputs. Fewer words in the final prompt do not automatically mean lower total cost.

### A small comparison you can do on paper

Imagine a baseline search returns the correct rule for 75 but misses the exception for 74. A query rewrite fixes 74 while making the invoice question produce a guessed date. Would you adopt the change? First inspect the evidence for both questions. An improvement on one example can hide a new failure elsewhere. Keep both examples for future comparison.

Use this blank record when reviewing a real response. There is no need to calculate a score.

```text
Question and expected source  ____________________________
Strategy and search wording   ____________________________
Passages returned, in order   ____________________________
Evidence sent to the model    ____________________________
Answer and unsupported claims ____________________________
First point of failure        ____________________________
One change to compare         ____________________________
```

## Self-check

1. The correct passage is fourth. Only three passages reach the reranker. Can it move the fourth one to first place?
2. Three passages all repeat the low-risk rule. What would you inspect before using MMR?
3. The policy says “deposit or letter of credit.” The answer says both are mandatory. Which two texts should you compare first?
4. A hypothetical draft says 30 days and the actual policy says 45 for the relevant group. Which one may support the answer?

<details>
<summary>Check your reasoning</summary>

1. No. Expand the initial candidate pool so the fourth passage is available for review.
2. Check that the larger pool actually contains other relevant rules. MMR cannot select missing evidence.
3. Compare the final prompt's evidence with the answer. If the prompt already lost “or,” trace the compressed evidence back to the original passage.
4. Only the actual policy. The draft's job ended once it helped locate a passage.

</details>

[Return to the lesson index](README.md)
