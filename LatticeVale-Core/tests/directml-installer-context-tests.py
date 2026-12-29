#!/usr/bin/env python3
"""Regression reproducer: configured provider is not usable at Hermes's floor.

This intentionally fails on the unpatched 14.7.4 source.  It exercises the
actual shell verifier with synthetic provider configuration, no Docker, no
model, and no GPU.  It is not an end-to-end qualification.
"""
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'stack/configure-stack.sh'


def actual_verifier() -> str:
    source = SOURCE.read_text(encoding='utf-8')
    start = source.index('verify_provider() {')
    end = source.index('\nprofile_gateway_s6_state() {', start)
    return source[start:end]


def actual_context_preflight() -> str:
    source = SOURCE.read_text(encoding='utf-8')
    start = source.index('verify_managed_directml_context_floor() {')
    end = source.index('\nverify_reconcile() {', start)
    return source[start:end]


class InstallerContextTests(unittest.TestCase):
    def test_unreadable_provider_does_not_leak_configuration(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'data/hermes').mkdir(parents=True)
            (root / 'data/hermes/config.yaml').write_text(
                'model: [private-fixture-token\n', encoding='utf-8')
            script = r'''
hermes_model_configured() { return 0; }
opt_bool() { printf true; }
local_text_context_length() { printf 8192; }
local_text_model_name() { printf Qwen/Qwen2.5-1.5B-Instruct; }
local_text_openai_base_url() { printf http://directml.host:11436/v1; }
''' + '\n' + actual_verifier() + '\nif verify_provider; then exit 0; else exit 1; fi\n'
            result = subprocess.run(['bash', '-c', script], cwd=root, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn('private-fixture-token', result.stdout + result.stderr)

    def test_valid_provider_is_accepted(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'data/hermes').mkdir(parents=True)
            (root / 'secrets').mkdir()
            (root / 'data/hermes/config.yaml').write_text(
                'model:\n  default: Qwen/Qwen2.5-1.5B-Instruct\n'
                '  provider: custom\n  base_url: http://directml.host:11436/v1\n'
                '  context_length: 8192\n  api_mode: chat_completions\n  api_key: fixture-token\n', encoding='utf-8')
            (root / 'secrets/directml-gateway.env').write_text('TOKEN=fixture-token\n', encoding='utf-8')
            script = r'''
hermes_model_configured() { return 0; }
opt_bool() { printf true; }
local_text_context_length() { printf 8192; }
local_text_model_name() { printf Qwen/Qwen2.5-1.5B-Instruct; }
local_text_openai_base_url() { printf http://directml.host:11436/v1; }
''' + '\n' + actual_verifier() + '\nif verify_provider; then exit 0; else exit 1; fi\n'
            result = subprocess.run(['bash', '-c', script], cwd=root, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_provider_verification_propagates_token_mismatch(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'data/hermes').mkdir(parents=True)
            (root / 'secrets').mkdir()
            (root / 'data/hermes/config.yaml').write_text(
                'model:\n  default: Qwen/Qwen2.5-1.5B-Instruct\n'
                '  provider: custom\n  base_url: http://directml.host:11436/v1\n'
                '  context_length: 8192\n  api_mode: chat_completions\n  api_key: wrong-token\n', encoding='utf-8')
            (root / 'secrets/directml-gateway.env').write_text('TOKEN=fixture-token\n', encoding='utf-8')
            script = r'''
hermes_model_configured() { return 0; }
opt_bool() { printf true; }
local_text_context_length() { printf 8192; }
local_text_model_name() { printf Qwen/Qwen2.5-1.5B-Instruct; }
local_text_openai_base_url() { printf http://directml.host:11436/v1; }
''' + '\n' + actual_verifier() + '\nif verify_provider; then exit 0; else exit 1; fi\n'
            result = subprocess.run(['bash', '-c', script], cwd=root, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0, 'installer accepted a mismatched gateway token')
            self.assertNotIn('fixture-token', result.stdout + result.stderr)
            self.assertNotIn('wrong-token', result.stdout + result.stderr)

    def test_provider_verification_refuses_directml_below_hermes_floor(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'data/hermes').mkdir(parents=True)
            (root / 'secrets').mkdir()
            (root / 'data/hermes/config.yaml').write_text(
                'model:\n  default: Qwen/Qwen2.5-1.5B-Instruct\n'
                '  provider: custom\n  base_url: http://directml.host:11436/v1\n'
                '  context_length: 8192\n  api_mode: chat_completions\n  api_key: fixture-token\n', encoding='utf-8')
            (root / 'secrets/directml-gateway.env').write_text('TOKEN=fixture-token\n', encoding='utf-8')
            script = r'''
opt_bool() { printf true; }
directml_text_enabled() { return 0; }
adaptive_directml_context_length() { printf 8192; }
timeout() { shift 3; "$@"; }
docker() { printf 64000; }
''' + '\n' + actual_context_preflight() + '\nverify_managed_directml_context_floor\n'
            result = subprocess.run(['bash', '-c', script], cwd=root, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0,
                                'installer accepted 8192 despite a known 64000 minimum')
            self.assertIn('context incompatible', result.stderr)
            self.assertNotIn('fixture-token', result.stdout + result.stderr)

    def test_context_preflight_is_not_full_qualification(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'data/hermes').mkdir(parents=True)
            (root / 'data/hermes/config.yaml').write_text(
                'model:\n  context_length: 65536\n', encoding='utf-8')
            script = r'''
opt_bool() { printf true; }
directml_text_enabled() { return 0; }
adaptive_directml_context_length() { printf 8192; }
timeout() { shift 3; "$@"; }
docker() { printf 64000; }
''' + '\n' + actual_context_preflight() + '\nverify_managed_directml_context_floor\n'
            result = subprocess.run(['bash', '-c', script], cwd=root, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0, result.stderr)
            self.assertIn('exceeds production policy ceiling', result.stderr)

    def test_unavailable_minimum_fails_closed_without_secrets(self):
        script = r'''
opt_bool() { printf true; }
directml_text_enabled() { return 0; }
adaptive_directml_context_length() { printf 8192; }
timeout() { return 1; }
''' + '\n' + actual_context_preflight() + '\nverify_managed_directml_context_floor\n'
        result = subprocess.run(['bash', '-c', script], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('unverified', result.stderr)

    def test_other_backends_are_not_blocked(self):
        script = r'''
opt_bool() { printf true; }
directml_text_enabled() { return 1; }
timeout() { exit 99; }
''' + '\n' + actual_context_preflight() + '\nverify_managed_directml_context_floor\n'
        result = subprocess.run(['bash', '-c', script], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_context_preflight_warns_without_blocking_other_repair(self):
        source = SOURCE.read_text(encoding='utf-8')
        reconcile = source.rindex("run_stage reconcile 'Reconcile and health-check the complete Docker stack'")
        gateway = source.rindex("run_stage kanban_gateway 'Initialize Kanban and reload the Hermes gateway'")
        segment = source[reconcile:gateway]
        self.assertIn('verify_managed_directml_context_floor', segment)
        self.assertIn('local chat may fail', segment)
        self.assertNotIn('exit 1', segment)

    def test_out_of_range_minimum_fails_closed(self):
        script = r'''
opt_bool() { printf true; }
directml_text_enabled() { return 0; }
adaptive_directml_context_length() { printf 8192; }
timeout() { printf 18446744073709551617; }
''' + '\n' + actual_context_preflight() + '\nverify_managed_directml_context_floor\n'
        result = subprocess.run(['bash', '-c', script], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('invalid', result.stderr)


if __name__ == '__main__':
    unittest.main(verbosity=2)
