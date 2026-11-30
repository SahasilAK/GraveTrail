---
hide:
  - navigation
  - toc
---

<div class="gt-hero" markdown>

# Nothing stays buried.

## Every dependency leaves a trail. { .gt-tagline }

<!-- Compatibility anchors for sections now linked from this page. -->
<span id="understand-your-datas-trail"></span>
<span id="nothing-stays-buried-every-dependency-leaves-a-trail"></span>
<span id="dbt-projects-models-and-macro-impact"></span>
<span id="how-can-my-tools-use-the-evidence"></span>


GraveTrail helps data engineers, analysts and architects understand SQL, SAS and
dbt projects. Turn source code and supported project artifacts into explorable
lineage, dependency relationships and the source evidence behind them. Use
[Migration](#migrate-to-dbt) to convert retained sources into a dbt project for Databricks or Snowflake.

<nav class="gt-hero-actions" aria-label="Get started and GitHub" markdown>

[Build your first lineage](getting-started/quick-start.md){ .md-button .md-button--primary }
[Explore a live example](examples/interactive-lineage.md){ .md-button }
[Visit repository](https://github.com/SahasilAK/GraveTrail){ .md-button }
[<span aria-hidden="true">☆</span> Leave a star](https://github.com/SahasilAK/GraveTrail){ .md-button .gt-star-button aria-label="Star GraveTrail on GitHub" }

</nav>

Local static analysis. No AI account required. Imported code is never executed.
{ .gt-local }

</div>

## Watch SQL turn into lineage

<figure class="gt-product" markdown>

<video controls playsinline preload="none" poster="assets/images/gravetrail-lineage-explorer.png" style="width: 100%" aria-label="GraveTrail SQL example showing table lineage, column lineage and transformation logic">
  <source src="assets/images/gravetrail-sql-example.mp4" type="video/mp4">
  <a href="assets/images/gravetrail-sql-example.mp4">Download the SQL example recording</a>
</video>

<figcaption>Run the bundled SQL example and follow the upstream tables for <code>pub.all_kpis</code>. Expand <code>stg.orders_clean</code> to see its incoming column links, then trace <code>amount</code> in Columns and open the SQL expression that casts it.</figcaption>
</figure>

<a id="migrate-to-dbt-on-databricks"></a>

## Migrate to dbt

Open **Engineering → Migration** to convert retained SQL, SAS or dbt sources for Databricks or Snowflake.
The guided AI workflow saves progress by source file, compares drafts against the original
logic and lets an engineer review each diff before applying it. Inspect unresolved source lines,
trace dependencies and export a dbt pilot. Warehouse checks run separately in your environment.

[Watch the migration walkthrough](user-guide/migration.md#watch-the-workflow){ .md-button }
[Set up a Snowflake migration](user-guide/migration.md#set-up-snowflake){ .md-button }

<figure class="gt-product" markdown>

![Migration review with the original SAS routing step pinned beside the annotated dbt draft](assets/images/gravetrail-migration-review.png)

<figcaption>The review finding asks an engineer to confirm which branch receives a missing order amount.</figcaption>
</figure>

## Begin with the question in front of you

Start here when you inherit a pipeline or need to understand what a change could
affect. GraveTrail traces dependencies from the project files you already have.

<div class="gt-questions" markdown>
<div markdown>

### Where does this table come from?

Explore inputs across persistent tables and supported temporary steps. Open the
original statement and line range to understand the relationship.
Expand a table to see its output columns and the direct column links to its neighbors.

[Explore lineage and evidence](user-guide/explore.md)

</div>
<div markdown>

### What depends on this change?

Follow consumers and trace a column through its transformations. The graph links
column rows across steps. Select a card or link to inspect the relevant logic.

[Investigate columns and impact](user-guide/columns.md)

</div>
<div markdown>

### What is hiding in this dbt project?

Inspect models, versions, sources and macro consumers. Supplied manifests can add
declared dependencies and compiled SQL evidence without executing dbt.

[Follow the dbt tutorial](examples/dbt.md)

</div>
</div>

## Design lineage before implementation

Open **Workspace → Lineage builder** in the app to define table schemas and build
an interactive diagram. Add tables to a canvas catalog, connect columns and joins,
trace downstream paths with colors, and save or transfer an editable design.
Clearing a canvas preserves workspace schemas.

[Use the lineage builder and canvas](user-guide/lineage-builder.md){ .md-button }

## Local analysis first. AI when you choose.

Static analysis runs locally after installation without an API key, AI account
or paid model service. Large projects can use it too. Unsupported syntax and
runtime-dependent behavior remain visible coverage boundaries.

Optional AI **independently extracts** inferred lineage from selected files. It
sends source and authorized context to the configured provider. A locally addressed
gateway can forward requests upstream. AI does not guarantee complete or correct lineage.

[Understand analysis and disclosure](concepts/local-and-ai.md){ .md-button }
[Configure optional AI](AI_ANALYSIS.md){ .md-button }

[How confidence and coverage work](TRANSFORMATION_LINEAGE.md#how-confidence-and-coverage-work)

## Choose your project

| Project | Start with | Know the boundary |
| --- | --- | --- |
| SQL | [SQL workflow](project-types/sql.md) | Dialect-specific syntax, dynamic SQL and unknown schema |
| SAS | [SAS workflow](project-types/sas.md) | [Static macro and generated-code examples](SAS_PARSING.md#macro-and-generated-code-examples) |
| dbt | [dbt workflow](project-types/dbt.md) | Source/enriched/artifact modes; no Jinja, package download or warehouse execution |

## A useful first run, on your machine.

Use [the pinned installation](getting-started/installation.md) to reproduce the
controls and examples shown here.

1. [Install and launch](getting-started/installation.md).
2. [Run the bundled SQL example or import a sample ZIP](getting-started/quick-start.md).
3. [Inspect evidence](user-guide/evidence.md) and [review coverage](concepts/evidence-and-coverage.md).
4. [Export and reopen findings](user-guide/exports.md).

## A place for every part of your work

<nav class="gt-guides" aria-label="Documentation sections">
  <a class="gt-guide-card" href="getting-started/">
    <span class="gt-guide-title">Getting started</span>
    <span class="gt-guide-description">Install GraveTrail and trace your first project.</span>
    <span class="gt-guide-arrow" aria-hidden="true">→</span>
  </a>
  <a class="gt-guide-card" href="user-guide/">
    <span class="gt-guide-title">User guides</span>
    <span class="gt-guide-description">Explore lineage, inspect evidence and export findings.</span>
    <span class="gt-guide-arrow" aria-hidden="true">→</span>
  </a>
  <a class="gt-guide-card" href="concepts/">
    <span class="gt-guide-title">Concepts and limits</span>
    <span class="gt-guide-description">Understand evidence, coverage and analysis boundaries.</span>
    <span class="gt-guide-arrow" aria-hidden="true">→</span>
  </a>
  <a class="gt-guide-card" href="examples/">
    <span class="gt-guide-title">Examples</span>
    <span class="gt-guide-description">Follow practical SQL, SAS and dbt walkthroughs.</span>
    <span class="gt-guide-arrow" aria-hidden="true">→</span>
  </a>
  <a class="gt-guide-card" href="integrations/">
    <span class="gt-guide-title">CLI and MCP</span>
    <span class="gt-guide-description">Automate lineage, design and dbt migration workflows.</span>
    <span class="gt-guide-arrow" aria-hidden="true">→</span>
  </a>
  <a class="gt-guide-card" href="development/">
    <span class="gt-guide-title">Developer documentation</span>
    <span class="gt-guide-description">Walk through the code, architecture and extension points.</span>
    <span class="gt-guide-arrow" aria-hidden="true">→</span>
  </a>
  <a class="gt-guide-card" href="deployment/">
    <span class="gt-guide-title">Deployment and recovery</span>
    <span class="gt-guide-description">Set up your environment and recover project data.</span>
    <span class="gt-guide-arrow" aria-hidden="true">→</span>
  </a>
  <a class="gt-guide-card" href="troubleshooting/help/">
    <span class="gt-guide-title">Troubleshooting</span>
    <span class="gt-guide-description">Find answers by symptom and get back to work.</span>
    <span class="gt-guide-arrow" aria-hidden="true">→</span>
  </a>
</nav>

!!! info "Follow the evidence, including its limits"
    A graph describes established analysis relationships, not observed warehouse
    execution. Missing edges can mean missing coverage. Installation, optional AI,
    local static analysis and HTML exports have different [network boundaries](concepts/local-and-ai.md).
