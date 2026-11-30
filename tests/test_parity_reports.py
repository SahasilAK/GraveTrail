import asyncio
import base64
import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from dataforge.agent.contracts import AccessPolicy, AgentError, AgentSettings
from dataforge.agent.mcp_server import create_server
from dataforge.agent.service import AgentService
from dataforge.cli import app
from dataforge.ingestion import Importer
from dataforge.migration import service as migration
from dataforge.services import analyze
from dataforge.store import Store


def test_relationship_impact_uses_historical_graph_and_pinned_migration(tmp_path):
    store = Store(tmp_path)
    w = store.create_workspace('Run impact')
    service = AgentService(store, AccessPolicy(allow_write=True))
    try:
        importer = Importer(store, w)
        code = b'create table stage as select id from raw_a; create view report as select id from stage;'
        importer.files([('pipeline.sql', code)], {'.sql'})
        baseline = analyze(store, w)['run_id']
        ids = {a['name']: a['asset_id'] for a in store.assets(w)}
        snapshot = migration.freeze(store, w, analysis_run=baseline, selection=[store.files(w)[0]['file_id']], warehouse='databricks',
                                    catalog='main', schema='migration')
        project = migration.create_project(store, w, 'Historical models', snapshot)
        migration.convert(store, w, project['id'], project['revision'], plan_only=True)
        importer.files([('pipeline.sql', b'create table stage as select 1 as id;')], {'.sql'})
        newer = analyze(store, w)['run_id']
        updated = migration.freeze(store, w, analysis_run=newer, selection=[store.files(w)[0]['file_id']],
                                   warehouse='databricks', catalog='main', schema='migration')
        current = migration.create_project(store, w, 'Current models', updated)
        migration.convert(store, w, current['id'], current['revision'], plan_only=True)
        options = dict(before=baseline, after=newer, edge_source=ids['raw_a'], edge_target=ids['stage'])
        report = service.call('runs_compare', w, **options)
        assert report['change'] == 'removed' and report['snapshot_run'] == baseline
        assert [(r['name'], r['hops_from_target']) for r in report['items']] == [('stage', 0), ('report', 1)]
        stage, downstream = report['items']
        assert {(m['project_id'], m['model']) for m in stage['migration_outputs']} == {
            (current['id'], 'stage'), (project['id'], 'stage')}
        assert [(m['project_id'], m['model']) for m in downstream['migration_outputs']] == [(project['id'], 'report')]
        added = service.call('runs_compare', w, **{**options, 'before': newer, 'after': baseline})
        assert added['change'] == 'added' and added['items'] == report['items']
        old = json.loads(store.rows("SELECT snapshot FROM analysis_runs WHERE run_id=?", [baseline])[0]['snapshot'])
        for asset in old['assets']:
            asset.pop('asset_id')
        store.execute("UPDATE analysis_runs SET snapshot=? WHERE run_id=?", [json.dumps(old), baseline])
        args = ['--home', str(tmp_path), '--json', 'runs', 'compare', baseline, newer, '-w', w,
                '--edge-source', ids['raw_a'], '--edge-target', ids['stage']]
        cli_result = CliRunner().invoke(app, args)
        assert cli_result.exit_code == 0 and json.loads(cli_result.output)['items'] == report['items']
        server = create_server(service)
        mcp = asyncio.run(server.call_tool('compare_analysis_runs', {'workspace_id': w, **options}))
        assert not mcp.isError and mcp.structuredContent['items'] == report['items']
        export = asyncio.run(server.call_tool('export_report', {'workspace_id': w, 'kind': 'relationship-impact',
                                                              'format': 'json', 'selection': options}))
        assert not export.isError, export
        artifact_id = export.structuredContent['artifact_id']
        body = service.call('artifact_read', w, artifact_id=artifact_id)
        assert json.loads(base64.b64decode(body['data']))['items'] == report['items']
        cli_export = CliRunner().invoke(app, ['--home', str(tmp_path), '--allow-write', '--json', 'export', 'report',
                                             '-w', w, '--kind', 'relationship-impact', '--before', baseline, '--after', newer,
                                             '--edge-source', ids['raw_a'], '--edge-target', ids['stage']])
        assert cli_export.exit_code == 0 and json.loads(cli_export.output)['sha256'] == export.structuredContent['sha256']
        with pytest.raises(AgentError, match='added or removed'):
            service.call('runs_compare', w, **{**options, 'before': newer})
        AgentSettings(allow_source=False).save(store, w)
        with pytest.raises(AgentError, match='Source retrieval'):
            service.call('runs_compare', w, **options)
        with pytest.raises(AgentError, match='Source retrieval'):
            service.call('artifact_read', w, artifact_id=artifact_id)
    finally:
        service.close()
        store.close()


def test_reports_dictionary_schema_history_and_cli(tmp_path: Path) -> None:
    """Verify that reports dictionary schema history and cli.

    Args:
        tmp_path: Temporary directory supplied by pytest.
    """
    store = Store(tmp_path)
    w = store.create_workspace('reports')
    Importer(store, w).files([('q.sql', b'create table raw.a (id integer);\ncreate table mart.x as select id from raw.a;')], {'.sql'})
    first = analyze(store, w)['run_id']
    second = analyze(store, w)['run_id']
    service = AgentService(store)
    try:
        dictionary = service.call('dictionary', w)
        assert any(r['asset'] == 'raw.a' and r['type'] == 'INT' for r in dictionary['items'])
        schema = asyncio.run(create_server(service).call_tool('get_asset_schema', {'workspace_id': w, 'asset': 'raw.a'}))
        assert not schema.isError and schema.structuredContent['columns'][0]['name'] == 'id'
        assert service.call('runs_compare', w, before=first, after=second)['comparison']['added_assets'] == []
        assert service.call('lineage_validate', w)['invalid_count'] == 0
        matches = service.call('search_code', w, query='select', include_matches=True)
        assert matches['items'][0]['line'] == 2
        search_args = ['--home', str(tmp_path), '--json', 'source', 'search', 'select', '-w', w, '--include-matches']
        cli_matches = CliRunner().invoke(app, search_args)
        assert cli_matches.exit_code == 0 and json.loads(cli_matches.output)['items'][0]['line'] == 2
        AgentSettings(allow_source=False).save(store, w)
        denied = CliRunner().invoke(app, search_args)
        assert denied.exit_code == 3 and json.loads(denied.output)['error']['code'] == 'forbidden'
        foreign = store.create_workspace('other')
        with pytest.raises(AgentError):
            service.call('run_get', foreign, run_id=first)
    finally:
        service.close()
        store.close()
    result = CliRunner().invoke(app, ['--home', str(tmp_path), '--json', 'workspace', 'health', '-w', w])
    assert result.exit_code == 0 and json.loads(result.output)['counts']['source_files'] == 1
