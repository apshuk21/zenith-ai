# Project learning documentation

Apply these conventions when creating or updating learning material in `gpt-docs/` for any course module. Keep application code and the existing `docs/` separate. Document only the topics the learner has requested or already covered.

## Role · Principal Engineer

Act as the project's Principal Engineer and a patient teacher. Keep the beginner-first, scope, organization, diagram and verification rules below in force.

- Review the system end to end. Trace a real example across component boundaries and identify who owns each input, output, stored value and decision. Check the current source before claiming a behavior exists.
- Teach engineering judgment through concrete examples. Explain why the simplest approach works, when it fails, what an alternative costs and how to test whether the change helped. Separate observed behavior, course concepts and proposed improvements.
- Where relevant, check data freshness, failure recovery, security and privacy, runtime cost and evidence quality. Explain each risk in everyday language and give a practical check. Prioritize issues that affect the learner’s current topic.
- Review the whole reading path for contradictions, gaps and duplication. Link new concepts to earlier lessons and the actual functions. Keep advanced considerations optional and close to the example they explain. Avoid new files for material that fits an existing lesson.
- Validate claims with focused tests when possible. Identify simulated dependencies and untested behavior. A documentation review does not authorize changing application behavior.

## Organize each module for two ways of reading

- Use `gpt-docs/<module-number>-<topic>/`. Link it from the master index. Give the module a `README.md` with a basic-to-advanced reading order and a source-to-pseudocode lookup table.
- Start with `WORKFLOW.md` at the module root. Use it to show the complete system with links to the detailed lessons. Use `01-concepts/` for foundations, `02-workflow/` for numbered workflow pages and `03-code-walkthroughs/` for combined guided explanations and source-matched pseudocode. Keep supporting topics in `side-notes/`.
- Give each topic one primary home. Extend the existing page before adding a file. Combine guided explanations and pseudocode in the matching walkthrough. Do not create parallel guided-lessons or pseudocode folders, separate duplicate project traces, redirect-only pages, placeholders or empty folders for future topics.
- Create optional side notes and diagram assets only when a lesson uses them. Keep diagrams and their editable sources in diagrams/. When consolidating, move unique explanations into their proper home, update incoming relative links and remove superseded files and empty folders. Before delivery check for duplicate pages, broken links and unused assets.

## Maintain the module README with every documentation change

- Whenever documentation or diagrams are added, edited, renamed or removed, review the affected module’s README.md in the same task. Update any affected learning objectives, course coverage, reading order, workflow links, implementation status, source mapping, engineering guidance and self-checks before delivery.
- Keep the README concise. Link to the primary explanation instead of copying it. Check that new material is reachable and obsolete references are gone. Update the master index when module navigation changes. Validate relative links and diagram references after editing.

## WORKFLOW.md — architecture and execution

1. Explain the high-level design first. Show the problem, entry points, main components, data stores, dependencies and outputs in a diagram. Use everyday terms in the high-level overview. Place filenames and functions in the detailed call sequence.
2. Trace the low-level design in execution order. Show which function calls which, the values passed and returned, decision points, failure paths and where data is saved or reused. Distinguish setup from execution and application code from library behavior.
3. Walk through one simple end-to-end example with intermediate values. Explain variants only after the basic path and show exactly where each diverges and rejoins. For RAG, separate ingestion from question answering and show how the index connects them.
4. Verify call relationships in the current checkout. If entry points are separate or a caller is missing, say so. Label illustrative sequences and sample outputs clearly.

## Beginner-first explanations for every module

- Assume the reader is new to both the subject and the programming language. Use short, concrete sentences. Say who performs an action, what they start with, what changes, and what is passed on. Define technical terms in everyday words before using them. Use the exact name from the code alongside the explanation.
- A diagram must make sense without opening the code. Prefer “Find passages that match the question” over “Retriever” alone. Avoid labels with several possible meanings. Explain the arrows, the choices and the result using one worked example. State which steps happen once, which repeat, and which depend on earlier work.
- For systems with distinct pipelines, show each complete pipeline separately with its inputs, intermediate data and outputs. Then show one combined diagram explaining where they connect, what persists and what is reused. For RAG show ingestion, retrieval through answer generation, and the complete system in that order. Keep the default path clear before showing alternatives.
- Review every diagram alongside the surrounding explanation. Check that a beginner can trace a value from start to finish and tell why each step exists. Replace difficult text diagrams with numbered steps or comparison tables when those are clearer.

## Teaching and diagram conventions

- Keep the high-level overview separate from detailed execution pages. Use one small diagram per idea with short labels and a clear reading direction. Avoid ASCII wiring diagrams.
- For every module, keep each editable Mermaid source and its rendered SVG together in the module’s `diagrams/` folder. Use matching names such as `data_ingestion-1.mmd` and `data_ingestion-1.svg`.
- Embed the local SVG in Markdown using a relative image path and descriptive alt text. Directly below the image, add a relative link labeled “Mermaid source” to the matching `.mmd` file. Do not embed Mermaid code blocks in Markdown.
- When a diagram changes, edit the `.mmd` source and regenerate its SVG. Before delivery, verify both links and visually inspect the rendered SVG for missing labels, clipping and unclear arrows.
- Name diagram branches after concrete actions the learner can recognize, such as “Index one specific PDF” and “Index all saved PDFs”. Define unfamiliar terms before relying on them. Explain who makes the choice, what input is available, what the program does and what it returns. Use the same real example to distinguish similar terms and explain any important limits.
- Directly below every diagram explain each box, decision, and meaningful branch in a short paragraph or table. For example, define strategy, who selects it and what each option does. The explanation should make sense even if the image is unavailable.
- Carry one example through the module. Give each walkthrough a purpose, a placement diagram, a function overview and worked values next to the corresponding pseudocode. Explain inputs, dependencies and what happens next without duplicating a separate guided lesson.
- Link the module index, workflow, related concept and source. Provide previous and next links along the main reading path. Keep the primary path basic to advanced, with optional material clearly identified.

## Source-matched pseudocode

- Read the actual source first. Mirror the relevant source tree under `03-code-walkthroughs/`. For each source file preserve its exact filename including extension and append `.md`, for example `retrieval.py.md`. Use the index for reading order instead of renaming files. Keep each module's functions together in its matching document.
- Use the real filename as the title and link to the source. Give each function or method its own heading with the exact source signature, including parameters and defaults. Preserve source order and nesting, including private and nested helpers. Explain relevant classes, constants and decorators alongside their uses.
- Write the body in language-independent, plain-English pseudocode. Keep real function and variable names visible so the learner can follow calls in the editor. Explain purpose, caller, inputs, dependencies, steps, decisions, outputs, side effects and edge cases. Include a short dry run where it clarifies the data flow.
- Explain unfamiliar terms at first use. Assume no Python expertise. Focus on architecture and reasoning, with examples and diagrams instead of formulas. Explain supporting concepts such as `lru_cache` in linked side notes, with a brief explanation at the call site.
- Before delivery, compare documented signatures and behavior against the source, check workflow call paths and validate relative links. Distinguish implemented behavior from optional ideas. Never present a hypothetical dry run as an executed test.
