#!/usr/bin/env python3
"""Isolated tests of the real host helper and its embedded Hermes worker.
No Docker daemon, plugin network, credentials, or runtime install is required.
"""
import contextlib
import copy
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import Mock, patch
import yaml

ROOT = Path(__file__).resolve().parents[1]
path = ROOT / 'stack/managed-plugins.py'
spec = importlib.util.spec_from_file_location('lv_managed_plugins', path)
host = importlib.util.module_from_spec(spec)
spec.loader.exec_module(host)
worker = types.ModuleType('lv_managed_plugins_worker')
exec(compile(host.WORKER, 'managed_plugin_worker', 'exec'), worker.__dict__)
OLD = '7dd3702933d5' + 'a' * 28
NEW = 'b36280b3f83aa12b53b81b04dd66c95a4e7a2143'
OFFICIAL = 'https://github.com/plastic-labs/honcho'


def response(status, changed=False, reason='test'):
    return dict(status=status, changed=changed, reason=reason)


class WorkerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name)
        self.target = self.home / 'plugins/honcho'
        self.target.mkdir(parents=True)
        self.metadata = self.target.parent / '.install-metadata.json'
        self.cfg = {'memory': {'provider': 'honcho'}, 'plugins': {'disabled': []}}
        self.hc = {'baseUrl': 'http://honcho-api:8000', 'hosts': {'hermes': {'enabled': True}}}
        self.record = {'pinned': True, 'revision': OLD, 'source': OFFICIAL + '#hermes-plugin-honcho',
                       'catalog': {'name': 'honcho', 'repo': OFFICIAL, 'pin': OLD, 'sha': OLD}}
        self.save()
        self.cache = self.home / 'catalog-cache.json'
        self.entry = types.SimpleNamespace(repo=OFFICIAL, subdir='hermes-plugin-honcho', sha=NEW, requires_hermes='')
        self.calls = []
        def fresh(*, force):
            self.assertTrue(force)
            self.cache.write_text('{}')
            return {'entries': []}
        def update(name, *, accept_capabilities, force, unattended):
            self.calls.append((name, accept_capabilities, force, unattended))
            if self.result.get('ok') and self.publish:
                self.record['revision'] = NEW
                self.record['catalog'].update(sha=NEW, pin=NEW)
                self.save()
            return self.result
        self.result = {'ok': True, 'sha': NEW, 'unchanged': False, 'gateway_reloaded': True, 'activation': {'name': 'honcho', 'key': 'honcho', 'activated_now': {}, 'deferred': {}}}
        self.publish = True
        cli = types.ModuleType('hermes_cli')
        catalog = types.ModuleType('hermes_cli.plugin_catalog')
        catalog._live_cache_path = lambda: self.cache
        catalog.fetch_live_catalog = fresh
        catalog.get_live_catalog_entry = lambda name: self.entry
        catalog.find_removed = lambda name: None
        cli.plugin_catalog = catalog
        const = types.ModuleType('hermes_constants'); const.get_hermes_home = lambda: self.home
        manifest = types.ModuleType('hermes_cli.plugins_manifest'); manifest.requires_hermes_error = lambda _: None
        auto = types.ModuleType('hermes_cli.plugins_auto_update'); auto.plugin_update_lock = lambda _: contextlib.nullcontext(); auto.HeldWithRef = type('HeldWithRef', (Exception,), {})
        upd = types.ModuleType('hermes_cli.plugins_cmd_update'); upd.dashboard_update_user_plugin = update
        self.catalog, self.manifest, self.upd = catalog, manifest, upd
        self.modules = patch.dict(sys.modules, {'hermes_yaml': yaml, 'hermes_cli': cli, 'hermes_cli.plugin_catalog': catalog,
            'hermes_constants': const, 'hermes_cli.plugins_manifest': manifest,
            'hermes_cli.plugins_auto_update': auto, 'hermes_cli.plugins_cmd_update': upd})
        self.modules.start(); self.addCleanup(self.modules.stop)

    def save(self):
        (self.home/'config.yaml').write_text(yaml.safe_dump(self.cfg))
        (self.home/'honcho.json').write_text(json.dumps(self.hc))
        self.metadata.write_text(json.dumps({'honcho': self.record, 'unrelated': {'revision': 'user-plugin'}}))

    def test_audited_update_available(self):
        self.assertEqual(worker.maintain(self.home, 'default', False)['status'], 'available')
        self.assertEqual(self.calls, [])

    def test_current_pin_no_mutation(self):
        self.entry.sha = OLD
        self.assertEqual(worker.maintain(self.home, 'default', True)['status'], 'current')
        self.assertEqual(self.calls, [])

    def test_targeted_update_uses_unattended_transaction(self):
        r = worker.maintain(self.home, 'default', True)
        self.assertEqual(r['status'], 'updated'); self.assertTrue(r['changed'])
        self.assertEqual(self.calls, [('honcho', False, False, True)])
        self.assertEqual(json.loads(self.metadata.read_text())['unrelated'], {'revision':'user-plugin'})
        self.assertEqual(worker.decision(self.home, 'default')[2][1], NEW)

    def test_explicit_ref_hold(self):
        self.record['catalog']['pin'] = ''; self.save()
        self.assertEqual(worker.maintain(self.home, 'default', True)['status'], 'preserved')
        self.assertFalse(self.calls)

    def test_disabled(self):
        self.cfg['plugins']['disabled'] = ['honcho']; self.save()
        self.assertEqual(worker.maintain(self.home, 'default', True)['status'], 'preserved')
        self.assertFalse(self.calls)

    def test_custom_source(self):
        self.record['source'] = 'https://github.com/user/custom#hermes-plugin-honcho'; self.save()
        self.assertEqual(worker.maintain(self.home, 'default', True)['status'], 'preserved')

    def test_wrong_subdir(self):
        self.record['source'] = OFFICIAL + '#user-other'; self.save()
        self.assertEqual(worker.maintain(self.home, 'default', True)['status'], 'preserved')

    def test_custom_endpoint(self):
        self.hc['baseUrl'] = 'https://custom.example'; self.save()
        self.assertEqual(worker.maintain(self.home, 'default', True)['status'], 'preserved')

    def test_other_provider(self):
        self.cfg['memory']['provider'] = 'custom'; self.save()
        self.assertEqual(worker.maintain(self.home, 'default', True)['status'], 'preserved')

    def test_missing_plugin(self):
        self.target.rmdir()
        self.assertEqual(worker.maintain(self.home, 'default', True)['status'], 'deferred')
        self.assertFalse(self.calls)

    def test_manual_plugin(self):
        self.metadata.unlink()
        self.assertEqual(worker.maintain(self.home, 'default', True)['status'], 'preserved')

    def test_linked_plugin_preserved(self):
        self.target.rmdir(); other=self.home/'custom'; other.mkdir(); self.target.symlink_to(other, target_is_directory=True)
        self.assertEqual(worker.maintain(self.home, 'default', True)['status'], 'preserved')

    def test_profile_specific_host(self):
        self.hc['hosts'] = {'hermes.assistant': {'enabled': True}}; self.save()
        self.assertEqual(worker.maintain(self.home, 'assistant', False)['status'], 'available')
        self.assertEqual(worker.maintain(self.home, 'default', False)['status'], 'deferred')

    def test_schema2_normalized_profile_host(self):
        self.hc = {'hosts': {'hermes_assistant': {'schemaVersion': 2, 'enabled': True, 'baseUrl':'http://honcho-api:8000','peerName':'unchanged','aiPeer':'assistant','workspace':'custom-workspace'}}}
        self.save()
        before = (self.home/'honcho.json').read_bytes()
        self.assertEqual(worker.maintain(self.home,'assistant',False)['status'],'available')
        self.assertEqual((self.home/'honcho.json').read_bytes(),before)

    def test_conflicting_aliases_defer(self):
        self.hc['hosts']={'hermes.assistant':{'enabled':True},'hermes_assistant':{'enabled':True}}
        self.save()
        self.assertEqual(worker.maintain(self.home,'assistant',True)['status'],'deferred')
        self.assertFalse(self.calls)

    def test_schema2_does_not_inherit_root_endpoint(self):
        self.hc['hosts']={'hermes_assistant':{'schemaVersion':2,'enabled':True}}
        self.save()
        self.assertEqual(worker.maintain(self.home,'assistant',True)['status'],'deferred')
        self.assertFalse(self.calls)

    def test_explicit_host_override_preserved(self):
        (self.home/'.env').write_text('HERMES_HONCHO_HOST=custom-host\n')
        self.assertEqual(worker.maintain(self.home,'default',True)['status'],'preserved')
        self.assertFalse(self.calls)

    def test_disabled_host_is_explicit_exclusion(self):
        self.hc['hosts']['hermes']['enabled']=False; self.save()
        result=worker.verify_existing_activation(self.home,'default')
        self.assertEqual(result['status'],'preserved'); self.assertTrue(result['activation_excluded'])

    def test_stale_catalog_not_current(self):
        self.cache.write_text('{}')
        self.catalog.fetch_live_catalog=lambda **_: {'entries': []}
        with self.assertRaises(worker.Deferred): worker.maintain(self.home, 'default', False)
        self.assertFalse(self.calls)

    def test_incompatible(self):
        self.entry.requires_hermes='>=999'
        self.manifest.requires_hermes_error=lambda _: 'incompatible'
        with self.assertRaises(worker.Deferred): worker.maintain(self.home, 'default', True)
        self.assertFalse(self.calls)

    def test_catalog_source_changed(self):
        self.entry.repo='https://github.com/user/untrusted'
        with self.assertRaises(worker.Deferred): worker.maintain(self.home, 'default', True)
        self.assertFalse(self.calls)

    def test_removed_catalog_entry(self):
        self.catalog.find_removed=lambda _: True
        with self.assertRaises(worker.Deferred): worker.maintain(self.home, 'default', True)

    def test_consent_and_scan_refusal(self):
        for field in ('consent_required','scan_blocked','held'):
            self.result={'ok': False, field:True}; self.publish=False
            r=worker.maintain(self.home,'default',True)
            self.assertEqual(r['status'], 'review' if field == 'consent_required' else 'deferred')
            self.assertFalse(r['changed']); self.assertTrue(r['no_change'])
            self.assertEqual(self.record['revision'],OLD)

    def test_exact_reported_dependency_refusal(self):
        self.result = {'ok': False, 'error': 'The update declares new Python dependencies (honcho-ai>=2.5.0,<3); run `hermes plugins update honcho` in a terminal to review them.'}
        self.publish = False
        result = worker.maintain(self.home, 'default', True)
        self.assertEqual(result['status'], 'review')
        self.assertIn('honcho-ai>=2.5.0,<3', result['reason'])
        self.assertTrue(result['no_change']); self.assertFalse(result['changed'])
        self.assertEqual(self.record['revision'], OLD)

    def test_raw_dependency_url_not_disclosed(self):
        r = worker.refusal({'error': 'The update declares new Python dependencies (package @ https://secret.example/token); run `hermes plugins update honcho` in a terminal to review them.'})
        self.assertEqual(r['status'], 'review')
        self.assertNotIn('secret', r['reason'])
        self.assertTrue(r['no_change'])

    def test_unknown_error_is_uncertain_and_redacted(self):
        r = worker.refusal({'error': 'failure with password=secret-value'})
        self.assertEqual(r['status'], 'deferred')
        self.assertFalse(r['no_change']); self.assertNotIn('secret', r['reason'])

    def test_interactive_review_uses_upstream_consent_not_force(self):
        calls = []
        def update_one(name, target, console, *, interactive, force, unattended):
            calls.append((name, target, interactive, force, unattended))
            self.record['revision'] = NEW
            self.record['catalog'].update(sha=NEW, pin=NEW); self.save()
            return True
        self.upd.update_one = update_one
        pc = types.ModuleType('hermes_cli.plugins_cmd'); pc._console = lambda: object()
        pc.PluginScanBlocked = type('PluginScanBlocked', (Exception,), {})
        pc.PluginOperationError = type('PluginOperationError', (Exception,), {})
        catalog = types.ModuleType('hermes_cli.plugins_cmd_catalog'); catalog.RepinConsentRequired = type('RepinConsentRequired', (Exception,), {})
        activation = types.ModuleType('hermes_cli.plugins_activation')
        activation.activate_plugin_now = lambda name, *, in_process: {'gateway_reloaded': True, 'activation': {'name': name}}
        with patch.dict(sys.modules, {'hermes_cli.plugins_cmd': pc, 'hermes_cli.plugins_cmd_catalog': catalog, 'hermes_cli.plugins_activation': activation}), patch.object(sys.stdin, 'isatty', return_value=True), patch.object(sys.stdout, 'isatty', return_value=True):
            result = worker.maintain(self.home, 'default', True, review=True)
        self.assertEqual(result['status'], 'updated'); self.assertTrue(result['changed'])
        self.assertEqual(calls, [('honcho', self.target, True, False, True)])

    def test_review_without_terminal_refuses(self):
        with patch.object(sys.stdin, 'isatty', return_value=False):
            r = worker.maintain(self.home, 'default', True, review=True)
        self.assertEqual(r['status'], 'deferred'); self.assertTrue(r['no_change'])
        self.assertEqual(self.record['revision'], OLD)
        self.assertFalse(self.calls)

    def test_effective_disabled_override(self):
        migration = types.ModuleType('hermes_cli.memory_provider_migration')
        migration._plugin_choice = lambda home: types.SimpleNamespace(selected='honcho', disabled={'honcho'})
        with patch.dict(sys.modules, {'hermes_cli.memory_provider_migration': migration}):
            r = worker.maintain(self.home, 'default', True)
        self.assertEqual(r['status'], 'preserved'); self.assertFalse(self.calls)

    def test_missing_without_orphaned_provenance_requires_review(self):
        self.target.rmdir(); self.metadata.unlink()
        migration = types.ModuleType('hermes_cli.memory_provider_migration')
        migration._plugin_choice = lambda home: types.SimpleNamespace(selected='honcho', disabled=set())
        migration.provider_present = lambda name, home: False
        with patch.dict(sys.modules, {'hermes_cli.memory_provider_migration': migration}):
            self.assertEqual(worker.maintain(self.home, 'default', False)['status'], 'available')
            r = worker.maintain(self.home, 'default', True)
            self.assertEqual(r['status'], 'review'); self.assertTrue(r['no_change'])
        self.assertFalse(self.calls)

    def test_bundled_or_alternate_provider_not_adopted(self):
        self.target.rmdir(); self.metadata.unlink()
        migration = types.ModuleType('hermes_cli.memory_provider_migration')
        migration._plugin_choice = lambda home: types.SimpleNamespace(selected='honcho', disabled=set())
        migration.provider_present = lambda name, home: True
        with patch.dict(sys.modules, {'hermes_cli.memory_provider_migration': migration}):
            self.assertEqual(worker.maintain(self.home, 'default', True)['status'], 'preserved')
        self.assertFalse(self.calls)

    def test_missing_install_uses_upstream_transaction_with_explicit_approval(self):
        self.target.rmdir(); self.metadata.unlink()
        migration = types.ModuleType('hermes_cli.memory_provider_migration')
        migration._plugin_choice = lambda home: types.SimpleNamespace(selected='honcho', disabled=set())
        migration.provider_present = lambda name, home: self.target.is_dir()
        migration.migrate_home = lambda home, *, install, wait: 'honcho' if install('honcho')['ok'] else None
        pc = types.ModuleType('hermes_cli.plugins_cmd')
        calls = []
        def install(name, *, force, enable, ref, allow_removed, no_deps, yes_deps):
            calls.append((name, force, enable, ref, allow_removed, no_deps, yes_deps))
            self.target.mkdir(); self.record['revision'] = NEW
            self.record['catalog'].update(sha=NEW, pin=NEW); self.save()
        pc.cmd_install = install
        activation = types.ModuleType('hermes_cli.plugins_activation')
        activation.activate_plugin_now = lambda name, *, in_process: {'gateway_reloaded': True, 'activation': {'name': name}}
        with patch.dict(sys.modules, {'hermes_cli.memory_provider_migration': migration, 'hermes_cli.plugins_cmd': pc, 'hermes_cli.plugins_activation': activation}), patch.object(sys.stdin, 'isatty', return_value=True), patch.object(sys.stdout, 'isatty', return_value=True), patch('builtins.input', side_effect=AssertionError('duplicate LatticeVale confirmation')):
            r = worker.maintain(self.home, 'default', True, review=True)
        self.assertEqual(r['status'], 'updated'); self.assertEqual(calls, [('honcho', False, None, NEW, False, False, False)])

    def test_unknown_transaction_signature(self):
        self.upd.dashboard_update_user_plugin = lambda name: None
        with self.assertRaises(worker.Deferred): worker.maintain(self.home,'default',True)
        self.assertFalse(self.calls)

    def test_publication_verification_required(self):
        self.publish=False
        r=worker.maintain(self.home,'default',True)
        self.assertEqual(r['status'],'deferred'); self.assertTrue(r['changed'])

    def test_empty_activation_is_unverified(self):
        self.result['activation'] = None
        r = worker.maintain(self.home, 'default', True)
        self.assertEqual(r['status'], 'deferred'); self.assertTrue(r['changed'])

    def test_activation_unverified(self):
        self.result['gateway_reloaded']=False
        r=worker.maintain(self.home,'default',True)
        self.assertEqual(r['status'],'deferred'); self.assertTrue(r['changed'])


class HostTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name); (self.root/'data/latticevale').mkdir(parents=True)
        self.names=[('default','/opt/data'),('assistant','/opt/data/profiles/assistant')]
        self.container='a'*64
        mocks={'safe_stack': Mock(return_value=(self.root,{'honcho':True})),
               'profiles':Mock(return_value=self.names), 'container':Mock(return_value=self.container),
               'honcho_runtime_observation':Mock(return_value='CURRENT - test')}
        self.patcher=patch.multiple(host,**mocks);self.patcher.start();self.addCleanup(self.patcher.stop)

    def run_maintenance(self, mode, results, *, review_required=False):
        with patch.object(host,'worker',side_effect=results) as probe, contextlib.redirect_stdout(io.StringIO()):
            code=host.maintain_stack(self.root,mode, review_required=review_required)
        return code, probe.call_args_list

    def test_two_profiles_and_no_unrelated_update(self):
        code,calls=self.run_maintenance('apply',[response('available'),response('updated',True),response('current')])
        self.assertEqual(code,4)
        self.assertEqual([(c.args[2],c.args[4]) for c in calls],[('default','check'),('default','apply'),('assistant','check')])
        self.assertFalse(host.read_pending(self.root))

    def test_check_mode_never_applies(self):
        code,calls=self.run_maintenance('check',[response('available'),response('deferred')])
        self.assertEqual(code,2); self.assertTrue(all(c.args[4]=='check' for c in calls)); self.assertFalse(host.read_pending(self.root))

    def test_idempotent_current(self):
        code,calls=self.run_maintenance('apply',[response('current'),response('current')])
        self.assertEqual(code,0); self.assertEqual(len(calls),2); self.assertFalse(host.read_pending(self.root))

    def test_interruption_retains_activation_journal(self):
        code,_=self.run_maintenance('apply',[response('available'),subprocess.TimeoutExpired('docker',10),response('current')])
        self.assertEqual(code,3); self.assertEqual(host.read_pending(self.root),{'default'})
        code,_=self.run_maintenance('apply',[response('current'),response('current')])
        self.assertEqual(code,3)
        with patch.object(host, 'worker', return_value=response('current')) as probe:
            self.assertEqual(host.maintain_stack(self.root,'clear-activation'),0)
        self.assertEqual(probe.call_args.args[4], 'activate')
        self.assertFalse(host.read_pending(self.root))

    def test_consent_refusal_does_not_schedule_restart(self):
        code,_=self.run_maintenance('apply',[response('available'),response('deferred',reason='capability review required'),response('current')])
        self.assertEqual(code,2); self.assertFalse(host.read_pending(self.root))

    def test_automatic_approval_refusal_never_prompts(self):
        review = dict(response('review', reason='new Python dependencies: honcho-ai>=2.5.0,<3'), no_change=True)
        with patch.object(host, 'review_worker') as prompt:
            code, calls = self.run_maintenance('apply', [response('available'), review, response('available'), response('updated', True)])
        prompt.assert_not_called()
        self.assertEqual(code, 5)
        self.assertFalse(host.read_pending(self.root))
        self.assertEqual([c.args[4] for c in calls], ['check','apply','check','apply'])

    def test_unknown_profile_does_not_block_confirmed_update(self):
        with patch.object(host, 'review_worker') as prompt:
            code, calls = self.run_maintenance('apply', [response('deferred'), response('available'), response('updated', True)])
        prompt.assert_not_called()
        self.assertEqual(code, 5)
        self.assertEqual([(c.args[2], c.args[4]) for c in calls], [('default','check'),('assistant','check'),('assistant','apply')])

    def test_catalog_verdict_matches_package_gate(self):
        for results, expected in [(['available','deferred'],'available'), (['current','deferred'],'unknown'), (['current','preserved'],'none'), (['available','current'],'available')]:
            with patch.object(host, 'worker', side_effect=[response(x) for x in results]) as probe, contextlib.redirect_stdout(io.StringIO()) as stream:
                host.maintain_stack(self.root, 'check')
            self.assertIn(host.UPDATE_STATUS + expected, stream.getvalue().splitlines())
            self.assertTrue(all(c.args[4]=='check' for c in probe.call_args_list))
        host.honcho_runtime_observation.return_value = 'UNVERIFIED - independent runtime mismatch'
        with patch.object(host, 'worker', return_value=response('current')), contextlib.redirect_stdout(io.StringIO()) as stream:
            self.assertEqual(host.maintain_stack(self.root, 'check'), 2)
        self.assertIn(host.UPDATE_STATUS + 'none', stream.getvalue().splitlines())

    def test_automatic_refusal_preserves_preexisting_pending_journal(self):
        host.write_pending(self.root, {'default'})
        review = dict(response('review', reason='capability review required'), no_change=True)
        with patch.object(host, 'review_worker') as prompt:
            code, _ = self.run_maintenance('apply', [response('available'), review, response('current')])
        prompt.assert_not_called()
        self.assertEqual(code, 3)
        self.assertEqual(host.read_pending(self.root), {'default'})

    def test_dependency_review_two_profiles_success(self):
        available = response('available')
        review = dict(response('review', reason='new Python dependencies: honcho-ai>=2.5.0,<3'), no_change=True)
        with patch.object(host, 'review_worker', return_value=response('updated', True)) as review_call:
            code, calls = self.run_maintenance('apply', [available, review, available, review], review_required=True)
        self.assertEqual(code, 4); self.assertFalse(host.read_pending(self.root))
        self.assertEqual([c.args[2] for c in review_call.call_args_list], ['default','assistant'])
        self.assertEqual([c.args[4] for c in calls], ['check','apply','check','apply'])

    def test_dependency_review_declined_does_not_reconverge(self):
        review = dict(response('review', reason='dependency review'), no_change=True)
        decline = dict(response('deferred', reason='declined'), no_change=True)
        with patch.object(host, 'review_worker', return_value=decline):
            code, _ = self.run_maintenance('apply', [response('available'), review, response('current')], review_required=True)
        self.assertEqual(code, 2); self.assertFalse(host.read_pending(self.root))

    def test_review_interruption_retains_journal(self):
        review = dict(response('review', reason='dependency review'), no_change=True)
        with patch.object(host, 'review_worker', side_effect=subprocess.TimeoutExpired('docker', 10)):
            code, _ = self.run_maintenance('apply', [response('available'), review, response('current')], review_required=True)
        self.assertEqual(code, 3); self.assertEqual(host.read_pending(self.root), {'default'})

    def test_real_review_command_inherits_tty_and_rechecks_pin(self):
        with patch.object(sys.stdin, 'isatty', return_value=True), patch.object(sys.stdout, 'isatty', return_value=True), patch.object(host.subprocess, 'run', return_value=subprocess.CompletedProcess([], 10)) as proc, patch.object(host, 'worker', return_value=response('current')) as check:
            result = host.review_worker(self.root, self.container, 'assistant', '/opt/data/profiles/assistant', 90)
        self.assertEqual(result['status'], 'updated'); self.assertTrue(result['changed'])
        command = proc.call_args.args[0]
        self.assertEqual(command[:4], ['docker','exec','-it','-u'])
        self.assertIn('HERMES_HOME=/opt/data/profiles/assistant', command)
        self.assertIn('-c', command); self.assertNotIn('input', proc.call_args.kwargs)
        self.assertNotIn('capture_output', proc.call_args.kwargs)
        self.assertEqual(check.call_args.args[4], 'check')

    def test_no_terminal_refuses_without_starting_docker(self):
        with patch.object(sys.stdin, 'isatty', return_value=False), patch.object(host.subprocess, 'run') as proc:
            result = host.review_worker(self.root, self.container, 'default', '/opt/data', 90)
        self.assertEqual(result['status'], 'deferred'); self.assertTrue(result['no_change']); proc.assert_not_called()

    def test_inventory_all_component_subsets(self):
        import itertools
        keys = sorted({row[0] for row in host.PLUGIN_ROLES})
        for values in itertools.product((False, True), repeat=len(keys)):
            opts = dict(zip(keys, values))
            expected = {(name, owner) for option, name, owner in host.PLUGIN_ROLES if opts[option]}
            self.assertEqual(set(host.selected_plugin_roles(opts)), expected)
        all_names = {name for name, _ in host.selected_plugin_roles(dict.fromkeys(keys, True))}
        self.assertTrue({'honcho','dashboard_auth/basic','platforms/matrix','web/searxng','web/latticevale-web-extract','latticevale-kanban-policy'} <= all_names)

    def test_activation_failure_retains_journal(self):
        code,_=self.run_maintenance('apply',[response('available'),response('deferred',True),response('current')])
        self.assertEqual(code,3); self.assertEqual(host.read_pending(self.root),{'default'})

    def test_not_selected(self):
        host.safe_stack.return_value=(self.root,{'honcho':False})
        code,calls=self.run_maintenance('apply',[])
        self.assertEqual(code,0);self.assertEqual(calls,[])

    def test_gateway_health_alone_does_not_clear_activation(self):
        host.write_pending(self.root, {'default','assistant'})
        with patch.object(host, 'worker', side_effect=[response('deferred'), response('current')]):
            self.assertEqual(host.maintain_stack(self.root,'clear-activation'),2)
        self.assertEqual(host.read_pending(self.root), {'assistant'})

    def test_preserved_without_exclusion_never_clears_pending(self):
        host.write_pending(self.root,{'assistant'})
        code,_=self.run_maintenance('clear-activation',[response('preserved')])
        self.assertEqual(code,2); self.assertEqual(host.read_pending(self.root),{'assistant'})

    def test_reassess_previously_cleared_profiles(self):
        code,calls=self.run_maintenance('reassess-activation',[response('deferred'),response('current')])
        self.assertEqual(code,2); self.assertEqual(host.read_pending(self.root),{'assistant'})
        self.assertEqual([c.args[2] for c in calls],['assistant','default'])
        code,_=self.run_maintenance('clear-activation',[dict(response('preserved'),activation_excluded=True)])
        self.assertEqual(code,0); self.assertFalse(host.read_pending(self.root))

    def test_runtime_mismatch_does_not_change_plugin_scope(self):
        host.honcho_runtime_observation.return_value='UNVERIFIED - mismatch'
        code,calls=self.run_maintenance('apply',[response('available'),response('updated',True),response('current')])
        self.assertEqual(code,5);self.assertEqual(len(calls),3)


class RuntimeObservationTests(unittest.TestCase):
    def test_mutable_tag_mismatch_is_not_an_update_order(self):
        root=Path('/tmp/example-stack')
        model={'name':'hermesstack','services':{'honcho-api':{'image':'hermes-honcho:local'},'honcho-deriver':{'image':'hermes-honcho:local'}}}
        def c(name):
            return {'Image':'sha256:'+'a'*64,'State':{'Running':True},'Config':{'Labels':{
                'com.docker.compose.project':'hermesstack','com.docker.compose.service':name,'com.docker.compose.project.working_dir':str(root)}}}
        def proc(s):return subprocess.CompletedProcess([],0,s,'')
        with patch.object(host,'docker',side_effect=[proc(json.dumps(model)),proc('sha256:'+'b'*64),proc(json.dumps([c('honcho-api'),c('honcho-deriver')]))]) as d:
            # HostTests mocks are scoped; call the real function.
            result=host.honcho_runtime_observation(root)
        self.assertTrue(result.startswith('UNVERIFIED'));self.assertIn('no automatic replacement',result)
        self.assertEqual(len(d.call_args_list),3)
        self.assertTrue(all(x.args[0][0] in ('compose','image','container') for x in d.call_args_list))

    def test_equivalent_platform_provenance_precedes_raw_tag_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve(); (root/'managed-upstreams.py').write_text('# mock scoped helper')
            model={'name':'hermesstack','services':{k:{'image':'hermes-honcho:local'} for k in ('honcho-api','honcho-deriver')}}
            rows=[{'Image':'sha256:'+'a'*64,'State':{'Running':True},'Config':{'Labels':{
                'com.docker.compose.project':'hermesstack','com.docker.compose.service':k,
                'com.docker.compose.project.working_dir':str(root)}}} for k in model['services']]
            def proc(text,rc=0):return subprocess.CompletedProcess([],rc,text,'')
            for rc,text,prefix in [(0,'Managed Honcho runtime: running Honcho image identity matches local tag and managed build receipt','CURRENT'),
                    (0,'Managed Honcho runtime: running Honcho image identity matches local tag (build provenance not established)','UNVERIFIED'),
                    (10,'Managed Honcho runtime: verified current managed build differs from owned running containers','UNVERIFIED')]:
                with patch.object(host,'docker',side_effect=[proc(json.dumps(model)),proc('sha256:'+'b'*64),proc(json.dumps(rows))]), patch.object(host.os,'geteuid',return_value=1000), patch.object(host.subprocess,'run',return_value=proc(text,rc)) as scoped:
                    self.assertTrue(host.honcho_runtime_observation(root).startswith(prefix))
                    self.assertNotIn('--apply',scoped.call_args.args[0])

    def test_script_wiring_and_independent_scope(self):
        ps=(ROOT/'Install-LatticeVale.ps1').read_text()
        block=ps.split('# Catalog plugins are an independent maintenance scope.',1)[1].split('$aptRefreshNeeded =',1)[0]
        self.assertIn("'check', '--stack'",block)
        self.assertNotIn('$forceManagedUpdate = $true',block)
        self.assertNotIn('$refreshPrerequisitesOnly = $true',block)
        sh=(ROOT/'stack/configure-stack.sh').read_text()
        self.assertIn('run_uncheckpointed_repair_step repair_managed_plugins',sh)
        self.assertIn('resume|update)',sh)
        self.assertIn('managed-plugins.py', (ROOT/'linux/bootstrap.sh').read_text())

class ActivationGenerationTests(unittest.TestCase):
    def test_generation_lease_classification(self):
        generation = Path('/opt/data/installs/key/environments/new')
        leases = generation.parent.parent / 'leases/environments'
        expected = {leases/'new', generation/'.leases'}
        self.assertEqual(worker.classify_generation_lease(generation, expected, {leases/'new'}), 'current')
        self.assertEqual(worker.classify_generation_lease(generation, expected, {leases/'old'}), 'stale')
        self.assertEqual(worker.classify_generation_lease(generation, expected, {generation.parent/'old'/'.leases'}), 'stale')
        self.assertEqual(worker.classify_generation_lease(generation, expected, {Path('/tmp')}), 'unknown')
        self.assertEqual(worker.classify_generation_lease(generation, expected, set()), 'unknown')

    def test_exact_s6_slot_identity(self):
        with patch.object(worker.subprocess, 'run', return_value=subprocess.CompletedProcess([],0,'up (pid 42 pgid 42) 5 seconds','')) as command:
            self.assertTrue(worker.slot_matches_pid('default', 42))
            self.assertFalse(worker.slot_matches_pid('assistant', 43))
            self.assertFalse(worker.slot_matches_pid('../foreign', 42))
            self.assertEqual(command.call_count, 2)

    def test_provider_uses_specific_loader_not_generic_activation(self):
        with tempfile.TemporaryDirectory() as td:
            home = Path(td)
            target = home/'plugins/honcho'; target.mkdir(parents=True)
            loader = types.ModuleType('hermes_cli.plugins_loader')
            loader.missing_dependencies_in = Mock(return_value=[])
            memory = types.ModuleType('plugins.memory')
            memory.find_provider_dir = Mock(return_value=target)
            provider = Mock(); provider.name = 'honcho'; provider.is_available.return_value = True
            memory.load_memory_provider = Mock(return_value=provider)
            resolved = types.SimpleNamespace(host='hermes', enabled=True, base_url='http://honcho-api:8000', bound_config_path=lambda: home/'honcho.json')
            client = types.SimpleNamespace(__file__=str(target/'client.py'), HonchoClientConfig=types.SimpleNamespace(from_global_config=lambda: resolved))
            memory.import_provider_module = Mock(return_value=client)
            modules = {'hermes_cli.plugins_loader':loader, 'plugins.memory':memory}
            with patch.dict(sys.modules,modules), patch.object(worker,'gateway_dependency_generation',return_value=('current','generation verified')):
                state, reason, restart = worker.verify_memory_provider(home, 'default', target)
                self.assertEqual(state,'current'); self.assertIsNone(restart)
                memory.load_memory_provider.assert_called_once_with('honcho',register_skills=False)
                self.assertIn('memory I/O not tested',reason)
                resolved.base_url='https://custom.example'
                self.assertEqual(worker.verify_memory_provider(home,'default',target)[0],'deferred')
                resolved.base_url='http://honcho-api:8000'
                loader.missing_dependencies_in.return_value=['honcho-ai>=2.5.0,<3']
                self.assertEqual(worker.verify_memory_provider(home,'default',target)[0],'deferred')
                self.assertEqual(memory.load_memory_provider.call_count,2)
                loader.missing_dependencies_in.return_value=[]
                memory.find_provider_dir.return_value=home/'foreign'
                self.assertEqual(worker.verify_memory_provider(home,'default',target)[0],'deferred')
                memory.find_provider_dir.return_value=target
                provider.is_available.return_value=False
                self.assertEqual(worker.verify_memory_provider(home,'default',target)[0],'deferred')
                provider.is_available.return_value=True
                memory.load_memory_provider.return_value=None
                self.assertEqual(worker.verify_memory_provider(home,'default',target)[0],'deferred')
            with patch.dict(sys.modules,modules), patch.object(worker,'gateway_dependency_generation',return_value=('stale','old generation','default','a'*64)):
                memory.load_memory_provider.return_value=provider
                resolved.host='hermes_assistant'
                self.assertEqual(worker.verify_memory_provider(home,'assistant',target),('deferred','old generation',('default','a'*64)))

    def test_worker_selects_pm_generation_for_activation_and_update_not_check(self):
        pm=types.ModuleType('pm.environments'); pm.activate_dependencies=Mock()
        with patch.dict(sys.modules, {'pm.environments':pm}), patch.dict(worker.os.environ, {'HERMES_HOME':'/opt/data'}), patch.object(worker,'dependency_write_readiness',return_value='ready'), patch.object(worker,'maintain',return_value=response('current')), patch.object(worker,'verify_existing_activation',return_value=response('current')), contextlib.redirect_stdout(io.StringIO()):
            for mode in ('check','activate','apply'):
                with patch.object(worker.sys,'argv',['probe','default',mode]):
                    worker.main()
            self.assertEqual(pm.activate_dependencies.call_count,2)
            pm.activate_dependencies.assert_called_with(Path('/opt/hermes'))


    def test_dependency_write_gate_defers_busy_and_unverified_without_mutation(self):
        pm=types.ModuleType('pm.environments'); pm.activate_dependencies=Mock()
        for states in [('busy',), ('unverified',), ('ready','busy'), ('ready','unverified')]:
            with self.subTest(states=states), patch.dict(sys.modules, {'pm.environments':pm}), patch.dict(worker.os.environ, {'HERMES_HOME':'/opt/data'}), patch.object(worker,'dependency_write_readiness',side_effect=states), patch.object(worker,'maintain') as mutate, patch.object(worker.sys,'argv',['probe','default','apply']), contextlib.redirect_stdout(io.StringIO()) as out:
                worker.main()
                mutate.assert_not_called()
                result=json.loads(out.getvalue().split('LATTICEVALE_PLUGIN_RESULT=')[1])
                self.assertEqual(result['status'],'deferred')
                self.assertTrue(result['no_change'])

    def test_dependency_write_gate_uses_upstream_context_and_releases_it(self):
        mod=types.ModuleType('hermes_cli.runtime_state')
        for held in (True,False):
            events=[]
            @contextlib.contextmanager
            def lock(project, *, timeout):
                self.assertEqual(project,Path('/opt/hermes'))
                self.assertEqual(timeout,1.0)
                events.append('enter')
                try: yield held
                finally: events.append('exit')
            mod.runtime_lock=lock
            with patch.dict(sys.modules, {'hermes_cli.runtime_state':mod}):
                self.assertEqual(worker.dependency_write_readiness(),'ready' if held else 'busy')
            self.assertEqual(events,['enter','exit'])


class ActivationRecoveryTests(unittest.TestCase):
    setUp = HostTests.setUp
    run_maintenance = HostTests.run_maintenance
    def test_published_pending_is_retained_even_with_success_status(self):
        updated=dict(response('updated',True),activation_pending=True)
        code,_=self.run_maintenance('apply',[response('available'),updated,response('current')])
        self.assertEqual(code,3); self.assertEqual(host.read_pending(self.root),{'default'})

    def test_review_publication_rc14_rechecks_catalog(self):
        with patch.object(sys.stdin,'isatty',return_value=True), patch.object(sys.stdout,'isatty',return_value=True), patch.object(host.subprocess,'run',return_value=subprocess.CompletedProcess([],14)), patch.object(host,'worker',return_value=response('current')):
            result=host.review_worker(self.root,self.container,'default','/opt/data',90)
        self.assertTrue(result['changed']); self.assertTrue(result['activation_pending'])
        self.assertIn('published catalog pin',result['reason'])

    def test_shared_gateway_restart_deduplicated_and_not_repeated(self):
        host.write_pending(self.root,{'default','assistant'})
        stale=dict(response('deferred'),restart_required=True,restart_target='default',restart_generation='a'*64)
        with patch.object(host,'worker',return_value=stale), contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(host.maintain_stack(self.root,'probe-activation'),3)
        self.assertEqual(out.getvalue().count('LATTICEVALE_PLUGIN_RESTART=default'),1)
        self.assertEqual(host.read_pending(self.root),{'default','assistant'})
        with patch.object(host,'worker',return_value=stale), contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(host.maintain_stack(self.root,'probe-activation'),2)
        self.assertNotIn('LATTICEVALE_PLUGIN_RESTART=',out.getvalue())
        with patch.object(host,'worker',return_value=response('current')):
            self.assertEqual(host.maintain_stack(self.root,'clear-activation'),0)
        self.assertFalse(host.activation_path(self.root).exists())

    def test_unknown_probe_never_restarts(self):
        host.write_pending(self.root,{'default'})
        with patch.object(host,'worker',return_value=response('deferred')), contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(host.maintain_stack(self.root,'probe-activation'),2)
        self.assertNotIn('LATTICEVALE_PLUGIN_RESTART=',out.getvalue())
        self.assertEqual(host.read_pending(self.root),{'default'})

    def test_legacy_journal_compatible(self):
        host.activation_path(self.root).write_text(json.dumps({'schema':1,'profiles':['default']}))
        self.assertEqual(host.read_activation_journal(self.root),({'default'},{}))


class SharedRosterRegressionTests(unittest.TestCase):
    def test_authoritative_roster_requires_current_exact_supervisor(self):
        from datetime import datetime, timezone, timedelta
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            state = {'gateway_state': 'running', 'pid': 123, 'served_profiles': ['default','assistant'],
                     'updated_at': datetime.now(timezone.utc).isoformat()}
            path = root/'gateway_state.json'
            path.write_text(json.dumps(state))
            with patch.object(worker, 'slot_matches_pid', return_value=True) as exact:
                self.assertTrue(worker.shared_roster_matches(root, 'assistant', 123))
                exact.assert_called_with('default', 123)
                self.assertFalse(worker.shared_roster_matches(root, 'unserved', 123))
                self.assertFalse(worker.shared_roster_matches(root, 'assistant', 124))
                state['served_profiles'] = 'assistant'
                path.write_text(json.dumps(state))
                self.assertFalse(worker.shared_roster_matches(root, 'assistant', 123))
                state['served_profiles'] = ['assistant']
                state['updated_at'] = (datetime.now(timezone.utc)+timedelta(minutes=2)).isoformat()
                path.write_text(json.dumps(state))
                self.assertFalse(worker.shared_roster_matches(root, 'assistant', 123))
            state['updated_at'] = datetime.now(timezone.utc).isoformat()
            path.write_text(json.dumps(state))
            with patch.object(worker, 'slot_matches_pid', return_value=False):
                self.assertFalse(worker.shared_roster_matches(root, 'assistant', 123))


class ExplicitVerificationTests(unittest.TestCase):
    def test_nested_generated_manifest_paths_and_hook(self):
        with tempfile.TemporaryDirectory() as td:
            stack=Path(td).resolve(); home=stack/'data/hermes'
            kanban=home/'plugins/latticevale-kanban-policy';kanban.mkdir(parents=True)
            web=home/'plugins/web/latticevale-web-extract';web.mkdir(parents=True)
            (home/'config.yaml').write_text('web: {extract_backend: latticevale-local}\n')
            (kanban/'plugin.yaml').write_text('name: latticevale-kanban-policy\nprovides_hooks: [pre_tool_call]\n')
            (web/'plugin.yaml').write_text('name: latticevale-web-extract\n')
            with contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertTrue(host.generated_plugin_diagnostics(stack,{'kanban':True,'searxng':True},[('default','/opt/data')]))
            self.assertIn('/opt/data/plugins/web/latticevale-web-extract',output.getvalue())
            (kanban/'plugin.yaml').write_text('name: latticevale-kanban-policy\n')
            self.assertFalse(host.generated_plugin_diagnostics(stack,{'kanban':True},[('default','/opt/data')]))

    def test_verify_never_applies_or_changes_journal(self):
        with tempfile.TemporaryDirectory() as td:
            stack=Path(td)
            with patch.object(host,'safe_stack',return_value=(stack,{'honcho':True})), patch.object(host,'profiles',return_value=[('default','/opt/data')]), patch.object(host,'generated_plugin_diagnostics',return_value=True), patch.object(host,'maintain_stack',return_value=0) as catalog, patch.object(host,'container',return_value='a'*64), patch.object(host,'read_pending',return_value=set()), patch.object(host,'worker',return_value={**response('current'),'effectiveConfig':'verified','timeoutSeconds':150,'timeoutSource':'profile_config','serviceReadiness':'ready'}) as activation, patch.object(host,'write_pending') as write, patch.object(host,'record_maintenance_status') as status, contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(host.verify_stack(stack),0)
                catalog.assert_called_once_with(stack,'check')
                self.assertEqual(activation.call_args.args[4],'verify')
                write.assert_not_called();status.assert_not_called()
                self.assertIn('functional memory I/O=NOT_TESTED',output.getvalue())

    def test_effective_honcho_timeout_from_profile_not_legacy_json(self):
        with tempfile.TemporaryDirectory() as td:
            home=Path(td);target=home/'plugins/honcho';target.mkdir(parents=True)
            config=types.SimpleNamespace(host='hermes',enabled=True,base_url='http://honcho-api:8000',timeout=None,bound_config_path=lambda:home/'honcho.json')
            client=types.SimpleNamespace(__file__=str(target/'client.py'),HonchoClientConfig=types.SimpleNamespace(from_global_config=lambda:config),_resolve_optional_float=lambda *a:next((float(x) for x in a if x is not None),None),_DEFAULT_HTTP_TIMEOUT=30)
            memory=types.ModuleType('plugins.memory');memory.import_provider_module=lambda *a:client
            cfg=types.ModuleType('hermes_cli.config');cfg.load_config=lambda:{'honcho':{'timeout':150}}
            opener=Mock();opener.open.return_value.__enter__=Mock(return_value=types.SimpleNamespace(status=200));opener.open.return_value.__exit__=Mock(return_value=False)
            with patch.dict(sys.modules,{'plugins.memory':memory,'hermes_cli.config':cfg}),patch('urllib.request.build_opener',return_value=opener):
                observed=worker.observe_effective_honcho(home,'default',target)
                self.assertEqual(observed['timeoutSeconds'],150)
                self.assertEqual(observed['timeoutSource'],'profile_config')
                self.assertEqual(observed['serviceReadiness'],'ready')
                self.assertEqual(observed['functionalOperation'],'not_tested')
                config.timeout=210
                self.assertEqual(worker.observe_effective_honcho(home,'default',target)['timeoutSeconds'],210)
                config.host='hermes_other'
                self.assertEqual(worker.observe_effective_honcho(home,'default',target)['effectiveConfig'],'unverified')


if __name__=='__main__':
    unittest.main(verbosity=2)
