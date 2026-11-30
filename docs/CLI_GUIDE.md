# GraveTrail CLI

Install from this checkout with `uv sync --locked --extra dev`. Run `uv run gravetrail
--help` or install the wheel and use `gravetrail`. Analysis and query commands
do not import or launch Streamlit; `gravetrail ui` and `gravetrail-ui` intentionally
launch it. Python 3.11+ is required.

## First workflow

Global options come **before** the subcommand. Substitute the exact workspace ID
returned by creation; names are not workspace identifiers.

```bash
gravetrail --home ./automation-data --allow-write --json workspace create ecommerce
gravetrail --home ./automation-data --allow-write --allowed-root ./tests/sample_data ingest ./tests/sample_data/dataforge_sql_lineage_test_project.zip --extensions sql --workspace WORKSPACE_ID
gravetrail --home ./automation-data --allow-write lineage build --workspace WORKSPACE_ID
gravetrail --home ./automation-data --json --max-depth 30 lineage upstream pub.all_kpis --workspace WORKSPACE_ID
```

Runtime files stay under `--home`, otherwise `DATAFORGE_HOME`. Without either override,
source launchers use `.dataforge/`; installed launchers use the platform user-data directory.
Do not commit runtime databases or journals. DuckDB permits one owning process per
home: stop Streamlit/MCP before a separate CLI opens its home, or choose another
home. CLI reports `storage_busy`, exit 5, rather than bypassing the database lock.
Do not copy an open database. A single MCP process shares its Store and jobs.

Use `ingest --sql-dialect databricks` to set the dialect for SQL files in an import.
Omit the option to inherit workspace rules. Pass an empty value to explicitly select Generic SQL.

## Commands

Verified against the registered interface on 2026-11-20. The CLI has **118 executable command
routes and 31 command groups**. Prefix every route below with `gravetrail`.
Global options go before the route; command options go after it. An empty
argument cell means no positional arguments, not that the command has no required
options. **required** marks mandatory options; all commands accept `--help`.
Boolean positive/negative forms and short aliases are listed explicitly.
Use `gravetrail ROUTE --help` for value types, choices, bounds and defaults.
The reference is checked against actual registrations by `tests/test_documentation.py`.

<!-- cli-commands:start -->
| Command | Positional arguments | Command options |
| --- | --- | --- |
| `agent client-config` | — | `--workspace`, `-w` **required**; `--client`; `--transport`; `--help` |
| `agent inspect` | — | `--workspace`, `-w` **required**; `--tool-name`; `--help` |
| `agent self-test` | — | `--workspace`, `-w` **required**; `--help` |
| `ai activity` | — | `--workspace`, `-w` **required**; `--help` |
| `ai chunks` | `FILE_ID` | `--workspace`, `-w` **required**; `--first` **required**; `--last` **required**; `--task` **required**; `--help` |
| `ai merge` | `RECORD_ID` | `--workspace`, `-w` **required**; `--refresh`, `--no-refresh`; `--help` |
| `ai request` | `FILE_ID` | `--workspace`, `-w` **required**; `--first` **required**; `--last` **required**; `--task` **required**; `--expected-hash` **required**; `--expected-job`; `--credential-prompt`, `--no-credential-prompt`; `--expected-request`; `--help` |
| `ai results export` | `RECORD_ID` | `--workspace`, `-w` **required**; `--help` |
| `ai results get` | `RECORD_ID` | `--workspace`, `-w` **required**; `--help` |
| `ai results list` | — | `--workspace`, `-w` **required**; `--help` |
| `ai review list` | — | `--workspace`, `-w` **required**; `--help` |
| `ai review preview` | `DIAGNOSTIC_ID` | `--workspace`, `-w` **required**; `--first`; `--last`; `--help` |
| `ai review request` | `DIAGNOSTIC_ID` | `--workspace`, `-w` **required**; `--expected-hash` **required**; `--first` **required**; `--last` **required**; `--expected-job`; `--expected-request`; `--help` |
| `application logging get` | — | `--help` |
| `application logging update` | `LEVEL` | `--help` |
| `application theme apply` | `NAME` | `--help` |
| `application theme get` | — | `--help` |
| `application theme list` | — | `--help` |
| `assets schema` | `ASSET` | `--workspace`, `-w` **required**; `--help` |
| `assets search` | — | `--workspace`, `-w` **required**; `--query`; `--help` |
| `batch lineage` | `ASSETS...` | `--workspace`, `-w` **required**; `--direction`; `--help` |
| `capabilities` | — | `--workspace`; `--help` |
| `cleanup ai` | — | `--workspace`, `-w` **required**; `--dry-run`, `--no-dry-run`; `--preview`; `--confirm`; `--backup`, `--no-backup`; `--file-id` (repeatable); `--run-id`; `--help` |
| `cleanup columns` | — | `--workspace`, `-w` **required**; `--dry-run`, `--no-dry-run`; `--preview`; `--confirm`; `--backup`, `--no-backup`; `--file-id` (repeatable); `--run-id`; `--help` |
| `cleanup history` | — | `--workspace`, `-w` **required**; `--dry-run`, `--no-dry-run`; `--preview`; `--confirm`; `--backup`, `--no-backup`; `--file-id` (repeatable); `--run-id`; `--help` |
| `cleanup inspect` | — | `--workspace`, `-w` **required**; `--help` |
| `cleanup jobs` | — | `--workspace`, `-w` **required**; `--dry-run`, `--no-dry-run`; `--preview`; `--confirm`; `--backup`, `--no-backup`; `--file-id` (repeatable); `--run-id`; `--help` |
| `cleanup lineage` | — | `--workspace`, `-w` **required**; `--dry-run`, `--no-dry-run`; `--preview`; `--confirm`; `--backup`, `--no-backup`; `--file-id` (repeatable); `--run-id`; `--help` |
| `cleanup reset` | — | `--workspace`, `-w` **required**; `--dry-run`, `--no-dry-run`; `--preview`; `--confirm`; `--backup`, `--no-backup`; `--file-id` (repeatable); `--run-id`; `--help` |
| `cleanup sources` | — | `--workspace`, `-w` **required**; `--dry-run`, `--no-dry-run`; `--preview`; `--confirm`; `--backup`, `--no-backup`; `--file-id` (repeatable); `--run-id`; `--help` |
| `cleanup workspace` | — | `--workspace`, `-w` **required**; `--dry-run`, `--no-dry-run`; `--preview`; `--confirm`; `--backup`, `--no-backup`; `--file-id` (repeatable); `--run-id`; `--help` |
| `columns catalog` | `ASSET` | `--workspace`, `-w` **required**; `--help` |
| `columns lineage` | `ASSET`, `COLUMN` | `--workspace`, `-w` **required**; `--direction`; `--status`; `--help` |
| `columns usage` | `ASSET` | `--workspace`, `-w` **required**; `--column-query`; `--usage-type`; `--file-id`; `--group-by`; `--view`; `--help` |
| `dictionary list` | — | `--workspace`, `-w` **required**; `--query`; `--help` |
| `export download` | `ARTIFACT_ID`, `DESTINATION` | `--workspace`, `-w` **required**; `--help` |
| `export graph` | `ASSET` | `--workspace`, `-w` **required**; `--format`; `--direction`; `--scale`; `--background`; `--title`; `--legend`, `--no-legend`; `--output`; `--all-assets`, `--no-all-assets`; `--help` |
| `export lineage` | `ASSET` | `--workspace`, `-w` **required**; `--format`; `--direction`; `--help` |
| `export paths` | `ASSET` | `--workspace`, `-w` **required**; `--format`; `--direction`; `--max-paths`; `--include-evidence`, `--no-include-evidence`; `--include-source-text`, `--no-include-source-text`; `--help` |
| `export read` | `RESULT_ID` | `--workspace`, `-w` **required**; `--format`; `--binary`, `--no-binary`; `--offset`; `--length`; `--help` |
| `export report` | — | `--workspace`, `-w` **required**; `--kind` **required**; `--format`; `--asset`; `--query`; `--before`; `--after`; `--record-id`; `--column`; `--direction`; `--status`; `--all-assets`, `--no-all-assets`; `--edge-source`; `--edge-target`; `--help` |
| `export sources` | — | `--workspace`, `-w` **required**; `--asset`; `--file-id` (repeatable); `--direction`; `--all-assets`, `--no-all-assets`; `--node-id`; `--edge-source`; `--edge-target`; `--version` (repeatable); `--help` |
| `history archive` | `PREVIEW` | `--workspace`, `-w` **required**; `--confirm`; `--help` |
| `history archives` | — | `--workspace`, `-w` **required**; `--help` |
| `history preview` | — | `--workspace`, `-w` **required**; `--keep-runs`; `--keep-imports`; `--batch-size`; `--help` |
| `history restore` | `ARCHIVE_ID` | `--workspace`, `-w` **required**; `--confirm`; `--help` |
| `impact analyze` | `ASSET` | `--workspace`, `-w` **required**; `--help` |
| `ingest` | `PATH` | `--workspace`, `-w` **required**; `--extensions`; `--background`, `--no-background`; `--source-kind`; `--dbt-mode`; `--artifact-path` (repeatable); `--include-packages`, `--no-include-packages`; `--file` (repeatable); `--sql-dialect`; `--help` |
| `dbt projects` | — | `--workspace`, `-w` **required**; `--help` |
| `dbt resources` | — | `--workspace`, `-w` **required**; `--project-id`; `--resource-type`; `--help` |
| `dbt resource` | `RESOURCE_ID` | `--workspace`, `-w` **required**; `--help` |
| `dbt dependencies` | `RESOURCE_ID` | `--workspace`, `-w` **required**; `--direction`; `--kind`; `--max-depth`; `--help` |
| `ingestions get` | `INGESTION_ID` | `--workspace`, `-w` **required**; `--help` |
| `ingestions list` | — | `--workspace`, `-w` **required**; `--help` |
| `issues` | — | `--workspace`, `-w` **required**; `--severity`; `--help` |
| `jobs cancel` | `JOB_ID` | `--workspace`, `-w` **required**; `--help` |
| `jobs status` | `JOB_ID` | `--workspace`, `-w` **required**; `--wait`, `--no-wait`; `--help` |
| `lineage analysis-report` | — | `--workspace`, `-w` **required**; `--run-id`; `--help` |
| `lineage build` | — | `--workspace`, `-w`; `--force`, `--no-force`; `--file-id`; `--background`, `--no-background`; `--mode`; `--max-output-tokens-total`; `--output-share`; `--input-token-limit`; `--output-token-limit`; `--resume-run-id`; `--retry-unknown`, `--no-retry-unknown`; `--help` |
| `lineage downstream` | `ASSET` | `--workspace`, `-w` **required**; `--help` |
| `lineage graph` | `ASSET` | `--workspace`, `-w` **required**; `--direction`; `--view`; `--node-id`; `--edge-id`; `--all-assets`, `--no-all-assets`; `--help` |
| `lineage paths` | `ASSET` | `--workspace`, `-w` **required**; `--direction`; `--max-paths`; `--help` |
| `lineage preview` | — | `--workspace`, `-w`; `--mode`; `--file-id`; `--max-output-tokens-total`; `--output-share`; `--input-token-limit`; `--output-token-limit`; `--resume-run-id`; `--help` |
| `lineage steps` | `ASSET` | `--workspace`, `-w` **required**; `--direction`; `--all-assets`, `--no-all-assets`; `--help` |
| `lineage upstream` | `ASSET` | `--workspace`, `-w` **required**; `--help` |
| `lineage validate` | — | `--workspace`, `-w` **required**; `--help` |
| `maintenance backup` | — | `--help` |
| `maintenance backups` | — | `--help` |
| `maintenance checkpoint` | — | `--help` |
| `maintenance download` | `BACKUP_ID`, `DESTINATION` | `--help` |
| `maintenance inspect` | — | `--help` |
| `maintenance restore` | `ARCHIVE`, `DESTINATION` | `--confirm`; `--help` |
| `mcp` | — | `--transport`; `--host`; `--port`; `--public-url`; `--help` |
| `migration ai-preview` | `PROJECT_ID` | `--workspace`, `-w` **required**; `--revision` **required**; `--profile` **required**; `--model` **required**; `--purpose` **required**; `--message`; `--dependencies`, `--no-dependencies`; `--offset`; `--help` |
| `migration ai-request` | `PROJECT_ID` | `--workspace`, `-w` **required**; `--revision` **required**; `--profile` **required**; `--model` **required**; `--purpose` **required**; `--expected-pin` **required**; `--message`; `--dependencies`, `--no-dependencies`; `--help` |
| `migration change` | `PROJECT_ID`, `OPERATION`, `ARGUMENTS` | `--workspace`, `-w` **required**; `--revision` **required**; `--help` |
| `migration convert` | `PROJECT_ID` | `--workspace`, `-w` **required**; `--expected-revision`, `--revision` **required**; `--reconvert`, `--no-reconvert`; `--plan-only`, `--no-plan-only`; `--background`, `--no-background`; `--help` |
| `migration create` | `NAME`, `SETUP` | `--workspace`, `-w` **required**; `--expected-pin` **required**; `--help` |
| `migration edit-preview` | `PROJECT_ID`, `ARGUMENTS` | `--workspace`, `-w` **required**; `--revision` **required**; `--help` |
| `migration export` | `PROJECT_ID` | `--workspace`, `-w` **required**; `--revision` **required**; `--reviewed`, `--no-reviewed`; `--image-format`; `--workbook`, `--no-workbook`; `--pilot`; `--destination`; `--include-sources`, `--no-include-sources`; `--help` |
| `migration inspect` | `PROJECT_ID` | `--workspace`, `-w` **required**; `--revision`; `--view`; `--item`; `--anchor`; `--offset`; `--line`; `--finding`; `--limit`; `--cursor`; `--help` |
| `migration stage-preview` | `PROJECT_ID`, `SOURCE_ID`, `STAGE` | `--workspace`, `-w` **required**; `--revision` **required**; `--profile` **required**; `--feedback`; `--static-reference`, `--no-static-reference`; `--offset`; `--help` |
| `migration stage-run` | `PROJECT_ID`, `SOURCE_ID`, `STAGE` | `--workspace`, `-w` **required**; `--revision` **required**; `--profile` **required**; `--expected-pin` **required**; `--feedback`; `--static-reference`, `--no-static-reference`; `--background`, `--no-background`; `--help` |
| `migration list` | — | `--workspace`, `-w` **required**; `--help` |
| `migration preview` | `NAME`, `SETUP` | `--workspace`, `-w` **required**; `--help` |
| `migration targets` | — | `--workspace`, `-w` **required**; `--help` |
| `providers credentials status` | `PROFILE_ID` | `--workspace`, `-w` **required**; `--help` |
| `providers get` | `PROFILE_ID` | `--workspace`, `-w` **required**; `--help` |
| `providers list` | — | `--workspace`, `-w` **required**; `--help` |
| `providers models` | `PROFILE_ID` | `--workspace`, `-w` **required**; `--draft`; `--credential-prompt`, `--no-credential-prompt`; `--help` |
| `providers remove` | `PROFILE_ID` | `--workspace`, `-w` **required**; `--expected-revision` **required**; `--help` |
| `providers routing get` | — | `--workspace`, `-w` **required**; `--help` |
| `providers routing update` | `FILE` | `--workspace`, `-w` **required**; `--expected-revision` **required**; `--help` |
| `providers save` | `FILE` | `--workspace`, `-w` **required**; `--expected-revision` **required**; `--profile-id`; `--help` |
| `providers test` | `PROFILE_ID` | `--workspace`, `-w` **required**; `--draft`; `--credential-prompt`, `--no-credential-prompt`; `--help` |
| `runs compare` | `BEFORE`, `AFTER` | `--workspace`, `-w` **required**; `--edge-source`, `--edge-target`, `--help` |
| `runs get` | `RUN_ID` | `--workspace`, `-w` **required**; `--help` |
| `runs list` | — | `--workspace`, `-w` **required**; `--help` |
| `runtime info` | — | `--workspace`; `--help` |
| `settings get` | `SECTION` | `--workspace`, `-w` **required**; `--help` |
| `settings schema` | — | `--workspace`, `-w` **required**; `--section`; `--help` |
| `settings update` | `SECTION`, `FILE` | `--workspace`, `-w` **required**; `--expected-revision` **required**; `--help` |
| `source download` | `FILE_ID`, `DESTINATION` | `--workspace`, `-w` **required**; `--content-hash`; `--help` |
| `source list` | — | `--workspace`, `-w` **required**; `--query`; `--help` |
| `source metadata` | `FILE_ID` | `--workspace`, `-w` **required**; `--help` |
| `source search` | `QUERY` | `--workspace`, `-w` **required**; `--include-matches`, `--no-include-matches`; `--file-id`; `--content-hash`; `--help` |
| `source show` | — | `--workspace`, `-w` **required**; `--file-id`; `--statement-id`; `--operation-id`; `--start-line`; `--end-line`; `--full`, `--no-full`; `--content-hash`; `--help` |
| `staging clean` | `PREVIEW` | `--workspace`, `-w` **required**; `--confirm`; `--name` (repeatable); `--expired`, `--no-expired`; `--help` |
| `staging preview` | — | `--workspace`, `-w` **required**; `--age-hours`; `--help` |
| `staging recoveries` | — | `--workspace`, `-w` **required**; `--help` |
| `staging restore` | `RECOVERY_ID` | `--workspace`, `-w` **required**; `--confirm`; `--help` |
| `ui` | — | `--help` |
| `workspace config export` | — | `--workspace`, `-w` **required**; `--help` |
| `workspace config import` | `FILE` | `--help` |
| `workspace create` | `NAME` | `--description`; `--help` |
| `workspace health` | — | `--workspace`, `-w` **required**; `--help` |
| `workspace list` | — | `--query`; `--help` |
| `workspace reset` | — | `--workspace`, `-w` **required**; `--dry-run`, `--no-dry-run`; `--preview`; `--confirm`; `--backup`, `--no-backup`; `--file-id` (repeatable); `--run-id`; `--help` |
| `workspace summary` | — | `--workspace`, `-w` **required**; `--help` |
| `workspace update` | `NAME` | `--workspace`, `-w` **required**; `--description`; `--expected-revision`; `--help` |
| `builder apply` | `DOCUMENT` | `--workspace`, `-w` **required**; `--revision` **required**; `--help` |
| `builder delete-tables` | `TABLE_IDS...` | `--workspace`, `-w` **required**; `--revision` **required**; `--confirm`; `--help` |
| `builder export` | — | `--workspace`, `-w` **required**; `--kind`; `--format`; `--work-id`; `--table-id` (repeatable); `--role`; `--output`; `--help` |
| `builder import-schemas` | `PATHS...` | `--workspace`, `-w` **required**; `--expected-pin` **required**; `--dialect`; `--help` |
| `builder import-work` | `NAME`, `DOCUMENT` | `--workspace`, `-w` **required**; `--help` |
| `builder inspect` | — | `--workspace`, `-w` **required**; `--view`; `--work-id`; `--table-id`; `--help` |
| `builder load-work` | `WORK_ID` | `--workspace`, `-w` **required**; `--revision` **required**; `--help` |
| `builder preview-delete-tables` | `TABLE_IDS...` | `--workspace`, `-w` **required**; `--help` |
| `builder preview-schemas` | `PATHS...` | `--workspace`, `-w` **required**; `--dialect`; `--help` |
| `builder save-work` | — | `--workspace`, `-w` **required**; `--revision` **required**; `--name`; `--work-id`; `--clear`, `--no-clear`; `--help` |
| `cleanup application` | — | `--dry-run`, `--no-dry-run`; `--preview`; `--confirm`; `--backup`, `--no-backup`; `--help` |
| `cleanup cache` | — | `--dry-run`, `--no-dry-run`; `--preview`; `--confirm`; `--backup`, `--no-backup`; `--help` |
| `cleanup orphans` | — | `--dry-run`, `--no-dry-run`; `--preview`; `--confirm`; `--backup`, `--no-backup`; `--help` |
| `lineage analysis-attempt-content` | `RUN_ID`, `ATTEMPT_ID` | `--workspace`, `-w` **required**; `--kind`; `--offset`; `--length`; `--destination`; `--help` |
| `lineage analysis-attempts` | `RUN_ID` | `--workspace`, `-w` **required**; `--offset`; `--help` |
| `lineage analysis-runs` | — | `--workspace`, `-w` **required**; `--help` |
| `providers credentials delete` | `PROFILE_ID` | `--workspace`, `-w` **required**; `--expected-revision` **required**; `--confirm` **required**; `--help` |
| `providers credentials save` | `PROFILE_ID` | `--workspace`, `-w` **required**; `--expected-revision` **required**; `--help` |
| `providers inspect-model` | `PROFILE_ID` | `--workspace`, `-w` **required**; `--draft`; `--model`; `--credential-prompt`, `--no-credential-prompt`; `--help` |
| `providers reset-limits` | `PROFILE_ID` | `--workspace`, `-w` **required**; `--expected-revision` **required**; `--help` |
| `source dialect` | `FILE_ID` | `--workspace`, `-w` **required**; `--dialect`; `--help` |
| `workspace example` | — | `--workspace`, `-w` **required**; `--help` |
<!-- cli-commands:end -->

### Command groups

Groups organize commands; use `gravetrail GROUP --help` to list their children.

<!-- cli-groups:start -->
| Group | Purpose |
| --- | --- |
| `dbt` | Offline dbt project/resource inventory and typed dependency or macro impact reports. |
| `agent` | Actual schemas, credential-free client examples and local MCP handler self-test. |
| `ai` | Explicit hash/job-pinned grounded assistance; preview operations are offline. |
| `ai results` | Durable results; detailed reads need source permission. |
| `ai review` | Current diagnostic review candidates and bounded source previews. |
| `application` | Application scope; mutation requires unrestricted write/config/application grants. |
| `application logging` | Home-wide persisted log level; no log-content access. |
| `application theme` | Eighteen presets; loaded UI state is unavailable to this process. |
| `assets` | Resolve asset names to stable IDs. |
| `batch` | Aggregate-budget lineage queries. |
| `cleanup` | Preview and explicitly confirm workspace cleanup. |
| `columns` | Direct source-column usage and transformation tracing. |
| `dictionary` | Declared, sampled and explicitly unknown column types. |
| `export` | Bounded lineage exports. |
| `history` | Local guarded history archive/recovery; metadata previews are read-only. |
| `impact` | Stored downstream change impact. |
| `ingestions` | Stored import reports and diagnostics. |
| `jobs` | Persisted job status and results. |
| `lineage` | Build and query stored lineage. |
| `maintenance` | Local database inspection, backup, checkpoint and safe restore. |
| `migration` | Static conversion, revision-pinned review, scoped AI and dbt handoffs for Databricks or Snowflake. |
| `providers` | Profiles, approved runtime references and explicit outbound tests. |
| `providers credentials` | Status only; use --credential-prompt on a single operation for hidden input. |
| `providers routing` | Default, five task routes and ordered fallbacks. |
| `runs` | Stored analysis runs and comparisons. |
| `runtime` | Runtime owner/home context; switching requires a new invocation. |
| `settings` | Typed atomic workspace settings; widening requires local --allow-admin. |
| `source` | Source inventory, literal search and explicit evidence retrieval. |
| `staging` | Local guarded stale staging cleanup/recovery; never automatic on CLI/MCP reads. |
| `workspace` | List, create and summarize workspaces. |
| `workspace config` | Safe configuration transfers into a new workspace. |
| `builder` | Author, save and export workspace lineage designs. |
<!-- cli-groups:end -->

### Global options

These apply to `gravetrail`, before any command. Query-specific limits may be further
restricted by workspace settings. The generated help/completion options do not open a
workspace or grant application permissions.

<!-- cli-options:start -->
| Option | Aliases / opposite form | Type / default | Purpose |
| --- | --- | --- | --- |
| `--home` | — | path; default `unset` | Runtime home: explicit path, otherwise DATAFORGE_HOME; without either override use checkout .dataforge/ or the installed platform user-data directory. |
| `--json` | — | flag; default `False` | Compact structured JSON output. |
| `--quiet` | `-q` | flag; default `False` | — |
| `--allow-write` | `--no-allow-write` | flag; default `False` | Explicitly authorize mutations for this launch. |
| `--allow-config-write` | `--no-allow-config-write` | flag; default `False` | — |
| `--allow-llm` | `--no-allow-llm` | flag; default `False` | — |
| `--allowed-llm-origin` | — | str; default `unset`; repeatable | — |
| `--allowed-credential-ref` | — | str; default `unset`; repeatable | — |
| `--allow-application-config` | `--no-allow-application-config` | flag; default `False` | — |
| `--allow-admin` | `--no-allow-admin` | flag; default `False` | Local CLI administration only; cannot be used by MCP. |
| `--allowed-workspace` | — | str; default `unset`; repeatable | Restrict to these workspace IDs; repeatable. |
| `--allowed-root` | — | path; default `unset`; repeatable | Authorized import root; repeatable. |
| `--limit` | — | int range; default `50` | — |
| `--cursor` | — | str; default `unset` | — |
| `--max-depth` | — | int range; default `15` | — |
| `--max-items` | — | int range; default `2000` | — |
| `--max-chars` | — | int range; default `12000` | — |
| `--detail` | — | str; default `summary` | summary, standard or detailed. |
| `--collapse-temporary` | `--keep-temporary` | flag; default `unset` | — |
| `--output` | — | path; default `unset` | Write JSON to a new local file, without overwriting. |
| `--install-completion` | — | flag; default `unset` | Install completion for the current shell. |
| `--show-completion` | — | flag; default `unset` | Show completion for the current shell, to copy it or customize the installation. |
| `--help` | — | flag; default `unset` | Show this message and exit. |
<!-- cli-options:end -->

### UI and build entry points

`gravetrail ui` forwards trailing arguments to the UI launcher, for example
`gravetrail --home ./automation-data ui --port 8502 --no-browser`.
The separate `gravetrail-ui` launcher accepts `--home`, `--port`, `--address`,
`--no-browser`, and `--help`; additional arguments are forwarded to Streamlit.
The separate `gravetrail-build` utility accepts `--target python|docker|executable|all`,
`--verify`, `--root`, `--output`, and `--help`. See [build and release](BUILD_AND_RELEASE.md).
The legacy `dataforge`, `dataforge-ui`, and `dataforge-build` executables remain aliases.

Use each command's `--help` for its full argument list. `--file-id` is repeatable.
Imports and builds wait by default; add command option `--background` to get a job
ID immediately. A detached fixed Python worker executes after the CLI closes its
database. Poll using `jobs status`; polling can read its journal while the worker
owns DuckDB. `--wait` polls up to five minutes, then returns exit 5 and the job ID;
it does not cancel the worker. A foreground timeout waits for safe thread shutdown.
Queued/running jobs with no heartbeat for 30 seconds are reported interrupted;
retry explicitly, never assume success. Completed results survive restarts.

## Output and access controls

Human-readable output is default. `--json` emits compact JSON, `--quiet` suppresses
successful terminal output, and `--output NEW_FILE` writes JSON using exclusive
creation so existing files are not overwritten. JSON errors are emitted even in
quiet mode. `export lineage` writes under `HOME/agent/results/WORKSPACE_ID/` and
returns a `result_id`, relative path, byte size, `complete` and continuation cursor.
An export is one bounded query page; follow its cursor to export subsequent pages.

Read-only is the startup default. `--allow-write` authorizes workspace creation,
import, analysis and artifact creation; workspace settings may revoke it further.
`--allowed-workspace ID` narrows access and is repeatable. A scoped launch cannot
create workspaces. `--allowed-root PATH` is repeatable; alternatively set
`DATAFORGE_ALLOWED_ROOTS` with the OS path separator. No import roots are implicitly
granted by the CLI. No arbitrary shell/SQL execution or secret discovery is exposed.
Provider configuration, AI requests and local cleanup require the independent grants below.

Automation & access controls workspace access, write permission,
source retrieval, default detail, response cap and optional read auditing. Mutation
events are always audited in `HOME/agent/audit.jsonl`, rotated at approximately 1 MB
with one previous file retained. Records omit arguments, source and credentials.
These controls govern application interfaces; OS users with filesystem access to a
data home can read its data and are trusted administrators of that home.

## Pagination and failures

`--limit` defaults 50 (maximum 500); `--cursor` continues a stable query. Cursors
are bound to workspace, filters, detail, analysis revision and result contents;
changed results invalidate them. `--max-depth` defaults 15 (maximum 30),
`--max-items` defaults 2,000 (maximum 20,000), `--max-chars` defaults 12,000
(maximum 100,000 and additionally capped by workspace settings).
`--collapse-temporary` / `--keep-temporary` override the saved collapse preference.
`--detail summary|standard|detailed` defaults summary. Standard includes relationship
identifiers, method/status/confidence and positions; detailed explicitly requests
code/expressions. Source retrieval is separately permission checked.

Pages include `count`, `total`, `next_cursor` and `complete`. `complete=false` also
covers stale analysis or graph boundaries; `analysis_current`, `boundaries`,
`unresolved_count` and `statuses` explain limits. A depth/item boundary may require
larger traversal limits rather than another page. Batch results include
`remaining_assets`; continue those individually. An oversized single record causes
`budget_too_small`, never an apparently complete truncated record. Retrieve a
narrow file range when a statement exceeds the server's response cap.

Errors have `{"error":{"code":"...","message":"..."}}`; ambiguous assets include
candidate IDs, never a guessed selection. Exit codes: 0 success, 2 invalid
request/budget, 3 forbidden, 4 missing/ambiguous identity, 5 busy/timeout,
6 I/O or failed/interrupted job. Typer syntax errors also exit 2.

Up to two jobs may run, one per workspace. Graph queries reject more than 20,000
assets or 100,000 evidence edges. Journals and exports cap at 1,000 each (exports
per workspace). Archive completed local files when reached. Use `jobs cancel` where
the job supports cooperative cancellation, including guided Migration stages.

Parity discovery: `gravetrail capabilities` / `get_capabilities` enumerate the [capability inventory](CLI_MCP_CAPABILITIES.md) with implemented or policy-restricted status. Follow `next_cursor`. Independent launch flags include `--allow-config-write`, `--allow-llm`, repeatable `--allowed-llm-origin`, `--allowed-credential-ref`, and `--allow-application-config`. `--allow-admin` is local CLI only. Grant each permission separately from `--allow-write`.

Workspace preferences: `settings schema -w ID [--section parsing]`, `settings get parsing -w ID`, `settings update parsing patch.json -w ID --expected-revision REV`. Use the returned settings_revision; stale patches fail with conflict. `workspace update -w ID --name NAME --description TEXT --expected-revision REV`; `workspace config export -w ID` returns a configuration object; `workspace config import config.json` accepts that object (v1/v2). Mutations require write+config; imports require unrestricted scope. Privacy/access widening requires local --allow-admin. No analysis is triggered.

Providers: `providers list|get|save|remove`, `providers routing get|update`, `providers credentials status`, `providers models|test PROFILE -w ID [--credential-prompt]`. Save/update take bounded JSON files and --expected-revision; remove refuses routed profiles. All outbound calls need --allow-write --allow-llm, an exact --allowed-llm-origin (scheme/host/port), approved --allowed-credential-ref and workspace privacy approval for remote recipients. Hidden input exists only during that invocation. Never pass key values in arguments/files.

AI: `ai chunks FILE -w ID --first N --last N --task sql_lineage` is offline. `ai request` takes the same bounds plus --expected-hash HASH, --expected-job JOB (default workspace), optionally --credential-prompt and --expected-request FINGERPRINT from the offline preview. Each request sends only that explicit selection; retries/fallback may bill more than once after an ambiguous disconnect. `ai review list|preview|request`, `ai results list|get`, `ai activity`, `ai merge RECORD -w ID` reuse stored evidence and contracts. Five tasks are sql_lineage, sas_lineage, lineage_validation, column_usage, code_explanation. Advisory/quarantined results cannot merge; merged lineage remains inferred. Detailed saved-result reads require source permission.

Reports: `runs list|get|compare BEFORE AFTER -w ID`, `ingestions list|get -w ID`, `dictionary list -w ID`, `assets schema ASSET -w ID`, `workspace health -w ID`, `lineage validate -w ID`, `source metadata FILE -w ID`. Source inventory adds encoding/file_size. `source search TEXT -w ID --include-matches` explicitly returns exact code lines with source permission; default remains matching file metadata. CSV values are excluded from line search. Schema evidence code requires --detail detailed; sampled types and unknowns retain provenance. Evidence validation reads original versions, does not reparse or repair.

Artifacts: `export graph ASSET --format html|json|svg|png`, `export paths ASSET --format csv|json|xlsx`, `export sources --asset ASSET` or repeated --file-id; `source download FILE DESTINATION [--content-hash HASH]`; `export report --kind KIND --format FORMAT` with --asset/--query/--before/--after; `ai results export RECORD`. All take -w ID. `export read ID --binary --offset N --length N` returns base64; `export download ID DESTINATION` reassembles/checks checksum and refuses existing destinations. Source-related creation and every read require source permission; backups are excluded.64MB/artifact,16KiB/chunk before encoding, further response-budget caps.

If a managed download fails before verification, the CLI removes the partial destination so the same path can be retried.

Format allowlist: graph HTML/JSON/SVG/PNG; paths CSV/JSON/XLSX; source-bundle ZIP; original-source raw bytes; inventory/code-search CSV/JSON; dictionary/columns/impact CSV/JSON/HTML; run-comparison/relationship-impact/ai-result JSON. Unsupported combinations fail. `lineage paths|steps|graph ASSET -w ID` returns bounded logical dependency data with depth/limit/cycle boundaries; graph --view nodes|edges|tree supports --node-id/--edge-id. `columns usage` supports --column-query/--usage-type/--file-id/--group-by none|file|usage_type. No runtime execution ordering claim.

Column transformation traces use the same scoped stored facts as the UI:

```bash
gravetrail --home ./automation-data --json columns catalog mart.order_totals -w WORKSPACE_ID
gravetrail --home ./automation-data --json --max-depth 5 --max-items 200 --detail standard columns lineage mart.order_totals gross_amount -w WORKSPACE_ID
gravetrail --home ./automation-data --json columns lineage raw.orders quantity --direction downstream --status all -w WORKSPACE_ID
```

Use an exact asset ID for ambiguous or temporary assets. `COLUMN` accepts a column
name within that asset or an exact ID from `columns catalog`. Status choices are
`all`, `verified`, `inferred` and `unresolved`. Global `--limit`, `--cursor`,
`--max-depth`, `--max-items` and `--max-chars` apply. Derivations appear in `items`
with input roles and their uncollapsed `paths`; follow `next_cursor` for later pages.
Retain `state`, `coverage`, `truncated`, `trace_complete`, `analysis_current` and
`boundaries` when saving output with global `--output`. Summary excludes expressions
and code; standard expressions require source permission, and detailed original code
requires source permission. Zero-input constants, unresolved columns, not analyzed
assets and no known dependencies remain distinct. `columns usage` still reports
direct references independently. The Transformation lineage UI exports bounded
CSV/JSON with evidence and coverage markers.

For Excel: `gravetrail --allow-write export paths ASSET -w ID --format xlsx
--include-evidence` creates an artifact; `export download ARTIFACT_ID lineage.xlsx -w ID`
retrieves it without overwriting an existing file. Add `--include-source-text` only
with `--include-evidence` to export raw analyzed SQL/SAS. Source permission is required
at creation and every read, including when evidence is excluded. Global `--max-depth`,
`--max-items` and `--collapse-temporary` bound the same shared scope used by Explorer.
The response includes revision, counts, warnings, safe filename, MIME type and artifact
ID, not workbook bytes. See [Excel workflow and limits](USER_GUIDE.md) for continuation,
coverage and size/time behavior.

Maintenance parity: `history preview --keep-runs N --keep-imports N --batch-size N -w ID`, `history archives -w ID`, `history archive PREVIEW.json -w ID --confirm NAME`, `history restore ARCHIVE_ID -w ID --confirm NAME`. `staging preview --age-hours 24 -w ID`, `staging clean PREVIEW.json -w ID --confirm NAME [--name UUID.tmp] [--expired]`, `staging recoveries|restore`. Save previews using global --output NEW_FILE; apply consumes that exact preview. Local mutations need --allow-write and unrestricted ownership; archive/clean create a recoverable whole-home backup before removal. General cleanup defaults to backup and refuses --no-backup. Specialized recovery journals remain separate from general undo. `maintenance backups` and `maintenance download BACKUP_ID NEW_DEST` require unrestricted --allow-application-config. Shared parser cache, orphan blobs, and application reset have guarded local CLI commands under `cleanup`. The browser's live Streamlit memory cache is session-specific.

Application/runtime: `application theme list|get|apply NAME`, `application logging get|update LEVEL`, `runtime info`, `agent inspect -w ID [--tool-name NAME]`, `agent client-config -w ID --client codex|claude --transport stdio|streamable-http`, `agent self-test -w ID`. Application mutations need --allow-write --allow-config-write --allow-application-config with unrestricted workspace scope. Theme path is startup-selected DATAFORGE_THEME_CONFIG or source-checkout .streamlit/config.toml; installed UI selects its home copy. Theme reads report configured/detected state, loaded=null, reload_required=true; never restart another owner. Logging is persisted per home. Self-test runs the actual in-process handler; external transport/client tests remain separate.

See the [complete UI capability matrix](CLI_MCP_CAPABILITIES.md) for every coverage ID, exact command/tool names and policy restrictions.

Graph images use the same filtered scene as Explorer. For example:
```bash
gravetrail --home ./automation-data --json --allow-write --max-depth 5 --max-items 150 export graph mart.sales -w WORKSPACE_ID --format svg --output lineage.svg
gravetrail --home ./automation-data --json --allow-write export graph mart.sales -w WORKSPACE_ID --format png --scale 2 --background light --title "Design review" --output lineage.png
```
`export graph --output` writes the image to a new file and stdout describes its
artifact/destination. The global `--output` before the subcommand still writes
response JSON. Existing destinations are refused before image creation. Omit
local `--output` to create a managed artifact for later `export download`.
Image options: `--scale 1|2`, `--background light|dark|transparent`, `--title TEXT`
(empty omits it), and `--legend/--no-legend`. Global traversal bounds, temporary
collapse and workspace confidence/inferred filters apply. Responses contain MIME,
filename, revision, graph revision, counts and explicit coverage/truncation.
See the [user guide](USER_GUIDE.md) for image bounds and metadata privacy.

## Explicit AI project builds

`lineage build` defaults to static `parser` mode. `--mode ai` selects independent
file extraction using the selected profile's token limits. `lineage preview` is
offline. One build accepts SQL, SAS, or a complete dbt project; it rejects mixed
families. Hybrid comparison, extra review, character/window/worker options and
file-count tuning are no longer new-build contracts.

`--max-output-tokens-total` is an optional run-wide reservation ceiling, including
physical retries and resumed attempts. `--resume-run-id` reuses completed parts
within that compatible run; `--retry-unknown` acknowledges a possibly billed lost
response. Ceilings cannot reset on resume. No push or live call is made by preview.
See [AI analysis](AI_ANALYSIS.md) for source permissions, semantic uncertainty and
historical-data compatibility.

Build and preview accept `--output-share` (10–50, default 30 for new runs),
`--input-token-limit` and `--output-token-limit`. Optional exact run overrides use
the same precedence and model clamps as the UI; omitted fields preserve pinned
resume choices. `--resume-run-id` also retries unresolved work from an explicitly
incomplete committed run, reusing successes without resetting cumulative spending.

## Source, graph and Builder workflows

Use `workspace example -w WORKSPACE_ID` to import and statically analyze the bundled SQL
example in a workspace with an empty source inventory. The result supplies the asset ID
and graph depth used by the Overview page.
To import individual files, pass the first path to `ingest` and add more paths with
`--file`. Files must be under an allowed root.

Use `lineage graph` and `lineage steps` with `--all-assets` for a whole-workspace view.
The same scope is available in `export graph`, `export sources`, and `export report --kind
lineage-steps`. To export a column trace, use `export report --kind column-lineage --asset
ASSET --column COLUMN --format json` or use CSV. For a historical source version, supply
its retained hash to `source show --content-hash HASH`.

- Search a single source file with `source search TEXT -w ID --file-id FILE`. Add
  `--content-hash HASH` for a retained version. File-scoped searches return exact matching line
  numbers and excerpts, including for a selected CSV file.
- Export Explorer evidence with `export sources -w ID --all-assets --node-id ASSET_ID` or use
  `--edge-source SOURCE_ID --edge-target TARGET_ID` for one visible relationship. An exact
  `--asset` can replace `--all-assets` to use a focused graph. For an explicit file selection,
  repeat `--version FILE_ID=HASH` alongside `--file-id FILE_ID` to package retained versions.
- Create a JSON download of a changed relationship with `export report -w ID --kind
  relationship-impact --before RUN_A --after RUN_B --edge-source SOURCE_ID --edge-target TARGET_ID`.
  The artifact is bounded by `--max-items`. Retrieve it with `export download`.
Use `lineage graph --view columns` for final column names or `--view column-links`
for the column links visible in the selected graph. `columns usage --view used` and
`--view unused` list column names with the same coverage rules as the Columns page.

Use `lineage analysis-runs` and `lineage analysis-attempts RUN_ID` to find saved AI requests.
`lineage analysis-attempt-content RUN_ID ATTEMPT_ID --kind input` retrieves the corresponding
evidence. Use `output`, `decoded`, or `diagnostics` for the other retained views and follow
`next_offset` for larger results. Use `--destination FILE` to download the retained text to
a new file. Evidence reads require workspace source access.

Use `builder inspect` to obtain the current revision, table IDs, links, and named work.
Export editable JSON with `builder export --format json --output DESIGN.json`, edit
it, and use `builder apply DESIGN.json --revision REVISION` with an allowed import root.
Use the same document format for table, column, layout, and relationship edits.
`builder save-work` can update a named snapshot or save and clear the canvas.
`builder load-work` restores a selected snapshot. Use `builder preview-schemas` before
`builder import-schemas`; the preview pin binds the files to the current design.
Use `source dialect FILE_ID --dialect DIALECT` to change a retained SQL file's parsing
override. Omit `--dialect` to inherit the workspace setting.

Saved credential changes and destructive shared-storage cleanup have local-admin CLI
routes. Use a preview and the required confirmation for cleanup. Provider tests can use a
saved profile or an unsaved `--draft` profile file. Use an approved reference or the
hidden credential prompt when a provider requires a key.
`providers reset-limits` applies the UI's automatic recommendations to a saved profile
at the expected revision.
Clear a profile's default, task, and fallback assignments before removing it.
Project Lineage has its own task assignment in both the UI and automation.

<span id="static-dbt-migration"></span>

## dbt migration

Watch the [app walkthrough](user-guide/migration.md#watch-the-workflow) to see the same project
setup, source findings, lineage and pilot that the CLI exposes.

Run `gravetrail migration targets -w ID` to find target profiles, the latest committed analysis,
and the current Lineage Builder revision and table IDs. Run `migration list -w ID` to find project
and revision IDs. The setup file supports the same target and source fields as the
[MCP migration tools](MCP_INTEGRATION.md#migration-tools). For example, `setup.json` can contain
`{"analysis_run":"latest","selected_outputs":["mart.sales"],"catalog":"main","schema":"migration"}`.
For Snowflake, use `{"warehouse":"snowflake","catalog":"ANALYTICS","schema":"MIGRATION"}`.
The setup field `catalog` supplies the Snowflake database. `migration targets` lists both profiles.

```bash
gravetrail --json migration preview "Sales pilot" setup.json -w WORKSPACE_ID
gravetrail --json --allow-write migration create "Sales pilot" setup.json -w WORKSPACE_ID --expected-pin SETUP_PIN
gravetrail --json --allow-write migration convert PROJECT_ID -w WORKSPACE_ID --revision REVISION_ID --plan-only
gravetrail --json migration inspect PROJECT_ID -w WORKSPACE_ID --view findings
gravetrail --json migration inspect PROJECT_ID -w WORKSPACE_ID --view artifact --item MODEL --anchor annotated
```

Omit `--plan-only` to run offline static conversion. Add `--background` to obtain a job ID
for `jobs status --wait` or `jobs cancel`. Add `--reconvert` to regenerate a static draft
from pinned sources. Inspect `history` or use `change ...
restore` to return to a prior revision. The inspection views include mappings, schemas, original and
migrated lineage, validation, reconciliation templates, review comments and lessons. Use `--cursor`
for result pages and `--offset` for artifact text. Use `--view pilot --item MODEL,OTHER_MODEL` to
preview a reviewed pilot's dependency closure.

Use `migration edit-preview PROJECT_ID EDIT.json -w ID --revision REVISION` to see manual or
ordered SAS diffs, or to review a returned AI proposal. Apply with `migration change PROJECT_ID
apply APPLY.json -w ID --revision REVISION` and include the exact previewed `proposal` and its
pin as `expected_pin`. Other `change` operations accept the same JSON arguments listed in the
[migration operation table](MCP_INTEGRATION.md#migration-tools), including schema and mapping
imports, review decisions, external dbt/reconciliation evidence, comments and approved lessons.
For evidence paths, grant the enclosing directory with `--allowed-root`.

Use `migration ai-preview` with `--profile`, repeatable `--model`, `--purpose`, and the message.
Review the full disclosure, following its offset continuation if needed. Send the same request
through `migration ai-request --expected-pin` with launch network, write, origin and credential
grants. Workspace source and provider privacy settings also apply.

### Guided AI migration

Use `migration convert --plan-only` when starting the project. The returned revision is the
base for requests and changes. Run
`migration inspect --view workflow` for source IDs. For each source, preview and run the stages
`convert`, `validate`, and `optimize` using `migration stage-preview` and `migration stage-run`.
Pass the same options and the preview's `--expected-pin` for each request. `--static-reference`
adds an offline draft during conversion. Provider dispatch uses the same launch and workspace
permissions as `ai-request`. For a saved local LM Studio profile:

```bash
gravetrail --home ./automation-data --json migration stage-preview PROJECT_ID SOURCE_ID convert -w WORKSPACE_ID --revision REVISION_ID --profile PROFILE_ID
gravetrail --home ./automation-data --json --allow-write --allow-llm --allowed-llm-origin http://127.0.0.1:1997 migration stage-run PROJECT_ID SOURCE_ID convert -w WORKSPACE_ID --revision REVISION_ID --profile PROFILE_ID --expected-pin STAGE_PIN
```

Use the origin of your saved profile. Add an approved credential reference grant if the profile
requires one. Use `change skip_optimization` with `source_id` to
continue without optimization. Inspect `--view workflow --item SOURCE_ID` for the saved diff
and its pin. Apply it with `change apply_source_draft` and JSON containing `source_id` and
`expected_pin`. Use `--feedback` on a new conversion pass to iterate on the staged draft.
Use `stage-run --background` for a cancellable job. Check `jobs status` and preview the next
part after a partial result or an interruption. Completed stage parts are saved with the
project. Use `--view lineage_comparison` for missing or extra lineage
edges, and `--line` or `--finding` in the artifact view to start at the relevant evidence.
To preview source mapping changes, pass `mapping_csv` or `mapping_path` to `edit-preview`.

### Export a migration

Use `migration export PROJECT_ID -w ID --revision REVISION --destination project.zip` for a
checksummed ZIP at a new local path. Add `--reviewed`, repeatable `--pilot MODEL`,
`--image-format svg|png`, `--workbook`, or `--include-sources`. Source evidence needs source access at creation and
download. Conversion and inspection are static. Run warehouse and dbt checks externally and
import their evidence against the exact handoff revision.
