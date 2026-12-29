#!/usr/bin/env python3
"""LatticeVale DirectML/OpenAI-compatible local text gateway.

This process deliberately runs on the WSL host instead of in Docker so
``torch-directml`` can use WSL's DirectML device path without making the
container stack depend on GPU-device plumbing.  It exposes only the Docker
host-gateway interface and routes text generation to DirectML when healthy.
If DirectML/model execution fails, the same request is retried through the
selected Ollama backend only when the durable fallback policy enables that role.
A no-fallback selection fails closed. Honcho embeddings bypass this gateway and
can independently use Ollama without making it a text fallback.
"""

from __future__ import annotations

import argparse
import gc
import hmac
import json
import os
import re
import signal
import subprocess
import sys
import threading
import time
import traceback
import urllib.error
import urllib.request
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

VERSION = "14.7.4"
MAX_BODY_BYTES = 2 * 1024 * 1024
MODEL_ID = os.environ.get("LATTICEVALE_DIRECTML_MODEL", "Qwen/Qwen2.5-1.5B-Instruct").strip()
FALLBACK_MODEL = os.environ.get("LATTICEVALE_OLLAMA_TEXT_MODEL", "qwen3.5:4b").strip()
OLLAMA_BACKEND = os.environ.get("LATTICEVALE_OLLAMA_BACKEND", "managed").strip()
FALLBACK_POLICY = os.environ.get("LATTICEVALE_DIRECTML_FALLBACK_POLICY", OLLAMA_BACKEND).strip()
if FALLBACK_POLICY not in {"managed", "windows-native", "none"}:
    FALLBACK_POLICY = OLLAMA_BACKEND if OLLAMA_BACKEND in {"managed", "windows-native"} else "managed"
FALLBACK_ENABLED = FALLBACK_POLICY != "none"
STACK_DIR = Path(os.environ.get("LATTICEVALE_STACK_DIR", os.getcwd())).resolve()
HF_HOME = Path(os.environ.get("HF_HOME", str(STACK_DIR / "data" / "directml" / "hf-cache"))).resolve()
from directml_context_qualification import (CANDIDATE, QUALIFIED_CONTEXT, read_receipt,
    load_candidate, bounded_generate, render_candidate, parse_candidate_tools, normalized_adapter_name)
CANDIDATE_SELECTED = MODEL_ID == CANDIDATE
MAX_CONTEXT = max(1024, min(int(os.environ.get("LATTICEVALE_DIRECTML_CONTEXT", "8192")),
                            QUALIFIED_CONTEXT if CANDIDATE_SELECTED else 32768))
VRAM_LIMIT_PCT = max(5, min(int(os.environ.get("LATTICEVALE_DIRECTML_VRAM_LIMIT_PCT", "75")), 85))
DEFAULT_MAX_NEW = max(32, min(int(os.environ.get("LATTICEVALE_DIRECTML_MAX_NEW_TOKENS", "512")), 2048))
IDLE_UNLOAD_SECONDS = max(60, min(int(os.environ.get("LATTICEVALE_DIRECTML_IDLE_UNLOAD_SECONDS", "300")), 3600))
FAILURE_COOLDOWN_SECONDS = max(15, min(int(os.environ.get("LATTICEVALE_DIRECTML_FAILURE_COOLDOWN_SECONDS", "60")), 600))
NATIVE_FALLBACK_URL = os.environ.get("LATTICEVALE_NATIVE_OLLAMA_URL", "").rstrip("/")
GATEWAY_BEARER_TOKEN = os.environ.get("LATTICEVALE_DIRECTML_BEARER_TOKEN", "")
HANDLER_READ_TIMEOUT_SECONDS = 30
MAX_HTTP_HANDLERS = 8
REQUESTED_ADAPTER_NAME = normalized_adapter_name(os.environ.get("LATTICEVALE_DIRECTML_ADAPTER_NAME", ""))
REQUESTED_GPU_VENDOR = os.environ.get("LATTICEVALE_DIRECTML_GPU_VENDOR", "").strip().lower()
try:
    DECLARED_VRAM_MIB = max(0, min(int(os.environ.get("LATTICEVALE_DIRECTML_VRAM_MIB", "0")), 1024 * 1024))
except Exception:
    DECLARED_VRAM_MIB = 0
DECLARED_VRAM_SOURCE = os.environ.get("LATTICEVALE_DIRECTML_VRAM_SOURCE", "legacy-install-options").strip() or "legacy-install-options"
DECLARED_VRAM_CONFIDENCE = os.environ.get("LATTICEVALE_DIRECTML_VRAM_CONFIDENCE", "legacy").strip() or "legacy"
FORCE_FALLBACK = FALLBACK_ENABLED and os.environ.get("LATTICEVALE_DIRECTML_FORCE_FALLBACK", "0").strip().lower() in {"1", "true", "yes", "on"}
HOST_RESERVE_MIB = max(1024, min(int(os.environ.get("LATTICEVALE_DIRECTML_HOST_RESERVE_MIB", "2048")), 8192))
CPU_THREADS = max(1, min(int(os.environ.get("LATTICEVALE_DIRECTML_CPU_THREADS", str(max(1, round((os.cpu_count() or 1) * 0.25))))), 12))

os.environ.setdefault("HF_HOME", str(HF_HOME))
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
os.environ.setdefault("OMP_NUM_THREADS", str(CPU_THREADS))
os.environ.setdefault("MKL_NUM_THREADS", str(CPU_THREADS))

MODEL_LOCK = threading.RLock()
INFERENCE_LOCK = threading.Lock()  # one GPU generation at a time: bounded VRAM/RAM spikes
STATE_LOCK = threading.RLock()
MODEL: Any = None
TOKENIZER: Any = None
DML_DEVICE: Any = None
TORCH: Any = None
LAST_USED = 0.0
LAST_ERROR = ""
LAST_FAILURE = 0.0
DEPENDENCY_PROBE: dict[str, Any] = {"ready": False, "detail": "not-probed"}
VRAM_TOTAL_MIB = 0
VRAM_SOURCE = "unknown"
VRAM_BUDGET_MIB = 0
MODEL_WEIGHT_MIB = 0
ESTIMATED_MODEL_VRAM_MIB = 0
EFFECTIVE_MAX_CONTEXT = MAX_CONTEXT
VRAM_POLICY_DETAIL = "not-evaluated"
DIRECTML_TRANSFORMERS_COMPAT = "not-applied"
STOP_EVENT = threading.Event()


class ContextLengthExceeded(ValueError):
    """Caller prompt is too large for DirectML without destructive truncation."""


def _no_proxy_opener() -> urllib.request.OpenerDirector:
    return urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _http_json(url: str, payload: dict[str, Any] | None = None, timeout: int = 180) -> dict[str, Any]:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"} if data is not None else {},
        method="POST" if data is not None else "GET",
    )
    with _no_proxy_opener().open(req, timeout=timeout) as resp:
        raw = resp.read(16 * 1024 * 1024)
    obj = json.loads(raw.decode("utf-8"))
    if not isinstance(obj, dict):
        raise RuntimeError("upstream returned non-object JSON")
    return obj


def _managed_ollama_url() -> str:
    """Resolve the current managed Ollama container address at request time.

    Container IPs can change after repair/recreate, so the gateway must not cache one
    in a generated config file. Prefer hermes-edge because it is non-internal, then
    fall back to any assigned Docker network address.
    """
    cp = subprocess.run(
        ["docker", "inspect", "hermes-ollama"],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
        timeout=8,
        check=False,
    )
    if cp.returncode != 0:
        raise RuntimeError("managed Ollama container is not inspectable")
    arr = json.loads(cp.stdout)
    networks = (((arr or [{}])[0].get("NetworkSettings") or {}).get("Networks") or {})
    preferred = []
    for key in ("hermes-edge", "hermes-backend"):
        item = networks.get(key)
        if isinstance(item, dict) and item.get("IPAddress"):
            preferred.append(str(item["IPAddress"]))
    if not preferred:
        for item in networks.values():
            if isinstance(item, dict) and item.get("IPAddress"):
                preferred.append(str(item["IPAddress"]))
    if not preferred:
        raise RuntimeError("managed Ollama has no current Docker IP")
    return f"http://{preferred[0]}:11434/v1"


def fallback_base_url() -> str:
    if not FALLBACK_ENABLED:
        raise RuntimeError("Ollama text fallback is disabled by fail-closed policy")
    if FALLBACK_POLICY == "windows-native":
        if not NATIVE_FALLBACK_URL:
            raise RuntimeError("native Windows Ollama fallback URL is unavailable")
        return NATIVE_FALLBACK_URL.rstrip("/") + ("" if NATIVE_FALLBACK_URL.endswith("/v1") else "/v1")
    return _managed_ollama_url()


def fallback_ready() -> tuple[bool, str]:
    if not FALLBACK_ENABLED:
        return False, "disabled by fail-closed policy"
    try:
        base = fallback_base_url()
        if FALLBACK_POLICY == "managed":
            api = base[:-3] if base.endswith("/v1") else base
            _http_json(api + "/api/version", timeout=5)
        else:
            # Native relay is Ollama-compatible too.
            api = base[:-3] if base.endswith("/v1") else base
            _http_json(api + "/api/version", timeout=5)
        return True, base
    except Exception as exc:
        return False, str(exc)


def _normalize_vram_mib(raw: Any) -> int:
    """Normalize torch-directml gpu_memory() output to MiB without guessing tiny values."""
    try:
        value = int(raw)
    except Exception:
        return 0
    if value <= 0:
        return 0
    # torch-directml has historically exposed this as bytes. Keep compatibility with
    # builds/wrappers that may already normalize to MiB. Values below 256 MiB are
    # not useful for this managed LLM backend and are treated as unavailable.
    mib = value // (1024 * 1024) if value >= 1024 * 1024 else value
    return mib if mib >= 256 else 0


def _adapter_vendor(name: str) -> str:
    n = name.lower()
    if any(x in n for x in ("amd", "radeon", "advanced micro devices")):
        return "amd"
    if any(x in n for x in ("nvidia", "geforce", "quadro", "tesla", "rtx", "gtx")):
        return "nvidia"
    if any(x in n for x in ("intel", "arc", "iris", "uhd graphics", "hd graphics")):
        return "intel"
    if any(x in n for x in ("qualcomm", "adreno")):
        return "qualcomm"
    return "other"


def _directml_device_and_vram(torch_directml: Any, *, require_exact: bool = False) -> tuple[Any, int, int, str, str]:
    count = 0
    try:
        count = int(torch_directml.device_count())
    except Exception:
        count = 0
    if count <= 0:
        raise RuntimeError("torch-directml reports no DirectML adapters")

    adapters: list[tuple[int, str, str]] = []
    for idx in range(count):
        try:
            name = normalized_adapter_name(str(torch_directml.device_name(idx)))
        except Exception:
            name = f"DirectML adapter {idx}"
        if not name or "\x00" in name:
            # Invalid native names must not qualify as an exact identity.
            name = f"DirectML adapter {idx}" if not require_exact else ""
        adapters.append((idx, name, _adapter_vendor(name)))

    index: int | None = None
    if require_exact:
        wanted = normalized_adapter_name(REQUESTED_ADAPTER_NAME).casefold()
        exact = [idx for idx, name, _vendor in adapters
                 if wanted and "\x00" not in wanted and name.casefold() == wanted]
        if len(exact) != 1:
            raise RuntimeError("candidate adapter did not uniquely and exactly match saved adapter")
        index = exact[0]
    elif REQUESTED_ADAPTER_NAME:
        wanted = REQUESTED_ADAPTER_NAME.lower()
        exact = [idx for idx, name, _vendor in adapters if name.lower() == wanted]
        partial = [idx for idx, name, _vendor in adapters if wanted in name.lower() or name.lower() in wanted]
        matches = exact or partial
        if len(matches) == 1:
            index = matches[0]
        elif len(matches) > 1:
            raise RuntimeError(f"saved DirectML adapter name is ambiguous: {REQUESTED_ADAPTER_NAME!r}")

    if index is None and REQUESTED_GPU_VENDOR in {"amd", "nvidia", "intel", "qualcomm", "other"}:
        vendor_matches = [idx for idx, _name, vendor in adapters if vendor == REQUESTED_GPU_VENDOR]
        if len(vendor_matches) == 1:
            index = vendor_matches[0]
        elif len(vendor_matches) > 1 and not REQUESTED_ADAPTER_NAME:
            raise RuntimeError(
                f"multiple {REQUESTED_GPU_VENDOR} DirectML adapters are visible; choose an exact adapter in the Windows installer"
            )

    if index is None:
        if REQUESTED_ADAPTER_NAME or REQUESTED_GPU_VENDOR:
            visible = "; ".join(f"{i}:{name}" for i, name, _vendor in adapters)
            raise RuntimeError(
                f"saved DirectML GPU selection is not visible (adapter={REQUESTED_ADAPTER_NAME!r}, "
                f"vendor={REQUESTED_GPU_VENDOR!r}); visible={visible}"
            )
        try:
            index = int(torch_directml.default_device()) if hasattr(torch_directml, "default_device") else 0
        except Exception:
            index = 0

    device = torch_directml.device(index)
    name = next((name for idx, name, _vendor in adapters if idx == index), f"DirectML adapter {index}")
    vram_mib = 0
    vram_source = "torch-directml"
    try:
        if hasattr(torch_directml, "gpu_memory"):
            vram_mib = _normalize_vram_mib(torch_directml.gpu_memory(index))
    except Exception:
        vram_mib = 0
    # torch-directml builds in WSL do not consistently expose dedicated-memory
    # capacity.  The Windows installer therefore records the selected adapter's
    # DXGI/dxdiag dedicated-memory value.  Use that only when the runtime API is
    # unavailable; it is tied to the exact saved adapter and remains subject to
    # LatticeVale's conservative percentage admission budget.
    if vram_mib <= 0 and DECLARED_VRAM_MIB >= 256:
        vram_mib = DECLARED_VRAM_MIB
        vram_source = f"canonical:{DECLARED_VRAM_SOURCE}:{DECLARED_VRAM_CONFIDENCE}"
    elif vram_mib <= 0:
        vram_source = "unavailable"
    return device, index, vram_mib, name, vram_source


def _model_vram_plan(model: Any) -> tuple[int, int, int, int, str]:
    """Return weight MiB, estimated MiB, effective context, budget MiB, detail.

    torch-directml does not expose a stable allocator hard-limit API. LatticeVale
    therefore enforces a fail-closed admission budget before the model is moved to
    DirectML. Exact parameter bytes plus a KV-cache estimate and a deliberately
    conservative runtime/activation reserve must fit within the configured share of
    detected dedicated VRAM. If not, DirectML is rejected and Ollama handles text.
    """
    global VRAM_TOTAL_MIB, VRAM_BUDGET_MIB
    if VRAM_TOTAL_MIB <= 0:
        raise RuntimeError(
            "DirectML model admission has no trusted bounded memory-capacity source; "
            "torch-directml did not report capacity and canonical Windows/WSL hardware state supplied none"
        )
    budget_mib = VRAM_TOTAL_MIB * VRAM_LIMIT_PCT // 100
    VRAM_BUDGET_MIB = budget_mib
    if budget_mib < 1024:
        raise RuntimeError(
            f"LatticeVale policy-selected DirectML VRAM budget={budget_mib}MiB "
            f"({VRAM_LIMIT_PCT}% of detected {VRAM_TOTAL_MIB}MiB) is below the 1024MiB safe minimum; "
            "refusing to exceed the requested percentage"
        )
    weight_bytes = 0
    for item in list(model.parameters()) + list(model.buffers()):
        try:
            weight_bytes += int(item.numel()) * int(item.element_size())
        except Exception:
            continue
    weight_mib = (weight_bytes + 1048575) // 1048576
    cfg = getattr(model, "config", None)
    layers = int(getattr(cfg, "num_hidden_layers", getattr(cfg, "n_layer", 0)) or 0)
    hidden = int(getattr(cfg, "hidden_size", getattr(cfg, "n_embd", 0)) or 0)
    heads = int(getattr(cfg, "num_attention_heads", getattr(cfg, "n_head", 0)) or 0)
    kv_heads = int(getattr(cfg, "num_key_value_heads", heads) or heads or 0)
    head_dim = hidden // heads if hidden > 0 and heads > 0 else 0
    # Key + value, fp16, per layer/head/token. When architecture metadata is not
    # available, use a conservative generic 96 KiB/token allowance.
    kv_per_token = 2 * layers * kv_heads * head_dim * 2 if layers and kv_heads and head_dim else 96 * 1024
    runtime_reserve_mib = max(768, (weight_mib * 30 + 99) // 100)
    fixed_mib = weight_mib + runtime_reserve_mib
    if fixed_mib >= budget_mib:
        raise RuntimeError(
            f"DirectML model admission refused: weights={weight_mib}MiB + runtime reserve={runtime_reserve_mib}MiB "
            f"exceeds LatticeVale VRAM budget={budget_mib}MiB ({VRAM_LIMIT_PCT}% of detected {VRAM_TOTAL_MIB}MiB)"
        )
    available_kv_bytes = max(0, (budget_mib - fixed_mib) * 1048576)
    context_fit = available_kv_bytes // max(1, kv_per_token)
    native_context = getattr(cfg, "max_position_embeddings", None)
    if type(native_context) is int and native_context > 0:
        # The hardware policy is an upper request limit, not proof that this
        # model supports it. Honor native metadata; do not invent RoPE scaling.
        effective_context = min(MAX_CONTEXT, int(context_fit), native_context)
    else:
        effective_context = min(MAX_CONTEXT, int(context_fit))
    effective_context = (effective_context // 256) * 256
    if effective_context < 1024:
        raise RuntimeError(
            f"DirectML model admission refused: only {effective_context} context tokens fit inside "
            f"the {budget_mib}MiB VRAM safety budget"
        )
    kv_mib = (kv_per_token * effective_context + 1048575) // 1048576
    estimated_mib = fixed_mib + kv_mib
    detail = (
        f"weights={weight_mib}MiB runtime-reserve={runtime_reserve_mib}MiB kv={kv_mib}MiB "
        f"context={effective_context} budget={budget_mib}MiB/{VRAM_TOTAL_MIB}MiB ({VRAM_LIMIT_PCT}%)"
    )
    return weight_mib, estimated_mib, effective_context, budget_mib, detail


def _host_mem_available_mib() -> int:
    try:
        for line in Path("/proc/meminfo").read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("MemAvailable:"):
                return max(0, int(line.split()[1]) // 1024)
    except Exception:
        pass
    return 0


def _install_transformers_directml_compat() -> str:
    """Install narrowly-scoped fixes for operations broken by torch-directml.

    transformers 4.46.3 Qwen2/Qwen2.5 causal-mask construction uses two operations
    with known torch-directml incompatibilities: in-place float ``*=`` boolean-mask
    promotion and ``masked_fill`` with the fp16 minimum.  LatticeVale pins this
    transformers version, so replace only Qwen2's mask builder and only inside this
    installer-owned DirectML process.  ``torch.where`` preserves the same mask
    semantics without mutating a float tensor through those problematic kernels.
    """
    global DIRECTML_TRANSFORMERS_COMPAT
    try:
        import transformers
        if getattr(transformers, "__version__", "") != "4.46.3":
            DIRECTML_TRANSFORMERS_COMPAT = f"not-applied:transformers-{getattr(transformers, '__version__', 'unknown')}"
            return DIRECTML_TRANSFORMERS_COMPAT
        from transformers.cache_utils import SlidingWindowCache
        from transformers.models.qwen2.modeling_qwen2 import Qwen2Model

        torch = TORCH
        if torch is None:
            raise RuntimeError("PyTorch is not initialized")

        def _prepare_4d_causal_attention_mask_with_cache_position(
            attention_mask: Any,
            sequence_length: int,
            target_length: int,
            dtype: Any,
            device: Any,
            cache_position: Any,
            batch_size: int,
            config: Any,
            past_key_values: Any,
        ) -> Any:
            if attention_mask is not None and attention_mask.dim() == 4:
                return attention_mask

            min_dtype = torch.finfo(dtype).min
            positions = torch.arange(target_length, device=device)
            diagonal_attend_mask = positions > cache_position.reshape(-1, 1)
            if getattr(config, "sliding_window", None) is not None:
                if not isinstance(past_key_values, SlidingWindowCache) or sequence_length > target_length:
                    sliding_attend_mask = positions <= (cache_position.reshape(-1, 1) - config.sliding_window)
                    diagonal_attend_mask = torch.logical_or(diagonal_attend_mask, sliding_attend_mask)

            min_values = torch.full(diagonal_attend_mask.shape, min_dtype, dtype=dtype, device=device)
            causal_mask = torch.where(diagonal_attend_mask, min_values, torch.zeros_like(min_values))
            causal_mask = causal_mask[None, None, :, :].expand(batch_size, 1, -1, -1)

            if attention_mask is not None:
                causal_mask = causal_mask.clone()
                if attention_mask.shape[-1] > target_length:
                    attention_mask = attention_mask[:, :target_length]
                mask_length = attention_mask.shape[-1]
                current = causal_mask[:, :, :, :mask_length]
                padding_mask = (current + attention_mask[:, None, None, :]) == 0
                prefix = torch.where(padding_mask, torch.full_like(current, min_dtype), current)
                if mask_length < causal_mask.shape[-1]:
                    causal_mask = torch.cat((prefix, causal_mask[:, :, :, mask_length:]), dim=-1)
                else:
                    causal_mask = prefix
            return causal_mask

        Qwen2Model._prepare_4d_causal_attention_mask_with_cache_position = staticmethod(
            _prepare_4d_causal_attention_mask_with_cache_position
        )
        DIRECTML_TRANSFORMERS_COMPAT = "qwen2-mask-where-v1"
        return DIRECTML_TRANSFORMERS_COMPAT
    except Exception as exc:
        DIRECTML_TRANSFORMERS_COMPAT = f"failed:{exc}"
        raise RuntimeError(f"DirectML transformers compatibility setup failed: {exc}") from exc


def probe_dependencies() -> dict[str, Any]:
    global TORCH, DML_DEVICE, DEPENDENCY_PROBE, LAST_ERROR
    with STATE_LOCK:
        try:
            if FORCE_FALLBACK:
                raise RuntimeError("DirectML is temporarily disabled after a prior hard gateway/model failure; serving Ollama fallback without importing the DirectML runtime")
            import torch
            import torch_directml
            import transformers
            if CANDIDATE_SELECTED:
                from directml_context_qualification import runtime_versions
                runtime_versions(torch, transformers)
                receipt = read_receipt(STACK_DIR, VRAM_LIMIT_PCT)
                if MAX_CONTEXT != receipt["context"]:
                    raise RuntimeError("DirectML configuration does not match qualified context")
            device, device_index, vram_mib, device_name, vram_source = _directml_device_and_vram(torch_directml, require_exact=CANDIDATE_SELECTED)
            # A real operation proves more than merely constructing the device handle.
            value = (torch.tensor([1.0], dtype=torch.float32).to(device) + 2.0).cpu().item()
            if abs(float(value) - 3.0) > 0.001:
                raise RuntimeError("DirectML tensor verification produced an unexpected result")
            try:
                torch.set_num_threads(CPU_THREADS)
            except Exception:
                pass
            TORCH = torch
            DML_DEVICE = device
            global VRAM_TOTAL_MIB, VRAM_BUDGET_MIB, VRAM_SOURCE
            VRAM_TOTAL_MIB = vram_mib
            VRAM_SOURCE = vram_source
            VRAM_BUDGET_MIB = vram_mib * VRAM_LIMIT_PCT // 100
            detail = "DirectML tensor probe passed"
            if vram_mib > 0:
                detail += f"; VRAM capacity={vram_mib}MiB source={vram_source}"
            else:
                detail += "; VRAM capacity unavailable (model admission will remain fail-closed)"
            DEPENDENCY_PROBE = {
                "ready": True,
                "detail": detail,
                "torch": getattr(torch, "__version__", "unknown"),
                "transformers": getattr(transformers, "__version__", "unknown"),
                "device": str(device),
                "device_index": device_index,
                "device_name": device_name,
                "vram_total_mib": VRAM_TOTAL_MIB,
                "vram_source": VRAM_SOURCE,
                "vram_budget_mib": VRAM_BUDGET_MIB,
                "vram_limit_pct": VRAM_LIMIT_PCT,
            }
            return dict(DEPENDENCY_PROBE)
        except Exception as exc:
            LAST_ERROR = f"DirectML dependency/device probe failed: {exc}"
            DEPENDENCY_PROBE = {"ready": False, "detail": LAST_ERROR}
            return dict(DEPENDENCY_PROBE)


def _load_model() -> tuple[Any, Any, Any]:
    global MODEL, TOKENIZER, TORCH, DML_DEVICE, LAST_USED, LAST_ERROR, LAST_FAILURE
    global MODEL_WEIGHT_MIB, ESTIMATED_MODEL_VRAM_MIB, EFFECTIVE_MAX_CONTEXT, VRAM_POLICY_DETAIL
    with MODEL_LOCK:
        now = time.monotonic()
        if MODEL is not None and TOKENIZER is not None and DML_DEVICE is not None:
            LAST_USED = now
            return MODEL, TOKENIZER, DML_DEVICE
        if LAST_FAILURE and now - LAST_FAILURE < FAILURE_COOLDOWN_SECONDS:
            raise RuntimeError(f"DirectML load is in {FAILURE_COOLDOWN_SECONDS}s cooldown after: {LAST_ERROR}")
        probe = probe_dependencies()
        if not probe.get("ready"):
            LAST_FAILURE = time.monotonic()
            raise RuntimeError(str(probe.get("detail") or "DirectML is not ready"))
        try:
            if CANDIDATE_SELECTED:
                import transformers
                read_receipt(STACK_DIR, VRAM_LIMIT_PCT)
                model, tokenizer, plan, budget = load_candidate(
                    TORCH, transformers, DML_DEVICE, min(VRAM_TOTAL_MIB, DECLARED_VRAM_MIB),
                    VRAM_LIMIT_PCT, _host_mem_available_mib, HOST_RESERVE_MIB,
                    local_only=True, context=MAX_CONTEXT)
                MODEL_WEIGHT_MIB = (plan["weights"]+1048575)//1048576
                ESTIMATED_MODEL_VRAM_MIB = (plan["total"]+1048575)//1048576
                EFFECTIVE_MAX_CONTEXT = MAX_CONTEXT
                VRAM_POLICY_DETAIL = f"qualified hybrid context={MAX_CONTEXT} budget={budget//1048576}MiB"
                TOKENIZER, MODEL = tokenizer, model
                LAST_USED, LAST_ERROR, LAST_FAILURE = now, "", 0.0
                return MODEL, TOKENIZER, DML_DEVICE
            from transformers import AutoModelForCausalLM, AutoTokenizer

            _install_transformers_directml_compat()
            available_mib = _host_mem_available_mib()
            if available_mib and available_mib < HOST_RESERVE_MIB:
                raise RuntimeError(
                    f"DirectML host-RAM admission refused: MemAvailable={available_mib}MiB is below "
                    f"the LatticeVale host reserve={HOST_RESERVE_MIB}MiB; using Ollama fallback instead"
                )
            HF_HOME.mkdir(parents=True, exist_ok=True)
            tokenizer = AutoTokenizer.from_pretrained(MODEL_ID, cache_dir=str(HF_HOME), trust_remote_code=False)
            kwargs: dict[str, Any] = {
                "cache_dir": str(HF_HOME),
                "trust_remote_code": False,
                "torch_dtype": TORCH.float16,
                # Meta/sharded loading avoids the old ~2x model-size CPU peak before
                # weights are moved to DirectML, which is critical on 16GB hosts.
                "low_cpu_mem_usage": True,
            }
            # Eager attention avoids newer CUDA/SDPA-only fast paths that are not the
            # compatibility target for the torch-directml 0.2.5 / PyTorch 2.4.1 wheel envelope.
            kwargs["attn_implementation"] = "eager"
            model = AutoModelForCausalLM.from_pretrained(MODEL_ID, **kwargs)
            model.eval()
            weight_mib, estimated_mib, effective_context, _budget_mib, policy_detail = _model_vram_plan(model)
            MODEL_WEIGHT_MIB = weight_mib
            ESTIMATED_MODEL_VRAM_MIB = estimated_mib
            EFFECTIVE_MAX_CONTEXT = effective_context
            VRAM_POLICY_DETAIL = policy_detail
            # This is the admission boundary: no model is moved to the DirectML
            # device until LatticeVale proves its conservative estimate fits.
            model.to(DML_DEVICE)
            TOKENIZER = tokenizer
            MODEL = model
            LAST_USED = time.monotonic()
            LAST_ERROR = ""
            LAST_FAILURE = 0.0
            return MODEL, TOKENIZER, DML_DEVICE
        except Exception as exc:
            MODEL = None
            TOKENIZER = None
            LAST_ERROR = f"DirectML model load failed: {exc}"
            LAST_FAILURE = time.monotonic()
            raise RuntimeError(LAST_ERROR) from exc


def unload_model(reason: str = "idle") -> None:
    global MODEL, TOKENIZER, LAST_USED
    with MODEL_LOCK:
        if MODEL is None and TOKENIZER is None:
            return
        MODEL = None
        TOKENIZER = None
        LAST_USED = 0.0
        gc.collect()
        # torch-directml does not expose a stable empty_cache equivalent across all
        # preview builds; releasing model references is the portable bounded action.
        sys.stderr.write(f"DirectML model unloaded ({reason}).\n")
        sys.stderr.flush()


def idle_unloader() -> None:
    while not STOP_EVENT.wait(15):
        with MODEL_LOCK:
            last = LAST_USED
            loaded = MODEL is not None
        if loaded and last and time.monotonic() - last >= IDLE_UNLOAD_SECONDS and not INFERENCE_LOCK.locked():
            unload_model("idle timeout")


def _render_prompt(tokenizer: Any, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None) -> str:
    if CANDIDATE_SELECTED:
        return render_candidate(tokenizer, messages, tools)
    kwargs: dict[str, Any] = {"tokenize": False, "add_generation_prompt": True}
    if tools:
        kwargs["tools"] = tools
    try:
        return tokenizer.apply_chat_template(messages, **kwargs)
    except Exception:
        # Conservative fallback for tokenizers without a tool-aware chat template.
        parts: list[str] = []
        if tools:
            parts.append(
                "Available tools (respond with <tool_call>{\"name\":...,\"arguments\":{...}}</tool_call> when needed):\n"
                + json.dumps(tools, ensure_ascii=False)
            )
        for item in messages:
            role = str(item.get("role") or "user")
            content = item.get("content", "")
            if isinstance(content, list):
                content = "\n".join(str(x.get("text", "")) if isinstance(x, dict) else str(x) for x in content)
            parts.append(f"{role}: {content}")
        parts.append("assistant:")
        return "\n".join(parts)


_TOOL_CALL_RE = re.compile(r"<tool_call>\s*(\{.*?\})\s*</tool_call>", re.DOTALL)


def parse_tool_calls(text: str) -> tuple[str | None, list[dict[str, Any]]]:
    calls: list[dict[str, Any]] = []
    for match in _TOOL_CALL_RE.finditer(text):
        try:
            obj = json.loads(match.group(1))
            if not isinstance(obj, dict):
                continue
            name = str(obj.get("name") or "").strip()
            args = obj.get("arguments", {})
            if not name:
                continue
            if isinstance(args, str):
                arg_text = args
            else:
                arg_text = json.dumps(args, separators=(",", ":"), ensure_ascii=False)
            calls.append(
                {
                    "id": "call_" + uuid.uuid4().hex[:24],
                    "type": "function",
                    "function": {"name": name, "arguments": arg_text},
                }
            )
        except Exception:
            continue
    cleaned = _TOOL_CALL_RE.sub("", text).strip()
    return (cleaned or None), calls


def directml_chat(payload: dict[str, Any]) -> dict[str, Any]:
    global LAST_USED, LAST_ERROR, LAST_FAILURE
    messages = payload.get("messages")
    if not isinstance(messages, list) or not messages:
        raise ValueError("messages must be a non-empty array")
    tools = payload.get("tools") if isinstance(payload.get("tools"), list) else None
    requested = payload.get("max_tokens", payload.get("max_completion_tokens", DEFAULT_MAX_NEW))
    try:
        max_new = int(requested)
    except Exception:
        max_new = DEFAULT_MAX_NEW
    max_new = max(1, min(max_new, DEFAULT_MAX_NEW, 2048))

    # Serializing model generation bounds transient VRAM and host RAM.  HTTP handling
    # remains threaded, so concurrent clients wait rather than creating multiple model
    # copies or generation graphs.
    acquired = INFERENCE_LOCK.acquire(timeout=300)
    if not acquired:
        raise RuntimeError("DirectML inference queue timed out")
    try:
        model, tokenizer, device = _load_model()
        prompt = _render_prompt(tokenizer, messages, tools)
        max_input = EFFECTIVE_MAX_CONTEXT - max_new
        if max_input < 1:
            raise ContextLengthExceeded(
                f"Requested completion allowance {max_new} leaves no room for input "
                f"inside the DirectML context window of {EFFECTIVE_MAX_CONTEXT} tokens"
            )
        # Never silently truncate the newest conversation turns. Full tokenization
        # occurs on CPU so we can reject before allocating a GPU generation graph.
        encoded = tokenizer(prompt, return_tensors="pt", truncation=False, **({"add_special_tokens": False} if CANDIDATE_SELECTED else {}))
        if int(encoded["input_ids"].shape[-1]) > max_input:
            raise ContextLengthExceeded(
                f"Prompt exceeds DirectML context window: max {max_input} input tokens "
                f"after reserving {max_new} completion tokens"
            )
        if CANDIDATE_SELECTED:
            input_tokens = int(encoded["input_ids"].shape[-1])
            text, output_tokens, _, _ = bounded_generate(
                TORCH, model, tokenizer, device, encoded["input_ids"], max_new,
                _host_mem_available_mib, HOST_RESERVE_MIB, context=EFFECTIVE_MAX_CONTEXT)
        else:
            input_ids = encoded["input_ids"].to(device)
            attention_mask = encoded.get("attention_mask")
            if attention_mask is not None:
                attention_mask = attention_mask.to(device)
            input_tokens = int(input_ids.shape[-1])
            generation: dict[str, Any] = {
                "max_new_tokens": max_new,
                "do_sample": False,
                "use_cache": True,
                "pad_token_id": tokenizer.eos_token_id,
            }
            if attention_mask is not None:
                generation["attention_mask"] = attention_mask
            with TORCH.no_grad():
                output = model.generate(input_ids=input_ids, **generation)
            generated = output[0][input_tokens:].detach().cpu()
            text = tokenizer.decode(generated, skip_special_tokens=True).strip()
            output_tokens = int(generated.shape[-1])
        stops = payload.get("stop")
        if isinstance(stops, str):
            stops = [stops]
        if isinstance(stops, list):
            for stop in [str(x) for x in stops if str(x)]:
                pos = text.find(stop)
                if pos >= 0:
                    text = text[:pos]
        content, tool_calls = parse_candidate_tools(text, tools) if CANDIDATE_SELECTED else parse_tool_calls(text)
        LAST_USED = time.monotonic()
        LAST_ERROR = ""
        return {
            "backend": "directml",
            "content": content,
            "tool_calls": tool_calls,
            "prompt_tokens": input_tokens,
            "completion_tokens": output_tokens,
        }
    except ContextLengthExceeded:
        # Invalid client input does not mark the GPU/model as failed.
        raise
    except Exception as exc:
        LAST_ERROR = f"DirectML inference failed: {exc}"
        LAST_FAILURE = time.monotonic()
        raise
    finally:
        INFERENCE_LOCK.release()


def ollama_chat(payload: dict[str, Any], directml_error: str = "") -> dict[str, Any]:
    base = fallback_base_url()
    if CANDIDATE_SELECTED:
        # A 64K DirectML receipt is NOT a receipt for the independently selected
        # Ollama model. Refuse a potentially truncated retry instead of silently
        # treating a short fallback window as interchangeable. Small text-only
        # requests may still use the user's existing managed fallback.
        if FALLBACK_POLICY != "managed" or payload.get("tools"):
            raise ContextLengthExceeded("DirectML unavailable; fallback context/tool compatibility is unverified for this request")
        cp = subprocess.run(["docker","inspect","--format","{{json .Config.Env}}","hermes-ollama"],
                            capture_output=True,text=True,timeout=5,check=True)
        settings = dict(line.split("=",1) for line in json.loads(cp.stdout) if "=" in line)
        try:
            cap = int(settings["OLLAMA_CONTEXT_LENGTH"])
            allowance = int(payload.get("max_tokens",payload.get("max_completion_tokens",DEFAULT_MAX_NEW)))
        except (KeyError, ValueError, TypeError):
            raise ContextLengthExceeded("DirectML unavailable; fallback context setting could not be verified")
        # Oversize conservatism: UTF-8 message bytes plus a template reserve.
        # Never claim this fallback supports the qualified DirectML window.
        if cap < 1024 or allowance < 1 or len(json.dumps(payload.get("messages"),ensure_ascii=False).encode("utf-8")) + allowance + 2048 > cap:
            raise ContextLengthExceeded("DirectML unavailable; requested context exceeds conservative fallback admission")
    forwarded = dict(payload)
    forwarded["model"] = FALLBACK_MODEL
    # Always request a complete response so the gateway can provide one consistent
    # OpenAI-compatible streaming implementation to callers.
    forwarded["stream"] = False
    obj = _http_json(base.rstrip("/") + "/chat/completions", forwarded, timeout=300)
    message = ((obj.get("choices") or [{}])[0].get("message") or {})
    usage = obj.get("usage") or {}
    return {
        "backend": "ollama-fallback",
        "content": message.get("content"),
        "tool_calls": message.get("tool_calls") or [],
        "prompt_tokens": int(usage.get("prompt_tokens") or 0),
        "completion_tokens": int(usage.get("completion_tokens") or 0),
        "directml_error": directml_error,
    }


def routed_chat(payload: dict[str, Any]) -> dict[str, Any]:
    if FORCE_FALLBACK:
        return ollama_chat(payload, "DirectML temporarily disabled after a prior hard gateway/model failure")
    try:
        return directml_chat(payload)
    except ContextLengthExceeded:
        # The client's requested context must not silently spill to an Ollama
        # fallback with different semantics or be reported as gateway health loss.
        raise
    except Exception as exc:
        error = str(exc)
        if not FALLBACK_ENABLED:
            raise RuntimeError(f"DirectML failed ({error}); Ollama text fallback is disabled by fail-closed policy") from exc
        # When this request owned the completed DirectML attempt, release the model
        # before invoking Ollama so fallback does not unnecessarily compete for VRAM.
        if not INFERENCE_LOCK.locked():
            unload_model("inference failure before Ollama fallback")
        gc.collect()
        try:
            return ollama_chat(payload, error)
        except Exception as fallback_exc:
            raise RuntimeError(f"DirectML failed ({error}); Ollama fallback also failed ({fallback_exc})") from fallback_exc


def completion_object(result: dict[str, Any], model: str) -> dict[str, Any]:
    now = int(time.time())
    cid = "chatcmpl-lv-" + uuid.uuid4().hex
    tool_calls = result.get("tool_calls") or []
    message: dict[str, Any] = {"role": "assistant", "content": result.get("content")}
    if tool_calls:
        message["tool_calls"] = tool_calls
    prompt_tokens = int(result.get("prompt_tokens") or 0)
    completion_tokens = int(result.get("completion_tokens") or 0)
    return {
        "id": cid,
        "object": "chat.completion",
        "created": now,
        "model": model,
        "choices": [{"index": 0, "message": message, "finish_reason": "tool_calls" if tool_calls else "stop"}],
        "usage": {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": prompt_tokens + completion_tokens,
        },
        "x_latticevale_backend": result.get("backend"),
        "x_latticevale_directml_error": result.get("directml_error") or None,
    }


def stream_chunks(handler: BaseHTTPRequestHandler, result: dict[str, Any], model: str) -> None:
    cid = "chatcmpl-lv-" + uuid.uuid4().hex
    created = int(time.time())

    def send(delta: dict[str, Any], finish: str | None = None) -> None:
        obj = {
            "id": cid,
            "object": "chat.completion.chunk",
            "created": created,
            "model": model,
            "choices": [{"index": 0, "delta": delta, "finish_reason": finish}],
            "x_latticevale_backend": result.get("backend"),
        }
        handler.wfile.write(("data: " + json.dumps(obj, separators=(",", ":"), ensure_ascii=False) + "\n\n").encode("utf-8"))
        handler.wfile.flush()

    send({"role": "assistant"})
    calls = result.get("tool_calls") or []
    if calls:
        for index, call in enumerate(calls):
            fn = call.get("function") or {}
            send(
                {
                    "tool_calls": [
                        {
                            "index": index,
                            "id": call.get("id"),
                            "type": "function",
                            "function": {"name": fn.get("name"), "arguments": fn.get("arguments", "")},
                        }
                    ]
                }
            )
        send({}, "tool_calls")
    else:
        text = str(result.get("content") or "")
        # Chunk completed output for client compatibility. Generation itself is not
        # token-streamed because the preview DirectML backend is intentionally kept on
        # one bounded generation path for reliability.
        for start in range(0, len(text), 96):
            send({"content": text[start : start + 96]})
        send({}, "stop")
    handler.wfile.write(b"data: [DONE]\n\n")
    handler.wfile.flush()


class GatewayHandler(BaseHTTPRequestHandler):
    def setup(self) -> None:
        # Bound abandoned/incomplete request-body reads even when the client
        # leaves the socket open after sending Content-Length.
        self.request.settimeout(HANDLER_READ_TIMEOUT_SECONDS)
        super().setup()

    def _authorized(self) -> bool:
        # No implicit unauthenticated inference if an installer token is missing.
        if not GATEWAY_BEARER_TOKEN:
            return False
        provided = self.headers.get("Authorization", "")
        return hmac.compare_digest(provided, "Bearer " + GATEWAY_BEARER_TOKEN)

    def _require_authorization(self) -> bool:
        if self._authorized():
            return True
        self._json(401, {"error": {"message": "authentication required", "type": "authentication_error"}})
        return False

    server_version = f"LatticeValeDirectML/{VERSION}"

    def log_message(self, fmt: str, *args: Any) -> None:
        sys.stderr.write("%s - - [%s] %s\n" % (self.client_address[0], self.log_date_time_string(), fmt % args))

    def _json(self, status: int, obj: dict[str, Any]) -> None:
        raw = json.dumps(obj, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def _read_payload(self) -> dict[str, Any]:
        try:
            size = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            raise ValueError("invalid Content-Length")
        if size <= 0 or size > MAX_BODY_BYTES:
            raise ValueError("request body is empty or too large")
        obj = json.loads(self.rfile.read(size).decode("utf-8"))
        if not isinstance(obj, dict):
            raise ValueError("request JSON must be an object")
        return obj

    def do_GET(self) -> None:  # noqa: N802
        if self.path.rstrip("/") in ("", "/health"):
            fb_ok, fb_detail = fallback_ready()
            # Health must remain responsive while the DirectML model is loading or
            # generating. MODEL_LOCK can be held for tens of seconds during first-load
            # inference; taking it here made the supervisor misclassify a healthy worker
            # as dead and kill it mid-self-test. These fields are telemetry snapshots;
            # atomic object/reference reads are sufficient and transient skew is harmless.
            with STATE_LOCK:
                payload = {
                    "status": "ok" if DEPENDENCY_PROBE.get("ready") or fb_ok else "degraded",
                    "selected_backend": "directml",
                    "directml_ready": bool(DEPENDENCY_PROBE.get("ready")),
                    "directml_detail": DEPENDENCY_PROBE.get("detail"),
                    "model": MODEL_ID,
                    "model_loaded": MODEL is not None,
                    "inference_busy": INFERENCE_LOCK.locked(),
                    "fallback_policy": FALLBACK_POLICY,
                    "fallback_enabled": FALLBACK_ENABLED,
                    "fallback_backend": FALLBACK_POLICY if FALLBACK_ENABLED else "none",
                    "fallback_ready": fb_ok,
                    "fallback_detail": fb_detail,
                    "last_error": LAST_ERROR or None,
                    "idle_unload_seconds": IDLE_UNLOAD_SECONDS,
                    "max_context": MAX_CONTEXT,
                    "effective_max_context": EFFECTIVE_MAX_CONTEXT,
                    "context_qualified": CANDIDATE_SELECTED and bool(DEPENDENCY_PROBE.get("ready")),
                    "vram_total_mib": VRAM_TOTAL_MIB or None,
                    "vram_source": VRAM_SOURCE,
                    "declared_vram_mib": DECLARED_VRAM_MIB or None,
                    "declared_vram_source": DECLARED_VRAM_SOURCE,
                    "declared_vram_confidence": DECLARED_VRAM_CONFIDENCE,
                    "vram_limit_pct": VRAM_LIMIT_PCT,
                    "vram_budget_mib": VRAM_BUDGET_MIB or None,
                    "model_weight_mib": MODEL_WEIGHT_MIB or None,
                    "estimated_model_vram_mib": ESTIMATED_MODEL_VRAM_MIB or None,
                    "vram_policy_detail": VRAM_POLICY_DETAIL,
                    "transformers_directml_compat": DIRECTML_TRANSFORMERS_COMPAT,
                    "requested_adapter_name": REQUESTED_ADAPTER_NAME or None,
                    "requested_gpu_vendor": REQUESTED_GPU_VENDOR or None,
                    "force_fallback": FORCE_FALLBACK,
                    "version": VERSION,
                }
            if not self._authorized():
                # Preserve the read-only, authentication-free readiness contract
                # for the supervisor and managed diagnostics. Never reveal the
                # model, adapter identity, precise VRAM, runtime errors or paths.
                payload = {key: payload[key] for key in (
                    "status", "directml_ready", "fallback_ready", "model_loaded")}
            self._json(200 if payload["status"] == "ok" else 503, payload)
            return
        if not self._require_authorization():
            return
        if self.path.rstrip("/") == "/v1/models":
            self._json(
                200,
                {
                    "object": "list",
                    "data": [
                        {
                            "id": MODEL_ID,
                            "object": "model",
                            "created": 0,
                            "owned_by": "latticevale-directml",
                            "context_length": EFFECTIVE_MAX_CONTEXT if DEPENDENCY_PROBE.get("ready") else None,
                        }
                    ],
                },
            )
            return
        self._json(404, {"error": {"message": "not found", "type": "invalid_request_error"}})

    def do_POST(self) -> None:  # noqa: N802
        if not self._require_authorization():
            return
        if self.path.rstrip("/") != "/v1/chat/completions":
            self._json(404, {"error": {"message": "not found", "type": "invalid_request_error"}})
            return
        try:
            payload = self._read_payload()
            result = routed_chat(payload)
            model = MODEL_ID
            if bool(payload.get("stream")):
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Connection", "close")
                self.end_headers()
                stream_chunks(self, result, model)
            else:
                self._json(200, completion_object(result, model))
        except ContextLengthExceeded as exc:
            self._json(400, {"error": {"message": str(exc), "type": "invalid_request_error", "code": "context_length_exceeded"}})
        except ValueError as exc:
            self._json(400, {"error": {"message": str(exc), "type": "invalid_request_error"}})
        except Exception as exc:
            traceback.print_exc(file=sys.stderr)
            self._json(503, {"error": {"message": str(exc), "type": "service_unavailable"}})


class BoundedGatewayServer(ThreadingHTTPServer):
    # The old request_queue_size assignment happened *after* bind/listen and
    # therefore did not set the kernel backlog. Apply it before initialization.
    daemon_threads = True
    request_queue_size = 32

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        self._request_slots = threading.BoundedSemaphore(MAX_HTTP_HANDLERS)
        super().__init__(*args, **kwargs)

    def process_request(self, request: Any, client_address: Any) -> None:
        if not self._request_slots.acquire(blocking=False):
            try:
                request.settimeout(1)
                request.sendall(b"HTTP/1.1 503 Service Unavailable\r\nContent-Length: 0\r\nConnection: close\r\nRetry-After: 1\r\n\r\n")
            except OSError:
                pass
            finally:
                self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except Exception:
            self._request_slots.release()
            raise

    def process_request_thread(self, request: Any, client_address: Any) -> None:
        try:
            super().process_request_thread(request, client_address)
        finally:
            self._request_slots.release()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--listen-address", required=True)
    parser.add_argument("--listen-port", required=True, type=int)
    args = parser.parse_args()
    if not 1 <= args.listen_port <= 65535:
        parser.error("listen port must be 1..65535")
    if not re.fullmatch(r"[0-9a-f]{64}", GATEWAY_BEARER_TOKEN):
        parser.error("DirectML requires an installer-provisioned bearer token; run Resume / repair")

    probe_dependencies()
    HF_HOME.mkdir(parents=True, exist_ok=True)
    unloader = threading.Thread(target=idle_unloader, name="directml-idle-unloader", daemon=True)
    unloader.start()
    server = BoundedGatewayServer((args.listen_address, args.listen_port), GatewayHandler)

    def _term(_signum: int, _frame: Any) -> None:
        STOP_EVENT.set()
        # Avoid BaseServer.shutdown() from the serving thread/signal handler; close
        # the listening socket and let serve_forever exit through its poll loop.
        try:
            server.socket.close()
        except Exception:
            pass

    signal.signal(signal.SIGTERM, _term)
    signal.signal(signal.SIGINT, _term)
    sys.stderr.write(
        f"LatticeVale DirectML gateway {VERSION} listening on {args.listen_address}:{args.listen_port}; "
        f"model={MODEL_ID}; fallback={OLLAMA_BACKEND}; dependency_ready={DEPENDENCY_PROBE.get('ready')}\n"
    )
    sys.stderr.flush()
    try:
        server.serve_forever(poll_interval=0.5)
    except (KeyboardInterrupt, OSError):
        pass
    finally:
        STOP_EVENT.set()
        unload_model("shutdown")
        try:
            server.server_close()
        except Exception:
            pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
