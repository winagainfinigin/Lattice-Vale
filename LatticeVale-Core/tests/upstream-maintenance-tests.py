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


class RegressionQCTests(unittest.TestCase):
    """Exercise the actual helpers with isolated Docker/SQL/QMD observations."""
    def setUp(self):
        import runpy
        self.up = types.SimpleNamespace(**runpy.run_path(str(ROOT/'stack/managed-upstreams.py')))
        self.audit = types.SimpleNamespace(**runpy.run_path(str(ROOT/'stack/state-audit.py')))
        # runpy functions retain their original global dictionaries; patch those.
        self.g = self.up.deployment_inventory.__globals__
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        (self.root/'data/latticevale').mkdir(parents=True)
        (self.root/'.env').write_text('')
        self.tag = 'sha256:'+'a'*64
        self.old = 'sha256:'+'b'*64

    def completed(self, out='', rc=0):
        import subprocess
        return subprocess.CompletedProcess([],rc,out,'')

    def inventory(self, changed=(), foreign=(), stopped=()):
        channels=self.up.DEPLOYMENT_CHANNELS
        model={'name':'hermesstack','services':{name:{'image':spec[1], 'container_name':('hermes-agent' if name=='hermes' else 'hermes-'+name)} for name,spec in channels.items()}}
        def invoke(args, **kw):
            if args[:3]==['docker','compose','config']:
                return self.completed(json.dumps(model))
            if args[:3]==['docker','image','inspect']:
                return self.completed(self.tag)
            if args[:3]==['docker','container','inspect']:
                name=args[3]; service='hermes' if name=='hermes-agent' else name[7:]
                obj={'Name':'/'+name,'Image':self.old if service in changed else self.tag,
                     'Id':hashlib.sha256(service.encode()).hexdigest(),
                     'State':{'Running':service not in stopped},
                     'Config':{'Image':channels[service][1], 'Labels':{'com.docker.compose.project':'foreign' if service in foreign else 'hermesstack',
                        'com.docker.compose.service':service,'com.docker.compose.project.working_dir':str(self.root)}}}
                return self.completed(json.dumps([obj]))
            self.fail('unexpected mutating or network command '+str(args[:3]))
        opts={k:True for k in ('matrix','honcho','searxng','qmd','hermesLocalAI')}
        opts['ollamaBackend']='managed'
        with patch.dict(self.g,run=Mock(side_effect=invoke)):
            return self.up.deployment_inventory(self.root,opts)

    def test_all_selected_services_and_three_qc_mismatches(self):
        rows=self.inventory(changed=('qmd','qmd-indexer','synapse-db'))
        self.assertEqual(len(rows['services']),12)
        self.assertEqual(rows['status'],'MISMATCH')
        self.assertEqual({n for n,r in rows['services'].items() if r['status']=='MISMATCH'},{'qmd','qmd-indexer','synapse-db'})
        self.assertEqual(rows['services']['synapse-db']['localImageId'],self.tag)
        self.assertEqual(rows['services']['synapse-db']['containerImageId'],self.old)
        self.assertEqual(self.inventory()['status'],'ALIGNED')

    def test_foreign_container_and_custom_override_are_not_claimed(self):
        row=self.inventory(changed=('qmd',), foreign=('qmd',))
        self.assertEqual(row['status'],'UNVERIFIED')
        self.assertEqual(row['services']['qmd']['status'],'UNVERIFIED')
        (self.root/'compose.override.yaml').write_text('services: {}')
        self.assertEqual(self.inventory(changed=('qmd',))['status'],'PRESERVED')

    def test_stopped_container_identity_does_not_imply_running(self):
        row=self.inventory(stopped=('qmd-indexer',))
        self.assertEqual(row['services']['qmd-indexer']['status'],'ALIGNED')
        self.assertFalse(row['services']['qmd-indexer']['running'])

    def test_qmd_receipt_requires_exact_version_and_image(self):
        inputs={'recipeSha256':'c'*64,'buildModelSha256':'d'*64,'channel':'latest'}
        rows={'qmd':('a'*64,self.old,'MISMATCH'),'qmd-indexer':('b'*64,self.old,'MISMATCH')}
        path=self.up.qmd_receipt_path(self.root)
        with patch.dict(self.g,managed_qmd_build_inputs=Mock(return_value=inputs),qmd_tag_image_id=Mock(return_value=self.tag),qmd_runtime_rows=Mock(return_value=rows)):
            self.assertEqual(self.up.qmd_runtime_plan(self.root),(11,None))
            path.write_text(json.dumps({'schema':1,**inputs,'imageId':self.tag,'resolvedVersion':'2.9.0'}))
            rc,plan=self.up.qmd_runtime_plan(self.root)
            self.assertEqual(rc,10)
            self.assertEqual(plan['rows'],rows)
            path.write_text(json.dumps({'schema':1,**inputs,'imageId':self.old,'resolvedVersion':'2.9.0'}))
            self.assertEqual(self.up.qmd_runtime_plan(self.root),(11,None))
            path.write_text(json.dumps({'schema':1,**inputs,'imageId':self.tag,'resolvedVersion':'2.9.0-rc.1'}))
            self.assertEqual(self.up.qmd_runtime_plan(self.root),(11,None))
        with patch.dict(self.g,managed_qmd_build_inputs=Mock(return_value=None)):
            self.assertEqual(self.up.qmd_runtime_plan(self.root),(2,None))

    def test_qmd_build_pin_and_receipt_invalidation(self):
        from argparse import Namespace
        inputs={'recipeSha256':'c'*64,'buildModelSha256':'d'*64,'channel':'latest'}
        path=self.up.qmd_receipt_path(self.root); path.write_text('old receipt')
        def build(stack,args,timeout):
            self.assertFalse(path.exists())
            self.assertEqual(args,['build','--pull','--build-arg','QMD_VERSION=2.10.0','qmd'])
        # Direct receipt-validation tests remain meaningful on root CI; the
        # build entrypoint must refuse actual root execution.
        if os.geteuid()==0:
            self.assertEqual(self.up.cmd_build_qmd(Namespace(stack=str(self.root),pull=True,require_owned=True)),2)
            self.assertEqual(path.read_text(),'old receipt')
        else:
            with patch.dict(self.g,managed_qmd_build_inputs=Mock(return_value=inputs),qmd_stable_version=Mock(return_value='2.10.0'),honcho_compose=Mock(side_effect=build),qmd_tag_image_id=Mock(return_value=self.tag),qmd_built_version=Mock(return_value='2.10.0')):
                self.assertEqual(self.up.cmd_build_qmd(Namespace(stack=str(self.root),pull=True,require_owned=True)),0)
                self.assertTrue(self.up.valid_qmd_receipt(json.loads(path.read_text()),inputs,self.tag))

    def test_receipt_backed_qmd_replacement_is_scoped_and_rechecked(self):
        from argparse import Namespace
        inputs={'recipeSha256':'c'*64,'buildModelSha256':'d'*64,'channel':'latest'}
        receipt={'schema':1,**inputs,'imageId':self.tag,'resolvedVersion':'2.9.0'}
        self.up.qmd_receipt_path(self.root).write_text(json.dumps(receipt))
        rows={'qmd':('a'*64,self.old,'MISMATCH'),'qmd-indexer':('b'*64,self.old,'MISMATCH')}
        calls=[]
        def replace(stack,args,timeout):
            self.assertEqual(args[:-1],['up','-d','--pull','never','--no-build','--no-deps','--force-recreate'])
            svc=args[-1]; calls.append(svc); rows[svc]=(hashlib.sha256(svc.encode()).hexdigest(),self.tag,'ALIGNED')
        with patch.dict(self.g,managed_qmd_build_inputs=Mock(return_value=inputs),qmd_tag_image_id=Mock(return_value=self.tag),qmd_runtime_rows=Mock(side_effect=lambda stack, **kw:dict(rows)),honcho_compose=Mock(side_effect=replace),reconcile_honcho_replacement_resources=Mock(),run=Mock(return_value=self.completed('healthy'))):
            self.assertEqual(self.up.cmd_qmd_runtime(Namespace(stack=str(self.root),apply=True)),10)
            self.assertEqual(calls,['qmd','qmd-indexer'])
            self.assertEqual(self.g['reconcile_honcho_replacement_resources'].call_count,2)
            self.assertEqual(self.up.cmd_qmd_runtime(Namespace(stack=str(self.root),apply=True)),0)
            self.assertEqual(calls,['qmd','qmd-indexer'])

    def test_qmd_cycle_status_real_shell_failure_and_success(self):
        import subprocess
        for phase in ('collection','update','embed','success'):
            with self.subTest(phase=phase), tempfile.TemporaryDirectory() as d:
                root=Path(d); config=root/'config'; config.mkdir(); bin=root/'bin'; bin.mkdir()
                qmd=bin/'qmd'
                qmd.write_text('#!/bin/sh\ncase "$1" in collection) echo obsidian; [ "$QC_PHASE" != collection ];; update) [ "$QC_PHASE" != update ];; embed) echo embed >> "$QC_TRACE"; [ "$QC_PHASE" != embed ];; *) exit 1;; esac\n')
                (bin/'sleep').write_text('#!/bin/sh\nexit 17\n')
                qmd.chmod(0o755); (bin/'sleep').chmod(0o755)
                proc=subprocess.run(['sh',str(ROOT/'stack/qmd-index-cycle.sh')],env={**os.environ,'PATH':str(bin)+':'+os.environ['PATH'],'QMD_CONFIG_DIR':str(config),'QMD_INDEX_INTERVAL':'1','HOME':str(root),'QC_PHASE':phase,'QC_TRACE':str(root/'trace')},capture_output=True,text=True,timeout=15)
                self.assertEqual(proc.returncode,17)
                data=json.loads((config/'latticevale-index-status.json').read_text())
                self.assertEqual(data['phase'],{'collection':'collection-failed','update':'update-failed','embed':'embedding-failed','success':'complete'}[phase])
                self.assertEqual('QMD cycle complete' in proc.stdout,phase=='success')
                self.assertEqual('lastCycleSuccess' in data,phase=='success')
                self.assertEqual((root/'trace').exists(),phase in ('embed','success'))

    def test_qmd_index_status_not_live_or_success_after_failure(self):
        config=self.root/'data/qmd/config'; config.mkdir(parents=True)
        cache=self.root/'data/qmd/cache'; cache.mkdir(); (cache/'index.sqlite').touch()
        path=config/'latticevale-index-status.json'
        data={'schema':1,'phase':'complete','observedAt':1000,'intervalSeconds':7200,'lastCycleSuccess':1000}
        path.write_text(json.dumps(data))
        self.assertEqual(self.audit.qmd_index_observation(self.root,now=1001)['status'],'RECORDED_SUCCESS')
        self.assertEqual(self.audit.qmd_index_observation(self.root,now=10000)['status'],'OVERDUE_OR_LONG_RUNNING')
        data.update(phase='embedding-failed'); path.write_text(json.dumps(data))
        self.assertEqual(self.audit.qmd_index_observation(self.root,now=1001)['status'],'FAILED_ATTEMPT')

    def test_database_maintenance_gate(self):
        import subprocess
        body=SOURCE.split('database_manual_maintenance_due() {',1)[1].split('\n}\n',1)[0]
        for forced,answer,expected in (('false','due','due'),('false','not-due','skip'),('false','unavailable','skip'),('true','not-due','due')):
            script='set -eu\nopt_bool() { echo "$FORCED"; }\nopt_text() { echo resume; }\ntimeout() { if [ "$ANSWER" = unavailable ]; then return 1; fi; echo "$ANSWER"; }\ndatabase_manual_maintenance_due() {'+body+'\n}\nif database_manual_maintenance_due synapse-db synapse; then echo due; else echo skip; fi\n'
            proc=subprocess.run(['bash','-c',script],env={**os.environ,'FORCED':forced,'ANSWER':answer},capture_output=True,text=True,timeout=10,check=True)
            self.assertEqual(proc.stdout.splitlines()[-1],expected)

class PlatformImageIdentityTests(unittest.TestCase):
    # Exact three identities observed on Docker 29.10.1 in the user's QC.
    local = "sha256:a0aa83bb6b608d6d3471e79745b6be0fd25f09d1ae6a2ad87bb4b0074816ffbf"
    running = "sha256:5f667e716d3899b935aa34bea216fafc64aab6aa26636dae2db76881b526e614"
    manifest = "sha256:5d522d0586817f1c679d9ae2c1952fc2989fefe65d48738982b48501c558f6ee"
    media = "application/vnd.oci.image.manifest.v1+json"

    def setUp(self):
        import runpy
        self.helper = runpy.run_path(str(ROOT/'stack/latticevale_image_identity.py'))['compare_container_image']
        self.up = types.SimpleNamespace(**runpy.run_path(str(ROOT/'stack/managed-upstreams.py')))
        self.row = {'Image':self.running,'ImageManifestDescriptor':self.descriptor(self.manifest)}

    def descriptor(self, digest):
        return {'digest':digest,'mediaType':self.media,'platform':{'os':'linux','architecture':'amd64'}}

    def response(self, digest=None, *, descriptor=True, arch='amd64', rc=0):
        import subprocess
        digest = digest or self.manifest
        meta = {'Id':digest,'Os':'linux','Architecture':arch}
        if descriptor: meta['Descriptor']=self.descriptor(digest)
        return subprocess.CompletedProcess([],rc,json.dumps([meta]),'')

    def check(self, row, local, response):
        inspect=Mock(return_value=response)
        return self.helper(row,local,inspect),inspect

    def test_exact_qc_platform_manifest_equivalence(self):
        verdict,probe=self.check(self.row,self.local,self.response())
        self.assertEqual(verdict,('ALIGNED','platform manifest'))
        probe.assert_called_once_with(['docker','image','inspect','--platform','linux/amd64',self.local])
        # Exact digest equality remains provable if the experimental image
        # Descriptor field is not emitted, or no platform API call is needed.
        self.assertEqual(self.check(self.row,self.local,self.response(descriptor=False))[0][0],'ALIGNED')
        verdict,probe=self.check(self.row,self.manifest,self.response(rc=1))
        self.assertEqual(verdict[0],'ALIGNED'); probe.assert_not_called()

    def test_distinct_platform_manifest_even_with_equal_top_level_ids(self):
        different='sha256:'+'d'*64
        row={**self.row,'Image':self.local}
        self.assertEqual(self.check(row,self.local,self.response(different))[0],('MISMATCH','platform manifest'))
        self.assertEqual(self.check(row,self.local,self.response(different,descriptor=False))[0][0],'UNVERIFIED')

    def test_malformed_unavailable_wrong_platform_and_legacy(self):
        self.assertEqual(self.check(self.row,self.local,self.response(rc=1))[0][0],'UNVERIFIED')
        self.assertEqual(self.check(self.row,self.local,self.response(arch='arm64'))[0][0],'UNVERIFIED')
        self.assertEqual(self.check({**self.row,'ImageManifestDescriptor':{}},self.local,self.response())[0][0],'UNVERIFIED')
        self.assertEqual(self.check({'Image':self.running,'Driver':'overlayfs'},self.local,self.response())[0][0],'UNVERIFIED')
        for raw,expected in ((self.local,'ALIGNED'),(self.running,'MISMATCH')):
            verdict,probe=self.check({'Image':raw,'Driver':'overlay2'},self.local,self.response(rc=1))
            self.assertEqual(verdict,(expected,'legacy image ID')); probe.assert_not_called()
        self.assertEqual(self.check({'Image':'invalid'},self.local,self.response())[0][0],'UNVERIFIED')

    def test_real_deployment_inventory_consumes_platform_relation(self):
        import subprocess
        with tempfile.TemporaryDirectory() as td:
            root=Path(td).resolve(); (root/'.env').write_text('')
            model={'name':'hermesstack','services':{'hermes':{'image':'nousresearch/hermes-agent:latest','container_name':'hermes-agent'},
                'synapse':{'image':'matrixdotorg/synapse:latest','container_name':'hermes-synapse'},
                'synapse-db':{'image':'postgres:16-alpine','container_name':'hermes-synapse-db'}}}
            def invoke(argv,**kw):
                def done(out): return subprocess.CompletedProcess(argv,0,out,'')
                if argv[:3]==['docker','compose','config']: return done(json.dumps(model))
                if argv[:4]==['docker','image','inspect','--platform']:
                    self.assertEqual(argv[-1],self.local); return self.response()
                if argv[:3]==['docker','image','inspect']: return done(self.local)
                if argv[:3]==['docker','container','inspect']:
                    name=argv[3]; svc='hermes' if name=='hermes-agent' else name[7:]
                    obj={'Name':'/'+name,'Image':self.local,'Id':hashlib.sha256(svc.encode()).hexdigest(),'State':{'Running':True},
                         'Config':{'Image':model['services'][svc]['image'],'Labels':{'com.docker.compose.project':'hermesstack','com.docker.compose.service':svc,'com.docker.compose.project.working_dir':str(root)}}}
                    if svc=='synapse-db': obj.update(self.row)
                    return done(json.dumps([obj]))
                self.fail('unexpected operation: '+str(argv))
            with patch.dict(self.up.deployment_inventory.__globals__,run=Mock(side_effect=invoke)):
                report=self.up.deployment_inventory(root,{'matrix':True})
            self.assertEqual(report['status'],'ALIGNED')
            self.assertEqual(report['services']['synapse-db']['identityEvidence'],'platform manifest')
            self.assertEqual(report['services']['synapse-db']['containerImageId'],self.running)

    def test_scoped_search_equivalence_never_recreates(self):
        from argparse import Namespace
        with tempfile.TemporaryDirectory() as td:
            row={**self.row,'Id':'1'*64,'State':{'Running':True}}
            g=self.up.cmd_search_images.__globals__
            with patch.dict(g,scoped_search_model=Mock(return_value=('searxng-valkey','valkey/valkey:8-alpine')),
                            scoped_search_container=Mock(return_value=row),scoped_search_local_image=Mock(return_value=(self.local,[])),
                            run=Mock(return_value=self.response()),honcho_compose=Mock()):
                self.assertEqual(self.up.cmd_search_images(Namespace(stack=td,keys='VALKEY_IMAGE',phase='reconcile')),0)
                g['honcho_compose'].assert_not_called()
                g['run'].return_value=self.response(rc=1)
                self.assertEqual(self.up.cmd_search_images(Namespace(stack=td,keys='VALKEY_IMAGE',phase='reconcile')),1)
                g['honcho_compose'].assert_not_called()

class VerifyImageGuidanceTests(unittest.TestCase):
    def test_healthy_equivalence_and_genuine_drift_advice(self):
        import subprocess
        manage=(ROOT/'stack/manage.sh').read_text()
        body=manage.split('\nverify() {',1)[1].split('\n}\n',1)[0]
        for overall, alignment, pending, code, expected in (
            ('HEALTHY','ALIGNED',False,0,'HEALTHY (confirmed twice)'),
            ('HEALTHY','UNVERIFIED',True,0,'some deployment/profile evidence remains unverified'),
            ('NEEDS_REPAIR','MISMATCH',False,2,'Resume / repair alone may preserve this condition')):
            with self.subTest(alignment=alignment):
                audit={'overall':overall,'serviceHealth':'HEALTHY','deployment':{'status':alignment},'verificationPending':pending,'windowsFollowup':[],'honchoProfiles':[]}
                script='docker_ready() { return 0; }\npython3() { printf "%s\\n" "$AUDIT"; }\nstatus() { :; }\nverify() {'+body+'\n}\nverify 5\n'
                proc=subprocess.run(['bash','-c',script],env={**os.environ,'AUDIT':json.dumps(audit)},text=True,capture_output=True,timeout=10)
                self.assertEqual(proc.returncode,code,proc.stdout+proc.stderr)
                self.assertIn(expected,proc.stdout+proc.stderr)

if __name__=='__main__':
    unittest.main(verbosity=2)
