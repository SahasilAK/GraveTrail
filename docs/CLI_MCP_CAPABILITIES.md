# CLI and MCP capability coverage

Both `gravetrail capabilities` and MCP `get_capabilities` return the versioned inventory,
including scope, aggregate effects, required grants and current launch authorization.
Follow `next_cursor`; availability does not mean the current caller has permission.

The CLI and MCP guides list every registered route and tool, including discovery commands outside this table. Documentation tests check the guides against the registered interfaces.

Use [CLI guide](CLI_GUIDE.md) for command options/examples and [MCP integration](MCP_INTEGRATION.md)
for typed schemas and transport setup. Every workspace operation selects an explicit ID.
Use `--home` at launch and keep one DuckDB owning process per home. Stop that owner before
opening the same home with another process; separate test homes may run concurrently.

Read-only is the default. Write, configuration, outbound AI and application authority are
independent startup grants. `--allow-admin` is local CLI only, requires unrestricted scope
and cannot be accepted by MCP. Workspace settings can revoke access immediately. MCP may
tighten privacy/access settings; it cannot expand its own policy. Application writes need
unrestricted `--allow-write --allow-config-write --allow-application-config`.

Profile/routing reads and saves, chunk/review previews, reports and deterministic graph
queries make zero provider calls. Discovery, connection tests and explicit AI requests need
`--allow-llm`, exact `--allowed-llm-origin` and approved `--allowed-credential-ref` names,
in addition to write/source/privacy gates where applicable. The catalog aggregates effects
for each capability; an ordinary read within a mixed capability does not require its write grant.
Never put a credential value in arguments, patches, profiles or MCP payloads. Use a read-only
named launch variable, hidden per-invocation CLI input, or UI session input. Runtime bindings
are scoped to workspace/profile, expire on profile changes and clear on close; UI credentials
are separate. Fallback profiles resolve their own approved references. No environment mutation
is used for session credentials. Redirects are refused.

| ID | UI capability | CLI routes | MCP tools | State / restriction |
| --- | --- | --- | --- | --- |
| P01 | List/get/create/edit/remove provider profiles, including request options, manual model capacity, automatic budget settings and source disclosure limits | `providers list`<br>`providers get`<br>`providers save`<br>`providers remove`<br>`providers reset-limits` | `list_provider_profiles`<br>`get_provider_profile`<br>`save_provider_profile`<br>`remove_provider_profile`<br>`reset_provider_profile_limits` | Implemented |
| P02 | Session connect/status/clear, named references and native saved-key management | `providers credentials status`<br>`providers credentials save`<br>`providers credentials delete`<br>`providers test`<br>`ai request` | `connect_runtime_reference`<br>`get_runtime_connection_status`<br>`clear_runtime_connection` | **Restricted.** MCP binds only an approved named launch reference. Saved-key management is UI or unrestricted local administrator CLI. Raw credentials use hidden CLI/UI input. |
| P03 | Model discovery and selected-model capacity inspection for saved or draft endpoints | `providers models`<br>`providers inspect-model` | `discover_provider_models`<br>`inspect_provider_model` | Implemented |
| P04 | Actual model connection test and sanitized usage/failure | `providers test` | `test_provider_connection` | Implemented |
| P05 | Default profile, manual and project task routes, and ordered fallback profiles | `providers routing get`<br>`providers routing update` | `get_model_routing`<br>`update_model_routing` | Implemented |
| A01 | Selected evidence analysis: SQL lineage, SAS lineage, lineage validation, column usage, code explanation | `ai request` | `request_ai_assistance` | Implemented |
| A02 | Offline statement chunk preview, selected chunk/range and budget information | `ai chunks` | `preview_ai_chunks` | Implemented |
| A03 | Unresolved warning/error review queue, recommended source context, custom bounds and explicit AI review | `ai review list`<br>`ai review preview`<br>`ai review request` | `list_review_candidates`<br>`preview_diagnostic_review`<br>`request_diagnostic_review` | Implemented |
| A04 | Saved AI result list/get, outcomes/quarantine, source-job/hash warnings, advisory download and AI activity/usage/duration | `ai results list`<br>`ai results get`<br>`ai results export`<br>`ai activity` | `list_ai_results`<br>`get_ai_result`<br>`export_ai_result`<br>`get_ai_activity` | Implemented |
| A05 | Explicit validated lineage merge as inferred and graph refresh; no advisory merge | `ai merge` | `merge_ai_claims` | Implemented |
| A06 | Independent project AI analysis with offline disclosure preview, semantic validation and paged reports | `lineage build`<br>`lineage preview`<br>`lineage analysis-report` | `start_lineage_analysis`<br>`preview_project_analysis`<br>`get_project_analysis_report` | Implemented |
| A07 | Workspace-scoped cooperative analysis cancellation; dispatched calls may already be billed | `jobs cancel` | `cancel_job` | Implemented |
| A08 | Project AI run and attempt history, scoped retained input/output/decoded content and diagnostics | `lineage analysis-runs`<br>`lineage analysis-attempts`<br>`lineage analysis-attempt-content` | `list_project_analysis_runs`<br>`list_project_analysis_attempts`<br>`get_project_analysis_attempt_content` | Implemented |
| S01 | Default SQL dialect, per-folder/per-extension overrides | `settings schema`<br>`settings get`<br>`settings update` | `get_settings_schema`<br>`get_workspace_settings`<br>`update_workspace_settings` | Implemented |
| S02 | Case-sensitive identities, wildcard expansion, CSV sample rows | `settings schema`<br>`settings get`<br>`settings update` | `get_settings_schema`<br>`get_workspace_settings`<br>`update_workspace_settings` | Implemented |
| S03 | SAS library mappings, static macros, default job/session and folder job assignments | `settings schema`<br>`settings get`<br>`settings update` | `get_settings_schema`<br>`get_workspace_settings`<br>`update_workspace_settings` | Implemented |
| S04 | Saved minimum confidence, include_inferred, diagnostic visibility, reanalysis mode | `settings schema`<br>`settings get`<br>`settings update` | `get_settings_schema`<br>`get_workspace_settings`<br>`update_workspace_settings` | Implemented |
| S05 | max_file_mb1–100, max_files1–100000, parse_workers1–8 | `settings schema`<br>`settings get`<br>`settings update` | `get_settings_schema`<br>`get_workspace_settings`<br>`update_workspace_settings` | Implemented |
| S06 | AI workspace concurrency1–4, process cap8, chunk_chars500–100000 | `settings schema`<br>`settings get`<br>`settings update` | `get_settings_schema`<br>`get_workspace_settings`<br>`update_workspace_settings` | Implemented |
| S07 | external_llm, allow_full_source, max_context_chars500–100000, redact_secrets, llm_history, retention_days1–3650 | `settings schema`<br>`settings get`<br>`settings update` | `get_settings_schema`<br>`get_workspace_settings`<br>`update_workspace_settings` | **Restricted:** MCP may tighten privacy. Enabling transmission/full source/history, increasing disclosure/retention budgets or disabling redaction requires local CLI --allow-admin or UI. |
| S08 | Application logging DEBUG/INFO/WARNING/ERROR, persisted per home | `application logging get`<br>`application logging update` | `get_application_logging`<br>`update_application_logging` | Implemented |
| S09 | Agent enabled/write/source permissions, default detail, max_chars512–100000, audit_reads | `settings schema`<br>`settings get`<br>`settings update` | `get_settings_schema`<br>`get_workspace_settings`<br>`update_workspace_settings` | **Restricted:** MCP cannot enable disabled access/source/write, increase detail/response budgets or disable read auditing. Use local administrator CLI/UI. |
| S10 | Actual local MCP-handler check, available schemas and generated Codex/Claude stdio/HTTP examples | `agent inspect`<br>`agent self-test`<br>`agent client-config` | `get_agent_setup`<br>`test_local_agent_access` | Implemented |
| W01 | Rename existing workspace and edit description | `workspace update` | `update_workspace` | Implemented |
| W02 | Export allowed configuration and create new workspace from v1/v2 configuration; exclude profiles/secrets/privacy/source/history | `workspace config export`<br>`workspace config import` | `export_workspace_configuration`<br>`import_workspace_configuration` | Implemented |
| W03 | Storage locations/home status and current browser home selection equivalent | `runtime info` | `get_runtime_info` | **Restricted:** No live server home switch. Relaunch CLI/MCP with an authorized --home; UI changes its current browser session only. |
| W04 | Analysis and ingestion run lists/details, inventory file_size/encoding/metadata and import diagnostics | `runs list`<br>`runs get`<br>`ingestions list`<br>`ingestions get`<br>`source list`<br>`source metadata` | `list_analysis_runs`<br>`get_analysis_run`<br>`list_ingestion_runs`<br>`get_ingestion_run`<br>`search_source_code`<br>`get_source_metadata` | Implemented |
| W05 | Compare analysis runs, trace downstream impact of changed relationships and identify pinned migration models | `runs compare`<br>`export report` | `compare_analysis_runs`<br>`export_report` | Implemented |
| W06 | Load and analyze the bundled SQL example in an empty workspace | `workspace example` | `start_sql_example` | Implemented |
| V01 | Eighteen theme presets, detected/configured/loaded theme and explicit apply | `application theme list`<br>`application theme get`<br>`application theme apply` | `list_theme_presets`<br>`get_application_theme`<br>`apply_application_theme` | Implemented |
| V02 | Saved graph node limit10–1000, traversal depth1–30, tree expansion0–30, upstream/downstream/combined, collapse temporary | `settings schema`<br>`settings get`<br>`settings update` | `get_settings_schema`<br>`get_workspace_settings`<br>`update_workspace_settings` | Implemented |
| V03 | Graph labels compact/full/hidden, semantic/neutral palette, width1–5, source complete/relevant and line numbers | `settings schema`<br>`settings get`<br>`settings update` | `get_settings_schema`<br>`get_workspace_settings`<br>`update_workspace_settings` | Implemented |
| V04 | Interactive graph/tree/edge/node focus, expand/collapse, direct column usage and bounded column transformation lineage with roles, source evidence and coverage | `lineage graph`<br>`columns usage`<br>`columns catalog`<br>`columns lineage` | `get_graph_data`<br>`get_column_usage`<br>`get_transformation_columns`<br>`get_column_lineage` | Implemented |
| R01 | Data dictionary: declared SQL types, sampled CSV types, fallback direct references, provenance and unknowns | `dictionary list` | `get_data_dictionary` | Implemented |
| R02 | Declared schema columns plus original DDL evidence | `assets schema` | `get_asset_schema` | Implemented |
| R03 | Overview hotspots, isolated/temporary assets, cyclic groups and parsing-status counts | `workspace health` | `get_workspace_health` | Implemented |
| R04 | Standalone stored-lineage evidence check (does not analyze or repair) | `lineage validate` | `validate_stored_lineage` | Implemented |
| R05 | Dependency paths in both directions, max_paths1–500, depth, temporary view, boundaries and exports | `lineage paths`<br>`export paths` | `get_dependency_paths`<br>`export_dependency_paths` | Implemented |
| R06 | Step-wise lineage reports and CSV/JSON export for one asset or the whole workspace | `lineage steps`<br>`export report` | `get_lineage_steps`<br>`export_report` | Implemented |
| R07 | Literal source search with line numbers and excerpts, including a selected retained file version | `source search`<br>`export report` | `search_source_code`<br>`export_report` | Implemented |
| E01 | Interactive offline graph HTML and graph visualization JSON with appearance | `export graph` | `export_graph` | Implemented |
| E02 | Original source ZIP by graph scope, selected node or relationship, or explicit files and versions. Original file download and bounded source lines | `export sources`<br>`source download`<br>`source show` | `export_source_bundle`<br>`export_original_source`<br>`get_source_evidence` | Implemented |
| E03 | Inventory, dictionary, columns, lineage, code search, run comparison and relationship impact exports | `export report` | `export_report` | Implemented |
| C01 | Cleanup counts/estimates and all existing workspace-category previews/applies/reset/deletion | `cleanup inspect`<br>`cleanup sources`<br>`cleanup lineage`<br>`cleanup columns`<br>`cleanup ai`<br>`cleanup history`<br>`cleanup jobs`<br>`cleanup reset`<br>`cleanup workspace`<br>`workspace reset` | `inspect_cleanup`<br>`preview_cleanup` | **Restricted:** MCP cleanup is read-only. Guarded local CLI apply needs a fresh preview, typed name and full-home backup. |
| C02 | Shared parser/Streamlit caches, orphan blobs and full recognized application-data reset | `cleanup inspect`<br>`cleanup cache`<br>`cleanup orphans`<br>`cleanup application` | `inspect_cleanup`<br>`preview_cleanup` | **Restricted.** Local administrator CLI or UI applies shared cleanup with confirmation and a full-home backup. MCP previews expose estimates only. Streamlit memory cache clearing requires the UI process. |
| C03 | History retention preview, archive eligibility, archive list, local archive and recovery restore | `history preview`<br>`history archive`<br>`history archives`<br>`history restore` | `preview_history_archive`<br>`list_history_archives` | **Restricted:** MCP may preview/list history archives only. Archive/restore is an explicit guarded local CLI/UI action. |
| C04 | Stale staging preview, selected cleanup, age24–8760h, recovery list/restore | `staging preview`<br>`staging clean`<br>`staging recoveries`<br>`staging restore` | `preview_staging_cleanup`<br>`list_staging_recoveries` | **Restricted:** MCP may preview/list staging recoveries only. Clean/restore is an explicit guarded local CLI/UI action. |
| C05 | Automatic expired staging preference; only app-created files,24h,100 files/25MB per visit | `settings get`<br>`settings update`<br>`staging clean` | `get_workspace_settings`<br>`update_workspace_settings`<br>`preview_staging_cleanup` | **Restricted:** MCP may read/disable the automatic preference, never enable or execute it. Automatic cleanup runs only on the existing opt-in UI event. |
| M01 | Database integrity/storage, checkpoint, full-home backup, backup list/download, new-home restore | `maintenance inspect`<br>`maintenance backup`<br>`maintenance checkpoint`<br>`maintenance restore`<br>`maintenance backups`<br>`maintenance download` | `inspect_database_maintenance`<br>`list_runtime_backups` | **Restricted:** MCP exposes authorized unrestricted metadata only. Checkpoint/backup/restore and backup download are local CLI/UI; restore requires a new home. |
| I01 | Import ZIP archives, folders or selected sources and inspect inventory by path or status | `ingest`<br>`source list`<br>`source metadata`<br>`source download` | `ingest_sources`<br>`list_source_files`<br>`get_source_metadata`<br>`export_original_source` | Implemented |
| I02 | Set or clear a retained SQL source dialect override and mark changed evidence for reanalysis | `source dialect`<br>`source metadata` | `update_source_dialect`<br>`get_source_metadata` | Implemented |
| DBT01 | Offline dbt project/resource catalog and macro impact | `dbt projects`<br>`dbt resources`<br>`dbt resource`<br>`dbt dependencies` | `list_dbt_projects`<br>`list_dbt_resources`<br>`get_dbt_resource`<br>`trace_dbt_dependencies` | Implemented; detailed evidence requires source access |
| LINB01 | Inspect and revision-check authored tables, columns, relationships, layout and catalog folders | `builder inspect`<br>`builder apply` | `inspect_builder`<br>`apply_builder_document` | Implemented |
| LINB02 | Preview and import declared table schemas from supported offline files | `builder preview-schemas`<br>`builder import-schemas` | `preview_builder_schema_import`<br>`import_builder_schemas` | Implemented |
| LINB03 | Save, update, import, load and clear the active canvas with a named snapshot | `builder inspect`<br>`builder save-work`<br>`builder load-work`<br>`builder import-work` | `inspect_builder`<br>`save_builder_snapshot`<br>`load_builder_snapshot`<br>`import_builder_snapshot` | Implemented |
| LINB04 | Export authored lineage diagrams and editable designs or select schemas by table and role | `builder export`<br>`export download` | `export_builder`<br>`get_export` | Implemented |
| LINB05 | Preview and permanently delete selected workspace Builder schemas while retaining saved works | `builder preview-delete-tables`<br>`builder delete-tables` | `preview_builder_table_deletion` | **Restricted.** Permanent deletion requires revision-pinned local administrator confirmation. |
| MIG01 | Supported targets and workspace migration projects | `migration targets`<br>`migration list` | `list_migration_targets`<br>`list_migration_projects` | Implemented |
| MIG02 | Preview and pin ingested sources, analysis selections or Lineage Builder designs | `migration preview`<br>`migration create` | `preview_migration_project`<br>`create_migration_project` | Implemented |
| MIG03 | AI preparation, offline conversion and reconversion, lineage comparison, revision history and line-anchored artifacts | `migration convert`<br>`migration inspect`<br>`jobs status`<br>`jobs cancel` | `start_migration_conversion`<br>`inspect_migration_revision`<br>`get_job_status`<br>`cancel_job` | Implemented |
| MIG04 | Preview edits and ordered SAS drafts. Apply changes, record reviews and lessons, import external evidence | `migration edit-preview`<br>`migration change` | `preview_migration_edit`<br>`update_migration_revision` | Implemented |
| MIG05 | Preview disclosures, dispatch scoped assistance or resumable file-stage jobs, and review staged diffs | `migration ai-preview`<br>`migration ai-request`<br>`migration stage-preview`<br>`migration stage-run`<br>`migration inspect`<br>`jobs status`<br>`jobs cancel` | `preview_migration_ai`<br>`request_migration_ai`<br>`preview_migration_stage`<br>`run_migration_stage`<br>`inspect_migration_revision`<br>`get_job_status`<br>`cancel_job` | Implemented within source and provider policy |
| MIG06 | Export and download draft, reviewed and pilot ZIPs with optional lineage images and workbook | `migration export`<br>`export download` | `export_migration_bundle`<br>`get_export` | Implemented with source checks at export and download |

Artifacts use managed IDs, home/workspace binding, exact source versions, SHA-256 and
bounded base64 reads (at most 16 KiB before encoding and the response budget). Files cap at
64 MiB. Source authorization is checked again on retrieval, including saved exports after
revocation. CLI downloads create a new destination exclusively, verify the assembled hash,
and remove partial downloads if a transfer fails.
Unsupported kind/format pairs fail; no arbitrary file read/write or backup retrieval MCP tool exists.

Settings/profile patches require `expected_revision`; refresh stale state before retrying.
AI requests pin original hash/job and explicit line bounds. Schema/quote failures stay
quarantined. Only validated lineage tasks may merge, always as inferred relationships;
repeat merge is idempotent. A committed merge with failed graph refresh reports retry required.
Synchronous requests have bounded concurrency/timeouts; busy requests refuse without queuing.
After an ambiguous disconnect, inspect saved activity before retrying: provider billing is
not exactly once. Summary pages omit source-bearing details; exact evidence is an explicit,
separately authorized request. Respect `analysis_current`, `complete`, boundaries and cursors.

General cleanup requires a fresh preview, explicit local confirmation and successful full-home
backup. History/staging journals are specialized recovery, not general undo. Restore full-home
archives only into a new destination. The local administrator CLI and the UI can remove shared caches, orphan blobs and application data.
Clearing the running Streamlit memory cache requires the UI. MCP maintenance stays read-only. Reading settings/recoveries never triggers automatic cleanup.
Runtime reset and schema removal remain separate operations.

The checked-in [capability fixture](https://github.com/SahasilAK/GraveTrail/blob/main/tests/fixtures/parity_capabilities.json) is tested against
actual Typer routes/help, MCP schemas and authorization. The [testing guide](TESTING.md)
describes parity checks for transports, the running UI, both real ZIPs and live providers.

## Project AI analysis parity

The shared build service accepts `parser` (default) and independent `ai` extraction.
CLI uses `lineage build`, `lineage preview`, `lineage analysis-report` and `jobs cancel`;
MCP uses `start_lineage_analysis`, `preview_project_analysis`,
`get_project_analysis_report` and `cancel_job`. Preview/report reads stay offline. AI
execution requires source/write/network grants and current origin/reference/privacy
authorization. Detailed source-bearing reports remain source-gated.

Current project routing uses `project_lineage`, separately from the five manual contracts.
Legacy `lineage_review`, hybrid comparison, extra review and execution-window/worker/file
controls are not used for new builds. Token packing, one active request per build, durable
physical-attempt/output reservations, bounded item recovery and atomic partial publication
follow the [same project-analysis policy](AI_ANALYSIS.md) across interfaces.

S06's shared request slots are admission limits rather than per-build parallelism.
S07's persisted workspace character setting supports manual chunk previews; current project
packing uses model token capacity and any explicit profile source-disclosure restriction.
Protocol 5 sends exact source parts/definitions; manual pre-send redaction and retained-body
credential redaction do not sanitize that outgoing project source. See
[disclosure and revocation](SECURE_CONFIGURATION.md#project-ai-disclosure-and-revocation).

Capability A06 covers explicit AI builds, offline preview and paged reports; A07 covers
cooperative cancellation. dbt reports add project/resource inventory and typed dependency
traversal. Accepted AI facts remain inferred and do not establish semantic completeness.

## Migration

CLI and MCP open the same workspace-owned projects and immutable revisions as the Migration
page. Project creation uses the setup preview pin. Guided stages save progress by file and part
and require a fresh disclosure pin before each dispatch. Offline conversion and reconversion run
as local jobs against an expected revision. Edit previews bind patches to a specific revision and
return the pin required to apply the patch. Inspection and export checks are static.
Run dbt and warehouse checks externally, then import their evidence into the pinned revision.
See [MCP migration tools](MCP_INTEGRATION.md#migration-tools) and the [Migration user guide](user-guide/migration.md).
