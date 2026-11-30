"""Managed, version-bound artifacts with bounded binary retrieval and read-time authorization."""
import base64
import hashlib
import json
import os
import re
import uuid
from itertools import chain
from pathlib import Path
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from dataforge.agent.contracts import AgentError, QueryOptions, compact
from dataforge.cleanup import checked_path
from dataforge.configuration import VisualizationSettings
from dataforge.connections import current_connections
from dataforge.excel_exports import XLSX_MIME
from dataforge.exports import (
    column_trace_csv,
    evidence_versions,
    graph_data,
    graph_html,
    path_rows,
    report_csv,
    report_html,
    source_bundle,
)
from dataforge.graph import LineageGraph
from dataforge.reporting import code_matches, data_dictionary, relationship_impact
from dataforge.services import column_report, filter_column_report, source_inventory_rows
from dataforge.store import Store
from dataforge.transformations import final_column_names, table_column_links, trace_columns

READS = {'artifact_read', 'paths', 'steps', 'graph_view'}
WRITES = {'artifact_create'}
FORMATS = {'graph': {'html', 'json', 'svg', 'png'}, 'paths': {'csv', 'json', 'xlsx'}, 'source-bundle': {'zip'},
           'original-source': {'raw'}, 'inventory': {'csv', 'json'}, 'code-search': {'csv', 'json'},
           'dictionary': {'csv', 'json', 'html'}, 'columns': {'csv', 'json', 'html'},
           'column-lineage': {'csv', 'json'}, 'lineage-steps': {'csv', 'json'},
           'impact': {'csv', 'json', 'html'}, 'run-comparison': {'json'}, 'relationship-impact': {'json'}, 'ai-result': {'json'}}
SOURCE_KINDS = {'graph', 'paths', 'source-bundle', 'original-source', 'code-search', 'columns', 'column-lineage',
                'lineage-steps', 'impact', 'relationship-impact', 'ai-result'}
MAX_BYTES = 64 * 1024 * 1024
MAX_MANIFEST_BYTES = 16 * 1024 * 1024
BLOCK_BYTES = 16384


class Selection(BaseModel):
    """Validate and bound the selection fields accepted by artifact creation."""

    model_config = ConfigDict(extra='forbid', strict=True)
    asset: str = Field(default='', max_length=1024)
    all_assets: bool = False
    column: str = Field(default='', max_length=1024)
    status: Literal['all', 'verified', 'inferred', 'unresolved'] = 'all'
    direction: Literal['upstream', 'downstream', 'combined'] = 'upstream'
    file_id: str = Field(default='', max_length=64)
    content_hash: str = Field(default='', max_length=64)
    file_ids: list[str] = Field(default_factory=list, max_length=500)
    versions: dict[str, str | Annotated[list[str], Field(min_length=1, max_length=500)]] = Field(default_factory=dict, max_length=500)
    query: str = Field(default='', max_length=1024)
    before: str = Field(default='', max_length=64)
    after: str = Field(default='', max_length=64)
    node_id: str = Field(default='', max_length=64)
    edge_source: str = Field(default='', max_length=64)
    edge_target: str = Field(default='', max_length=64)
    record_id: str = Field(default='', max_length=64)
    max_paths: int = Field(default=50, ge=1, le=500)
    include_evidence: bool = False
    include_source_text: bool = False
    scale: Literal[1, 2] = 1
    background: Literal['light', 'dark', 'transparent'] = 'light'
    title: str = Field(default='GraveTrail lineage', max_length=200)
    legend: bool = True


def _directory(store: Store, workspace: str) -> Path:
    """Return the checked artifact directory for a valid workspace identifier."""
    if not re.fullmatch('[a-f0-9]{32}', workspace):
        raise AgentError('not_found', 'Artifact workspace does not exist')
    return checked_path(store.home, 'agent/artifacts/' + workspace)


def write_artifact(
    store: Store,
    workspace: str,
    kind: str,
    format: str,
    data: bytes,
    complete: bool,
    source_versions: dict[str, Any],
    source_required: bool,
) -> dict[str, Any]:
    """Write bounded artifact bytes and a metadata manifest into the managed directory."""
    if len(data) > MAX_BYTES:
        raise AgentError('resource_limit', 'Artifact exceeds 64 MB; narrow the selection')
    directory = _directory(store, workspace)
    directory.mkdir(parents=True, exist_ok=True)
    if sum(1 for _ in directory.iterdir()) >= 2000:
        raise AgentError('resource_limit', 'Managed artifact limit reached')
    aid = uuid.uuid4().hex
    mime = {'json': 'application/json', 'html': 'text/html', 'csv': 'text/csv', 'zip': 'application/zip',
            'raw': 'application/octet-stream', 'xlsx': XLSX_MIME, 'svg': 'image/svg+xml', 'png': 'image/png',
            'yaml': 'application/yaml', 'sql': 'text/plain'}[format]
    metadata = {'artifact_id': aid, 'schema_version': 1, 'workspace_id': workspace,
        'home_id': hashlib.sha256(str(store.home).encode()).hexdigest(), 'kind': kind, 'format': format,
        'mime_type': mime, 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(),
        'complete': complete, 'source_required': source_required, 'source_versions': source_versions}
    manifest_bytes = compact(metadata).encode('utf-8')
    if len(manifest_bytes) > MAX_MANIFEST_BYTES:
        raise AgentError('resource_limit', 'Artifact version manifest exceeds 16 MiB; narrow the selection')
    created = []
    try:
        binary, manifest = directory / (aid + '.bin'), directory / (aid + '.json')
        with binary.open('xb') as stream:
            created.append(binary)
            stream.write(data)
        with manifest.open('xb') as stream:
            created.append(manifest)
            stream.write(manifest_bytes)
    except OSError:
        for path in created:
            path.unlink(missing_ok=True)
        raise
    return {k: v for k, v in metadata.items() if k not in {'home_id', 'source_required', 'source_versions'}}


class ArtifactOperations:
    """Build authorized graph, report, source, and AI-result artifacts."""

    def _artifact_graph(self, w: str, opts: QueryOptions, asset: str, direction: str,
                        *, all_assets: bool = False) -> tuple[str, LineageGraph]:
        """Return the filtered workspace graph or a bounded focus around an exact asset."""
        if all_assets:
            if asset:
                raise AgentError('validation_failed', 'Choose an exact asset or all assets')
            return '', self._graph(w, opts, '')
        selected = self._asset(w, asset)['asset_id']
        graph = self._graph(w, opts, selected)
        return selected, graph.focus(selected, direction, opts.max_depth, opts.max_items)

    def _paths(self, w: str, opts: QueryOptions, asset: str, direction: str = 'upstream', max_paths: int = 50) -> dict[str, Any]:
        """Return paginated lineage paths with graph and depth boundaries."""
        if direction not in {'upstream', 'downstream'} or type(max_paths) is not int or not 1 <= max_paths <= 500:
            raise AgentError('validation_failed', 'Use upstream/downstream and 1–500 paths')
        selected = self._asset(w, asset)['asset_id']
        graph = self._graph(w, opts, selected)
        report = graph.path_report(selected, direction, max_paths, opts.max_depth)
        return self._page(w, opts, ['paths', selected, direction, max_paths], report['paths'],
            analysis_current=self._current(w), boundaries=(['path_limit_depth_cycle_or_graph'] if report['truncated'] else [])
            + (['unresolved'] if report.get('boundaries') else []),
            direction=direction, selected_asset=selected, ordering='logical dependencies; not runtime execution')

    def _steps(self, w: str, opts: QueryOptions, asset: str = '', direction: str = 'upstream',
               all_assets: bool = False) -> dict[str, Any]:
        """Return ordered evidence rows for the focused lineage graph."""
        _, graph = self._artifact_graph(w, opts, asset, direction, all_assets=all_assets)
        return self._page(w, opts, ['steps', asset, direction, all_assets], graph.lineage_rows(), analysis_current=self._current(w),
            boundaries=(['graph_limit_or_depth'] if graph.truncated else []) +
            (['unresolved'] if graph.unresolved_edges else []), ordering='logical dependencies; not runtime execution')

    def _graph_view(
        self,
        w: str,
        opts: QueryOptions,
        asset: str = '',
        direction: str = 'upstream',
        view: str = 'nodes',
        node_id: str = '',
        edge_id: str = '',
        all_assets: bool = False,
    ) -> dict[str, Any]:
        """Return a paginated graph view, including the visible table-column projection."""
        if view not in {'nodes', 'edges', 'tree', 'columns', 'column-links'} or direction not in {'upstream', 'downstream', 'combined'}:
            raise AgentError('validation_failed', 'Use nodes, edges, tree, columns or column-links and a supported direction')
        if all_assets and view == 'tree':
            raise AgentError('validation_failed', 'Choose an exact asset to explore its dependency tree')
        selected, graph = self._artifact_graph(w, opts, asset, direction, all_assets=all_assets)
        data = graph_data(graph, VisualizationSettings.from_store(self.store, w))
        boundaries = (['graph_limit_or_depth'] if graph.truncated else []) + (['unresolved'] if data['boundaries'] else [])
        if view == 'nodes':
            rows = [{k: v for k, v in n.items() if k != 'metadata'} for n in data['nodes'] if not node_id or n['asset_id'] == node_id]
        elif view == 'edges':
            rows = []
            for edge in data['edges']:
                evidence = edge['evidence']
                if node_id and node_id not in {edge['source'], edge['target']}:
                    continue
                if edge_id and not any(e['edge_id'] == edge_id for e in evidence):
                    continue
                row = {**edge, 'evidence': [{k: v for k, v in e.items() if k != 'code'} for e in evidence]}
                if opts.detail_level == 'detailed':
                    self._workspace(w, source=True)
                    row['evidence'] = evidence
                rows.append(row)
        elif view == 'tree':
            import networkx as nx
            traversal = graph.graph.reverse(copy=False) if direction == 'upstream' else (graph.graph.to_undirected(as_view=True) if direction == 'combined' else graph.graph)
            levels = nx.single_source_shortest_path_length(traversal, selected, cutoff=opts.max_depth)
            rows = [{'asset_id': n, 'name': graph.nodes[n]['name'], 'level': level,
                     'neighbors': sorted(traversal.neighbors(n)), 'boundary': 'depth' if level == opts.max_depth else ''}
                    for n, level in sorted(levels.items(), key=lambda x: (x[1], x[0]))]
        else:
            columns = final_column_names(self.store, w, graph.nodes)
            if view == 'columns':
                rows = [{'asset_id': aid, 'name': graph.nodes[aid]['name'], 'declared': entry['declared'], 'column': name}
                        for aid, entry in columns.items() if not node_id or node_id == aid
                        for name in entry['names'] or [None]]
            else:
                rows = []
                for edge, links in zip(data['edges'], table_column_links(self.store, w, graph, columns)):
                    source, target = edge['source'], edge['target']
                    if node_id and node_id not in {source, target}:
                        continue
                    if edge_id and not any(e['edge_id'] == edge_id for e in edge['evidence']):
                        continue
                    rows.extend({'source_asset_id': source, 'target_asset_id': target,
                                 'source_name': graph.nodes[source]['name'], 'target_name': graph.nodes[target]['name'],
                                 **link} for link in links)
            if len(rows) > opts.max_items:
                rows = rows[:opts.max_items]
                boundaries.append('projection_limit')
        return self._page(w, opts, ['graph_view', asset, direction, view, node_id, edge_id, all_assets], rows,
            analysis_current=self._current(w), boundaries=boundaries,
            selected_asset=selected, appearance=data['appearance'])

    def _artifact_create(
        self,
        w: str,
        opts: QueryOptions,
        kind: str,
        format: str,
        selection: dict[str, Any],
    ) -> dict[str, Any]:
        """Create a validated, version-bound artifact in managed workspace storage."""
        if kind == 'backup':
            raise AgentError('requires_local_admin', 'Whole-home backup downloads are local CLI/UI only')
        if format not in FORMATS.get(kind, set()):
            raise AgentError('validation_failed', 'Unsupported artifact kind/format combination')
        selection = Selection.model_validate(selection)
        if selection.all_assets and (selection.asset or selection.file_ids or kind not in {'graph', 'source-bundle', 'lineage-steps'}):
            raise AgentError('validation_failed', 'Choose an exact asset or use all assets for graph, step or source bundle export')
        source_required = kind in SOURCE_KINDS
        if source_required:
            self._workspace(w, write=True, source=True)
        if kind == 'relationship-impact':
            first, second = self._compared_runs(w, selection.before, selection.after)
            impact = relationship_impact(self.store, w, first, second, selection.edge_source, selection.edge_target)
            impact['complete'] = len(impact['items']) <= opts.max_items
            impact['items'] = impact['items'][:opts.max_items]
            data = compact(current_connections().sanitize(impact)).encode()
            return write_artifact(self.store, w, kind, format, data, impact['complete'], {}, source_required)
        if kind == 'graph' and format in {'svg', 'png'}:
            from dataforge.services import export_graph_image

            target = self._asset(w, selection.asset)['asset_id'] if selection.asset else ''
            try:
                data, summary = export_graph_image(self.store, w, target, direction=selection.direction,
                    max_depth=opts.max_depth, max_nodes=opts.max_items, collapse_temporary=opts.collapse_temporary,
                    format=format, options=selection.model_dump(include={'scale', 'background', 'title', 'legend'}))
            except ValueError as exc:
                raise AgentError('resource_limit' if any(s in str(exc) for s in ('limit', 'exceeds', 'budget'))
                                 else 'validation_failed', str(exc)) from None
            artifact = write_artifact(self.store, w, kind, format, data, summary['complete'], {}, source_required)
            return {**artifact, **summary}
        if format == 'xlsx':
            from dataforge.services import export_lineage_excel

            target = self._asset(w, selection.asset)['asset_id']
            try:
                data, summary = export_lineage_excel(self.store, w, target, direction=selection.direction,
                    max_paths=selection.max_paths, max_depth=opts.max_depth, max_relationships=opts.max_items,
                    collapse_temporary=opts.collapse_temporary, include_evidence=selection.include_evidence,
                    include_source_text=selection.include_source_text)
            except ValueError as exc:
                raise AgentError('resource_limit' if 'limit' in str(exc) or 'budget' in str(exc) or '32767' in str(exc)
                                 else 'validation_failed', str(exc)) from None
            versions = summary.pop('source_versions')
            artifact = write_artifact(self.store, w, kind, format, data, summary['complete'], versions, source_required)
            return {**artifact, **summary, 'filename': f'lineage-{w[:8]}.xlsx'}
        versions, complete = {}, self._current(w)
        rows = []
        if kind in {'graph', 'impact', 'lineage-steps'}:
            direction = 'downstream' if kind == 'impact' else selection.direction
            _, graph = self._artifact_graph(w, opts, selection.asset, direction, all_assets=selection.all_assets)
            complete &= not graph.truncated and not graph.unresolved_edges
            versions = evidence_versions(chain(graph.unresolved_edges,
                (e for _, _, attrs in graph.graph.edges(data=True) for e in attrs['evidence'])))
            if kind == 'graph':
                appearance = VisualizationSettings.from_store(self.store, w)
                data = (graph_html(graph, appearance) if format == 'html' else compact(graph_data(graph, appearance))).encode()
            else:
                rows = graph.lineage_rows()
                if kind == 'lineage-steps':
                    data = (report_csv(rows) if format == 'csv' else compact(rows)).encode()
        elif kind == 'paths':
            target = self._asset(w, selection.asset)['asset_id']
            graph = self._graph(w, opts, target)
            report = graph.path_report(target, selection.direction, selection.max_paths, opts.max_depth)
            complete &= report.get('complete', not report['truncated'])
            versions = evidence_versions(chain(report['boundaries'],
                (e for path in report['paths'] for step in path['steps'] for e in step['evidence'])))
            rows = path_rows(report)
            if format == 'json':
                data = compact(report).encode()
        elif kind in {'original-source', 'source-bundle'}:
            file_ids = [selection.file_id] if kind == 'original-source' else selection.file_ids
            edge = (selection.edge_source, selection.edge_target)
            if selection.node_id or any(edge):
                if (kind != 'source-bundle' or file_ids or selection.versions or selection.content_hash
                        or not (selection.asset or selection.all_assets)
                        or (any(edge) and (not all(edge) or selection.node_id))):
                    raise AgentError('validation_failed', 'Select a graph scope and either a node or both relationship endpoints')
            if not file_ids and (selection.asset or selection.all_assets):
                _, graph = self._artifact_graph(w, opts, selection.asset, selection.direction, all_assets=selection.all_assets)
                if all(edge):
                    if not graph.graph.has_edge(*edge):
                        raise AgentError('not_found', 'Relationship is outside the selected graph')
                    evidence = graph.graph.edges[edge]['evidence']
                else:
                    node = selection.node_id
                    if node and node not in graph.nodes:
                        raise AgentError('not_found', 'Node is outside the selected graph')
                    evidence = [e for s, t, attrs in graph.graph.edges(data=True)
                                if not node or node in (s, t) for e in attrs['evidence']]
                    evidence.extend(e for e in graph.unresolved_edges
                                    if not node or node in (e['source_id'], e['target_id']))
                file_ids = sorted({e['file_id'] for e in evidence if e.get('file_id')})
                versions = evidence_versions(evidence)
                complete &= not graph.truncated and not graph.unresolved_edges
            if not file_ids or len(file_ids) > 500 or set(selection.versions) - set(file_ids):
                raise AgentError('validation_failed', 'Select 1–500 authorized source files/versions')
            total = 0
            version_count = 0
            for fid in dict.fromkeys(file_ids):
                self._source_metadata(w, opts, fid)
                selected = selection.versions.get(fid) or selection.content_hash or versions.get(fid) or self.store.file(fid)['content_hash']
                hashes = list(dict.fromkeys(selected)) if isinstance(selected, list) else [selected]
                version_count += len(hashes)
                if version_count > 20000:
                    raise AgentError('resource_limit', 'Source bundle exceeds 20,000 file versions')
                for digest in hashes:
                    self.store.file(fid, digest)
                    path = checked_path(self.store.home, 'blobs/' + digest)
                    total += path.stat().st_size
                    if total > MAX_BYTES or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                        raise AgentError('resource_limit', 'Source bundle exceeds limit or blob integrity failed')
                versions[fid] = hashes if len(hashes) > 1 else hashes[0]
            data = self.store.original(file_ids[0], versions[file_ids[0]]) if kind == 'original-source' else source_bundle(self.store, file_ids, versions)
            if selection.file_ids or kind == 'original-source':
                complete = True
        elif kind == 'inventory':
            rows = source_inventory_rows(self.store, w, selection.query)
        elif kind == 'dictionary':
            rows = data_dictionary(self.store, w, selection.query)
        elif kind == 'columns':
            rows = filter_column_report(column_report(self.store, w, self._asset(w, selection.asset)['asset_id']),
                                        selection.query)
        elif kind == 'column-lineage':
            if not selection.column or selection.direction == 'combined':
                raise AgentError('validation_failed', 'Specify a column and an upstream or downstream direction')
            target = self._asset(w, selection.asset)['asset_id']
            trace = trace_columns(self.store, w, target, selection.column, direction=selection.direction,
                                  depth=opts.max_depth, limit=opts.max_items, status=selection.status, include_source=False)
            complete &= trace['complete']
            versions = evidence_versions(row['evidence'] for row in trace['derivations'] if row.get('evidence'))
            data = (column_trace_csv(trace) if format == 'csv' else compact(trace)).encode()
        elif kind == 'code-search':
            rows = code_matches(self.store, w, selection.query, opts.max_items + 1)
        elif kind == 'run-comparison':
            data = compact(self._runs_compare(w, opts, selection.before, selection.after)).encode()
        else:
            detailed = opts.model_copy(update={'detail_level': 'detailed'})
            data = compact(self._ai_result(w, detailed, selection.record_id)).encode()
        if kind not in {'graph', 'original-source', 'source-bundle', 'run-comparison', 'ai-result', 'column-lineage',
                        'lineage-steps'} and not (kind == 'paths' and format == 'json'):
            complete &= len(rows) <= opts.max_items
            rows = rows[:opts.max_items]
            data = (compact(rows) if format == 'json' else report_csv(rows) if format == 'csv' else report_html(rows)).encode()
        return write_artifact(self.store, w, kind, format, data, complete, versions, source_required)

    def _artifact_read(
        self,
        w: str,
        opts: QueryOptions,
        artifact_id: str,
        offset: int = 0,
        length: int = 16384,
    ) -> dict[str, Any]:
        """Read an authorized artifact segment after checking its manifest and digest."""
        if not re.fullmatch('[a-f0-9]{32}', artifact_id):
            raise AgentError('not_found', 'Artifact does not exist')
        directory = _directory(self.store, w)
        manifest = checked_path(self.store.home, (directory / (artifact_id + '.json')).relative_to(self.store.home))
        if not manifest.is_file() or manifest.stat().st_size > MAX_MANIFEST_BYTES:
            raise AgentError('not_found', 'Artifact does not exist in this workspace')
        metadata = json.loads(manifest.read_text(encoding='utf-8'))
        if metadata['workspace_id'] != w or metadata['home_id'] != hashlib.sha256(str(self.store.home).encode()).hexdigest() or metadata['kind'] == 'backup':
            raise AgentError('forbidden', 'Artifact does not belong to this authorized home/workspace')
        if metadata['source_required']:
            self._workspace(w, source=True)
        if type(offset) is not int or type(length) is not int or not 0 <= offset <= metadata['bytes'] or not 1 <= length <= 16384:
            raise AgentError('validation_failed', 'Use valid byte offset and length1–16384')
        path = checked_path(self.store.home, (directory / (artifact_id + '.bin')).relative_to(self.store.home))
        expected = metadata['bytes']
        digest = metadata['sha256']
        length = min(length, max(1, (opts.max_chars - 400) * 3 // 4), expected - offset)
        with path.open('rb') as stream:
            stat = os.fstat(stream.fileno())
            if stat.st_size != expected or expected > MAX_BYTES:
                raise AgentError('conflict', 'Artifact size changed')
            # Keep hashes for one verified artifact per service. Always verify the bytes being returned.
            key = (path, digest, expected, stat.st_dev, stat.st_ino, stat.st_mtime_ns, stat.st_ctime_ns)
            cached_key, hashes = getattr(self, '_verified_artifact_blocks', (None, ()))
            if cached_key != key:
                whole, hashes = hashlib.sha256(), []
                for _ in range(0, expected, BLOCK_BYTES):
                    block = stream.read(BLOCK_BYTES)
                    whole.update(block)
                    hashes.append(hashlib.sha256(block).digest())
                if whole.hexdigest() != digest:
                    raise AgentError('conflict', 'Artifact integrity failed')
                self._verified_artifact_blocks = (key, hashes)
            first = offset // BLOCK_BYTES
            stream.seek(first * BLOCK_BYTES)
            verified = bytearray()
            for index in range(first, (offset + length + BLOCK_BYTES - 1) // BLOCK_BYTES):
                block = stream.read(BLOCK_BYTES)
                if hashlib.sha256(block).digest() != hashes[index]:
                    raise AgentError('conflict', 'Artifact integrity failed')
                verified.extend(block)
            start = offset % BLOCK_BYTES
            data = verified[start:start + length]
        return {'artifact_id': artifact_id, 'encoding': 'base64', 'offset': offset,
                'data': base64.b64encode(data).decode(), 'next_offset': offset + len(data),
                'bytes': metadata['bytes'], 'sha256': digest, 'complete': offset + len(data) == metadata['bytes'],
                'artifact_complete': metadata['complete']}
