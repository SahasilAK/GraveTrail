# User guides

<!-- Compatibility anchors for sections now linked from this page. -->
<span id="build-a-trustworthy-workspace"></span>
<span id="choose-the-right-output"></span>
<span id="explore-dependencies-and-evidence"></span>
<span id="follow-column-transformations"></span>
<span id="inspect-direct-column-usage"></span>
<span id="maintain-the-workspace"></span>
<span id="start-locally-add-ai-when-useful"></span>
<span id="use-diagnostics-and-optional-assistance"></span>
<span id="user-guide"></span>


The [tutorial](../getting-started/quick-start.md) teaches the complete workflow.
These focused guides help you repeat one part on your own project.

| Task | Guide |
| --- | --- |
| Add files, choose a SQL source type or refresh sources | [Import and manage sources](sources.md) |
| Build static lineage and interpret diagnostics | [Run analysis](analysis.md) |
| Design schemas and author an editable lineage diagram | [Lineage builder and canvas](lineage-builder.md) |
| Trace inputs or change impact, and expand table cards | [Explore lineage](explore.md) |
| Read the original statement | [Inspect source evidence](evidence.md) |
| Trace column transformations and find references | [Columns and transformations](columns.md) |
| Save reports, images or snapshots | [Exports and sharing](exports.md) |
| Convert retained SAS, SQL or dbt sources into a reviewed project for Databricks or Snowflake | [Migration walkthrough](migration.md#watch-the-workflow) |
| Recover data or history | [Data management](../DATA_MANAGEMENT.md) |
| Use optional AI | [AI analysis](../AI_ANALYSIS.md) · [controls and recovery](ai-analysis-controls-and-recovery.md) |

For dbt use the [project workflow](../project-types/dbt.md) and [sample tutorial](../examples/dbt.md).
Static is the local default; optional AI independently extracts inferred facts with
[explicit disclosure](../concepts/local-and-ai.md). The [UI reference](../USER_GUIDE.md)
documents individual controls.
