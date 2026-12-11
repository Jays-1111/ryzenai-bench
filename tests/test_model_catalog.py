import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from rai_bench.model_catalog import (
    ModelCatalogEntry,
    build_model_store_path,
    download_model,
    extra_qwen3_entries,
    extra_vlm_entries,
    fetch_collection,
    parse_collection_payload,
    render_catalog_markdown,
    write_catalog,
)


class ModelCatalogTests(unittest.TestCase):
    class _FakeResponse:
        def __init__(self, payload: dict[str, object]):
            self.payload = payload

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def read(self):
            return json.dumps(self.payload).encode("utf-8")

    def test_parse_collection_payload_extracts_models_with_execution_mode(self):
        payload = {
            "title": "Ryzen AI 1.7.1 — NPU 16K",
            "items": [
                {"id": "amd/Phi-4-mini-instruct_rai_1.7.1_npu_16K", "repoType": "model"},
                {"id": "amd/not-a-space", "repoType": "dataset"},
            ],
        }

        entries = parse_collection_payload(payload, collection_key="npu_16k")

        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0].repo_id, "amd/Phi-4-mini-instruct_rai_1.7.1_npu_16K")
        self.assertEqual(entries[0].execution_mode, "npu_token_fusion")
        self.assertEqual(entries[0].context_limit, 16000)

    def test_fetch_collection_uses_version_specific_registry_url(self):
        calls = []

        def fake_opener(url, timeout):
            calls.append(url)
            return self._FakeResponse(
                {
                    "items": [
                        {"id": "amd/Llama-3.2-1B_rai_1.8.0_hybrid", "repoType": "model"},
                    ]
                }
            )

        entries = fetch_collection("hybrid", Path("project"), version="1.8.0", opener=fake_opener)

        self.assertIn("ryzen-ai-180-hybrid", calls[0])
        self.assertEqual(entries[0].repo_id, "amd/Llama-3.2-1B_rai_1.8.0_hybrid")

    def test_parse_collection_payload_marks_vlm_models(self):
        payload = {
            "items": [
                {"id": "amd/Qwen3-VL-4B-Instruct_rai_1.8.0_npu_16K", "repoType": "model"},
                {"id": "amd/VideoChat-Flash-Qwen2_5-7B_InternVideo2-1B_rai_1.8.0_npu_16K", "repoType": "model"},
                {"id": "amd/Gemma-3-4b_rai_1.8.0_npu_16K", "repoType": "model"},
            ]
        }

        entries = parse_collection_payload(payload, collection_key="npu_16k", version="1.8.0")

        self.assertTrue(all(entry.model_type == "vlm" for entry in entries))
        self.assertTrue(all(entry.input_modalities == ("text", "image") for entry in entries))
        self.assertTrue(all(entry.supported_runners == ("vlm_run", "vlm_benchmark") for entry in entries))

    def test_build_model_store_path_sanitizes_repo_id_under_project_models(self):
        path = build_model_store_path(Path("project"), "1.7.1", "amd/Foo-Bar")

        self.assertEqual(path, Path("project/models/ryzenai/1.7.1/amd__Foo-Bar"))

    def test_write_catalog_writes_json_with_entries(self):
        with TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "catalog.json"
            entries = [
                ModelCatalogEntry(
                    repo_id="amd/Foo",
                    collection="hybrid",
                    execution_mode="hybrid",
                    context_limit=16000,
                    local_dir="models/ryzenai/1.7.1/amd__Foo",
                )
            ]

            write_catalog(output, entries)

            payload = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(payload["models"][0]["repo_id"], "amd/Foo")

    def test_render_catalog_markdown_groups_by_collection(self):
        entries = [
            ModelCatalogEntry(
                repo_id="amd/Foo",
                collection="hybrid",
                execution_mode="hybrid",
                context_limit=16000,
                local_dir="models/ryzenai/1.7.1/amd__Foo",
            ),
            ModelCatalogEntry(
                repo_id="amd/Bar",
                collection="npu_4k",
                execution_mode="npu_full_fusion",
                context_limit=4096,
                local_dir="models/ryzenai/1.7.1/amd__Bar",
            ),
        ]

        markdown = render_catalog_markdown(entries)

        self.assertIn("# RyzenAI 1.7.1 Supported Model Catalog", markdown)
        self.assertIn("## hybrid", markdown)
        self.assertIn("amd/Foo", markdown)
        self.assertIn("## npu_4k", markdown)

    def test_extra_qwen3_entries_are_marked_as_legacy_17_hybrid(self):
        entries = extra_qwen3_entries(project_root=Path("project"), version="1.7.1")

        self.assertTrue(any(entry.repo_id == "amd/Qwen3-14B-onnx-ryzenai-1.7-hybrid" for entry in entries))
        self.assertTrue(all(entry.collection == "qwen3_legacy_1.7_hybrid" for entry in entries))
        self.assertTrue(all(entry.execution_mode == "hybrid" for entry in entries))

    def test_extra_vlm_entries_seed_180_multimodal_models(self):
        entries = extra_vlm_entries(project_root=Path("project"), version="1.8.0")
        repo_ids = {entry.repo_id for entry in entries}

        self.assertIn("amd/VideoChat-Flash-Qwen2_5-7B_InternVideo2-1B_rai_1.8.0_npu_16K", repo_ids)
        self.assertIn("amd/Qwen3-VL-4B-Instruct_rai_1.8.0_npu_16K", repo_ids)
        self.assertTrue(all(entry.model_type == "vlm" for entry in entries))
        self.assertTrue(all(entry.input_modalities == ("text", "image") for entry in entries))
        self.assertTrue(all("vlm_run" in entry.supported_runners for entry in entries))

    def test_download_model_uses_huggingface_snapshot_download(self):
        with TemporaryDirectory() as temp_dir:
            project_root = Path(temp_dir)
            calls = []

            def fake_downloader(**kwargs):
                calls.append(kwargs)
                destination = Path(kwargs["local_dir"])
                destination.mkdir(parents=True)
                (destination / "genai_config.json").write_text("{}", encoding="utf-8")
                return str(destination)

            destination = download_model(
                "amd/Foo",
                project_root=project_root,
                version="1.7.1",
                downloader=fake_downloader,
            )

            self.assertEqual(destination, build_model_store_path(project_root, "1.7.1", "amd/Foo"))
            self.assertEqual(calls[0]["repo_id"], "amd/Foo")
            self.assertEqual(calls[0]["local_dir"], str(destination))
            self.assertNotIn("local_dir_use_symlinks", calls[0])


if __name__ == "__main__":
    unittest.main()
