import json
import unittest
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from rai_bench.cli import build_parser, cmd_models, cmd_parse_model


class CliTests(unittest.TestCase):
    def test_parse_model_command_normalizes_huggingface_url(self):
        args = build_parser().parse_args(["parse-model", "https://huggingface.co/amd/Foo/tree/main"])

        with patch("sys.stdout", new=StringIO()) as output:
            exit_code = args.func(args)

        self.assertEqual(exit_code, 0)
        self.assertEqual(output.getvalue().strip(), "amd/Foo")

    def test_models_command_prints_catalog_payload(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            catalog_path = root / "models" / "ryzenai" / "1.8.0" / "catalog.json"
            catalog_path.parent.mkdir(parents=True)
            catalog_path.write_text(
                json.dumps({"models": [{"repo_id": "amd/Foo", "collection": "npu_16k", "local_dir": "models/ryzenai/1.8.0/amd__Foo"}]}),
                encoding="utf-8",
            )
            args = build_parser().parse_args(["--project-root", str(root), "models", "--sdk-version", "1.8.0"])

            with patch("sys.stdout", new=StringIO()) as output:
                exit_code = cmd_models(args)

        self.assertEqual(exit_code, 0)
        self.assertIn("amd/Foo", output.getvalue())


if __name__ == "__main__":
    unittest.main()
