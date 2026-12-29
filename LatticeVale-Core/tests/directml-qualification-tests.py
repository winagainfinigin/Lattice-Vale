#!/usr/bin/env python3
"""Behavioral unit tests for the isolated installer qualification logic."""
import unittest
from dataclasses import replace
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'stack'))
from directml_context_qualification import (Evidence, assess, attention_score_bytes, native_model_context,
    candidate_memory_bytes, check_memory_plan, ForwardBudget, MIB)


class DependencyCompatibilityTests(unittest.TestCase):
    def test_version_pin_and_versioned_environment_agree(self):
        import directml_context_qualification as q
        source = (Path(__file__).resolve().parents[1] / "stack/directml-gateway.sh").read_text()
        self.assertIn(f"candidate_transformers={q.TRANSFORMERS}\n", source)
        self.assertEqual(q.TRANSFORMERS, "5.10.2")
        self.assertEqual(q.CANDIDATE_VENV, "venv-5.10.2")
        self.assertIn('venv-$candidate_transformers', source)
        self.assertNotIn('transformers==5.10.0', source)

    def test_withdrawn_runtime_rejected(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        import directml_context_qualification as q
        with patch("importlib.metadata.version", side_effect={"torch-directml":"0.2.5.dev240914","accelerate":"1.12.0"}.__getitem__), patch("importlib.metadata.distributions", return_value=[]):
            q.runtime_versions(SimpleNamespace(__version__=q.TORCH_VERSION), SimpleNamespace(__version__=q.TRANSFORMERS))
            with self.assertRaisesRegex(RuntimeError, "unexpected isolated runtime versions"):
                q.runtime_versions(SimpleNamespace(__version__=q.TORCH_VERSION), SimpleNamespace(__version__="5.10.0"))

    def test_actual_lazy_import_and_generation_feature_required(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        import directml_context_qualification as q
        loader = SimpleNamespace(from_pretrained=lambda: None)
        transforms = SimpleNamespace(AutoModelForImageTextToText=loader, GenerationConfig=SimpleNamespace)
        model = SimpleNamespace(Qwen3_5ForConditionalGeneration=loader)
        with patch.object(q, "runtime_versions"), patch("importlib.import_module", return_value=model) as load:
            q.runtime_imports(None, transforms)
            load.assert_called_once_with("transformers.models.qwen3_5.modeling_qwen3_5")
            load.side_effect = NameError("name 'ParallelStyle' is not defined")
            with self.assertRaisesRegex(NameError, "ParallelStyle"):
                q.runtime_imports(None, transforms)
            load.side_effect = None
            transforms.GenerationConfig = lambda **kwargs: SimpleNamespace()
            with self.assertRaisesRegex(RuntimeError, "bounded prefill"):
                q.runtime_imports(None, transforms)

    def test_failure_locations_preserve_cause_without_absolute_paths(self):
        from directml_context_qualification import failure_locations
        try:
            try:
                raise NameError("private data sentinel")
            except NameError as cause:
                raise RuntimeError("outer") from cause
        except RuntimeError as error:
            locations = failure_locations(error)
        self.assertEqual(len(locations), 2)
        self.assertTrue(locations[0].startswith("RuntimeError:"))
        self.assertTrue(locations[1].startswith("NameError:"))
        self.assertTrue(all("/" not in x and "private data" not in x for x in locations))


class QualificationTests(unittest.TestCase):
    def setUp(self):
        self.good = Evidence(64000, 262144, 65536, 65536, 64000, True, True)

    def test_real_qualified_path(self):
        self.assertEqual(assess(self.good).state, 'verified')
        self.assertEqual(assess(self.good).usable_context, 64000)

    def test_legacy_model_and_gateway_cannot_meet_hermes(self):
        result = assess(replace(self.good, model_maximum=32768, runtime_maximum=32768))
        self.assertEqual((result.state, result.usable_context), ('incompatible', 32768))

    def test_short_inference_does_not_qualify_long_context(self):
        self.assertEqual(assess(replace(self.good, tested_tokens=20)).state, 'unverified')

    def test_health_and_fallback_cannot_prove_selected_gpu(self):
        self.assertEqual(assess(replace(self.good, selected_backend_verified=False)).state, 'unverified')

    def test_missing_and_invalid_values_fail_closed(self):
        for value in (None, 0, -1, True, '65536'):
            with self.subTest(value=value):
                self.assertEqual(assess(replace(self.good, admitted_maximum=value)).state, 'unverified')

    def test_longer_test_does_not_override_admitted_window(self):
        self.assertEqual(assess(replace(self.good, tested_tokens=100000)).state, 'unverified')

    def test_each_capacity_is_independently_authoritative(self):
        for key in ('model_maximum', 'runtime_maximum', 'admitted_maximum'):
            with self.subTest(key=key):
                result = assess(replace(self.good, **{key: 8000}))
                self.assertEqual(result.state, 'incompatible')

    def test_native_context_reads_nested_config_and_does_not_invent_scaling(self):
        self.assertEqual(native_model_context({'text_config': {'max_position_embeddings': 262144}}), 262144)
        self.assertEqual(native_model_context({'max_position_embeddings': 32768, 'rope_scaling': {'factor': 4}}), 32768)
        for config in ({}, {'max_position_embeddings': True}, {'text_config': None}):
            with self.subTest(config=config), self.assertRaises(ValueError):
                native_model_context(config)

    def test_score_tensor_size_is_lower_bound_not_fit_claim(self):
        self.assertEqual(attention_score_bytes(65536, 65536, 8, 2), 64 * 1024**3)
        self.assertEqual(attention_score_bytes(65536, 64, 8, 4), 128 * 1024**2)
        with self.assertRaises(ValueError):
            attention_score_bytes(64, 65, 8, 2)

    def test_non_boolean_runtime_evidence_is_unverified(self):
        self.assertEqual(assess(replace(self.good, selected_backend_verified='true')).state, 'unverified')


class AdapterIdentityTests(unittest.TestCase):
    def setUp(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "fixture_gateway", Path(__file__).resolve().parents[1] / "stack/directml-gateway.py")
        self.gateway = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.gateway)
        self.gateway.REQUESTED_ADAPTER_NAME = "AMD Radeon RX 6700 XT"
        self.gateway.REQUESTED_GPU_VENDOR = "amd"
        self.gateway.DECLARED_VRAM_MIB = 12242

    def select(self, names, exact=True):
        class FakeDirectML:
            def device_count(self): return len(names)
            def device_name(self, index): return names[index]
            def device(self, index): return index
        return self.gateway._directml_device_and_vram(FakeDirectML(), require_exact=exact)

    def test_native_nul_padding_matches_saved_exact_identity(self):
        for name in ("AMD Radeon RX 6700 XT\x00", " amd radeon rx 6700 xt\x00\x00 "):
            with self.subTest(name=name):
                result = self.select(["AMD Radeon RX 6600", name])
                self.assertEqual(result[1], 1)
                self.assertNotIn("\x00", result[3])
                self.assertEqual(result[2], 12242)

    def test_candidate_refuses_partial_vendor_only_ambiguous_or_embedded_nul(self):
        for names in (["AMD Radeon RX 6700"], ["AMD Radeon RX 6800 XT"],
                      ["AMD Radeon RX 6700 XT", "AMD Radeon RX 6700 XT\x00"],
                      ["AMD Radeon RX\x00 6700 XT"]):
            with self.subTest(names=names), self.assertRaises(RuntimeError):
                self.select(names)

    def test_missing_selected_name_does_not_qualify_vendor(self):
        self.gateway.REQUESTED_ADAPTER_NAME = ""
        with self.assertRaises(RuntimeError):
            self.select(["AMD Radeon RX 6700 XT"])

    def test_legacy_selection_still_normalizes_adapter_name(self):
        self.assertEqual(self.select(["AMD Radeon RX 6700 XT\x00"], False)[3],
                         "AMD Radeon RX 6700 XT")


class CandidateBudgetTests(unittest.TestCase):
    def setUp(self):
        self.config = {"text_config": {"model_type": "qwen3_5_text",
                       "max_position_embeddings": 262144,
                       "layer_types": ["linear_attention"]*18+["full_attention"]*6,
                       "num_hidden_layers":24,"num_attention_heads":8,
                       "num_key_value_heads":2,"head_dim":256,
                       "linear_num_key_heads":16,"linear_num_value_heads":16,
                       "linear_key_head_dim":128,"linear_value_head_dim":128,
                       "linear_conv_kernel_dim":4}}

    def test_hybrid_cache_and_workspace_math(self):
        p = candidate_memory_bytes(self.config, 2*1024**3, 65536, 64)
        self.assertEqual(p['kv'], 768*MIB)
        self.assertEqual(p['total'], sum(p[k] for k in ('weights','kv','recurrent','transient','reserve')))
        self.assertLess(p['total'], check_memory_plan(p, 12000, 75))
        with self.assertRaises(ValueError):
            check_memory_plan(p, 4096, 75)
        with self.assertRaises(ValueError):
            check_memory_plan(p, 12000, 0)

    def test_unknown_model_geometry_refused(self):
        self.config['text_config']['linear_num_key_heads'] = None
        with self.assertRaises(ValueError):
            candidate_memory_bytes(self.config, 2*1024**3, 65536, 64)

    def test_native_context_refused(self):
        self.config['text_config']['max_position_embeddings'] = 32768
        with self.assertRaises(ValueError):
            candidate_memory_bytes(self.config, 2*1024**3, 65536, 64)

    def test_smaller_chunk_bounds_score_workspace(self):
        small = candidate_memory_bytes(self.config, 2*1024**3, 65536, 64)
        big = candidate_memory_bytes(self.config, 2*1024**3, 65536, 65536)
        self.assertGreater(big['total'], small['total'] * 10)

    def test_forward_budget_limits_and_continuity_counter(self):
        m = ForwardBudget(64, lambda: 4096, 2048)
        for _ in range(1000):
            m.observe(64)
        self.assertEqual(m.tokens, 64000)
        self.assertEqual(m.calls, 1000)
        with self.assertRaises(RuntimeError): m.observe(65)
        self.assertEqual(m.tokens, 64000)
        with self.assertRaises(RuntimeError): ForwardBudget(64, lambda: 100, 2048).observe(64)


class ProductionIntegrationTests(unittest.TestCase):
    def test_tool_parser_preserves_strings_types_and_bad_calls(self):
        import json
        from directml_context_qualification import parse_candidate_tools
        schema = [{"type":"function","function":{"name":"probe","parameters":{"type":"object",
            "properties":{"word":{"type":"string"},"n":{"type":"integer"},"ok":{"type":"boolean"}},
            "required":["word","n","ok"]}}}]
        raw = "<tool_call><function=probe><parameter=word>123</parameter><parameter=n>42</parameter><parameter=ok>true</parameter></function></tool_call>"
        text, calls = parse_candidate_tools(raw, schema)
        self.assertIsNone(text)
        self.assertEqual(json.loads(calls[0]["function"]["arguments"]), {"word":"123","n":42,"ok":True})
        for bad in (raw.replace("42","true"), raw.replace("probe","unknown"), raw.replace("word>123","word2>123")):
            self.assertEqual(parse_candidate_tools(bad, schema), (bad, []))

    def test_candidate_renderer_normalizes_tool_history(self):
        from directml_context_qualification import render_candidate
        class Tokenizer:
            def apply_chat_template(self, messages, **kwargs):
                assert messages[0]["tool_calls"][0]["function"]["arguments"] == {"x": 2}
                assert kwargs["enable_thinking"] is False
                return "rendered"
        messages=[{"role":"assistant","tool_calls":[{"function":{"name":"tool","arguments":'{"x":2}'}}]}]
        self.assertEqual(render_candidate(Tokenizer(), messages), "rendered")
        self.assertIsInstance(messages[0]["tool_calls"][0]["function"]["arguments"], str)

    def test_receipt_binds_source_and_adapter_and_actual_test(self):
        import json,tempfile
        from directml_context_qualification import CANDIDATE_ROOT,read_receipt,write_receipt
        with tempfile.TemporaryDirectory() as temp:
            stack=Path(temp); state=stack/"data/latticevale"; state.mkdir(parents=True)
            (stack/CANDIDATE_ROOT).mkdir(parents=True)
            selected={"name":"test-adapter","id":"fixture","directmlAdmission":{"memoryKind":"dedicated","capacityMiB":12000}}
            (state/"backend-capabilities.json").write_text(json.dumps({"adapterSelection":{"selected":selected}}))
            for name in ("directml-gateway.py","directml_context_qualification.py","directml-gateway.sh"):
                (stack/name).write_text("fixture")
            report=stack/CANDIDATE_ROOT/"report.txt"
            report.write_text('DIRECTML_QUALIFICATION '+json.dumps({"stage":"production-adapter","backend":"directml","tool_translation":True})+'\nDIRECTML_QUALIFICATION '+json.dumps({"stage":"candidate-evidence","result":"test-passed","tested_prompt_tokens":63999,"tested_completion_tokens":2})+'\n')
            write_receipt(stack, 75, "Qwen/old")
            self.assertEqual(read_receipt(stack,75)["context"],64000)
            receipt_path = stack / CANDIDATE_ROOT / "receipt.json"
            current = json.loads(receipt_path.read_text())
            old = json.loads(receipt_path.read_text())
            old["binding"]["transformers"] = "5.10.0"
            old["binding"].pop("venv", None)
            receipt_path.write_text(json.dumps(old))
            with self.assertRaises(ValueError): read_receipt(stack,75)
            receipt_path.write_text(json.dumps(current))
            with self.assertRaises(ValueError): read_receipt(stack,50)
            (stack/"directml-gateway.py").write_text("changed")
            with self.assertRaises(ValueError): read_receipt(stack,75)
            report.write_text('DIRECTML_QUALIFICATION '+json.dumps({"stage":"production-adapter","backend":"directml","tool_translation":True})+'\nDIRECTML_QUALIFICATION '+json.dumps({"stage":"candidate-evidence","result":"test-passed","tested_prompt_tokens":30,"tested_completion_tokens":2})+'\n')
            with self.assertRaises(ValueError): write_receipt(stack,75,"Qwen/old")

    def test_cloned_profile_migration_preserves_other_providers(self):
        import json,tempfile
        from directml_context_qualification import (CANDIDATE,CANDIDATE_ROOT,managed_profile_model,local_profile_fields)
        with tempfile.TemporaryDirectory() as temp:
            stack=Path(temp); (stack/CANDIDATE_ROOT).mkdir(parents=True)
            (stack/CANDIDATE_ROOT/"receipt.json").write_text(json.dumps({"previous_model":"Qwen/old"}))
            (stack/"secrets").mkdir()
            (stack/"secrets/directml-gateway.env").write_text("LATTICEVALE_DIRECTML_BEARER_TOKEN="+"a"*64+"\n")
            url="http://directml.host:11436/v1"
            original={"default":"Qwen/old","provider":"custom","base_url":url,"context_length":900000,"temperature":0.5}
            self.assertTrue(managed_profile_model(original,CANDIDATE,url,stack))
            result=local_profile_fields(original,CANDIDATE,url,64000,stack)
            self.assertEqual(result["context_length"],64000)
            self.assertEqual(result["api_mode"],"chat_completions")
            self.assertEqual(result["api_key"],"a"*64)
            self.assertEqual(result["temperature"],0.5)
            self.assertEqual(original["context_length"],900000)
            for changed in (dict(original,provider="openrouter"),dict(original,base_url="http://other/v1"),dict(original,default="other/model")):
                self.assertFalse(managed_profile_model(changed,CANDIDATE,url,stack))

    def test_candidate_policy_does_not_raise_legacy_cap(self):
        from latticevale_arch import directml_context_recommendation
        from directml_context_qualification import CANDIDATE
        self.assertLessEqual(directml_context_recommendation(12288,12288),32768)
        self.assertEqual(directml_context_recommendation(12288,12288,CANDIDATE),64000)


if __name__ == '__main__':
    unittest.main(verbosity=2)
