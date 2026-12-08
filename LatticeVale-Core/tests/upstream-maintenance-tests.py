#!/usr/bin/env python3
"""Isolated behavior tests for embedded maintenance entry points (not live Docker/PG)."""
import copy
import hashlib
import json
import os
from pathlib import Path
import tempfile
import types
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
SOURCE = (ROOT/'stack/configure-stack.sh').read_text(encoding='utf-8')


def module(marker):
    code = SOURCE.split("<<'"+marker+"'\n", 1)[1].split('\n'+marker+'\n', 1)[0]
    m=types.ModuleType(marker.lower())
    exec(compile(code,marker,'exec'),m.__dict__)
    return m


pg = module('PY_LV_POSTGRES_COLLATION')
web = module('PY_LV_WEBAPP_MIGRATION')


class DatabaseTests(unittest.TestCase):
    def cluster(self, role='honcho', major=15):
        c=Mock(spec=pg.Cluster)
        c.role=role; c.major=major; c.service=role+'-db'
        c.inventory.return_value={'major':major,'primary':True,'superuser':True,
            'databases':[{'name':name,'connect':True,'owner':role} for name in (role,'postgres','template1','template0','custom')]}
        c.report.return_value={'default_drift':False,'explicit_drift':0,'affected_indexes':0,'user_objects':0,'size':1024,'blockers':[]}
        return c

    def test_current_no_mutation(self):
        c=self.cluster(); self.assertTrue(pg.maintain(c)); c.repair.assert_not_called()
        self.assertEqual([a.args[0] for a in c.report.call_args_list],['honcho','postgres','template1'])

    def test_audited_drift_all_three(self):
        c=self.cluster(); c.report.return_value.update(default_drift=True,explicit_drift=808,affected_indexes=20)
        self.assertTrue(pg.maintain(c)); self.assertEqual([a.args[0] for a in c.repair.call_args_list],['honcho','postgres','template1'])

    def test_synapse_explicit_only(self):
        c=self.cluster('synapse',16); c.report.return_value.update(explicit_drift=2)
        self.assertTrue(pg.maintain(c)); self.assertEqual(c.repair.call_count,3)

    def test_unknown_major(self):
        c=self.cluster(); c.inventory.return_value['major']=17
        with self.assertRaises(pg.Deferred): pg.maintain(c)
        c.repair.assert_not_called()

    def test_replica(self):
        c=self.cluster(); c.inventory.return_value['primary']=False
        with self.assertRaises(pg.Deferred): pg.maintain(c)
        c.repair.assert_not_called()

    def test_insufficient_privileges(self):
        c=self.cluster(); c.inventory.return_value['superuser']=False; c.report.return_value['default_drift']=True
        self.assertFalse(pg.maintain(c)); c.repair.assert_not_called()

    def test_unsupported_objects(self):
        c=self.cluster(); c.report.return_value.update(default_drift=True,blockers=['partition or invalid index'])
        self.assertFalse(pg.maintain(c)); c.repair.assert_not_called()

    def test_user_bootstrap_objects(self):
        c=self.cluster(); c.report.return_value.update(default_drift=True,user_objects=5)
        self.assertFalse(pg.maintain(c)); self.assertEqual([a.args[0] for a in c.repair.call_args_list],['honcho'])

    def test_incomplete_database_repair(self):
        c=self.cluster(); c.report.return_value['default_drift']=True; c.repair.side_effect=pg.Deferred('test failure')
        self.assertFalse(pg.maintain(c))

    def bare(self):
        c=object.__new__(pg.Cluster); c.role='honcho'; c.major=15; c.service='honcho-db'; c.cid='a'*64
        c.verify_owner=Mock(); c.sql=Mock(); c.report=Mock(return_value={'default_drift':False,'explicit_drift':0,'blockers':[]}); c.backup=Mock()
        return c

    def test_backup_failure_never_sql(self):
        c=self.bare(); c.backup.side_effect=pg.Deferred('invalid archive')
        with self.assertRaises(pg.Deferred): c.repair('honcho',{})
        c.sql.assert_not_called()

    def test_identity_failure_never_sql(self):
        c=self.bare(); c.verify_owner.side_effect=pg.Deferred('replacement')
        with self.assertRaises(pg.Deferred): c.repair('honcho',{})
        c.sql.assert_not_called()

    def test_transaction_and_refresh_order(self):
        c=self.bare(); c.repair('honcho',{})
        sql=c.sql.call_args.args[1]
        self.assertTrue(sql.startswith('BEGIN;')); self.assertTrue(sql.endswith('COMMIT;\n'))
        self.assertLess(sql.index('REINDEX INDEX %I'),sql.index('ALTER COLLATION %I'))
        self.assertLess(sql.index('ALTER COLLATION %I'),sql.index('ALTER DATABASE %I'))
        self.assertIn('SHARE ROW EXCLUSIVE',sql); self.assertIn('lv_blockers',sql)
        self.assertIn('collation versions still differ',sql); self.assertNotIn('REINDEX DATABASE',sql)

    def test_sql_failure_never_post_success(self):
        c=self.bare(); c.sql.side_effect=pg.Deferred('SQL failed')
        with self.assertRaises(pg.Deferred): c.repair('honcho',{})
        c.report.assert_not_called()

    def test_post_verification_failure(self):
        c=self.bare(); c.report.return_value['default_drift']=True
        with self.assertRaises(pg.Deferred): c.repair('honcho',{})

    def test_backup_verified_and_private(self):
        with tempfile.TemporaryDirectory() as d:
            c=self.bare(); c.root=Path(d).resolve(); (c.root/'backups').mkdir()
            def invoke(args,**kw):
                if args[0]=='df': return b'Filesystem 1024-blocks Used Available Capacity Mounted on\n/dev/test 99999999 1 99999998 1% /data\n'
                if 'pg_dump' in args: kw['stdout'].write(b'PGDMPtest-archive')
                if 'pg_restore' in args: self.assertEqual(kw['stdin'].read(),b'PGDMPtest-archive')
                return b''
            c.exec=Mock(side_effect=invoke)
            with patch.object(pg.shutil,'disk_usage',return_value=types.SimpleNamespace(free=10**10)):
                dest=pg.Cluster.backup(c,'honcho',{'size':1024})
            self.assertTrue(dest.name.startswith('collation-'))
            self.assertEqual(json.loads((dest/'backup.json').read_text())['sha256'],hashlib.sha256(b'PGDMPtest-archive').hexdigest())
            self.assertEqual(dest.stat().st_mode & 0o777,0o700)
            self.assertEqual(sum('pg_restore' in call.args[0] for call in c.exec.call_args_list),2)

    def test_disk_space_refusal(self):
        with tempfile.TemporaryDirectory() as d:
            c=self.bare(); c.root=Path(d).resolve(); (c.root/'backups').mkdir(); c.exec=Mock()
            with patch.object(pg.shutil,'disk_usage',return_value=types.SimpleNamespace(free=1)):
                with self.assertRaises(pg.Deferred): pg.Cluster.backup(c,'honcho',{'size':1024})
            c.exec.assert_not_called()

    def test_invalid_archive_not_promoted(self):
        with tempfile.TemporaryDirectory() as d:
            c=self.bare(); c.root=Path(d).resolve(); (c.root/'backups').mkdir()
            def invoke(args,**kw):
                if args[0]=='df': return b'Filesystem 1024-blocks Used Available Capacity Mounted on\n/dev/test 99999999 1 99999998 1% /data\n'
                if 'pg_dump' in args: kw['stdout'].write(b'bad')
                return b''
            c.exec=Mock(side_effect=invoke)
            with patch.object(pg.shutil,'disk_usage',return_value=types.SimpleNamespace(free=10**10)):
                with self.assertRaises(pg.Deferred): pg.Cluster.backup(c,'honcho',{'size':1024})
            self.assertEqual(list((c.root/'backups').glob('collation-*')),[])


class WebappTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve()
        for d in ('data/hermes/profiles','data/latticevale','secrets','backups'): (self.root/d).mkdir(parents=True)
        self.options={'dashboard':True,'dashboardLocalPort':19371,'tailscaleDashboard':False}
        (self.root/'install-options.json').write_text(json.dumps(self.options))
        self.m=web.Migration(self.root)
        self.original={'provider':{'model':'existing'},'dashboard':{'public_url':'https://example.test:9443'}}
        self.m.config.write_text(web.yaml.safe_dump(self.original)); self.launch=b'HERMES_DASHBOARD=1\nOTHER=value\n'; self.m.runtime.write_bytes(self.launch)
        self.obj={'Image':'sha256:'+'a'*64,'Id':'b'*64,'Config':{'Env':['HERMES_DASHBOARD=1','HERMES_DASHBOARD_HOST=0.0.0.0','HERMES_DASHBOARD_PORT=9119','HERMES_DASHBOARD_BASIC_AUTH_USERNAME=test','HERMES_DASHBOARD_BASIC_AUTH_PASSWORD_HASH=scrypt$fixture','HERMES_DASHBOARD_BASIC_AUTH_SECRET=fixture']}}
        self.m.container=Mock(return_value=self.obj); self.m.status=Mock(return_value={'basic'}); self.m.run=Mock(return_value=b''); self.m.bundle=Mock(return_value={'asset':'/assets/app.js','sha256':hashlib.sha256(b'fixture').hexdigest()})

    def begin(self): self.assertEqual(self.m.begin(),0)

    def verify_backend(self):
        self.obj['Config']['Env']=[x for x in self.obj['Config']['Env'] if not x.startswith('HERMES_DASHBOARD=')]
        self.m.get=Mock(side_effect=[(302,{'location':'/login'},b''),(200,{},b'fixture')])

    def test_custom_port_and_auth_preserved(self):
        self.begin(); cfg=web.mapping(self.m.config.read_bytes())
        self.assertEqual(self.m.port,19371); self.assertEqual(cfg['webapp']['port'],9119)
        self.assertEqual(cfg['webapp']['public_url'],'https://example.test:9443'); self.assertEqual(cfg['provider'],self.original['provider'])
        self.assertEqual(self.m.runtime.read_bytes(),b'OTHER=value\n'); self.assertEqual(self.m.state()['status'],'pending')
        self.assertEqual(len(list((self.root/'backups').glob('webapp-migration-*'))),1)

    def test_unsupported_upstream_no_writes(self):
        self.m.bundle.side_effect=web.Refused('missing bundle')
        with self.assertRaises(web.Refused): self.m.begin()
        self.assertFalse(self.m.journal.exists()); self.assertEqual(self.m.runtime.read_bytes(),self.launch)

    def test_unauthenticated_source_no_writes(self):
        self.m.status.side_effect=web.Refused('no gate')
        with self.assertRaises(web.Refused): self.m.begin()
        self.assertFalse(self.m.journal.exists())

    def test_custom_override_no_writes(self):
        (self.root/'compose.override.yaml').write_text('services: {}')
        with self.assertRaises(web.Refused): self.m.begin()
        self.assertFalse(self.m.journal.exists())

    def test_profile_override_no_writes(self):
        p=self.root/'data/hermes/profiles/worker'; p.mkdir(); (p/'config.yaml').write_text('webapp: {enabled: true}')
        with self.assertRaises(web.Refused): self.m.begin()
        self.assertFalse(self.m.journal.exists())

    def test_disabled_selection(self):
        self.m.opts['dashboard']=False; self.assertEqual(self.m.begin(),web.SKIP); self.assertFalse(self.m.journal.exists())

    def test_valid_asset_and_login(self):
        self.begin(); self.verify_backend(); self.assertTrue(self.m.verify())

    def test_wrong_asset_rejected(self):
        self.begin(); self.verify_backend(); self.m.get.side_effect=[(302,{'location':'/login'},b''),(200,{},b'wrong')]
        with self.assertRaises(web.Refused): self.m.verify()

    def test_missing_login_rejected(self):
        self.begin(); self.verify_backend(); self.m.get.side_effect=[(200,{},b'page')]
        with self.assertRaises(web.Refused): self.m.verify()

    def test_missing_provider_rejected(self):
        self.begin(); self.verify_backend(); self.m.status.return_value=set()
        with self.assertRaises(web.Refused): self.m.verify()

    def test_image_change_during_pending_rejected(self):
        self.begin(); self.verify_backend(); self.obj['Image']='sha256:'+'c'*64
        with self.assertRaises(web.Refused): self.m.verify()

    def test_rollback_retains_unrelated_edits(self):
        self.begin(); cfg=web.mapping(self.m.config.read_bytes()); cfg['provider']['model']='updated'; self.m.config.write_text(web.yaml.safe_dump(cfg))
        self.assertEqual(self.m.rollback(),web.RECOVERED); self.assertEqual(self.m.state()['status'],'rollback-pending')
        self.assertEqual(web.mapping(self.m.config.read_bytes())['provider']['model'],'updated'); self.assertNotIn('webapp',web.mapping(self.m.config.read_bytes()))
        self.assertEqual(web.env_lines(self.m.runtime.read_bytes(),web.LAUNCH),['HERMES_DASHBOARD=1'])
        self.assertEqual(self.m.finish_rollback(),0); self.assertIsNone(self.m.state())

    def test_rollback_not_committed_until_container_restored(self):
        self.begin(); self.verify_backend(); self.m.rollback()
        with self.assertRaises(web.Refused): self.m.finish_rollback()
        self.assertEqual(self.m.state()['status'],'rollback-pending')
        self.obj['Config']['Env'].append('HERMES_DASHBOARD=1'); self.assertEqual(self.m.finish_rollback(),0)

    def test_interruption_after_first_write(self):
        self.begin(); self.m.runtime.write_bytes(self.launch)
        self.assertEqual(self.m.rollback(),web.RECOVERED); self.assertEqual(self.m.finish_rollback(),0)
        self.assertEqual(web.mapping(self.m.config.read_bytes()),self.original)

    def test_user_edit_refused(self):
        self.begin(); cfg=web.mapping(self.m.config.read_bytes()); cfg['webapp']['port']=12345; self.m.config.write_text(web.yaml.safe_dump(cfg))
        with self.assertRaises(web.Refused): self.m.rollback()
        self.assertEqual(web.mapping(self.m.config.read_bytes())['webapp']['port'],12345)

    def test_active_prepare_preserves_auth_removes_reintroduced_flag(self):
        self.begin(); state=self.m.state(); state['status']='active'; self.m.write_state(state); self.m.runtime.write_bytes(self.launch)
        self.assertEqual(self.m.prepare(),0); self.assertEqual(self.m.runtime.read_bytes(),b'OTHER=value\n')

    def test_disable_active_selection(self):
        self.begin(); state=self.m.state(); state['status']='active'; self.m.write_state(state); self.m.opts['dashboard']=False
        self.verify_backend(); self.assertEqual(self.m.prepare(),0); self.assertEqual(self.m.state()['status'],'rollback-pending'); self.assertEqual(self.m.finish_rollback(),0)

    def test_real_container_ownership_rejection(self):
        m=web.Migration(self.root); c=copy.deepcopy(self.obj); c.update(State={'Running':True},Mounts=[],NetworkSettings={}); c['Config']['Labels']={'com.docker.compose.project':'foreign'}
        m.run=Mock(side_effect=[(c['Id']+'\n').encode(),json.dumps([c]).encode()])
        with self.assertRaises(web.Refused): m.container()

    def test_safe_port_and_scope_contract(self):
        compose=web.yaml.safe_load((ROOT/'stack/compose.yaml').read_text())
        self.assertIn('${DASHBOARD_HOST_BIND:-127.0.0.1}:${DASHBOARD_HOST_PORT:-9119}:9119',compose['services']['hermes']['ports'])
        self.assertIn('--pull never --no-build --no-deps --force-recreate hermes',SOURCE)
        self.assertIn('wait_live_multiplex_gateway_configure 45',SOURCE)
        self.assertIn('verify_live_resource_policy_limits || return 1',SOURCE)
        self.assertIn('--verify-managed-webapp',(ROOT/'stack/manage.sh').read_text())


if __name__=='__main__':
    unittest.main(verbosity=2)
