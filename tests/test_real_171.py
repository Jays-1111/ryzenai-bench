import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from rai_bench.real_171 import (
    build_default_sdk_manifest,
    discover_oga_models,
    load_model_manifest_from_dir,
    write_preflight_result,
)


class Real171Tests(unittest.TestCase):
    def test_build_default_sdk_manifest_points_to_171_runner_layout(self):
        sdk = build_default_sdk_manifest("C:/Program Files/RyzenAI/1.7.1")

        self.assertEqual(sdk.version, "1.7.1")
        self.assertEqual(sdk.oga_version, "0.11.2")
        self.assertEqual(sdk.runners["model_chat"], "LLM/example/model_chat.py")
        self.assertEqual(sdk.runners["model_benchmark"], "LLM/example/model_benchmark.exe")

    def test_discover_oga_models_prefers_ryzenai_model_dirs(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            good = root / "models--amd--SmolLM-135M-Instruct-onnx-ryzenai-1.7-hybrid" / "snapshots" / "abc"
            other = root / "models--amd--cpu-model" / "snapshots" / "def"
            good.mkdir(parents=True)
            other.mkdir(parents=True)
            (good / "genai_config.json").write_text('{"model": {"context_length": 2048}}', encoding="utf-8")
            (other / "genai_config.json").write_text("{}", encoding="utf-8")

            discovered = discover_oga_models((root,))

            self.assertEqual(discovered, (good,))

    def test_discover_oga_models_includes_project_model_store(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            model_dir = root / "models" / "ryzenai" / "1.7.1" / "amd__Foo_rai_1.7.1_hybrid"
            model_dir.mkdir(parents=True)
            (model_dir / "genai_config.json").write_text('{"model": {"context_length": 2048}}', encoding="utf-8")

            discovered = discover_oga_models(project_root=root)

            self.assertEqual(discovered[0], model_dir)

    def test_load_model_manifest_from_dir_reads_context_and_mode(self):
        with TemporaryDirectory() as temp_dir:
            model_dir = Path(temp_dir)
            (model_dir / "genai_config.json").write_text(
                json.dumps(
                    {
                        "model": {
                            "context_length": 2048,
                            "decoder": {
                                "session_options": {
                                    "provider_options": [
                                        {"RyzenAI": {"hybrid_opt_free_after_prefill": "1"}}
                                    ]
                                }
                            },
                        }
                    }
                ),
                encoding="utf-8",
            )

            model = load_model_manifest_from_dir(model_dir, sdk_version="1.7.1")

            self.assertEqual(model.context_length, 2048)
            self.assertEqual(model.execution_mode, "hybrid")
            self.assertEqual(model.compatible_sdk_versions, ("1.7.1",))

    def test_load_model_manifest_prefers_search_max_length(self):
        with TemporaryDirectory() as temp_dir:
            model_dir = Path(temp_dir)
            (model_dir / "genai_config.json").write_text(
                json.dumps(
                    {
                        "model": {
                            "context_length": 262144,
                            "decoder": {
                                "session_options": {
                                    "provider_options": [{"RyzenAI": {"hybrid_opt_token_backend": "npu"}}]
                                }
                            },
                        },
                        "search": {"max_length": 4096},
                    }
                ),
                encoding="utf-8",
            )

            from rai_bench.real_171 import read_genai_max_sequence_length

            self.assertEqual(read_genai_max_sequence_length(model_dir), 4096)
            model = load_model_manifest_from_dir(model_dir, sdk_version="1.9.0")
            self.assertEqual(model.context_length, 4096)

    def test_write_preflight_result_persists_json(self):
        with TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "preflight.json"

            write_preflight_result(output_path, {"ready": True, "blockers": []})

            self.assertEqual(json.loads(output_path.read_text(encoding="utf-8"))["ready"], True)


if __name__ == "__main__":
    unittest.main()
