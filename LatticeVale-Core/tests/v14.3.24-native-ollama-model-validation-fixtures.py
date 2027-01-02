from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
version = (ROOT / 'VERSION.txt').read_text(encoding='ascii').strip()
assert version in {'14.3.24','14.3.25','14.3.26','14.3.27','14.3.28','14.3.29','14.3.30','14.3.31','14.3.36','14.3.37','14.3.38','14.3.40','14.3.41','14.3.42','14.3.43','14.4.0','14.4.1','14.4.2','14.4.3','14.4.4','14.4.5','14.4.6','14.4.7','14.4.8','14.4.81','14.4.82','14.4.83','14.4.84','14.4.85','14.5.0','14.5.1','14.5.2','14.5.3','14.5.4','14.5.42','14.5.43','14.5.44','14.5.45','14.5.46','14.5.47','14.6.0','14.6.1','14.6.2','14.6.3','14.6.4','14.6.5','14.6.6','14.6.7','14.6.9','14.7.0','14.7.1','14.7.2','14.7.3','14.7.4','14.7.5'}, version

cs = (ROOT / 'stack/configure-stack.sh').read_text(encoding='utf-8')

# Native model discovery/pull stays API-based and requires no manual pre-download.
assert "base+'/api/tags'" in cs
assert "base+'/api/pull'" in cs
assert 'Selected models do not need to be pre-downloaded on Windows' in cs

# The native embedding capability check must not require the Compose network before
# infrastructure creates it. It uses the already-verified WSL relay endpoint directly.
start = cs.index('verify_honcho_embedding_model() {')
end = cs.index('\nread_yes_no() {', start)
block = cs[start:end]
assert 'if windows_native_ollama_enabled; then' in block
assert 'base="${base%/}/v1"' in block
assert "python3 - \"$model\" \"$base\" <<'PY_NATIVE_OLLAMA_EMBED_CHECK'" in block
native_start = block.index('if windows_native_ollama_enabled; then')
managed_start = block.index('  else\n    base="$(ollama_openai_base_url)"', native_start)
native_branch = block[native_start:managed_start]
assert '--network hermes-backend' not in native_branch
assert "base+'/embeddings'" in native_branch
assert "'dimensions':1536" in native_branch

# Managed Ollama still validates from the Honcho image on the real Compose backend.
managed_branch = block[managed_start:]
assert 'docker run --rm -i --network hermes-backend' in managed_branch
assert '--entrypoint /app/.venv/bin/python hermes-honcho:local' in managed_branch

print('v14.3.24 native Ollama model validation fixtures: PASS')

# 14.7.3 fresh/refresh check: exercise both actual inline scripts, without
# network requests or persistent model operations.
import io,json,sys,urllib.request,subprocess
from contextlib import redirect_stdout, redirect_stderr
from unittest.mock import Mock, patch
for marker in ('PY_NATIVE_OLLAMA_EMBED_CHECK','PY_OLLAMA_EMBED_CHECK'):
    body=block.split("<<'"+marker+"'",1)[1].split('\n',1)[1].split('\n'+marker+'\n',1)[0]
    for vector, expected in [([0.0]*1536,0),([False]*1536,1),([float('inf')]*1536,1),([0]*1535,1)]:
        response=Mock(); response.__enter__=Mock(return_value=io.BytesIO(json.dumps({'data':[{'embedding':vector}]}).encode())); response.__exit__=Mock(return_value=False)
        opener=Mock(); opener.open.return_value=response
        with patch.object(urllib.request,'build_opener',return_value=opener) as builder, patch.object(sys,'argv',['-','fixture:4b','http://ollama:11434/v1']), redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            try:
                exec(compile(body,'<installer-embedding>','exec'),{})
                rc=0
            except SystemExit as exc:
                rc=exc.code
        assert rc==expected, (marker,rc,expected)
        assert builder.call_args.args[0].proxies == {}
        assert builder.call_args.args[1].redirect_request(None,None,None,None,None,'http://external.invalid') is None
        opener.open.assert_called_once()
        assert opener.open.call_args.kwargs['timeout']==180

# Test actual Bash function control flow: successful probe cleans up; failed
# request (including timeout) never submits another model operation.
for native in (True,False):
    for code in (0,1,124,137):
        stub='''
windows_native_ollama_enabled() { return %d; }
native_ollama_ready_base_url() { printf 'http://127.0.0.1:11435'; }
ollama_openai_base_url() { printf 'http://ollama:11434/v1'; }
windows_host_ip() { printf '127.0.0.1'; }
timeout() { cat >/dev/null; return %d; }
unload_ollama_model() { printf 'UNLOAD_CALLED\\n'; }
''' % (0 if native else 1, code)
        p=subprocess.run(['bash','-c',stub+'\n'+block+'\nverify_honcho_embedding_model fixture:4b'],text=True,capture_output=True,timeout=10)
        assert p.returncode==code, (native,code,p.returncode,p.stderr)
        assert ('UNLOAD_CALLED' in p.stdout)==(code==0), (native,code,p.stdout)
print('14.7.3 installer embedding validation: finite vectors, direct no-redirect path, failure/no-unload and success cleanup PASS')
