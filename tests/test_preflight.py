import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from rai_bench.config import HostProfile, ModelManifest, SdkManifest
from rai_bench.preflight import (
    PreflightCheck,
    PreflightResult,
    evaluate_preflight,
    is_npu_driver_supported,
    parse_apu_type_from_pnputil,
)


class PreflightTests(unittest.TestCase):
    def test_evaluate_preflight_blocks_missing_required_checks(self):
        result = evaluate_preflight(
            [
                PreflightCheck("os", "pass", "Windows build is supported"),
                PreflightCheck("npu_driver", "fail", "NPU driver missing", required=True),
                PreflightCheck("power_mode", "warn", "Not best performance", required=False),
            ]
        )

        self.assertFalse(result.ready)
        self.assertEqual(result.blockers, ("npu_driver",))
        self.assertEqual(result.warnings, ("power_mode",))

    def test_preflight_result_serializes_snapshot(self):
        result = PreflightResult(
            ready=True,
            checks=(PreflightCheck("os", "pass", "ok"),),
            blockers=(),
            warnings=(),
            snapshot={"os_build": "26200"},
        )

        payload = result.to_dict()

        self.assertEqual(payload["ready"], True)
        self.assertEqual(payload["checks"][0]["name"], "os")
        self.assertEqual(payload["snapshot"]["os_build"], "26200")

    def test_manifest_file_checks_require_sdk_runner_and_model_config(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            sdk_dir = root / "RyzenAI" / "1.7.1"
            model_dir = root / "models" / "phi"
            (sdk_dir / "LLM" / "example").mkdir(parents=True)
            model_dir.mkdir(parents=True)
            (sdk_dir / "LLM" / "example" / "model_chat.py").write_text("# script", encoding="utf-8")
            (model_dir / "genai_config.json").write_text("{}", encoding="utf-8")

            sdk = SdkManifest(
                version="1.7.1",
                install_path=str(sdk_dir),
                conda_env="ryzen-ai-1.7.1",
                oga_version="0.11.2",
                llm_example_dir="LLM/example",
                runners={"model_chat": "LLM/example/model_chat.py"},
            )
            model = ModelManifest(
                name="phi",
                local_path=str(model_dir),
                family="oga",
                execution_mode="npu_token_fusion",
                compatible_sdk_versions=("1.7.1",),
                context_length=16000,
            )
            host = HostProfile(name="stx", os_family="windows", apu_type="STX")

            result = evaluate_preflight.from_manifests(host, sdk, model)

            self.assertTrue(result.ready)
            self.assertEqual(result.blockers, ())

    def test_manifest_file_checks_require_declared_decoder_file(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            sdk_dir = root / "RyzenAI" / "1.7.1"
            model_dir = root / "models" / "qwen"
            (sdk_dir / "LLM" / "example").mkdir(parents=True)
            model_dir.mkdir(parents=True)
            (sdk_dir / "LLM" / "example" / "model_chat.py").write_text("# script", encoding="utf-8")
            (model_dir / "genai_config.json").write_text(
                '{"model": {"decoder": {"filename": "model.onnx"}}}',
                encoding="utf-8",
            )
            sdk = SdkManifest(
                version="1.7.1",
                install_path=str(sdk_dir),
                conda_env="ryzen-ai-1.7.1",
                oga_version="0.11.2",
                llm_example_dir="LLM/example",
                runners={"model_chat": "LLM/example/model_chat.py"},
            )
            model = ModelManifest(
                name="qwen",
                local_path=str(model_dir),
                family="oga",
                execution_mode="hybrid",
                compatible_sdk_versions=("1.7.1",),
                context_length=16000,
            )
            host = HostProfile(name="stx", os_family="windows", apu_type="STX")

            result = evaluate_preflight.from_manifests(host, sdk, model)

            self.assertFalse(result.ready)
            self.assertIn("model_decoder_file", result.blockers)

    def test_parse_apu_type_from_pnputil_detects_stx_and_krk(self):
        self.assertEqual(parse_apu_type_from_pnputil("PCI\\VEN_1022&DEV_17F0&REV_00"), "STX")
        self.assertEqual(parse_apu_type_from_pnputil("PCI\\VEN_1022&DEV_17F0&REV_20"), "KRK")
        self.assertEqual(parse_apu_type_from_pnputil("PCI\\VEN_1022&DEV_1502&REV_00"), "PHX/HPT")
        self.assertIsNone(parse_apu_type_from_pnputil("PCI\\VEN_1022&DEV_UNKNOWN"))

    def test_is_npu_driver_supported_compares_dotted_versions(self):
        self.assertTrue(is_npu_driver_supported("32.0.203.280"))
        self.assertTrue(is_npu_driver_supported("32.0.203.314"))
        self.assertFalse(is_npu_driver_supported("32.0.203.100"))
        self.assertFalse(is_npu_driver_supported(""))


if __name__ == "__main__":
    unittest.main()
