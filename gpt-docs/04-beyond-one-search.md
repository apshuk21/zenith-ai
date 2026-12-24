# 04 · Beyond one search

[Slide 21](https://meridian-ai-course.netlify.app/module-4#21) introduces broader designs. Understand what each changes before learning its implementation.

| Design | Example question | What changes | Main cost |
|---|---|---|---|
| Agentic RAG | Which suppliers are overdue under their agreed terms? | A controller can look up policy, query permitted invoice records, calculate dates and decide when to stop. | Tool permissions, extra calls and stopping rules |
| Graph RAG | Which suppliers provide components used by two factories? | Represent suppliers, components and factories as entities linked by relationships. Follow those links and check the supporting documents. | Extracting and updating reliable relationships |
| Multimodal RAG | Which quarter has the tallest bar in a scanned chart? | Preserve visual material during indexing and retrieve the relevant image or structured representation for a capable model. | Parsing, visual interpretation and storage |

A fixed corrective loop asks whether the current evidence is sufficient. An agent can choose the next action from several tools. A graph changes how relationships are represented. Multimodal retrieval changes the kinds of evidence available. These choices can coexist.

**Try a simpler design first.** If the invoice question always requires the same two lookups and calculation, a fixed sequence is easier to test. If the answer is in a clean text table, extracting its rows with column headings may be enough. Never infer invoice status from a policy alone.

## Follow the control flow

In a fixed pipeline, the developer specifies the sequence of steps. A **tool** is an operation the application lets a model request, such as searching documents or looking up an invoice. An **agent** selects the next available action based on what it has learned. The application executes permitted actions and returns their results.

```text
Question → choose an action → policy search → rule found
                 ▲                                │
                 └──────── inspect result ◄───────┘
                 │
                 ├─► invoice lookup → missing date → explain gap
                 └─► enough evidence → answer with sources
```

Suppose the policy says Net-45 but no invoice date is available. The agent should stop or request the missing record. Repeatedly reading the policy cannot establish whether a specific invoice is overdue. A **stopping rule** defines when to finish, such as finding sufficient evidence, running out of permitted actions or reaching a maximum number of attempts.

**Corrective or agentic?** A preset rule like “if the evidence is poor, rewrite once” is corrective. A system choosing whether to consult an invoice database, search policies or ask for a missing identifier is exercising broader control. An agent can also use a corrective check.

## Follow a relationship through a graph

A **graph** represents things and the links between them. An **entity** is a particular thing, such as a supplier. A **node** represents it. An **edge** represents a relationship, ideally with a reference to the document supporting it. Following one link is often called a **hop**.

```text
Supplier A ──supplies──► Motor X ──used by──► Factory East
                             └─────used by──► Factory West
Supplier B ──supplies──► Motor Y ──used by──► Factory East
```

In this invented example, start at each factory, identify shared motors, then look up who supplies them. Motor X appears at both factories, so Supplier A qualifies. Supplier B has only one documented connection. Verify the links before answering. Two documents might use the same short name for different motors, creating a false connection.

A graph helps when the answer depends on combining links. For “What is the duty on Motor X?” a single passage may be sufficient.

## Follow a fact through a scanned table

A **modality** is a form of information such as text or an image. A scanned page may be a picture of words. **Optical character recognition (OCR)** converts visible characters into machine-readable text. **Parsing** organizes extracted content into meaningful pieces such as rows and headings.

```text
Image of a table                 Flattened text
Risk       Terms                 Low Moderate Net-45 Deposit
Low        Net-45                  ↑ Which term belongs to which risk?
Moderate   Deposit

Structure-preserving extraction
  Row 1 → Risk = Low       | Terms = Net-45
  Row 2 → Risk = Moderate  | Terms = Deposit
```

This table is simplified for illustration. For a question about moderate risk, the link between the row label and the value is part of the evidence. OCR may recognize every word and still lose that link. Preserve the row with its headers or retrieve the image for a model that can interpret it. When a chart uses colors, include its legend and axes as well.

**Check yourself.** If a chart was never indexed, can an agent find its missing values by repeatedly querying the same text store? No. Fix how evidence enters the system. These architectures describe possible designs beyond the three strategy choices in the current project.

[Next · Trace the project](05-trace-the-project.md)
