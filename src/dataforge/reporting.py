"""Shared stored-fact inventory, history, dictionary, schema and health reports."""
import json
from collections import Counter, defaultdict, deque
from itertools import groupby
from typing import Any

from dataforge.agent.contracts import AgentError, QueryOptions
from dataforge.asset_identity import asset_label
from dataforge.connections import current_connections
from dataforge.graph import LineageGraph
from dataforge.services import compare_runs
from dataforge.store import Store

READS = {'dictionary', 'asset_schema', 'health', 'lineage_validate', 'runs_list', 'run_get',
         'ingestions_list', 'ingestion_get', 'runs_compare', 'source_metadata'}


def _snapshot_assets(store, workspace, run_id, snapshot):
    """Index retained asset identities, including names frozen in older migration pins."""
    assets = {a['asset_id']: a for a in snapshot['assets'] if a.get('asset_id')}
    names = Counter(a['name'] for a in snapshot['assets'])
    if snapshot['assets'] and not assets:
        # Older analysis snapshots can have an exact ID/name map preserved by a migration pin.
        pins = store.rows("""SELECT json_extract(snapshot,'$.original_edges') AS edges,
            json_extract(snapshot,'$.original_edge_labels') AS labels FROM migration_projects
            WHERE workspace_id=? AND json_extract_string(snapshot,'$.analysis_run')=?
            AND json_exists(snapshot,'$.original_edge_labels') LIMIT 1""", [workspace, run_id])
        if pins:
            unique = {a['name']: a for a in snapshot['assets'] if names[a['name']] == 1}
            for pair, labels in zip(json.loads(pins[0]['edges']), json.loads(pins[0]['labels']), strict=True):
                for aid, label in zip(pair, labels, strict=True):
                    if label in unique:
                        assets.setdefault(aid, unique[label])
    return assets, names


def relationship_impact(store, workspace, first, second, source_id, target_id):
    """Trace one changed relationship using the run in which it existed."""
    edge = [source_id, target_id]
    before, after = (json.loads(run['snapshot']) for run in (first, second))
    was, now = edge in before['edges'], edge in after['edges']
    if was == now:
        raise AgentError('validation_failed', 'Select an added or removed relationship from this comparison.')
    snapshot, run_id = (after, second['run_id']) if now else (before, first['run_id'])
    children = defaultdict(set)
    for parent, child in snapshot['edges']:
        children[parent].add(child)
    distances = {target_id: 0}
    queue = deque([target_id])
    while queue:
        parent = queue.popleft()
        for child in children[parent]:
            if child not in distances:
                distances[child] = distances[parent] + 1
                queue.append(child)
    asset_maps = {run['run_id']: _snapshot_assets(store, workspace, run['run_id'], saved)
                  for run, saved in ((first, before), (second, after))}
    by_run = {rid: {assets[k]['name']: k for k in distances if k in assets and names[assets[k]['name']] == 1}
              for rid, (assets, names) in asset_maps.items()}
    assets = asset_maps[run_id][0]
    models = defaultdict(list)
    from dataforge.migration import engine, service
    projects = store.rows("""SELECT project_id,name,revision_id FROM migration_projects
        WHERE workspace_id=? AND json_extract_string(snapshot,'$.analysis_run') IN (?,?) ORDER BY name,project_id""",
        [workspace, first['run_id'], second['run_id']])
    for project in projects:
        pinned, revision = service.load(store, workspace, project['project_id'], project['revision_id'])
        project_run = pinned['snapshot']['analysis_run']
        by_name = by_run[project_run]
        plan = revision.get('plan') or {}
        regions = {r['id']: r['source'] for r in plan.get('regions', [])}
        known = pinned['snapshot'].get('known_outputs', {})
        for model, out in sorted(plan.get('outputs', {}).items()):
            confirmed = known.get(regions[out['region']], ())
            name = out['name'] if out['name'] in confirmed else engine.source_relation(out['name'], out['kind'])
            if name in by_name and name in confirmed and not out.get('excluded'):
                models[by_name[name]].append({'project': project['name'], 'project_id': project['project_id'],
                                              'revision': project['revision_id'], 'analysis_run': project_run, 'model': model})
    items = [{'asset_id': k, 'name': asset_label(assets[k]) if k in assets else None, 'hops_from_target': distances[k],
              'migration_outputs': models[k]} for k in sorted(distances, key=lambda k: (distances[k], k))]
    return {'change': 'added' if now else 'removed', 'snapshot_run': run_id, 'source_id': source_id,
            'target_id': target_id, 'unlabelled_assets': len(distances.keys() - assets.keys()), 'items': items}


def data_dictionary(store: Store, workspace: str, query: str = '') -> list[dict[str, str]]:
    """Build a workspace data dictionary from stored schema and usage facts.

    Args:
        store: Workspace store containing asset metadata and column usage.
        workspace: Workspace identifier whose assets to inspect.
        query: Optional case-insensitive asset-name filter.

    Returns:
        Dictionary rows containing asset, column, type, and provenance fields.
    """
    rows = []
    term = query.casefold()
    assets = [(asset, json.loads(asset['metadata'])) for asset in store.assets(workspace)
              if term in asset['name'].casefold()]
    missing = [asset['asset_id'] for asset, metadata in assets if not metadata.get('columns')]
    by_asset = defaultdict(list)
    if missing:
        references = store.rows("""SELECT DISTINCT asset_id,column_name FROM column_usages
            WHERE workspace_id=? AND asset_id IN (SELECT unnest(?::VARCHAR[])) ORDER BY asset_id,column_name""",
            [workspace, missing])
        for reference in references:
            by_asset[reference['asset_id']].append(reference['column_name'])
    for asset, metadata in assets:
        columns = metadata.get('columns', [])
        if columns:
            provenance = {'dbt_catalog': 'Imported dbt catalog', 'seed_header': 'Imported CSV seed header'}.get(
                metadata.get('schema_origin'),
                'SQL DDL declaration' if metadata.get('schema_status') == 'declared' else 'CSV header / sampled type')
            rows.extend({'asset': asset['name'], 'column': c['name'], 'type': c['type'], 'provenance': provenance} for c in columns)
        else:
            usages = by_asset[asset['asset_id']]
            rows.extend({'asset': asset['name'], 'column': column, 'type': 'unknown',
                         'provenance': 'direct code reference; incomplete schema'} for column in usages)
            if not usages:
                rows.append({'asset': asset['name'], 'column': 'unknown', 'type': 'unknown', 'provenance': 'table reference only'})
    return rows


def workspace_health(store: Store, workspace: str, graph: LineageGraph | None = None,
                     limit: int = 50) -> dict[str, Any]:
    """Summarize stored workspace counts, parsing status, graph hotspots, and cycles.

    Args:
        store: Workspace store containing source, asset, edge, and diagnostic facts.
        workspace: Workspace identifier to summarize.
        graph: Optional lineage graph to reuse for the report.
        limit: Maximum number of hotspots and cycles to include.

    Returns:
        Health counts, parsing status, bounded graph findings, and truncation status.
    """
    graph = graph or LineageGraph(store.assets(workspace), store.edges(workspace),
        store.setting(workspace, 'min_lineage_confidence', 0.), store.setting(workspace, 'include_inferred', True))
    files = store.files(workspace)
    hotspots = sorted([{'asset_id': n, 'name': a['name'], 'connections': graph.graph.degree(n),
                        'downstream': graph.graph.out_degree(n)} for n, a in graph.nodes(data=True)],
                       key=lambda x: (-x['connections'], x['name'], x['asset_id']))
    cycles = graph.cycles()
    totals = store.rows("""SELECT (SELECT count(*) FROM edges WHERE workspace_id=?) AS edges,
                          (SELECT count(*) FROM diagnostics WHERE workspace_id=?) AS diagnostics""",
                        [workspace, workspace])[0]
    return {'counts': {'source_files': len(files), 'assets': len(graph.nodes), **totals,
            'isolated': sum(graph.graph.degree(n) == 0 for n in graph.nodes),
            'temporary': sum(a['temporary'] for _, a in graph.nodes(data=True)), 'cyclic_groups': len(cycles)},
            'parsing_status': dict(Counter(f['parsing_status'] for f in files)), 'hotspots': hotspots[:limit],
            'cycles': cycles[:limit], 'unresolved_support_count': len(graph.unresolved_edges),
            'complete': not graph.unresolved_edges and not graph.truncated and len(hotspots) <= limit and len(cycles) <= limit,
            'truncated': graph.truncated or len(hotspots) > limit or len(cycles) > limit}


def validate_lineage_evidence(store: Store, workspace: str) -> dict[str, Any]:
    """Check that stored lineage edges still match their original source evidence.

    Args:
        store: Workspace store containing edges and original source files.
        workspace: Workspace identifier whose stored edges to check.

    Returns:
        Check counts, invalid edge details, and the scope of the integrity check.
    """
    invalid = []
    edges = store.edges(workspace)
    def version(edge):
        return edge['file_id'], edge['source_hash'] or ''

    edges.sort(key=version)
    for (fid, digest), group in groupby(edges, version):
        try:
            source = store.file(fid, digest)
            lines = source['raw_content'].splitlines(keepends=True)
        except (ValueError, OSError):
            lines = []
        for edge in group:
            valid = (bool(edge['code']) and 1 <= edge['start_line'] <= edge['end_line'] <= len(lines)
                     and 0 <= edge['confidence'] <= 1
                     and edge['code'].strip() in ''.join(lines[edge['start_line'] - 1:edge['end_line']]))
            if not valid:
                invalid.append({'edge_id': edge['edge_id'], 'file_id': fid, 'reason': 'missing_or_invalid_original_evidence'})
    from dataforge.dbt.evidence import validate_dbt_evidence
    dbt = validate_dbt_evidence(store, workspace)
    invalid.extend(dbt['invalid'])
    return {'checked': len(edges) + dbt['checked'], 'invalid_count': len(invalid), 'invalid': invalid,
            'meaning': 'Stored evidence integrity only; no reparsing, repair or runtime correctness claim'}


def code_matches(store: Store, workspace: str, query: str, limit: int = 1000, *,
                 file_id: str = '', content_hash: str = '') -> list[dict[str, Any]]:
    """Find case-insensitive matches across code files or one exact source version.

    Args:
        store: Workspace store containing imported source files.
        workspace: Workspace identifier whose sources to search.
        query: Literal text to search for.
        limit: Maximum number of matching lines to return.
        file_id: Optional workspace file to search, including CSV.
        content_hash: Optional retained version of that file.

    Returns:
        Matching source locations and their content hashes.

    Raises:
        AgentError: If the query is empty or exceeds 1024 characters.
    """
    if not query or len(query) > 1024:
        raise AgentError('validation_failed', 'Literal code query requires 1–1024 characters')
    if content_hash and not file_id:
        raise AgentError('invalid_argument', 'Select a file_id when specifying a content hash')
    if file_id:
        if not store.rows('SELECT 1 FROM source_files WHERE workspace_id=? AND file_id=?', [workspace, file_id]):
            raise AgentError('not_found', 'File does not exist in this workspace')
        try:
            sources = [store.file(file_id, content_hash or None)]
        except ValueError:
            raise AgentError('not_found', 'Source version is unavailable in this workspace') from None
    else:
        sources = (store.file(entry['file_id'], entry['content_hash']) for entry in store.files(workspace)
                   if entry['extension'] != '.csv')
    rows = []
    term = query.casefold()
    for source in sources:
        for line, text in enumerate(source['raw_content'].splitlines(), 1):
            if term in text.casefold():
                rows.append({'file_id': source['file_id'], 'path': source['relative_path'], 'line': line, 'code': text,
                             'content_hash': source['content_hash']})
                if len(rows) >= limit:
                    return rows
    return rows


class ReportOperations:
    """Provide agent report operations over persisted workspace facts."""

    def _dictionary(self, w: str, opts: QueryOptions, query: str = '') -> dict[str, Any]:
        """Return a paginated data dictionary for a workspace.

        Args:
            w: Workspace identifier.
            opts: Validated pagination and detail options.
            query: Optional case-insensitive asset-name filter.

        Returns:
            Paginated dictionary result and current-analysis status.
        """
        return self._page(w, opts, ['dictionary', query], data_dictionary(self.store, w, query), analysis_current=self._current(w))

    def _health(self, w: str, opts: QueryOptions) -> dict[str, Any]:
        """Return a bounded workspace health summary.

        Args:
            w: Workspace identifier.
            opts: Validated pagination and detail options.

        Returns:
            Workspace health counts, hotspots, cycles, and completeness status.
        """
        graph = self._graph(w, opts, '')
        result = workspace_health(self.store, w, graph, min(opts.limit, opts.max_items))
        return {**result, 'analysis_current': self._current(w),
                'complete': self._current(w) and result['complete'] and not result['truncated']}

    def _asset_schema(self, w: str, opts: QueryOptions, asset: str) -> dict[str, Any]:
        """Return stored schema metadata and optional original evidence for an asset.

        Args:
            w: Workspace identifier.
            opts: Validated detail options that control source evidence inclusion.
            asset: Asset identifier or name accepted by the service resolver.

        Returns:
            Stored column metadata, schema evidence, and completeness information.
        """
        selected = self._asset(w, asset)
        metadata = json.loads(selected['metadata'])
        evidence = metadata.get('schema_evidence', [])
        if opts.detail_level == 'detailed':
            self._workspace(w, source=True)
            evidence = [{**e, 'original': self._statement(w, e['statement_id'])} for e in evidence]
        return {'asset_id': selected['asset_id'], 'columns': metadata.get('columns', []),
                'schema_status': metadata.get('schema_status', 'sampled' if selected['kind'] == 'csv' else 'unknown'),
                'evidence': evidence, 'analysis_current': self._current(w), 'complete': self._current(w),
                'warning': 'Declared/sample metadata is not a verified live database schema'}

    def _lineage_validate(self, w: str, opts: QueryOptions) -> dict[str, Any]:
        """Return paginated integrity findings for stored lineage evidence.

        Args:
            w: Workspace identifier.
            opts: Validated pagination and detail options.

        Returns:
            Paginated invalid-edge findings and integrity-check metadata.
        """
        result = validate_lineage_evidence(self.store, w)
        invalid = result.pop('invalid')
        return self._page(w, opts, 'lineage_validate', invalid, **result, analysis_current=self._current(w))

    def _runs_list(self, w: str, opts: QueryOptions) -> dict[str, Any]:
        """Return recent analysis runs for a workspace.

        Args:
            w: Workspace identifier.
            opts: Validated pagination and detail options.

        Returns:
            Paginated analysis run records and current-analysis status.
        """
        rows = self.store.rows('SELECT run_id,status,analyzed,cached,duration,created_at FROM analysis_runs WHERE workspace_id=? ORDER BY created_at DESC,run_id', [w])
        return self._page(w, opts, 'runs', rows, analysis_current=self._current(w))

    def _run_get(self, w: str, opts: QueryOptions, run_id: str) -> dict[str, Any]:
        """Return one analysis run belonging to the workspace.

        Args:
            w: Workspace identifier.
            opts: Validated operation options.
            run_id: Analysis run identifier.

        Returns:
            The run record and whether the current analysis matches it.

        Raises:
            AgentError: If the run does not exist in this workspace.
        """
        rows = self.store.rows('SELECT * FROM analysis_runs WHERE workspace_id=? AND run_id=?', [w, run_id])
        if not rows:
            raise AgentError('not_found', 'Analysis run does not exist in this workspace')
        return {'run': rows[0], 'analysis_current': self._current(w), 'complete': True}

    def _ingestions_list(self, w: str, opts: QueryOptions) -> dict[str, Any]:
        """Return recent ingestion records for a workspace.

        Args:
            w: Workspace identifier.
            opts: Validated pagination and detail options.

        Returns:
            Paginated ingestion records.
        """
        rows = self.store.rows('SELECT ingestion_id,created_at,report FROM ingestion_runs WHERE workspace_id=? ORDER BY created_at DESC,ingestion_id', [w])
        return self._page(w, opts, 'ingestions', rows)

    def _ingestion_get(self, w: str, opts: QueryOptions, ingestion_id: str) -> dict[str, Any]:
        """Return one ingestion record belonging to the workspace.

        Args:
            w: Workspace identifier.
            opts: Validated operation options.
            ingestion_id: Ingestion record identifier.

        Returns:
            The ingestion record.

        Raises:
            AgentError: If the ingestion does not exist in this workspace.
        """
        rows = self.store.rows('SELECT ingestion_id,created_at,report FROM ingestion_runs WHERE workspace_id=? AND ingestion_id=?', [w, ingestion_id])
        if not rows:
            raise AgentError('not_found', 'Ingestion does not exist in this workspace')
        return {'ingestion': rows[0], 'complete': True}

    def _runs_compare(self, w: str, opts: QueryOptions, before: str, after: str,
                      edge_source: str = '', edge_target: str = '') -> dict[str, Any]:
        """Compare two completed analysis runs.

        Args:
            w: Workspace identifier owning both runs.
            opts: Validated operation options.
            before: Earlier analysis run identifier.
            after: Later analysis run identifier.
            edge_source: Source asset ID of a changed relationship to trace.
            edge_target: Target asset ID of that relationship.

        Returns:
            The run identifiers, comparison, and completeness status.

        Raises:
            AgentError: If either run is not completed.
        """
        first, second = self._compared_runs(w, before, after)
        if edge_source or edge_target:
            self._workspace(w, source=True)
            impact = relationship_impact(self.store, w, first, second, edge_source, edge_target)
            items = current_connections().sanitize(impact.pop('items'))
            return self._page(w, opts, ['relationship_impact', before, after, edge_source, edge_target], items,
                              before=before, after=after, **impact)
        return {'before': before, 'after': after, 'comparison': compare_runs(first, second), 'complete': True}

    def _compared_runs(self, w: str, before: str, after: str) -> tuple[dict, dict]:
        rows = self.store.rows("""SELECT run_id,status,snapshot FROM analysis_runs
                                WHERE workspace_id=? AND run_id IN (?,?)""", [w, before, after])
        runs = {r['run_id']: r for r in rows}
        if before not in runs or after not in runs:
            raise AgentError('not_found', 'Analysis run does not exist in this workspace')
        first, second = runs[before], runs[after]
        if first['status'] != 'completed' or second['status'] != 'completed':
            raise AgentError('validation_failed', 'Compare completed analysis runs only')
        return first, second

    def _source_metadata(self, w: str, opts: QueryOptions, file_id: str) -> dict[str, Any]:
        """Return safe metadata for one source file, omitting previews in summary mode.

        Args:
            w: Workspace identifier owning the source.
            opts: Validated detail options controlling preview inclusion.
            file_id: Source file identifier.

        Returns:
            Source metadata and current-analysis status.

        Raises:
            AgentError: If the source file does not exist in this workspace.
        """
        files = [f for f in self.store.files(w) if f['file_id'] == file_id]
        if not files:
            raise AgentError('not_found', 'Source does not exist in this workspace')
        fields = ('file_id', 'relative_path', 'extension', 'encoding', 'file_size', 'metadata', 'line_count', 'content_hash', 'parsing_status', 'error_details')
        result = {key: files[0][key] for key in fields}
        metadata = json.loads(result['metadata'])
        if opts.detail_level != 'detailed':
            metadata.pop('preview', None)
        result['metadata'] = metadata
        return {**result, 'analysis_current': self._current(w)}
