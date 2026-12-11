import unittest

from rai_bench.config import (
    BenchmarkCase,
    HostProfile,
    ModelManifest,
    SdkManifest,
    load_benchmark_case,
    load_host_profile,
    load_model_manifest,
    load_sdk_manifest,
    mvp_scope,
    validate_benchmark_case,
    validate_host_profile,
    validate_model_manifest,
    validate_sdk_manifest,
)


class ConfigSchemaTests(unittest.TestCase):
    def test_mvp_scope_covers_171_180_text_and_vlm_runners(self):
        scope = mvp_scope()

        self.assertEqual(scope.os_family, "windows")
        self.assertIn("1.7.1", scope.sdk_versions)
        self.assertIn("1.8.0", scope.sdk_versions)
        self.assertIn("1.9.0", scope.sdk_versions)
        self.assertEqual(scope.supported_apus, ("STX", "KRK"))
        self.assertEqual(scope.model_family, "oga")
        self.assertIn("model_chat", scope.runners)
        self.assertIn("model_benchmark", scope.runners)
        self.assertIn("vlm_run", scope.runners)

    def test_sdk_manifest_validates_runner_paths_and_oga_version(self):
        manifest = SdkManifest(
            version="1.7.1",
            install_path="C:/Program Files/RyzenAI/1.7.1",
            conda_env="ryzen-ai-1.7.1",
            oga_version="0.11.2",
            llm_example_dir="LLM/example",
            runners={
                "model_benchmark": "LLM/example/model_benchmark.exe",
                "model_chat": "LLM/example/model_chat.py",
            },
        )

        self.assertEqual(validate_sdk_manifest(manifest), [])

    def test_model_manifest_rejects_full_fusion_case_above_4096_total_tokens(self):
        model = ModelManifest(
            name="Example Full Fusion",
            local_path="models/example",
            family="oga",
            execution_mode="npu_full_fusion",
            compatible_sdk_versions=("1.7.1",),
            context_length=4096,
        )
        case = BenchmarkCase(
            name="too-long",
            runner="model_benchmark",
            prompt_file="prompts/long.txt",
            prompt_tokens=4000,
            output_tokens=128,
            repeats=3,
            warmups=1,
        )

        errors = validate_benchmark_case(case, model)

        self.assertIn("total_tokens_exceed_full_fusion_limit", errors)

    def test_host_profile_flags_non_stx_krk_for_oga_npu(self):
        host = HostProfile(name="phoenix-host", os_family="windows", apu_type="PHX")

        errors = validate_host_profile(host, require_oga_npu=True)

        self.assertIn("unsupported_apu_for_oga_npu", errors)

    def test_model_manifest_requires_oga_family_for_mvp(self):
        model = ModelManifest(
            name="cnn",
            local_path="models/cnn",
            family="cnn",
            execution_mode="npu",
            compatible_sdk_versions=("1.7.1",),
            context_length=0,
        )

        self.assertIn("unsupported_model_family", validate_model_manifest(model))

    def test_loaders_build_all_manifest_types_from_dicts(self):
        sdk = load_sdk_manifest(
            {
                "version": "1.7.1",
                "install_path": "C:/Program Files/RyzenAI/1.7.1",
                "conda_env": "ryzen-ai-1.7.1",
                "oga_version": "0.11.2",
                "llm_example_dir": "LLM/example",
                "runners": {"model_chat": "LLM/example/model_chat.py"},
            }
        )
        model = load_model_manifest(
            {
                "name": "phi",
                "local_path": "D:/models/phi",
                "family": "oga",
                "execution_mode": "npu_token_fusion",
                "compatible_sdk_versions": ["1.7.1"],
                "context_length": 16000,
            }
        )
        case = load_benchmark_case(
            {
                "name": "smoke",
                "runner": "model_chat",
                "prompt_file": "prompts/short.txt",
                "prompt_tokens": 128,
                "output_tokens": 64,
                "repeats": 3,
                "warmups": 1,
            }
        )
        host = load_host_profile({"name": "stx-host", "os_family": "windows", "apu_type": "STX"})

        self.assertEqual(sdk.oga_version, "0.11.2")
        self.assertEqual(model.compatible_sdk_versions, ("1.7.1",))
        self.assertEqual(case.prompt_tokens, 128)
        self.assertEqual(host.apu_type, "STX")


if __name__ == "__main__":
    unittest.main()
