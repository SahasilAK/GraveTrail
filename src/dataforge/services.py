"""Inventory-to-lineage analysis, transactional materialization and direct usage reports."""
from __future__ import annotations

import json
import logging
import time
import uuid
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from datetime import datetime, timezone
from typing import Any

from dataforge.asset_identity import AssetResolver, asset_label, source_job
from dataforge.configuration import ParsingSettings
from dataforge.graph_image_service import export_graph_image as export_graph_image
from dataforge.models import AssetRef, ParseResult, operation_ids, stable_id
from dataforge.parsers.csv import parse_csv
from dataforge.parsers.sas import parse_sas
from dataforge.parsers.sql import parse_sql
from dataforge.schemas import collect_schemas
from dataforge.store import Store

PARSER_VERSION = "25"
log = logging.getLogger(__name__)


def run_sql_example(store: Store, workspace: str, *, progress=None, cancelled=None):
    """Import the bundled fixture into an empty inventory and build static lineage."""
    from dataforge.ingestion import Importer, Limits
    from dataforge.launcher import application_root

    archive = application_root() / "tests/sample_data/dataforge_sql_lineage_test_project.zip"
    limits = Limits(max_file_bytes=int(store.setting(workspace, "max_file_mb", 20)) * 1024 * 1024,
                    max_files=int(store.setting(workspace, "max_files", 10000)))
    with store.lock:
        if store.files(workspace):
            raise ValueError("Choose a workspace with no imported sources for the SQL example")
        report = Importer(store, workspace, limits=limits).zip(archive.read_bytes(), {".sql"}, sql_dialect="")
        if report.diagnostics or not report.accepted:
            raise ValueError("The example import was incomplete. Review the workspace import limits.")
        source_ids = [source["file_id"] for source in store.files(workspace)]
    analyze(store, workspace, source_ids, progress=progress, cancelled=cancelled)
    asset = next((row for row in store.assets(workspace) if row["name"] == "pub.all_kpis"), None)
    if asset is None:
        raise ValueError("Analysis did not find pub.all_kpis. Review the analysis diagnostics.")
    return {"asset_id": asset["asset_id"], "asset_name": asset["name"], "direction": "upstream",
            "max_depth": 30, "source_count": len(source_ids)}


def analysis_is_current(store: Store, workspace: str) -> bool:
    """Require current publication semantics, files and settings for static and AI runs.

    Historical publications without a recorded parser version require reanalysis.
    AI publications also use this version for normalization and materialization.
    """
    from dataforge.dbt.service import dbt_settings_current
    with store.lock:
        files = store.files(workspace)
        runs = store.rows("SELECT run_id,snapshot,configuration FROM analysis_runs WHERE workspace_id=? AND status='completed' ORDER BY created_at DESC LIMIT 1", [workspace])
        publication = store.rows('SELECT run_id,parser_version FROM column_analysis WHERE workspace_id=?', [workspace])
        if not publication or not runs or any(f['parsing_status'] == 'pending' for f in files):
            return False
        snapshot = json.loads(runs[0]['snapshot'])
        config = ParsingSettings.from_store(store, workspace).model_dump()
        return (publication[0]['run_id'] == runs[0]['run_id']
                and publication[0]['parser_version'] == PARSER_VERSION
                and snapshot.get('parser_version') == PARSER_VERSION
                and snapshot['files'] == {f['relative_path']: f['content_hash'] for f in files}
                and snapshot.get('dialects') == _analysis_dialects(files, config)
                and json.loads(runs[0]['configuration']) == config
                and dbt_settings_current(store, workspace))


def export_lineage_excel(store: Store, workspace: str, asset: str, *, direction: str='upstream', max_paths: int=50, max_depth: int=15,
                         max_relationships: int=2000, collapse_temporary: bool | None=None, include_evidence: bool=False,
                         include_source_text: bool=False) -> tuple[bytes, dict[str, Any]]:
    """Snapshot committed facts and build a bounded, evidence-aware lineage workbook.

    Args:
        store: Workspace store containing committed lineage and source evidence.
        workspace: Workspace identifier to export.
        asset: Exact asset ID at which path traversal starts.
        direction: Upstream or downstream traversal direction.
        max_paths: Maximum number of paths to include.
        max_depth: Maximum relationships per path.
        max_relationships: Maximum total relationships in the report.
        collapse_temporary: Whether eligible temporary assets are contracted.
        include_evidence: Whether to include the offline evidence worksheet.
        include_source_text: Whether to include source excerpts in evidence rows.

    Returns:
        Workbook bytes and metadata, including the selected source versions.

    Raises:
        ValueError: If the selection or export limits are invalid or exceeded."""
    from dataforge.excel_exports import MAX_SECONDS, MAX_TEXT_BYTES, lineage_xlsx
    from dataforge.graph import LineageGraph

    started = time.monotonic()
    if direction not in {'upstream', 'downstream'}:
        raise ValueError('Use upstream/downstream for an Excel path export')
    if any(type(value) is not int or not 1 <= value <= maximum for value, maximum in [
        (max_paths, 500), (max_depth, 30), (max_relationships, 20000)]):
        raise ValueError('Use 1–500 paths, 1–30 depth and 1–20000 relationships')
    if any(type(value) is not bool for value in [include_evidence, include_source_text]) or (
        collapse_temporary is not None and type(collapse_temporary) is not bool
    ):
        raise ValueError('Evidence, source text and temporary-stage options must be booleans')
    if include_source_text and not include_evidence:
        raise ValueError('Source text requires the Evidence sheet')
    with store.transaction():
        workspace_rows = store.rows('SELECT name FROM workspaces WHERE workspace_id=?', [workspace])
        if not workspace_rows:
            raise ValueError('Select an existing workspace')
        counts = store.rows('SELECT count(*) AS n, coalesce(sum(length(name)+length(metadata)),0) AS text_size FROM assets WHERE workspace_id=?', [workspace])[0]
        edge_count = store.rows('SELECT count(*) AS n FROM edges WHERE workspace_id=?', [workspace])[0]['n']
        if counts['n'] > 20000 or edge_count > 100000:
            raise ValueError('Excel graph exceeds 20000 assets or 100000 evidence edges; narrow workspace')
        text_size = store.rows("""SELECT coalesce(sum(length(f.relative_path) + ? * length(s.code)),0) AS n
            FROM edges e JOIN statements s ON e.statement_id=s.statement_id
            JOIN source_files f ON e.file_id=f.file_id WHERE e.workspace_id=?""",
            [int(include_source_text), workspace])[0]['n']
        # UTF-8 can take four bytes per character. Bound input before loading text.
        if (text_size + counts['text_size']) * 4 > MAX_TEXT_BYTES:
            raise ValueError('Excel graph text exceeds input budget; exclude source text or narrow workspace')
        assets = store.rows('SELECT * FROM assets WHERE workspace_id=? ORDER BY asset_id', [workspace])
        if not any(a['asset_id'] == asset for a in assets):
            raise ValueError('Select an existing exact asset ID')
        code = 's.code' if include_source_text else "'' AS code"
        edges = store.rows(f"""SELECT e.*,s.start_line,s.end_line,{code},s.content_hash AS source_hash,f.relative_path
            FROM edges e JOIN statements s ON e.statement_id=s.statement_id
            JOIN source_files f ON e.file_id=f.file_id WHERE e.workspace_id=? ORDER BY e.edge_id""", [workspace])
        confidence = store.setting(workspace, 'min_lineage_confidence', 0.)
        inferred = store.setting(workspace, 'include_inferred', True)
        collapse = store.setting(workspace, 'collapse_temporary', False) if collapse_temporary is None else collapse_temporary
        revisions = store.rows("SELECT run_id FROM analysis_runs WHERE workspace_id=? AND status='completed' ORDER BY created_at DESC LIMIT 1", [workspace])
        current = analysis_is_current(store, workspace)
        diagnostic_count = store.rows("SELECT count(*) AS n FROM diagnostics WHERE workspace_id=? AND severity IN ('warning','error')", [workspace])[0]['n']
        scope = {'workspace': workspace_rows[0]['name'], 'workspace_id': workspace,
            'revision': revisions[0]['run_id'] if revisions else 'unanalysed', 'analysis_current': current,
            'export_time': datetime.now(timezone.utc).isoformat(), 'max_relationships': max_relationships,
            'temporary_policy': 'collapsed' if collapse else 'included',
            'filters': f'minimum confidence {confidence:g}; inferred {"included" if inferred else "excluded"}',
            'warnings': []}
        if not current:
            scope['warnings'].append('Analysis is not current; pending imports/settings changes are not represented.')
        if diagnostic_count:
            scope['warnings'].append(f'{diagnostic_count} stored analysis warnings/errors; unsupported coverage may remain.')
    graph = LineageGraph(assets, edges, confidence, inferred)
    if collapse:
        graph = graph.simplified(keep=[asset], preserve_paths=True, evidence_limit=20000)
    report = graph.path_report(asset, direction, max_paths, max_depth,
        max_relationships=max_relationships, max_evidence=20000, include_code=include_source_text)
    if time.monotonic() - started > MAX_SECONDS:
        raise ValueError('Excel export time limit exceeded; narrow the selection and retry')
    data, metadata = lineage_xlsx(report, graph.nodes, scope, include_evidence=include_evidence,
                                 include_source_text=include_source_text)
    if time.monotonic() - started > MAX_SECONDS:
        raise ValueError('Excel export time limit exceeded; narrow the selection and retry')
    versions = {}
    for path in report['paths']:
        for step in path['steps']:
            for evidence in step['evidence']:
                versions.setdefault(evidence['file_id'], set()).add(evidence['source_hash'])
    for evidence in report.get('boundaries', []):
        if evidence.get('file_id') and evidence.get('source_hash'):
            versions.setdefault(evidence['file_id'], set()).add(evidence['source_hash'])
    metadata['source_versions'] = {fid: sorted(hashes) for fid, hashes in versions.items()}
    return data, metadata


def analyze(store: Store, workspace: str, file_ids: list[str] | None = None, force: bool = False,
            progress: Callable[[float, str], None] | None=None, cancelled: Callable[[], bool] | None=None,
            *, stage: Callable[[float, str], None] | None = None) -> dict[str, Any]:
    """Analyze selected or pending workspace files under the exclusive analysis lock.

    Raises:
        ValueError: If the supplied value violates the operation constraints."""
    from dataforge.ai_analysis_store import active_project_runs
    with store.analysis_lock:
        if active_project_runs(store, workspace):
            raise ValueError('An active AI analysis blocks parser publication')
        return _analyze(store, workspace, file_ids, force, progress, cancelled, stage)


def _analyze(store: Store, workspace: str, file_ids: list[str] | None, force: bool, progress: Callable[[float, str], None] | None,
             cancelled: Callable[[], bool] | None, stage: Callable[[float, str], None] | None) -> dict[str, Any]:
    """Rebuild derived facts atomically while reusing compatible cached parse results.

    A selection reparses selected files and reuses compatible cached analysis for others.
    Previously analyzed files whose cache became incompatible are refreshed to preserve a
    coherent workspace. Newly imported unselected files remain pending.

    Args:
        store: Workspace store for inventory, cache, and transactional facts.
        workspace: Workspace identifier to analyze.
        file_ids: Optional source IDs to select for parsing.
        force: Whether selected files bypass otherwise reusable cached results.
        progress: Optional callback receiving fractional progress and the current path.
        cancelled: Optional callback checked between completed parse jobs.
        stage: Optional callback receiving completed stage fraction and current activity.

    Returns:
        Run ID, parsed/cache counts, duration, and resulting asset and edge counts.

    Raises:
        Exception: If the operation cannot complete."""
    start = time.perf_counter()
    run_id = uuid.uuid4().hex
    with store.lock:
        config = ParsingSettings.from_store(store, workspace).model_dump()
        files = store.files(workspace)
        dbt_settings_snapshot = store.setting(workspace, 'dbt', {})
    store.execute("INSERT INTO analysis_runs(run_id,workspace_id,status,configuration) VALUES (?,?,?,?)",
                  [run_id, workspace, "running", json.dumps(config)])
    analyzed = cached = 0
    results = []
    try:
        from dataforge.dbt.service import is_dbt, prepare_dbt_analysis
        dbt_projects, dbt_counts = prepare_dbt_analysis(store, workspace, file_ids, force, cancelled)
        results.extend(pair for project in dbt_projects for pair in project.file_results)
        if stage:
            stage(1 / 6, "Parsing source files and reusing cached results")
        workers = min(8, max(1, int(store.setting(workspace, "parse_workers", 1))))
        with ThreadPoolExecutor(max_workers=workers) as pool:
            jobs = []
            for metadata in files:
                if is_dbt(metadata):
                    continue
                fid = metadata["file_id"]
                key = _parse_cache_key(metadata, config)
                existing = store.rows("SELECT result FROM parse_cache WHERE cache_key=?", [key])
                selected = file_ids is None or fid in file_ids
                if existing and (not force or not selected):
                    jobs.append((metadata, key, ParseResult.from_dict(json.loads(existing[0]["result"])), None))
                elif selected or metadata["parsing_status"] != "pending":
                    jobs.append((metadata, key, None, pool.submit(_parse_inventory, store, metadata, config)))
            _collect_jobs(store, jobs, results, progress, cancelled)
        analyzed = sum(job[3] is not None for job in jobs) + dbt_counts['analyzed']
        cached = sum(job[3] is None for job in jobs) + dbt_counts['cached']
        restore_manual_ai_results(store, workspace, results, config)
        with store.transaction():
            current_files = store.files(workspace)
            before, current = _source_choices(files), _source_choices(current_files)
            # Replaced bytes stay pending under the existing content-hash check. A source
            # choice can change without a new hash, so guard publication explicitly.
            if (any(before[key] != current[key] for key in before.keys() & current.keys())
                    or ParsingSettings.from_store(store, workspace).model_dump() != config
                    or (dbt_projects and (
                        {m['file_id']: m['content_hash'] for m in current_files if is_dbt(m)}
                        != {m['file_id']: m['content_hash'] for m in files if is_dbt(m)}
                        or store.setting(workspace, 'dbt', {}) != dbt_settings_snapshot))):
                raise ValueError('Inventory changed during analysis or parsing settings changed; previous lineage retained')
            snapshot = _materialize(store, workspace, run_id, results, config, dbt_projects=dbt_projects, stage=stage)
            duration = time.perf_counter() - start
            store.execute("UPDATE analysis_runs SET status='completed',analyzed=?,cached=?,duration=?,snapshot=? WHERE run_id=?",
                          [analyzed, cached, duration, json.dumps(snapshot), run_id])
        return {"run_id": run_id, "analyzed": analyzed, "cached": cached, "duration": duration,
                "assets": len(snapshot["assets"]), "edges": len(snapshot["edges"])}
    except Exception as exc:
        store.execute("UPDATE analysis_runs SET status=?,error=?,duration=? WHERE run_id=?",
                      ["cancelled" if isinstance(exc, InterruptedError) else "failed",
                       type(exc).__name__, time.perf_counter() - start, run_id])
        log.exception("analysis_failed", extra={"run_id": run_id})
        raise


def explicit_source_dialect(metadata: dict[str, Any]) -> str | None:
    """Return the stored SQL source choice, preserving explicit Generic SQL."""
    return json.loads(metadata.get('metadata') or '{}').get('sql_dialect') if metadata['extension'] == '.sql' else None


def source_dialect(metadata: dict[str, Any], config: dict[str, Any]) -> str:
    """Resolve an explicit source choice, then folder, extension, and workspace settings."""
    explicit = explicit_source_dialect(metadata)
    if explicit is not None:
        return explicit
    dialect = config.get("dialect_by_extension", {}).get(metadata["extension"], config.get("dialect", ""))
    for prefix, override in sorted(config.get("dialect_by_folder", {}).items(), key=lambda p: len(p[0])):
        if metadata["relative_path"].startswith(prefix):
            dialect = override
    return dialect


def set_source_dialect(store: Store, workspace: str, file_id: str, sql_dialect: str | None) -> None:
    """Save a SQL file's override and mark it pending reanalysis."""
    from dataforge.dbt.service import is_dbt

    if sql_dialect is not None:
        ParsingSettings(dialect=sql_dialect)
    with store.transaction():
        rows = store.rows('SELECT extension,metadata FROM source_files WHERE workspace_id=? AND file_id=?',
                          [workspace, file_id])
        if not rows or rows[0]['extension'] != '.sql' or is_dbt(rows[0]):
            raise ValueError('Choose a SQL file in this workspace')
        metadata = json.loads(rows[0]['metadata'] or '{}')
        if metadata.get('sql_dialect') == sql_dialect:
            return
        if sql_dialect is None:
            metadata.pop('sql_dialect', None)
        else:
            metadata['sql_dialect'] = sql_dialect
        store.execute("UPDATE source_files SET metadata=?,parsing_status='pending',error_details='' WHERE file_id=?",
                      [json.dumps(metadata), file_id])


def source_inventory_rows(store: Store, workspace: str, query: str = '') -> list[dict[str, Any]]:
    """Build filtered inventory metadata without returning original source text or previews."""
    from dataforge.dbt.service import is_dbt

    fields = ('file_id', 'relative_path', 'extension', 'parsing_status', 'line_count', 'content_hash', 'file_size', 'encoding')
    config = ParsingSettings.from_store(store, workspace).model_dump()
    needle = query.casefold()
    items = []
    for row in store.files(workspace):
        if needle not in (row['relative_path'] + ' ' + row['parsing_status']).casefold():
            continue
        sql = row['extension'] == '.sql' and not is_dbt(row)
        items.append({**{key: row[key] for key in fields},
                      'sql_dialect': source_dialect(row, config) if sql else None,
                      'sql_dialect_override': explicit_source_dialect(row) if sql else None})
    return items


def _source_choices(files: list[dict[str, Any]]) -> dict[tuple[str, str], str | None]:
    return {(f['file_id'], f['content_hash']): explicit_source_dialect(f)
            for f in files if f['extension'] == '.sql'}


def _analysis_dialects(files: list[dict[str, Any]], config: dict[str, Any]) -> dict[str, str]:
    from dataforge.dbt.service import is_dbt

    return {f['relative_path']: source_dialect(f, config) for f in files
            if f['extension'] in {'.sql', '.sas'} and not is_dbt(f)}


def _parse_cache_key(metadata: dict[str, Any], config: dict[str, Any]) -> str:
    dialect = source_dialect(metadata, config) if metadata['extension'] in {'.sql', '.sas'} else ''
    return stable_id(PARSER_VERSION, metadata['content_hash'], metadata['relative_path'],
                     dialect, json.dumps(config, sort_keys=True))


def prepare_analysis_results(store: Store, workspace: str, file_ids: list[str] | None=None, force: bool=False,
                             progress: Callable[[float, str], None] | None=None,
                             cancelled: Callable[[], bool] | None=None) -> tuple[list[tuple[dict[str, Any], ParseResult]], dict[str, Any], dict[str, Any]]:
    """Compatibility preparation for historical publication fixtures and saved facts.

    Protocol-5 execution uses independent file extraction instead. Unselected accepted
    representations remain intact; selected extraction uses a parser-only cache.

    Raises:
        ValueError: If the supplied value violates the operation constraints."""
    from dataforge.ai_analysis_store import accepted_file_ids, load_accepted_file_results

    started = time.perf_counter()
    from dataforge.dbt.service import is_dbt, prepare_dbt_analysis
    dbt_projects, dbt_counts = prepare_dbt_analysis(store, workspace, file_ids, force, cancelled)
    config = ParsingSettings.from_store(store, workspace).model_dump()
    accepted = load_accepted_file_results(store, workspace, config)
    saved_scope = accepted_file_ids(store, workspace)
    if file_ids is not None:
        incompatible = (saved_scope - set(file_ids)) & {m['file_id'] for m in store.files(workspace)} - set(accepted)
        if incompatible:
            raise ValueError('Saved AI facts for unselected files are incompatible; include affected files for reanalysis')
    results, jobs = [pair for project in dbt_projects for pair in project.file_results], []
    with ThreadPoolExecutor(max_workers=min(8, max(1, int(store.setting(workspace, 'parse_workers', 1))))) as pool:
        for metadata in store.files(workspace):
            if is_dbt(metadata):
                continue
            fid = metadata['file_id']
            selected = file_ids is None or fid in file_ids
            if not selected and fid in accepted:
                results.append(accepted[fid])
                continue
            key = _parse_cache_key(metadata, config)
            cached = store.rows('SELECT result FROM parse_cache WHERE cache_key=?', [key])
            if cached and (not force or not selected):
                jobs.append((metadata, key, ParseResult.from_dict(json.loads(cached[0]['result'])), None))
            elif selected or metadata['parsing_status'] != 'pending':
                jobs.append((metadata, key, None, pool.submit(_parse_inventory, store, metadata, config)))
        _collect_jobs(store, jobs, results, progress, cancelled)
    return results, config, {'analyzed': sum(j[3] is not None for j in jobs) + dbt_counts['analyzed'],
        'cached': sum(j[3] is None for j in jobs) + dbt_counts['cached'], 'started': started, 'dbt_projects': dbt_projects}


def retained_publication_results(store, workspace, selected, config, prior_revision):
    """Read unselected saved publication without parsing or restoring superseded AI."""
    from dataforge.ai_analysis_store import load_accepted_file_results
    from dataforge.dbt.persistence import load_committed_dbt_results
    selected = set(selected)
    current_ai = store.rows("SELECT 1 FROM ai_analysis_runs WHERE workspace_id=? AND analysis_run_id=? AND status='committed'",
                           [workspace, prior_revision])
    parsing_config = {k: v for k, v in config.items() if k != 'dbt'}
    accepted = load_accepted_file_results(store, workspace, parsing_config) if current_ai else {}
    dbt = {m['file_id']: parsed for project in load_committed_dbt_results(store, workspace)
           for m, parsed in project.file_results}
    published_ids = {row['file_id'] for row in store.rows('SELECT DISTINCT file_id FROM statements WHERE workspace_id=?', [workspace])}
    result = []
    for metadata in store.files(workspace):
        fid = metadata['file_id']
        if fid in selected or (metadata['parsing_status'] == 'pending' and fid not in published_ids):
            continue
        if fid in accepted:
            result.append(accepted[fid])
            continue
        from dataforge.dbt.service import is_dbt
        if is_dbt(metadata):
            if fid not in dbt:
                raise ValueError('Unselected dbt publication changed; include its project for reanalysis')
            result.append((metadata, dbt[fid]))
            continue
        key = _parse_cache_key(metadata, parsing_config)
        cached = store.rows('SELECT result FROM parse_cache WHERE cache_key=?', [key])
        if not cached:
            raise ValueError('Unselected saved publication is incompatible; include affected files for reanalysis')
        result.append((metadata, ParseResult.from_dict(json.loads(cached[0]['result']))))
    return result


def publish_analysis_results(store: Store, workspace: str, results: list[tuple[dict[str, Any], ParseResult]],
                             config: dict[str, Any], counts: dict[str, Any], *, run_id: str | None=None,
                             progress: Callable[[float, str], None] | None=None,
                             cancelled: Callable[[], bool] | None=None) -> dict[str, Any]:
    """Publish prepared normalized facts; caller owns coordination/CAS transaction.

    Raises:
        InterruptedError: If cancellation interrupts the operation."""
    if cancelled and cancelled():
        raise InterruptedError('Analysis cancelled; previous lineage retained')
    run_id = run_id or uuid.uuid4().hex
    store.execute('INSERT INTO analysis_runs(run_id,workspace_id,status,configuration) VALUES (?,?,?,?)',
                  [run_id, workspace, 'running', json.dumps(config)])
    snapshot = _materialize(store, workspace, run_id, results, config, dbt_projects=counts.get('dbt_projects'))
    duration = time.perf_counter() - counts.get('started', time.perf_counter())
    store.execute("UPDATE analysis_runs SET status='completed',analyzed=?,cached=?,duration=?,snapshot=? WHERE run_id=?",
        [counts.get('analyzed', 0), counts.get('cached', 0), duration, json.dumps(snapshot), run_id])
    return {'run_id': run_id, 'analyzed': counts.get('analyzed', 0), 'cached': counts.get('cached', 0),
            'duration': duration, 'assets': len(snapshot['assets']), 'edges': len(snapshot['edges'])}


def _parse_inventory(store: Store, metadata: dict[str, Any], config: dict[str, Any]) -> ParseResult:
    """Read a pinned inventory snapshot and dispatch it to the matching parser."""
    content = store.snapshot_content(metadata)
    ext = metadata["extension"]
    if ext == ".sql":
        return parse_sql(content, source_dialect(metadata, config))
    if ext == ".sas":
        return parse_sas(content, config["library_mappings"], config["macros"], source_dialect(metadata, config))
    if ext == '.csv':
        return parse_csv(content, metadata["relative_path"], sample_size=config["csv_sample_rows"])
    return ParseResult()


def _collect_jobs(store: Store, jobs: list[tuple[dict[str, Any], str, ParseResult | None, Future[ParseResult] | None]], results: list[tuple[dict[str, Any], ParseResult]], progress: Callable[[float, str], None] | None, cancelled: Callable[[], bool] | None) -> None:
    """Collect parser results, persist cache entries, and report bounded progress.

    Raises:
        InterruptedError: If cancellation interrupts the operation.
        ValueError: If the supplied value violates the operation constraints."""
    for i, (metadata, key, parsed, future) in enumerate(jobs):
        if cancelled and cancelled():
            raise InterruptedError("Analysis cancelled; previous lineage retained")
        if future is not None:
            parsed = future.result()
            if (any(d.severity == 'error' for d in parsed.diagnostics)
                    and store.rows('SELECT 1 FROM statements WHERE file_id=? LIMIT 1', [metadata['file_id']])):
                raise ValueError('Parsing failed; previous committed analysis retained')
            store.execute("INSERT INTO parse_cache VALUES (?,?) ON CONFLICT(cache_key) DO UPDATE SET result=excluded.result",
                          [key, json.dumps(parsed.to_dict())])
        results.append((metadata, parsed))
        if progress:
            progress((i + 1) / max(len(jobs), 1), metadata["relative_path"])


def _materialize(store: Store, workspace: str, run_id: str, results: list[tuple[dict[str, Any], ParseResult]],
                 config: dict[str, Any], *, dbt_projects=None, stage: Callable[[float, str], None] | None = None) -> dict[str, Any]:
    """Resolve parsed facts and replace a workspace's derived records transactionally.

    Raises:
        ValueError: If the supplied value violates the operation constraints."""
    from dataforge.transformations import materialize_columns
    if stage:
        stage(2 / 6, "Resolving source names and reading schemas")
    resolver = AssetResolver(workspace, results, config)
    resolve = resolver.resolve
    registry, aliases = resolver.registry, resolver.aliases

    schemas, query_layouts = collect_schemas(results, workspace, resolver)
    rows = {"assets": [], "statements": [], "operations": [], "operation_assets": [], "edges": [],
            "column_usages": [], "diagnostics": [], "asset_aliases": []}
    if stage:
        stage(3 / 6, "Tracing column inputs and transformations")
    column_rows = materialize_columns(workspace, run_id, results, resolver, schemas, query_layouts, config)
    if stage:
        stage(4 / 6, "Linking tables and attaching source evidence")
    statuses = []
    static_assets, manual_assets = set(), set()
    for metadata, parsed in results:
        fid = metadata["file_id"]
        parsed.metadata["job_id"] = source_job(metadata, config)
        for ref in parsed.assets:
            aid, _ = resolve(ref, metadata, parsed)
            static_assets.add(aid)
            registry[aid][6] = json.dumps({**{k: v for k, v in parsed.metadata.items() if k not in {"job_id", 'dbt_asset_metadata'}},
                                         **json.loads(registry[aid][6])})
        for i, op in enumerate(parsed.operations):
            sid, oid = operation_ids(workspace, metadata, i, op)
            rows["statements"].append([sid, workspace, fid, op.start, op.end, op.code, metadata["content_hash"]])
            rows["operations"].append([oid, workspace, sid, op.kind, op.method,
                min(op.confidence, .8) if op.method == 'ai-project' else op.confidence, json.dumps(op.warnings)])
            inputs = [resolve(s, metadata, parsed, "input") for s in op.sources]
            outputs = [resolve(t, metadata, parsed, "output" if op.method != "llm" else "reference") for t in op.targets]
            (manual_assets if op.method == 'llm' else static_assets).update(aid for aid, _ in [*inputs, *outputs])
            for role, refs in [("input", inputs), ("output", outputs)]:
                for aid, _ in set(refs):
                    rows["operation_assets"].append([workspace, oid, aid, role])
            pairs = op.table_pairs if op.table_pairs is not None else [(s, t) for s in range(len(inputs)) for t in range(len(outputs))]
            for pair in pairs:
                if (len(pair) != 2 or any(type(index) is not int for index in pair)
                        or not 0 <= pair[0] < len(inputs) or not 0 <= pair[1] < len(outputs)):
                    raise ValueError('Invalid accepted table pair')
                source, source_inferred = inputs[pair[0]]
                target, target_inferred = outputs[pair[1]]
                inferred = source_inferred or target_inferred or op.method in {'llm', 'ai-project'}
                eid = stable_id(oid, source, target)
                rows["edges"].append([eid, workspace, source, target, oid, sid, fid, op.kind,
                    op.method, min(op.confidence, .8 if op.method in {'llm', 'ai-project'} else .85) if inferred else op.confidence,
                    "unresolved" if any(registry[a][4] == "unresolved" for a in (source, target)) else "inferred" if inferred else "verified", run_id])
            for j, u in enumerate(op.usages):
                aid, inferred = resolve(AssetRef(u.table, identity=u.table_identity), metadata, parsed)
                schema = schemas.get(aid, {})
                expanded = (registry[aid][4] != "unresolved" and u.column == "*" and u.wildcard_safe and config["expand_wildcards"]
                            and schema.get("schema_status") == "declared")
                columns = [c["name"] for c in schema["columns"]] if expanded else [u.column]
                for column in columns:
                    rows["column_usages"].append([stable_id(oid, str(j), column), workspace, aid, column,
                        u.context + " (schema expansion)" if expanded else u.context, u.alias, u.expression,
                        "unresolved" if registry[aid][4] == "unresolved" or (u.status == 'unresolved' and not expanded) else "inferred" if inferred or expanded or op.method == 'ai-project' else u.status, sid, fid, oid])
        for i, d in enumerate(parsed.diagnostics):
            rows["diagnostics"].append([stable_id(fid, str(i)), workspace, fid, d.line, d.severity, d.message, d.symbol])
        errors = any(d.severity == "error" for d in parsed.diagnostics)
        status = "failed" if errors and not parsed.operations and not parsed.assets else (
            "partial" if any(d.severity != "info" for d in parsed.diagnostics) else "success")
        source_metadata = dict(parsed.metadata)
        explicit = explicit_source_dialect(metadata)
        if explicit is not None:
            source_metadata['sql_dialect'] = explicit
        statuses.append([status, json.dumps(source_metadata), "\n".join(d.message for d in parsed.diagnostics), fid, metadata["content_hash"]])
    for aid, schema in schemas.items():
        if aid in registry and registry[aid][4] != "unresolved":
            registry[aid][6] = json.dumps({**schema, **json.loads(registry[aid][6])})
    for aid in manual_assets - static_assets:
        registry[aid][6] = json.dumps({**json.loads(registry[aid][6]), 'origin': 'ai_inferred'})
    rows["assets"] = list(registry.values())
    rows["asset_aliases"] = list(aliases)
    rows.update(column_rows)
    rows['column_analysis'] = [[workspace, run_id, PARSER_VERSION]]
    if stage:
        stage(5 / 6, "Saving lineage and diagnostics to the workspace")
    for table, values in rows.items():
        store.execute(f"DELETE FROM {table} WHERE workspace_id=?", [workspace])
        if values:
            store.db.executemany(f"INSERT INTO {table} VALUES ({','.join('?' for _ in values[0])})", values)
    if statuses:
        store.db.executemany("UPDATE source_files SET parsing_status=?,metadata=?,error_details=? WHERE file_id=? AND content_hash=?", statuses)
    if dbt_projects is not None:
        from dataforge.dbt.persistence import DBT_CURRENT_TABLES, stage_dbt_rows
        for table in DBT_CURRENT_TABLES:
            store.execute(f'DELETE FROM {table} WHERE workspace_id=?', [workspace])
        for project in dbt_projects:
            from dataforge.dbt.models import DbtSettings
            for table, records in stage_dbt_rows(project, run_id, workspace,
                    DbtSettings.model_validate(store.setting(workspace, 'dbt', {})).model_dump()).items():
                if records:
                    unique = {tuple(row): row for row in records}
                    store.db.executemany(f'INSERT INTO {table} VALUES ({",".join("?" for _ in records[0])})', list(unique.values()))
    from dataforge.ai_analysis_store import refresh_published_support
    refresh_published_support(store, workspace, results)
    return {"assets": [{"asset_id": a[0], "name": a[3], "kind": a[4], "job_id": json.loads(a[6]).get("job_id")} for a in registry.values()],
            "edges": sorted({(e[2], e[3]) for e in rows["edges"]}),
            "files": {m["relative_path"]: m["content_hash"] for m, _ in results},
            "parser_version": PARSER_VERSION, "dialects": _analysis_dialects([m for m, _ in results], config)}


def column_report(store: Store, workspace: str, asset_id: str) -> list[dict]:
    """List direct column usages with source evidence and declared-schema context."""
    rows = store.rows("""SELECT u.*,a.name AS source_table,a.metadata AS schema_metadata,f.file_name,f.relative_path,s.start_line,s.end_line,s.code,s.content_hash AS source_hash,
        o.kind AS operation_type FROM column_usages u JOIN assets a ON u.asset_id=a.asset_id
        JOIN source_files f ON u.file_id=f.file_id JOIN statements s ON u.statement_id=s.statement_id
        JOIN operations o ON u.operation_id=o.operation_id WHERE u.workspace_id=? AND u.asset_id=?
        ORDER BY u.column_name,f.relative_path,s.start_line""", [workspace, asset_id])
    for row in rows:
        metadata = json.loads(row.pop("schema_metadata"))
        row["schema_source"] = "; ".join(f"{e['relative_path']}:{e['start_line']}–{e['end_line']}"
            for e in metadata.get("schema_evidence", [])) if "(schema expansion)" in row["context"] else ""
    return rows


def filter_column_report(rows: list[dict], query: str) -> list[dict]:
    """Match any comma-separated column-name substring, ignoring case."""
    terms = [term.strip().casefold() for term in query.split(',') if term.strip()]
    return [row for row in rows if not terms or any(term in row['column_name'].casefold() for term in terms)]


def column_usage_coverage(store: Store, workspace: str, asset_id: str) -> dict[str, Any]:
    """Establish direct-usage coverage before deriving unused declared columns.

    Diagnostics without reliable asset attribution conservatively affect the workspace.
    Reasons contain no source text, so callers can expose them under summary access.
    """
    with store.lock:
        if not store.rows('SELECT 1 FROM assets WHERE workspace_id=? AND asset_id=?', [workspace, asset_id]):
            raise ValueError('Asset does not exist in this workspace')
        reasons = []
        if not analysis_is_current(store, workspace):
            reasons.append('Analysis is missing or out of date; run Analysis to refresh direct references.')
        versions = store.rows('SELECT parser_version FROM column_analysis WHERE workspace_id=?', [workspace])
        if not versions or versions[0]['parser_version'] != PARSER_VERSION:
            reasons.append('Reanalysis is required for the current parser version.')
        if store.rows("SELECT 1 FROM source_files WHERE workspace_id=? AND parsing_status='failed' LIMIT 1", [workspace]):
            reasons.append('A source failed parsing; direct usage coverage is incomplete.')
        if store.rows("SELECT 1 FROM diagnostics WHERE workspace_id=? AND severity<>'info' LIMIT 1", [workspace]):
            reasons.append('Analysis diagnostics include unresolved references or unsupported syntax.')
        if store.rows("""SELECT 1 FROM column_usages WHERE workspace_id=? AND asset_id=?
                         AND (column_name='*' OR status='unresolved') LIMIT 1""", [workspace, asset_id]):
            reasons.append('Wildcard or unresolved direct references prevent a complete column list.')
        return {'complete': not reasons, 'reasons': reasons}


def column_names(rows: list[dict[str, Any]], metadata: dict[str, Any], *,
                 coverage_complete: bool = False) -> tuple[list[str], list[str] | None]:
    """Return used column names and unused declared columns when coverage is complete."""
    names = {r["column_name"] for r in rows}
    used = sorted(names - {"*"}, key=str.casefold)
    if not coverage_complete or metadata.get("schema_status") != "declared" or "*" in names:
        return used, None
    declared = {c["name"] for c in metadata["columns"]}
    if not names <= declared:
        return used, None
    return used, sorted(declared - names, key=str.casefold)


def compare_runs(first: dict[str, Any], second: dict[str, Any]) -> dict[str, Any]:
    """Compare two stored analysis snapshots by assets, edges, and source file hashes."""
    a, b = json.loads(first["snapshot"]), json.loads(second["snapshot"])
    aset, bset = {asset_label(x) for x in a["assets"]}, {asset_label(x) for x in b["assets"]}
    ae, be = {tuple(e) for e in a["edges"]}, {tuple(e) for e in b["edges"]}
    return {"added_assets": sorted(bset - aset), "removed_assets": sorted(aset - bset),
            "added_edges": sorted(be - ae), "removed_edges": sorted(ae - be),
            "changed_files": sorted(k for k in set(a["files"]) | set(b["files"]) if a["files"].get(k) != b["files"].get(k))}


def restore_manual_ai_results(store: Store, workspace: str, results: list[tuple[dict[str, Any], ParseResult]],
                              config: dict[str, Any]) -> None:
    """Reapply explicit legacy merges without replacing selected project operations."""
    from dataforge.focused_grounding import resource_key, validate_saved_response
    from dataforge.llm import GroundedResponse, focused_evidence_key
    from dataforge.models import Operation

    by_file = {m['file_id']: (m, parsed) for m, parsed in results}
    records = [record for record in store.rows("""SELECT * FROM llm_records WHERE workspace_id=? AND outcome='merged'
        AND task IN ('sas_lineage','sql_lineage','lineage_validation') ORDER BY created_at,record_id""", [workspace])
        if record['file_id'] in by_file and json.loads(record['details']).get('content_hash') ==
        by_file[record['file_id']][0]['content_hash']]
    if not records:
        return
    resolver = AssetResolver(workspace, results, config)
    # Build current static identities rather than using yesterday's publication.
    for metadata, parsed in results:
        for ref in parsed.assets:
            resolver.resolve(ref, metadata, parsed)
        for op in parsed.operations:
            for role, refs in [('input', op.sources), ('output', op.targets)]:
                for ref in refs:
                    resolver.resolve(ref, metadata, parsed, role)
    current_assets = [dict(zip(['asset_id', 'workspace_id', 'name', 'canonical_name', 'kind', 'temporary', 'metadata'], row))
                      for row in resolver.registry.values()]
    for record in records:
        details = json.loads(record["details"])
        metadata, parsed = by_file[record["file_id"]]
        if parsed.metadata.get('source_kind') == 'dbt':
            continue
        if metadata["content_hash"] != details["content_hash"]:
            continue
        if source_dialect(metadata, config) != details.get('dialect', source_dialect({**metadata, 'metadata': '{}'}, config)):
            continue
        if details.get("job_id", "workspace") != source_job(metadata, config):
            continue
        content = store.snapshot_content(metadata)
        try:
            response = GroundedResponse.model_validate(details["result"])
            settings = {**config, 'dialect': source_dialect(metadata, config)}
            grounded, _, _ = validate_saved_response(response, details, workspace,
                {**metadata, 'raw_content': content}, settings, current_assets)
        except ValueError:
            continue
        for c in response.claims:
            refs = grounded['references']
            op = Operation(c.operation, [refs[resource_key(c.source, settings)]], [refs[resource_key(c.target, settings)]],
                c.quote, c.start_line, c.end_line, "llm", min(c.confidence, .8), warnings=[c.explanation],
                evidence_key=focused_evidence_key(c, source_job(metadata, config)))
            if not any(existing.method == 'llm' and existing.evidence_key == op.evidence_key for existing in parsed.operations):
                parsed.operations.append(op)
