# Run analysis and review diagnostics

Open **Analysis → Run** after import. Leave **Use AI for analysis** unchecked for local
static analysis. No AI account, connection or API key is needed.

Choose **Analyze all files** initially. Compatible unchanged static parses can be reused.
**Rebuild all lineage** forces parsing. Selecting a dbt member includes its project closure because
macros, configuration and YAML can affect models together.

The progress card separates file processing from publication. It shows when the
app resolves names and schemas, traces column transformations, connects table
dependencies, and saves lineage and diagnostics. **Analysis complete** appears
after publication succeeds.

![Static Analysis controls and sample result with AI unchecked](../assets/images/gravetrail-analysis-results.png)

Choose **Explore lineage** or **Review diagnostics** after success. Warnings can identify
unsupported constructs, ambiguous names or partial coverage even when some edges were
found. No errors does not prove complete runtime lineage.

Pending imports can be newer than the saved graph. Check freshness. Failed/cancelled
work preserves the previous graph; do not mistake it for a successful refresh.

Optional [AI](../AI_ANALYSIS.md) independently extracts inferred facts for one selected
SQL, SAS or dbt family. Current builds have no parser-comparison, parallel-request or
execution-window controls. Read [coverage](../concepts/evidence-and-coverage.md) before
relying on either analysis workflow.

### Trace a changed relationship

In **Analysis → History**, select two completed runs and choose **Trace a changed relationship**.
An added edge uses the comparison run. A removed edge uses the baseline. The target has distance
zero. Each additional step follows a downstream relationship recorded in that same snapshot.
The report measures potential impact from stored dependencies. Changes inside an expression can
leave those dependencies unchanged.

The table checks migration projects pinned to either compared run. A match requires the asset ID
in the project's run and an unambiguous output name recorded for the model's producing file.
Older snapshots can recover names from a
migration pin or show asset IDs. An empty model list means there was no confirmed match.
Choose **Open affected migration** to review a matching project. Download the JSON for asset IDs,
project IDs and the migration revisions shown in the report.

For automation, pass the two asset IDs from a changed edge to `runs compare` using
`--edge-source` and `--edge-target`, or to `compare_analysis_runs` using `edge_source` and
`edge_target`. Impact details require workspace source access. Follow `next_cursor` for additional rows.
