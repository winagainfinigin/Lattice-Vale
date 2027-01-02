from pathlib import Path
import ast
import importlib.util
import os
import socket
import textwrap
from unittest.mock import patch
import sys
import types
import json
import subprocess
import tempfile
import yaml

ROOT = Path(__file__).resolve().parents[1]
VERSION = (ROOT / "VERSION.txt").read_text(encoding="ascii").strip()
CONFIGURE = (ROOT / "stack" / "configure-stack.sh").read_text(encoding="utf-8")

assert VERSION in {"14.4.7","14.4.8","14.4.81","14.4.82","14.4.83","14.4.84","14.4.85","14.5.0","14.5.1","14.5.2","14.5.3","14.5.4","14.5.42","14.5.43","14.5.44",'14.5.45','14.5.46','14.5.47','14.6.0','14.6.1','14.6.2','14.6.3','14.6.4','14.6.5','14.6.6','14.6.7','14.6.9','14.7.0','14.7.1','14.7.2','14.7.3','14.7.4','14.7.5'}, VERSION
assert "integrations) printf '5' ;;" in CONFIGURE
assert "web['search_backend']='searxng'" in CONFIGURE
assert "web['extract_backend']='latticevale-local'" in CONFIGURE
assert "shared in {'','searxng'}" in CONFIGURE
assert "extract in {'','searxng','latticevale-local'}" in CONFIGURE
assert "latticevale-web-extract" in CONFIGURE
assert "register_web_search_provider" in CONFIGURE
assert "follow_redirects=False" in CONFIGURE
assert "create_ssrf_safe_client" in CONFIGURE
assert "normalize_url_for_request" in CONFIGURE
assert "sensitive_query_param_name" in CONFIGURE
assert "is_safe_url" in CONFIGURE
assert "_MAX_RESPONSE_BYTES = 2_000_000" in CONFIGURE
assert "_MAX_OUTPUT_CHARS = 250_000" in CONFIGURE
assert "_MAX_REDIRECTS = 5" in CONFIGURE
assert "browser['cloud_provider']='local'" in CONFIGURE
assert "web_extract_aux.setdefault('timeout',360)" in CONFIGURE

# Explicit non-SearXNG shared/extract providers remain authoritative: the local extractor
# is selected only when both the shared fallback and extract choice are empty/SearXNG.
config_block = CONFIGURE[CONFIGURE.index("# SearXNG is Hermes' keyless search backend"):CONFIGURE.index("if opts.get('qmd'):", CONFIGURE.index("# SearXNG is Hermes' keyless search backend"))]
assert "shared in {'','searxng'}" in config_block
assert "extract in {'','searxng','latticevale-local'}" in config_block
assert "else:\n        enabled=[x for x in enabled if x not in {'web/latticevale-web-extract','latticevale-web-extract'}]" in config_block

# Execute the exact managed-profile config heredoc against representative repair/install
# states. This guards preservation semantics rather than merely checking source strings.
stage_marker = "python3 - install-options.json data/hermes .installer-managed-profiles .installer-temporary-standalone-profiles.json <<'PY'\n"
stage_start = CONFIGURE.index(stage_marker) + len(stage_marker)
stage_end = CONFIGURE.index("\nPY\n", stage_start)
stage_source = CONFIGURE[stage_start:stage_end]
plugin_marker = "python3 - data/hermes .installer-managed-profiles <<'PY_LATTICEVALE_WEB_EXTRACT_PLUGIN'\n"
plugin_start = CONFIGURE.index(plugin_marker) + len(plugin_marker)
plugin_end = CONFIGURE.index("\nPY_LATTICEVALE_WEB_EXTRACT_PLUGIN\n", plugin_start)
plugin_source = CONFIGURE[plugin_start:plugin_end]


def run_profile_scenario(initial_web, searxng=True, initial_browser=None, initial_auxiliary=None, initial_tool_gateway=None, env_lines=None):
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        hermes = base / "data" / "hermes"
        assistant = hermes / "profiles" / "assistant"
        assistant.mkdir(parents=True)
        initial = {
            "skills": {"write_approval": False},
            "plugins": {"enabled": [], "disabled": []},
        }
        if initial_web is not None:
            initial["web"] = initial_web
        if initial_browser is not None:
            initial["browser"] = initial_browser
        if initial_auxiliary is not None:
            initial["auxiliary"] = initial_auxiliary
        if initial_tool_gateway is not None:
            initial["tool_gateway"] = initial_tool_gateway
        for cfg_path in (hermes / "config.yaml", assistant / "config.yaml"):
            cfg_path.write_text(yaml.safe_dump(initial, sort_keys=False), encoding="utf-8")
        if env_lines:
            (hermes / ".env").write_text("\n".join(env_lines) + "\n", encoding="utf-8")
            (assistant / ".env").write_text("\n".join(env_lines) + "\n", encoding="utf-8")
        opts = {
            "searxng": searxng,
            "kanban": False,
            "dashboard": False,
            "qmd": False,
            "honcho": False,
        }
        opts_path = base / "install-options.json"
        managed = base / ".installer-managed-profiles"
        temporary = base / ".installer-temporary-standalone-profiles.json"
        opts_path.write_text(json.dumps(opts), encoding="utf-8")
        managed.write_text("assistant\n", encoding="utf-8")
        temporary.write_text("{}\n", encoding="utf-8")
        stage_py = base / "stage.py"
        stage_py.write_text(stage_source, encoding="utf-8")
        subprocess.run(
            [sys.executable, str(stage_py), str(opts_path), str(hermes), str(managed), str(temporary)],
            cwd=base,
            check=True,
            capture_output=True,
            text=True,
        )
        plugin_py = base / "plugin.py"
        plugin_py.write_text(plugin_source, encoding="utf-8")
        subprocess.run(
            [sys.executable, str(plugin_py), str(hermes), str(managed)],
            cwd=base,
            check=True,
            capture_output=True,
            text=True,
        )
        root_cfg = yaml.safe_load((hermes / "config.yaml").read_text(encoding="utf-8")) or {}
        assistant_cfg = yaml.safe_load((assistant / "config.yaml").read_text(encoding="utf-8")) or {}
        root_plugin = hermes / "plugins" / "web" / "latticevale-web-extract"
        assistant_plugin = assistant / "plugins" / "web" / "latticevale-web-extract"
        return root_cfg, assistant_cfg, root_plugin.exists(), assistant_plugin.exists()


root_cfg, assistant_cfg, root_plugin, assistant_plugin = run_profile_scenario({}, True)
for cfg in (root_cfg, assistant_cfg):
    assert cfg["web"]["search_backend"] == "searxng"
    assert cfg["web"]["extract_backend"] == "latticevale-local"
    assert cfg["browser"]["cloud_provider"] == "local"
    assert cfg["browser"]["engine"] == "auto"
    assert cfg["auxiliary"]["web_extract"]["timeout"] == 360
    assert "web/latticevale-web-extract" in cfg["plugins"]["enabled"]
assert root_plugin and assistant_plugin

# Repair must preserve explicit browser and auxiliary choices while still updating
# the installer-owned SearXNG/extraction integration.
root_cfg, assistant_cfg, _, _ = run_profile_scenario(
    {}, True,
    initial_browser={"cloud_provider": "browserbase", "engine": "auto"},
    initial_auxiliary={"web_extract": {"timeout": 75}},
)
for cfg in (root_cfg, assistant_cfg):
    assert cfg["browser"]["cloud_provider"] == "browserbase"
    assert cfg["auxiliary"]["web_extract"]["timeout"] == 75

# Other deliberate browser selections/routing remain authoritative on repair.
for browser_cfg in (
    {"cloud_provider": "browser-use", "engine": "auto"},
    {"cloud_provider": "camofox", "engine": "auto"},
    {"cloud_provider": "custom-browser", "engine": "auto", "executable_path": "/custom/chromium"},
    {"backend": "custom-backend", "engine": "auto"},
):
    root_cfg, assistant_cfg, _, _ = run_profile_scenario({}, True, initial_browser=browser_cfg)
    for cfg in (root_cfg, assistant_cfg):
        for key, value in browser_cfg.items():
            assert cfg["browser"][key] == value
        assert cfg["browser"].get("cloud_provider") != "local"

root_cfg, assistant_cfg, _, _ = run_profile_scenario(
    {}, True, initial_tool_gateway={"browser": "gateway"}
)
for cfg in (root_cfg, assistant_cfg):
    assert cfg["tool_gateway"]["browser"] == "gateway"
    assert cfg["browser"].get("cloud_provider") != "local"

# Legacy/direct cloud credentials are evidence of an intentional cloud choice even if
# cloud_provider has not yet been written into config.yaml.
for env_line in ("BROWSER_USE_API_KEY=test", "BROWSERBASE_API_KEY=test", "BROWSERBASE_PROJECT_ID=test", "CAMOFOX_URL=http://localhost:9377", "BROWSER_CDP_URL=http://127.0.0.1:9222"):
    root_cfg, assistant_cfg, _, _ = run_profile_scenario({}, True, env_lines=[env_line])
    for cfg in (root_cfg, assistant_cfg):
        assert cfg["browser"].get("cloud_provider") != "local"

# A second repair pass over LatticeVale defaults is idempotent.
root_cfg, assistant_cfg, _, _ = run_profile_scenario({}, True)
root2, assistant2, _, _ = run_profile_scenario(
    root_cfg.get("web", {}), True,
    initial_browser=root_cfg.get("browser"),
    initial_auxiliary=root_cfg.get("auxiliary"),
    initial_tool_gateway=root_cfg.get("tool_gateway"),
)
assert root2["web"] == root_cfg["web"]
assert root2["browser"] == root_cfg["browser"]
assert root2["auxiliary"] == root_cfg["auxiliary"]
assert assistant2["web"] == assistant_cfg["web"]
assert assistant2["browser"] == assistant_cfg["browser"]
assert assistant2["auxiliary"] == assistant_cfg["auxiliary"]

root_cfg, assistant_cfg, root_plugin, assistant_plugin = run_profile_scenario({"extract_backend": "tavily"}, True)
for cfg in (root_cfg, assistant_cfg):
    assert cfg["web"]["search_backend"] == "searxng"
    assert cfg["web"]["extract_backend"] == "tavily"
    assert "web/latticevale-web-extract" not in cfg["plugins"]["enabled"]
assert not root_plugin and not assistant_plugin

root_cfg, assistant_cfg, root_plugin, assistant_plugin = run_profile_scenario({"backend": "firecrawl", "extract_backend": "latticevale-local"}, True)
for cfg in (root_cfg, assistant_cfg):
    assert cfg["web"]["search_backend"] == "searxng"
    assert cfg["web"]["backend"] == "firecrawl"
    assert "extract_backend" not in cfg["web"]
assert not root_plugin and not assistant_plugin

root_cfg, assistant_cfg, root_plugin, assistant_plugin = run_profile_scenario(
    {"backend": "custom", "search_backend": "searxng", "extract_backend": "latticevale-local"},
    False,
)
for cfg in (root_cfg, assistant_cfg):
    assert cfg["web"] == {"backend": "custom"}
assert not root_plugin and not assistant_plugin


# Execute the exact production generator; do not fabricate the missing upstream
# helper or assume the provider_code literal is adjacent to the write loop.
# Optional independent checkout qualification uses the actual Hermes modules;
# the default deterministic suite models the v0.23.5 public API (no helper).
hermes_source = os.environ.get("HERMES_SOURCE_ROOT")
if hermes_source:
    sys.path.insert(0, str(Path(hermes_source).resolve()))
    from agent.web_search_provider import WebSearchProvider
    from tools import url_safety
    assert all(callable(getattr(url_safety, name, None)) for name in (
        "normalize_url_for_request", "is_safe_url", "create_ssrf_safe_client"))
    print("Testing generated provider with supplied Hermes API:", url_safety.__file__)
else:
    agent = types.ModuleType("agent")
    web_search_provider = types.ModuleType("agent.web_search_provider")
    class WebSearchProvider: pass
    web_search_provider.WebSearchProvider = WebSearchProvider
    sys.modules["agent"] = agent
    sys.modules["agent.web_search_provider"] = web_search_provider
    tools = types.ModuleType("tools")
    url_safety = types.ModuleType("tools.url_safety")
    def _fake_normalize(url):
        return str(url).strip()
    def _fake_safe(url):
        from urllib.parse import urlsplit
        return urlsplit(url).hostname not in {"127.0.0.1", "::1", "localhost", "169.254.169.254", "10.1.2.3"}
    def _fake_client(**kwargs):
        raise AssertionError("Unmocked network request")
    url_safety.normalize_url_for_request = _fake_normalize
    url_safety.is_safe_url = _fake_safe
    url_safety.create_ssrf_safe_client = _fake_client
    # Deliberately no sensitive_query_param_name; adding one masks the regression.
    sys.modules["tools"] = tools
    sys.modules["tools.url_safety"] = url_safety
    if "httpx" not in sys.modules:
        httpx = types.ModuleType("httpx")
        httpx.Timeout = lambda *a, **k: (a, k)
        sys.modules["httpx"] = httpx

# A small test of the actual installer checkpoint verifier's extractor block:
# old provider text must not be accepted just because config selects it.
verify_src = CONFIGURE.split("<<'PY_VERIFY_INTEGRATIONS'\n", 1)[1].split("\nPY_VERIFY_INTEGRATIONS", 1)[0]
verify_block = textwrap.dedent(verify_src[verify_src.index("    if extract=='latticevale-local':"):verify_src.index("    mcp=cfg.get('mcp_servers')")])
verify_code = compile(verify_block, "extractor integration checkpoint", "exec")


def check_checkpoint(home):
    scope = {"extract": "latticevale-local", "enabled": ["web/latticevale-web-extract"],
             "disabled": [], "p": home / "config.yaml"}
    try:
        exec(verify_code, scope)
        return True
    except SystemExit:
        return False


def import_generated(plugin, name):
    spec = importlib.util.spec_from_file_location(name, plugin / "__init__.py",
                                                  submodule_search_locations=[str(plugin)])
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    received = []
    module.register(types.SimpleNamespace(register_web_search_provider=received.append))
    assert len(received) == 1
    provider = received[0]
    assert isinstance(provider, WebSearchProvider)
    assert provider.name == "latticevale-local"
    assert provider.is_available() is True
    assert provider.supports_search() is False
    assert provider.supports_extract() is True
    return provider, sys.modules[name + ".provider"]


with tempfile.TemporaryDirectory() as td:
    base = Path(td)
    root = base / "hermes"
    managed = base / ".installer-managed-profiles"
    managed.write_text("assistant\nexternal\n", encoding="utf-8")
    homes = [root, root / "profiles/assistant", root / "profiles/external"]
    for home, selected in zip(homes, ("latticevale-local", "latticevale-local", "tavily")):
        home.mkdir(parents=True, exist_ok=True)
        (home / "config.yaml").write_text(yaml.safe_dump({"web": {"extract_backend": selected}}), encoding="utf-8")
    user_home = root / "profiles/user-owned"
    user_plugin = user_home / "plugins/web/latticevale-web-extract"
    user_plugin.mkdir(parents=True)
    (user_plugin / "provider.py").write_text("user-owned", encoding="utf-8")
    # Simulate a previous same-version managed plugin. The old text contains all
    # the original verifier tokens but imports the missing Hermes export.
    for home in homes[:2]:
        plugin = home / "plugins/web/latticevale-web-extract"
        plugin.mkdir(parents=True)
        (plugin / "plugin.yaml").write_text("name: latticevale-web-extract\nprovides: latticevale-local\n")
        (plugin / "__init__.py").write_text("# register_web_search_provider\n")
        (plugin / "provider.py").write_text("from tools.url_safety import sensitive_query_param_name\n# class LatticeValeLocalExtractProvider supports_extract create_ssrf_safe_client normalize_url_for_request is_safe_url follow_redirects=False\n")
        assert not check_checkpoint(home), "old managed plugin incorrectly adopted"
    def regenerate():
        subprocess.run([sys.executable, "-c", plugin_source, str(root), str(managed)],
                       check=True, capture_output=True, text=True, timeout=20)
    regenerate()
    results = []
    for i, home in enumerate(homes[:2]):
        plugin = home / "plugins/web/latticevale-web-extract"
        assert check_checkpoint(home)
        # No top-level import of a non-existent helper. Import and register
        # both default and managed named-profile files, not a source literal.
        source = (plugin / "provider.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        assert not any(isinstance(n, ast.ImportFrom) and n.module == "tools.url_safety"
                       and any(a.name == "sensitive_query_param_name" for a in n.names)
                       for n in ast.walk(tree))
        results.append(import_generated(plugin, "lv_extractor_fixture_" + str(i)))
    assert not (homes[2] / "plugins/web/latticevale-web-extract").exists()
    assert (user_plugin / "provider.py").read_text() == "user-owned"
    assert (homes[0] / "plugins/web/latticevale-web-extract/provider.py").read_bytes() == (homes[1] / "plugins/web/latticevale-web-extract/provider.py").read_bytes()
    before = (homes[0] / "plugins/web/latticevale-web-extract/provider.py").read_bytes()
    regenerate()
    assert (homes[0] / "plugins/web/latticevale-web-extract/provider.py").read_bytes() == before

    # Real Hermes destination checks may resolve public hostnames. Supply a
    # deterministic public DNS response only; never make an external request.
    def fixture_dns(host, port, *args, **kwargs):
        import ipaddress
        host = {"example.com": "93.184.216.34", "www.example.com": "93.184.216.34", "localhost": "127.0.0.1"}.get(host, host)
        try:
            address = ipaddress.ip_address(host)
        except ValueError:
            raise socket.gaierror("fixture denies unlisted DNS names")
        family = socket.AF_INET if address.version == 4 else socket.AF_INET6
        sockaddr = (str(address), port or 443) if address.version == 4 else (str(address), port or 443, 0, 0)
        return [(family, socket.SOCK_STREAM, socket.IPPROTO_TCP, "", sockaddr)]
    with patch("socket.getaddrinfo", side_effect=fixture_dns):
        for provider, module in results:
            validate = module._normalized_safe_url
            for blocked in (
                "http://127.0.0.1/", "http://[::1]/", "http://localhost/", "http://169.254.169.254/",
                "http://10.1.2.3/", "file:///etc/passwd", "ftp://example.com/", "https://user:secret@example.com/",
                "https://example.com/?token=secret", "https://example.com/?APIKey=secret", "https://example.com/?apikey=secret",
                "https://example.com/?ACCESS%5FTOKEN=secret", "https://example.com/?%2561ccess_token=secret",
                "https://example.com/?%25252561ccess%2525255ftoken=secret", "https://example.com/?access-token=",
                "https://example.com/?token", "https://example.com/?q=ok&clientsecret=secret",
                "https://example.com/?q=ok;token=secret", "https://example.com/?x-amz-credential=secret",
                "https://example.com/?x-amz-signature=secret", "https://example.com/?auth%5Btoken%5D=secret",
                "https://example.com/?x_apikey=secret", "https://example.com/?X-Amz-AccessToken=secret",
            ):
                try:
                    validate(blocked)
                except ValueError:
                    pass
                else:
                    raise AssertionError(f"private/invalid/sensitive URL was accepted: {blocked}")
            for allowed in ("https://example.com/", "https://example.com/?q=token%3Dword&page=2", "https://example.com/?monkey=1", "https://example.com/?utm_source=test", "https://example.com/?q=api_key"):
                assert validate(allowed) == allowed
            title, content = module._extract_text(
                "<html><head><title> Example </title><style>secret-style</style></head>"
                "<body><h1>Hello</h1><script>secret-script</script><p>Useful text.</p></body></html>",
                "text/html; charset=utf-8",
            )
            assert title == "Example"
            assert "Hello" in content and "Useful text." in content
            assert "secret-style" not in content and "secret-script" not in content
            _, json_text = module._extract_text('{"ok":true,"items":[1,2]}', "application/json")
            assert '"ok": true' in json_text

            # Exercise the actual provider.extract -> _fetch_text path, including
            # redirects, the secure-client arguments and visible per-URL errors.
            class Response:
                encoding = "utf-8"
                def __init__(self, status=200, headers=None, body=b"<html><title>OK</title><p>Public text.</p></html>"):
                    self.status_code = status
                    self.headers = headers if headers is not None else {"content-type": "text/html"}
                    self.body = body
                def __enter__(self): return self
                def __exit__(self, *args): return False
                def raise_for_status(self):
                    if self.status_code >= 400: raise ValueError("HTTP failure")
                def iter_bytes(self): yield self.body
            class Client:
                def __init__(self, routes): self.routes = routes; self.calls = []
                def __enter__(self): return self
                def __exit__(self, *args): return False
                def stream(self, method, url):
                    assert method == "GET"
                    self.calls.append(url)
                    return self.routes[url]
            def simulate(routes, urls):
                client = Client(routes)
                def factory(**kwargs):
                    assert kwargs["follow_redirects"] is False
                    assert kwargs["trust_env"] is False
                    return client
                with patch.object(module, "create_ssrf_safe_client", factory):
                    extracted = provider.extract(urls)
                return extracted, client.calls
            start = "https://example.com/"
            end = "https://example.com/next"
            extracted, calls = simulate({start: Response(302, {"location": "/next"}), end: Response()}, [start])
            assert calls == [start, end] and "Public text." in extracted[0]["content"]
            assert extracted[0]["metadata"]["final_url"] == end
            for target in ("http://127.0.0.1/", "http://169.254.169.254/", "https://example.com/?%2574oken=secret"):
                extracted, calls = simulate({start: Response(302, {"location": target})}, [start])
                assert calls == [start] and extracted[0].get("error") and not extracted[0]["content"]
                assert "secret" not in extracted[0]["error"]
            extracted, calls = simulate({start: Response(302, {"location": start})}, [start])
            assert len(calls) == module._MAX_REDIRECTS + 1 and "redirect" in extracted[0]["error"]
            extracted, calls = simulate({start: Response(headers={"content-type": "application/octet-stream"})}, [start])
            assert extracted[0].get("error")
            extracted, calls = simulate({start: Response(headers={"content-type": "text/plain"}, body=b"a" * (module._MAX_RESPONSE_BYTES + 1))}, [start])
            assert extracted[0]["metadata"]["truncated"] and len(extracted[0]["raw_content"]) <= module._DEFAULT_MAX_CHARS
            extracted, calls = simulate({end: Response()}, ["https://example.com/?token=secret", end])
            assert len(extracted) == 2 and extracted[0].get("error") and "Public text." in extracted[1]["content"]
            assert calls == [end]
            assert extracted[0]["url"] == "[redacted URL]"
            assert "secret" not in json.dumps(extracted[0])
            class CredentialErrorResponse(Response):
                def raise_for_status(self):
                    raise RuntimeError("upstream diagnostic included fixture-secret")
            extracted, calls = simulate({start: CredentialErrorResponse()}, [start])
            assert extracted[0]["error"] == "extraction failed (RuntimeError)"
            assert "fixture-secret" not in json.dumps(extracted[0])

print("v14.4.7+ web extraction fixtures: PASS (generated provider, profile repair, registration, safety, extraction, redirects)")
