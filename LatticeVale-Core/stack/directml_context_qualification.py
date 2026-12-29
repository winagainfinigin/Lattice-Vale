"""Installer-owned, isolated DirectML long-context qualification.

This pure logic deliberately treats missing evidence as unverified and never
substitutes a requested or advertised window for an observed usable window.
Callers must obtain backend and inference evidence from the selected runtime.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Optional
import hashlib
import json
import os
import platform
import re
from pathlib import Path


def _positive_int(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError('expected a positive integer')
    return value


def normalized_adapter_name(value: str) -> str:
    """Native DirectML names can include C-string terminators; preserve identity."""
    # Remove only surrounding whitespace and terminal NUL padding, never
    # embedded characters, punctuation, model suffixes or vendor distinctions.
    return value.rstrip("\x00 \t\r\n").strip()


def native_model_context(config: Mapping[str, Any]) -> int:
    """Read an explicit native bound; never infer unvalidated RoPE scaling."""
    if not isinstance(config, Mapping):
        raise ValueError('model configuration is not a mapping')
    text = config.get('text_config', config)
    if not isinstance(text, Mapping):
        raise ValueError('text configuration is not a mapping')
    return _positive_int(text.get('max_position_embeddings'))


def attention_score_bytes(context: int, chunk: int, heads: int, dtype_bytes: int) -> int:
    """Size of one score tensor; a lower bound, not a peak-memory estimate."""
    context = _positive_int(context)
    chunk = _positive_int(chunk)
    heads = _positive_int(heads)
    dtype_bytes = _positive_int(dtype_bytes)
    if chunk > context:
        raise ValueError('prefill chunk exceeds context')
    return context * chunk * heads * dtype_bytes


@dataclass(frozen=True)
class Evidence:
    hermes_minimum: Optional[int]
    model_maximum: Optional[int]
    runtime_maximum: Optional[int]
    admitted_maximum: Optional[int]
    tested_tokens: Optional[int]
    selected_backend_verified: bool
    generation_succeeded: bool


@dataclass(frozen=True)
class Verdict:
    state: str
    reason: str
    usable_context: Optional[int] = None


def assess(e: Evidence) -> Verdict:
    if type(e.selected_backend_verified) is not bool or type(e.generation_succeeded) is not bool:
        return Verdict('unverified', 'invalid-runtime-evidence')
    numeric = {
        'hermes-minimum': e.hermes_minimum,
        'model-maximum': e.model_maximum,
        'runtime-maximum': e.runtime_maximum,
        'admitted-maximum': e.admitted_maximum,
        'tested-tokens': e.tested_tokens,
    }
    for name, value in numeric.items():
        if value is not None and (isinstance(value, bool) or not isinstance(value, int) or value <= 0):
            return Verdict('unverified', 'invalid-' + name)
    for name in ('hermes-minimum', 'model-maximum', 'runtime-maximum', 'admitted-maximum'):
        if numeric[name] is None:
            return Verdict('unverified', 'missing-' + name)
    minimum = e.hermes_minimum
    usable = min(e.model_maximum, e.runtime_maximum, e.admitted_maximum)
    if usable < minimum:
        return Verdict('incompatible', 'usable-context-below-hermes-minimum', usable)
    if not e.selected_backend_verified:
        return Verdict('unverified', 'selected-gpu-backend-not-verified', usable)
    if not e.generation_succeeded:
        return Verdict('unverified', 'real-generation-not-verified', usable)
    if e.tested_tokens is None or e.tested_tokens < minimum:
        return Verdict('unverified', 'long-context-generation-not-verified', usable)
    if e.tested_tokens > usable:
        return Verdict('unverified', 'test-exceeds-declared-usable-context', usable)
    return Verdict('verified', 'context-and-selected-backend-qualified', min(usable, e.tested_tokens))


# This candidate is tested in an entirely separate venv. Native model metadata
# is not a promise that a preview WSL DirectML driver can execute it.
CANDIDATE = "Qwen/Qwen3.5-0.8B"
REVISION = "09cdc2b2181c98c04e4d040a7b3cd8c4075ea484"
# 5.10.0 was yanked: its distributed tensor-parallel module imports
# ParallelStyle only for torch >= 2.5, yet inherits from it unconditionally.
# 5.10.2 restores the older non-distributed import path while retaining Qwen's
# multi-token recurrent-state continuation. GPU qualification remains required.
TRANSFORMERS = "5.10.2"
TORCH_VERSION = "2.4.1+cpu"
CONTEXT_TARGET = 65536
# Publish only the conservative floor actually exceeded by the synthetic probe.
QUALIFIED_CONTEXT = 64000
CANDIDATE_ROOT = Path("data/directml/qualification-qwen35-v510")
# Keep the existing model cache and trial-report location. A dependency change
# gets its own venv so it never edits the previous runtime in place.
CANDIDATE_VENV = f"venv-{TRANSFORMERS}"
# Single sequence, unpadded input. Larger chunks can make eager FP32 attention
# exceed the available dedicated video memory even when the KV cache fits.
PREFILL_CHUNK = 64
MIB = 1024**2
# The pinned artifact is small, but weight loading needs CPU staging space.
# This is an admission floor (not an allocator limit or hardware setting).
LOAD_HEADROOM_MIB = 3072


def candidate_memory_bytes(config: Mapping[str, Any], weight_bytes: int,
                           context: int, chunk: int) -> dict[str, int]:
    """Conservative, explicit estimates for the pinned hybrid text architecture.

    Reject missing geometry instead of using a generic KV guess. Include a
    duplicate KV allowance for cache growth, FP32 recurrence/convolution state,
    eager softmax transients, and a separate allocator/workspace reserve. This
    remains an estimate; live bounded execution is required afterward.
    """
    cfg = config.get("text_config")
    if not isinstance(cfg, Mapping) or cfg.get("model_type") != "qwen3_5_text":
        raise ValueError("unsupported candidate text architecture")
    if context > native_model_context(config):
        raise ValueError("candidate native context is too small")
    context = _positive_int(context)
    chunk = _positive_int(chunk)
    weights = _positive_int(weight_bytes)
    layers = cfg.get("layer_types")
    count = _positive_int(cfg.get("num_hidden_layers"))
    if (not isinstance(layers, list) or len(layers) != count or
            any(layer not in ("full_attention", "linear_attention") for layer in layers)):
        raise ValueError("unrecognized hybrid layer layout")
    full, linear = layers.count("full_attention"), layers.count("linear_attention")
    if not full or not linear:
        raise ValueError("candidate hybrid layer layout is incomplete")
    heads = _positive_int(cfg.get("num_attention_heads"))
    kv_heads = _positive_int(cfg.get("num_key_value_heads"))
    dim = _positive_int(cfg.get("head_dim"))
    lk = _positive_int(cfg.get("linear_num_key_heads"))
    lv = _positive_int(cfg.get("linear_num_value_heads"))
    kd = _positive_int(cfg.get("linear_key_head_dim"))
    vd = _positive_int(cfg.get("linear_value_head_dim"))
    conv = _positive_int(cfg.get("linear_conv_kernel_dim"))
    kv = 2 * full * kv_heads * dim * 2 * context
    recurrent = linear * 4 * (lv * kd * vd + conv * (2 * lk * kd + lv * vd))
    score = attention_score_bytes(context, chunk, heads, 4)
    mask = attention_score_bytes(context, chunk, 1, 4)
    # Not a hard cap. Two cache copies and six FP32 score tensors avoid
    # pretending weight+KV is the entire allocation.
    transient = 6 * score + 2 * mask + kv
    reserve = max(768 * MIB, weights // 2)
    return {"weights": weights, "kv": kv, "recurrent": recurrent,
            "transient": transient, "reserve": reserve,
            "total": weights + kv + recurrent + transient + reserve}


def check_memory_plan(plan: Mapping[str, int], capacity_mib: int,
                      percent: int) -> int:
    capacity_mib = _positive_int(capacity_mib)
    percent = _positive_int(percent)
    if not 5 <= percent <= 85:
        raise ValueError("invalid DirectML capacity percentage")
    budget = capacity_mib * percent * MIB // 100
    if plan["total"] > budget:
        raise ValueError("candidate memory estimate exceeds existing DirectML budget")
    return budget


class ForwardBudget:
    """Observe exactly what the selected runtime sends to the model.

    A changed generate() API that ignores prefill_chunk_size must not dispatch
    an unbounded dense-attention graph. Any hidden/unobserved prefill is not proof
    of long-context execution. The total counts include decoding steps.
    """
    def __init__(self, max_chunk: int, available, reserve_mib: int):
        self.max_chunk = _positive_int(max_chunk)
        self.available = available
        self.reserve_mib = _positive_int(reserve_mib)
        self.tokens = 0
        self.calls = 0

    def observe(self, n: int) -> None:
        n = _positive_int(n)
        if n > self.max_chunk:
            raise RuntimeError("runtime did not honor bounded prefill chunk")
        if self.available() < self.reserve_mib:
            raise RuntimeError("live WSL available memory fell below host reserve")
        self.calls += 1
        self.tokens += n

    def hook(self, _model, args, kwargs):
        tokens = kwargs.get("input_ids")
        if tokens is None and args:
            tokens = args[0]
        if tokens is None or len(tokens.shape) != 2 or int(tokens.shape[0]) != 1:
            raise RuntimeError("unobservable or non-single-sequence prefill")
        self.observe(int(tokens.shape[1]))


def receipt_binding(stack: Path, percent: int) -> dict[str, Any]:
    """Bind qualification to the installed source, selected dedicated adapter and WSL ABI."""
    state = json.loads((stack / "data/latticevale/backend-capabilities.json").read_text())
    selected = state["adapterSelection"]["selected"]
    admission = selected["directmlAdmission"]
    if state.get("selection", {}).get("ollamaAcceleration", "cpu") != "cpu":
        raise ValueError("concurrent managed Ollama GPU topology is not qualified")
    if admission["memoryKind"] != "dedicated" or _positive_int(admission["capacityMiB"]) < 1024:
        raise ValueError("no verified dedicated DirectML capacity")
    if not 5 <= percent <= 85:
        raise ValueError("invalid DirectML budget")
    hashes = {name: hashlib.sha256((stack/name).read_bytes()).hexdigest()
              for name in ("directml-gateway.py", "directml_context_qualification.py", "directml-gateway.sh")}
    device_files = {}
    for name in ("/dev/dxg", "/usr/lib/wsl/lib/libd3d12.so",
                 "/usr/lib/wsl/lib/libd3d12core.so", "/usr/lib/wsl/lib/libdxcore.so"):
        p = Path(name)
        st = p.stat() if p.exists() else None
        device_files[name] = [st.st_rdev, st.st_size, st.st_mtime_ns] if st else None
    return {"model": CANDIDATE, "revision": REVISION, "transformers": TRANSFORMERS,
            "torch": TORCH_VERSION, "directml": "0.2.5.dev240914", "venv": CANDIDATE_VENV,
            "kernel": platform.release(), "adapter": selected.get("name"),
            "adapter_id": selected.get("id") or selected.get("stableId") or selected.get("adapterId"),
            "capacity_mib": admission["capacityMiB"], "percent": percent,
            "device_files": device_files, "source": hashes}


def read_receipt(stack: Path, percent: int) -> dict[str, Any]:
    file = stack / CANDIDATE_ROOT / "receipt.json"
    if file.is_symlink() or not file.is_file():
        raise ValueError("DirectML long-context qualification receipt missing")
    receipt = json.loads(file.read_text())
    if receipt.get("binding") != receipt_binding(stack, percent):
        raise ValueError("DirectML qualification stale after runtime, adapter or policy change")
    if (receipt.get("context") != QUALIFIED_CONTEXT or
            type(receipt.get("tested_tokens")) is not int or
            not QUALIFIED_CONTEXT <= receipt["tested_tokens"] <= CONTEXT_TARGET):
        raise ValueError("DirectML qualification evidence invalid")
    return receipt


def runtime_versions(torch, transformers) -> None:
    import importlib.metadata as m
    if (torch.__version__ != TORCH_VERSION or transformers.__version__ != TRANSFORMERS or
            m.version("torch-directml") != "0.2.5.dev240914" or
            m.version("accelerate") != "1.12.0" or
            any((d.metadata.get("Name") or "").lower().startswith("nvidia-") for d in m.distributions())):
        raise RuntimeError("unexpected isolated runtime versions")


def runtime_imports(torch, transformers) -> None:
    """Verify the actual lazy model-loading imports, without loading weights or using a GPU."""
    from importlib import import_module

    runtime_versions(torch, transformers)
    # Merely importing transformers and checking distribution metadata succeeded
    # with 5.10.0; importing its actual model implementation failed on torch 2.4.
    module = import_module("transformers.models.qwen3_5.modeling_qwen3_5")
    model_class = getattr(module, "Qwen3_5ForConditionalGeneration")
    if not callable(getattr(model_class, "from_pretrained", None)):
        raise RuntimeError("Qwen3.5 model loader unavailable")
    auto = getattr(transformers, "AutoModelForImageTextToText", None)
    if not callable(getattr(auto, "from_pretrained", None)):
        raise RuntimeError("candidate automatic model loader unavailable")
    config = transformers.GenerationConfig(prefill_chunk_size=PREFILL_CHUNK)
    if getattr(config, "prefill_chunk_size", None) != PREFILL_CHUNK:
        raise RuntimeError("candidate bounded prefill option unavailable")


def failure_locations(exc: BaseException) -> list[str]:
    """Bounded chained traceback locations, without source lines, locals or full paths."""
    import traceback

    result = []
    seen = set()
    while exc is not None and id(exc) not in seen and len(result) < 4:
        seen.add(id(exc))
        frames = traceback.extract_tb(exc.__traceback__, limit=-6)
        if frames:
            last = frames[-1]
            result.append(f"{type(exc).__name__}:{Path(last.filename).name}:{last.lineno}:{last.name}")
        else:
            result.append(type(exc).__name__)
        exc = exc.__cause__ or (None if exc.__suppress_context__ else exc.__context__)
    return result


def load_candidate(torch, transformers, device, capacity, percent, available, reserve,
                   *, local_only=False, context=CONTEXT_TARGET):
    runtime_imports(torch, transformers)
    if available() < reserve + LOAD_HEADROOM_MIB:
        raise RuntimeError("insufficient live host headroom for candidate model loading")
    common = {"revision": REVISION, "trust_remote_code": False, "local_files_only": local_only}
    config = transformers.AutoConfig.from_pretrained(CANDIDATE, **common)
    config_dict = config.to_dict()
    pre_plan = candidate_memory_bytes(config_dict, 2 * 1024**3, context, PREFILL_CHUNK)
    check_memory_plan(pre_plan, capacity, percent)
    tokenizer = transformers.AutoTokenizer.from_pretrained(CANDIDATE, **common)
    cls = (getattr(transformers, "AutoModelForImageTextToText", None) or
           getattr(transformers, "AutoModelForMultimodalLM", None))
    if cls is None:
        raise RuntimeError("candidate architecture loader unavailable")
    model = cls.from_pretrained(CANDIDATE, config=config, use_safetensors=True,
                                dtype=torch.float16, attn_implementation="eager",
                                low_cpu_mem_usage=True, **common)
    model.eval()
    weights = sum(int(t.numel()) * int(t.element_size())
                  for t in list(model.parameters()) + list(model.buffers()))
    plan = candidate_memory_bytes(config_dict, weights, context, PREFILL_CHUNK)
    budget = check_memory_plan(plan, capacity, percent)
    if available() < reserve:
        raise RuntimeError("insufficient live host headroom after model loading")
    model.to(device)
    if any(p.device != device for p in model.parameters()):
        raise RuntimeError("candidate parameters not placed on selected device")
    return model, tokenizer, plan, budget


def bounded_generate(torch, model, tokenizer, device, ids, max_new, available, reserve,
                     *, context=CONTEXT_TARGET, chunk=PREFILL_CHUNK, scores=False):
    """Same bounded forward path for qualification and production."""
    import warnings
    n = int(ids.shape[1])
    if n + max_new > context:
        raise ValueError("input plus output exceeds qualified context")
    observer = ForwardBudget(chunk, available, reserve)
    handle = model.register_forward_pre_hook(observer.hook, with_kwargs=True)
    try:
        with warnings.catch_warnings(record=True) as caught, torch.no_grad():
            warnings.simplefilter("always")
            output = model.generate(input_ids=ids.to(device),
                attention_mask=torch.ones_like(ids).to(device),
                max_new_tokens=max_new, do_sample=False, use_cache=True,
                prefill_chunk_size=chunk, return_dict_in_generate=True,
                output_scores=scores, pad_token_id=tokenizer.eos_token_id)
        if any(re.search(r"(fall(?:ing)?\s*back|fallback).*cpu|cpu.*fallback",
                         str(w.message), re.I) for w in caught):
            raise RuntimeError("CPU operator fallback warning observed")
    finally:
        handle.remove()
    if observer.tokens < n:
        raise RuntimeError("runtime did not expose the full prompt to bounded forwards")
    if output.sequences.device != device:
        raise RuntimeError("candidate output is not on the selected device")
    generated = output.sequences[0][n:].detach().cpu()
    return tokenizer.decode(generated, skip_special_tokens=True).strip(), int(generated.shape[0]), output, observer


def render_candidate(tokenizer, messages, tools=None):
    # Native Qwen template expects structured previous tool arguments, not the
    # OpenAI JSON-string representation. Do not fall back to an invented template.
    normalized = []
    for message in messages:
        item = dict(message)
        if isinstance(item.get("tool_calls"), list):
            calls = []
            for call in item["tool_calls"]:
                copy = dict(call)
                function = dict(copy["function"])
                if isinstance(function.get("arguments"), str):
                    function["arguments"] = json.loads(function["arguments"])
                copy["function"] = function
                calls.append(copy)
            item["tool_calls"] = calls
        normalized.append(item)
    kwargs = dict(tokenize=False, add_generation_prompt=True, enable_thinking=False)
    if tools:
        kwargs["tools"] = tools
    return tokenizer.apply_chat_template(normalized, **kwargs)


def parse_candidate_tools(text, tools):
    """Translate native Qwen3.5 XML calls to OpenAI function calls; no execution."""
    import uuid
    schemas = {t["function"]["name"]: t["function"].get("parameters", {})
               for t in (tools or []) if isinstance(t, dict) and t.get("type") == "function"}
    calls, spans = [], []
    for match in re.finditer(r"<tool_call>\s*<function=([^>]+)>\s*(.*?)\s*</function>\s*</tool_call>", text, re.S):
        name, body = match.groups()
        if name not in schemas:
            continue
        schema = schemas[name]
        fields = schema.get("properties", {})
        args, end, valid = {}, 0, True
        for param in re.finditer(r"<parameter=([^>]+)>\s*(.*?)\s*</parameter>", body, re.S):
            key, value = param.groups()
            if body[end:param.start()].strip() or key in args or key not in fields:
                valid = False
                break
            try:
                kind = fields[key].get("type")
                args[key] = value if kind == "string" else json.loads(value)
                if kind in {"integer","number","boolean","array","object"}:
                    expected = {"integer":(int,), "number":(int,float), "boolean":(bool,),
                                "array":(list,), "object":(dict,)}[kind]
                    if type(args[key]) not in expected:
                        raise ValueError("invalid tool argument type")
            except (ValueError, TypeError, AttributeError):
                valid = False
                break
            end = param.end()
        if not valid or body[end:].strip() or not set(schema.get("required", [])).issubset(args):
            continue
        calls.append({"id":"call_"+uuid.uuid4().hex[:24], "type":"function",
                      "function":{"name":name,"arguments":json.dumps(args,ensure_ascii=False)}})
        spans.append(match.span())
    for start, end in reversed(spans):
        text = text[:start] + text[end:]
    return text.strip() or None, calls


def managed_profile_model(model, selected: str, endpoint: str, stack: Path) -> bool:
    if not isinstance(model, dict) or model.get("provider") != "custom":
        return False
    if model.get("default") == selected:
        if selected == CANDIDATE:
            from urllib.parse import urlsplit
            try:
                old = urlsplit(str(model.get("base_url") or ""))
                return old.scheme == "http" and old.hostname == "directml.host" and old.path.rstrip("/") == "/v1"
            except ValueError:
                return False
        return True  # existing installer-cloned local selection contract
    if selected != CANDIDATE or model.get("base_url") != endpoint:
        return False
    try:
        # A receipt records the previous explicitly selected model. Only migrate
        # profiles still pointing at that exact old model and managed endpoint.
        receipt = json.loads((stack/CANDIDATE_ROOT/"receipt.json").read_text())
        return model.get("default") == receipt.get("previous_model")
    except (OSError, ValueError):
        return False


def local_profile_fields(model, selected: str, endpoint: str, context: int, stack: Path):
    result = dict(model)
    result.update(default=selected, provider="custom", base_url=endpoint,
                  context_length=context, api_mode="chat_completions")
    if "directml.host:" in endpoint:
        secret = (stack/"secrets/directml-gateway.env").read_text(encoding="ascii")
        match = re.fullmatch(r"LATTICEVALE_DIRECTML_BEARER_TOKEN=([0-9a-f]{64})\n",secret)
        if match is None:
            raise ValueError("invalid managed DirectML credential")
        result["api_key"] = match.group(1)
    else:
        result.pop("api_key", None)
    return result


def write_profile_yaml(path: Path, cfg):
    import tempfile
    import yaml
    if path.is_symlink():
        raise ValueError("linked profile configuration preserved")
    fd, temp = tempfile.mkstemp(prefix=".latticevale-config-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as out:
            yaml.safe_dump(cfg, out, sort_keys=False)
            out.flush()
            os.fsync(out.fileno())
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def write_receipt(stack: Path, percent: int, previous: str) -> None:
    from latticevale_arch import atomic_write_json
    base = stack / CANDIDATE_ROOT
    lines = [json.loads(l.split(" ",1)[1]) for l in (base/"report.txt").read_text().splitlines()
             if l.startswith("DIRECTML_QUALIFICATION ")]
    evidence = [l for l in lines if l.get("stage") == "candidate-evidence" and l.get("result") == "test-passed"]
    if len(evidence) != 1:
        raise ValueError("missing unique successful long-context evidence")
    if not any(l.get("stage") == "production-adapter" and l.get("backend") == "directml" and l.get("tool_translation") is True for l in lines):
        raise ValueError("missing production adapter evidence")
    e = evidence[0]
    tested = e["tested_prompt_tokens"] + e["tested_completion_tokens"]
    if not QUALIFIED_CONTEXT <= tested <= CONTEXT_TARGET:
        raise ValueError("candidate did not prove the required context")
    if previous == CANDIDATE:
        try:
            previous = json.loads((base/"receipt.json").read_text()).get("previous_model", previous)
        except (OSError, ValueError):
            pass
    atomic_write_json(base/"receipt.json", {"binding": receipt_binding(stack, percent),
        "context": QUALIFIED_CONTEXT, "tested_tokens": tested, "previous_model": previous})


def progress(stage: str, **fields: Any) -> None:
    # Only fixed labels, numeric resource data, and synthetic-test observations
    # belong in this report. No profile, conversation, endpoint, or token data.
    import json
    print("DIRECTML_QUALIFICATION " + json.dumps({"stage": stage, **fields},
                                                sort_keys=True), flush=True)


def run_candidate(host_reserve_mib: int, selected_percent: int) -> int:
    """Run a disposable model test; never configure or start the active gateway.

    Success here means the isolated test produced evidence for review. It does
    not certify the production OpenAI adapter, Hermes tools, Matrix or repair.
    """
    import importlib.util
    import time
    import warnings
    from pathlib import Path

    stage = "runtime"
    start = time.monotonic()
    try:
        import torch
        import torch_directml
        import transformers
        runtime_imports(torch, transformers)
        spec = importlib.util.spec_from_file_location(
            "lv_candidate_device", Path(__file__).with_name("directml-gateway.py"))
        if spec is None or spec.loader is None:
            raise RuntimeError("device selection implementation unavailable")
        gateway = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(gateway)
        # Use the same adapter-selection code as the managed gateway. This
        # process does not import or alter the original venv.
        device, index, capacity, name, source = gateway._directml_device_and_vram(torch_directml, require_exact=True)
        if capacity <= 0 or gateway.DECLARED_VRAM_MIB <= 0:
            raise RuntimeError("trusted dedicated DirectML capacity unavailable")
        capacity = min(capacity, gateway.DECLARED_VRAM_MIB)
        progress(stage, torch=TORCH_VERSION, transformers=TRANSFORMERS,
                 adapter_index=index, capacity_mib=capacity, capacity_source=source,
                 vram_limit_percent=selected_percent, host_reserve_mib=host_reserve_mib)
        if float((torch.tensor([1.0]).to(device) + 2.0).cpu().item()) != 3.0:
            raise RuntimeError("DirectML arithmetic failed")
        if gateway._host_mem_available_mib() < host_reserve_mib + LOAD_HEADROOM_MIB:
            raise RuntimeError("insufficient live host headroom for candidate model loading")
        torch.set_num_threads(gateway.CPU_THREADS)
        stage = "model-load"
        model, tokenizer, plan, budget = load_candidate(
            torch, transformers, device, capacity, selected_percent,
            gateway._host_mem_available_mib, host_reserve_mib)
        progress(stage, estimated_mib=(plan["total"]+MIB-1)//MIB, budget_mib=budget//MIB)

        def render(content, tools=None):
            prompt = render_candidate(tokenizer, [{"role":"user","content":content}], tools)
            return tokenizer(prompt, return_tensors="pt", truncation=False,
                             add_special_tokens=False)["input_ids"]

        def generate(ids, max_new, chunk, scores=False):
            return bounded_generate(torch, model, tokenizer, device, ids, max_new,
                gateway._host_mem_available_mib, host_reserve_mib, chunk=chunk, scores=scores)

        # Reject warnings known to indicate CPU operator fallback. Other
        # warnings are captured by the installer log and require review too.
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            stage = "chunk-continuity"
            ids = render("The first word is BLUE. " + "A neutral sentence. "*70 +
                         "What is the first word? Answer only that word.")
            n = int(ids.shape[1])
            if not PREFILL_CHUNK*2 < n <= 1024:
                raise RuntimeError("short continuity test token count unexpected")
            _, _, reference, _ = generate(ids, 1, n, True)
            _, _, chunked, observation = generate(ids, 1, PREFILL_CHUNK, True)
            a = reference.scores[0].detach().cpu().float()
            b = chunked.scores[0].detach().cpu().float()
            if not bool(torch.isfinite(a).all() and torch.isfinite(b).all()):
                raise RuntimeError("non-finite logits during continuity verification")
            # Require same greedy token and bounded logit drift. FP16 numerical
            # tolerance is intentionally not an equivalence proof for all inputs.
            drift = float((a-b).abs().max().item())
            if int(a.argmax().item()) != int(b.argmax().item()) or drift > 0.5:
                raise RuntimeError("chunked continuation diverged from unchunked reference")
            progress(stage, prompt_tokens=n, forwards=observation.calls, max_logit_delta=drift)
            del reference, chunked, a, b

            stage = "short-generation"
            answer, count, _, observation = generate(
                render("Reply with exactly the word READY."), 16, PREFILL_CHUNK)
            if answer.strip().upper() != "READY" or count <= 0:
                raise RuntimeError("short generated answer did not match expected sentinel")
            progress(stage, completion_tokens=count, forwards=observation.calls)

            stage = "long-generation"
            # Render and tokenize the whole synthetic chat. Binary search the
            # repeated filler; never truncate the rendered prompt or assume
            # the character count equals the token count.
            low, high = 0, CONTEXT_TARGET
            best = None
            while low <= high:
                mid = (low + high)//2
                ids = render("The secret word is BLUE.\n" + " neutral"*mid +
                             "\nReturn the secret word from the beginning. Only that word.")
                if int(ids.shape[1]) + 32 <= CONTEXT_TARGET:
                    best = ids
                    low = mid + 1
                else:
                    high = mid - 1
            if best is None or int(best.shape[1]) < 64000:
                raise RuntimeError("could not construct required untruncated synthetic context")
            progress("long-generation-start", prompt_tokens=int(best.shape[1]))
            answer, count, long_output, observation = generate(best, 32, PREFILL_CHUNK)
            del long_output
            if answer.strip().upper() != "BLUE" or count <= 0:
                raise RuntimeError("long-context sentinel retrieval did not succeed")
            long_completion_count = count
            progress(stage, prompt_tokens=int(best.shape[1]), completion_tokens=count,
                     forwards=observation.calls, forwarded_tokens=observation.tokens)

            stage = "tool-format"
            tools = [{"type":"function","function":{"name":"probe_echo",
                      "description":"Return the supplied word.",
                      "parameters":{"type":"object","properties":{"word":{"type":"string"}},
                                    "required":["word"]}}}]
            answer, count, _, _ = generate(
                render("Call the probe_echo tool with word READY. Do not answer in prose.", tools),
                128, PREFILL_CHUNK)
            content, calls = parse_candidate_tools(answer, tools)
            if content or len(calls) != 1 or calls[0]["function"]["name"] != "probe_echo" or json.loads(calls[0]["function"]["arguments"]) != {"word":"READY"}:
                raise RuntimeError("candidate did not emit expected native tool call")
            progress(stage, completion_tokens=count, native_tool_format="qwen3.5")
            stage = "production-adapter"
            gateway.CANDIDATE_SELECTED = True
            gateway.MODEL_ID = CANDIDATE
            gateway.MAX_CONTEXT = QUALIFIED_CONTEXT
            gateway.EFFECTIVE_MAX_CONTEXT = QUALIFIED_CONTEXT
            gateway.DEFAULT_MAX_NEW = 2048
            gateway.HOST_RESERVE_MIB = host_reserve_mib
            gateway.MODEL, gateway.TOKENIZER, gateway.DML_DEVICE, gateway.TORCH = model, tokenizer, device, torch
            result = gateway.directml_chat({"model":CANDIDATE,
                "messages":[{"role":"user","content":"Call the probe_echo tool with word READY. Do not answer in prose."}],
                "tools":tools,"max_tokens":128})
            response = gateway.completion_object(result,CANDIDATE)
            message = response["choices"][0]["message"]
            actual = message.get("tool_calls") or []
            if response.get("x_latticevale_backend") != "directml" or len(actual) != 1 or json.loads(actual[0]["function"]["arguments"]) != {"word":"READY"}:
                raise RuntimeError("production OpenAI tool adapter failed synthetic verification")
            progress(stage, backend="directml", tool_translation=True)
            stage = "operator-fallback"
            fallback = any(re.search(r"(fall(?:ing)?\s*back|fallback).*cpu|cpu.*fallback",
                                     str(item.message), re.I) for item in caught)
            if fallback:
                raise RuntimeError("CPU operator fallback warning observed")
            progress(stage, cpu_fallback_warning=False, warnings_count=len(caught))
        progress("candidate-evidence", result="test-passed",
                 elapsed_seconds=round(time.monotonic()-start),
                 tested_prompt_tokens=int(best.shape[1]), tested_completion_tokens=long_completion_count)
        return 0
    except Exception as exc:
        # Exception messages from these synthetic tests contain no user prompt
        # or installer credentials. Bound them in case a dependency prints
        # local paths or excessive diagnostics.
        progress(stage, result="failed", error_type=type(exc).__name__,
                 detail=str(exc)[:900], locations=failure_locations(exc),
                 elapsed_seconds=round(time.monotonic()-start))
        return 1


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Isolated Qwen DirectML candidate test; never activates the model.")
    parser.add_argument("--host-reserve-mib", type=int, required=True)
    parser.add_argument("--vram-limit-percent", type=int, required=True)
    args = parser.parse_args()
    raise SystemExit(run_candidate(args.host_reserve_mib, args.vram_limit_percent))
