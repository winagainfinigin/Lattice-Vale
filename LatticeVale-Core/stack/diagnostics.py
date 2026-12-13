#!/usr/bin/env python3
from __future__ import annotations
import argparse,json,sys,os,re,ipaddress,subprocess,secrets,urllib.request,urllib.error
from pathlib import Path
sys.dont_write_bytecode=True
from latticevale_arch import load_json,parse_compatibility,parse_env_state,schema_value,validate_runtime_policy_state

def observe_container_exposure(root: Path) -> dict:
    """Report local Docker publication/privilege observations, not reachability.

    Only the exact Compose project/working directory is in scope. No environment,
    command lines, bind-source paths, tokens, or raw inspect errors are returned.
    """
    env = os.environ.copy()
    for name in ('DOCKER_CONTEXT','DOCKER_TLS','DOCKER_TLS_VERIFY','DOCKER_CERT_PATH','DOCKER_API_VERSION'):
        env.pop(name, None)
    env['DOCKER_HOST'] = 'unix:///var/run/docker.sock'
    def run(argv):
        return subprocess.run(['docker', *argv], cwd=root, env=env, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              timeout=8, check=True).stdout
    try:
        ids = run(['ps','-aq','--filter','label=com.docker.compose.project=hermesstack']).split()
        if not ids:
            return {'status':'NO_CONTAINERS','findings':[]}
        if len(ids)>128 or any(not re.fullmatch(r'[a-f0-9]{12,64}', i) for i in ids):
            raise ValueError('invalid inventory')
        rows = json.loads(run(['inspect','--type','container',*ids]))
        findings = []
        inspected = 0
        for row in rows:
            labels = (row.get('Config') or {}).get('Labels') or {}
            if labels.get('com.docker.compose.project') != 'hermesstack' or labels.get('com.docker.compose.project.working_dir') != str(root):
                continue
            service = labels.get('com.docker.compose.service','')
            if not re.fullmatch(r'[a-zA-Z0-9_.-]{1,80}', service):
                service = '(unknown)'
            inspected += 1
            host = row.get('HostConfig') or {}
            def finding(code, **kwargs):
                findings.append({'service':service,'code':code,**kwargs})
            if host.get('Privileged') is True:
                finding('PRIVILEGED_CONTAINER')
            if host.get('NetworkMode') == 'host' or host.get('PidMode') == 'host' or host.get('IpcMode') == 'host':
                finding('HOST_NAMESPACE')
            if host.get('CapAdd'):
                finding('ADDITIONAL_CAPABILITIES')
            for mount in row.get('Mounts') or []:
                dest, source = str(mount.get('Destination','')), str(mount.get('Source',''))
                if source.endswith('/docker.sock') or dest.endswith('/docker.sock') or source.endswith('/containerd.sock') or dest.endswith('/containerd.sock'):
                    finding('ENGINE_SOCKET_MOUNT')
                if source in ('/','/etc','/proc','/sys','/dev','/var/run','/run','/var/lib/docker','/var/lib/containerd') or re.fullmatch(r'/mnt/[a-z]',source):
                    finding('BROAD_HOST_MOUNT', writable=bool(mount.get('RW')))
            # Effective ports can differ from configured ports when stopped.
            ports = (row.get('NetworkSettings') or {}).get('Ports') or {}
            for port, binds in ports.items():
                if not re.fullmatch(r'\d{1,5}/(?:tcp|udp|sctp)',port):
                    continue
                for binding in binds or []:
                    address = str(binding.get('HostIp') or '')
                    try:
                        local = ipaddress.ip_address(address).is_loopback
                    except ValueError:
                        local = False
                    hostport = str(binding.get('HostPort') or '')
                    if not local:
                        # NAT relay uses broader WSL binds for Dashboard/Synapse
                        # intentionally. This is a review item, not a public-access claim.
                        finding('NON_LOOPBACK_PUBLICATION', containerPort=port,
                                hostPort=hostport if hostport.isdigit() else 'unknown',
                                bindKind='wildcard' if address in ('','0.0.0.0','::') else 'specific')
        return {'status':'OBSERVED' if inspected else 'NO_OWNED_CONTAINERS','inspected':inspected,
                'findings':findings,'scope':'local Docker metadata; LAN, Windows firewall and tailnet reachability not tested'}
    except (OSError,ValueError,TypeError,AttributeError,subprocess.SubprocessError):
        return {'status':'UNVERIFIED','findings':[],'scope':'local Docker inspection unavailable'}


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def observe_http_auth(root: Path) -> dict:
    """Advisory, non-mutating loopback status probes; no credentials or bodies printed."""
    options=load_json(root/'install-options.json',{})
    if not isinstance(options,dict):
        return {'status':'UNVERIFIED'}
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),_NoRedirect())
    def status(port,path,token=None):
        try:
            if type(port) is not int or not 1<=port<=65535:
                return None
            headers={} if token is None else {'Authorization':'Bearer '+token}
            with opener.open(urllib.request.Request(f'http://127.0.0.1:{port}{path}',headers=headers),timeout=3) as resp:
                return resp.status
        except urllib.error.HTTPError as exc:
            code=exc.code
            exc.close()
            return code
        except (OSError,ValueError,TypeError):
            return None
    # /v1/models is a read-only OpenAI-compatible API route. A missing route,
    # stopped service, or nonstandard auth mechanism is inconclusive, not a failure.
    api_port=options.get('hermesApiPort',8642)
    absent=status(api_port,'/v1/models')
    wrong=status(api_port,'/v1/models','latticevale-invalid-'+secrets.token_hex(16))
    api={'missingCredentialHttp':absent,'invalidCredentialHttp':wrong,
         'status':'REJECTED' if absent in (401,403) and wrong in (401,403) else
                  'REVIEW' if any(isinstance(x,int) and 200<=x<300 for x in (absent,wrong)) else 'UNVERIFIED'}
    out={'hermesApi':api,'scope':'negative loopback probes only; no valid credential, session or WebSocket testing'}
    if options.get('dashboard') is True:
        # Dashboard root may legitimately return a login page or redirect. Do not
        # infer authentication enforcement from an HTTP 200 or 302 alone.
        out['dashboard']={'rootHttp':status(options.get('dashboardLocalPort',9119),'/'),
                          'status':'CONNECTIVITY_ONLY'}
    return out


def main()->int:
    p=argparse.ArgumentParser(description='Read-only canonical LatticeVale diagnostics.')
    p.add_argument('--stack',default='.'); p.add_argument('--json',action='store_true'); a=p.parse_args(); root=Path(a.stack).resolve()
    files={
      'hardware':'data/latticevale/hardware-capabilities.json','backends':'data/latticevale/backend-capabilities.json','policy':'data/latticevale/runtime-policy.json','health':'data/latticevale/backend-health.json'}
    payload={'schema':1,'stack':str(root),'states':{},'issues':[]}
    for key,rel in files.items():
        value=load_json(root/rel,None); payload['states'][key]=value
        if not isinstance(value,dict): payload['issues'].append({'code':'GENERATED_STATE_MISSING','state':key,'path':rel})
    compat=parse_compatibility(root/'compatibility.conf')
    if (root/'.latticevale-resource-state').is_file():
        try: validate_runtime_policy_state(parse_env_state(root/'.latticevale-resource-state'),compat)
        except Exception as exc: payload['issues'].append({'code':'POLICY_VALIDATION_FAILED','detail':str(exc)})
    hw=payload['states'].get('hardware') or {}; be=payload['states'].get('backends') or {}
    summary={
      'windowsGpuCount':len(((hw.get('windows') or {}).get('gpus') or [])) if isinstance(hw,dict) else 0,
      'wslDxg':bool((((hw.get('wsl') or {}).get('dxg') or {}).get('present'))) if isinstance(hw,dict) else False,
      'wslRenderNodeCount':len(((hw.get('wsl') or {}).get('driRenderNodes') or [])) if isinstance(hw,dict) else 0,
      'selectedBackend':((be.get('selection') or {}).get('inferenceBackend')) if isinstance(be,dict) else None,
      'selectedTextBackend':((be.get('selection') or {}).get('textBackend')) if isinstance(be,dict) else None,
      'selectedOllamaAcceleration':((be.get('selection') or {}).get('ollamaAcceleration')) if isinstance(be,dict) else None,
    }
    payload['exposure']=observe_container_exposure(root)
    payload['httpAuth']=observe_http_auth(root)
    payload['summary']=summary; payload['overall']='OK' if not payload['issues'] else 'NEEDS_ATTENTION'
    if a.json: print(json.dumps(payload,indent=2,sort_keys=True))
    else:
        print('== LatticeVale canonical diagnostics =='); print(f"Overall: {payload['overall']}")
        for k,v in summary.items(): print(f"{k}: {v}")
        for issue in payload['issues']: print(f"- {issue}")
        print("Exposure observations (advisory): " + json.dumps(payload['exposure'],sort_keys=True))
        print("HTTP authentication observations (advisory): " + json.dumps(payload['httpAuth'],sort_keys=True))
    return 0 if not payload['issues'] else 1
if __name__=='__main__': raise SystemExit(main())
