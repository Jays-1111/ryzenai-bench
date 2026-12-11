import importlib.util
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


def _load_adapter_module():
    path = Path(__file__).resolve().parents[1] / "llm_performance_dashboard" / "convert_standard_data_to_js.py"
    spec = importlib.util.spec_from_file_location("convert_standard_data_to_js", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class StandardDataAdapterTests(unittest.TestCase):
    def test_adapter_converts_standard_csv_to_dashboard_data_js(self):
        adapter = _load_adapter_module()
        with TemporaryDirectory() as temp_dir:
            csv_path = Path(temp_dir) / "performance_standard_v1_summary.csv"
            output_path = Path(temp_dir) / "data.js"
            csv_path.write_text(
                "\n".join(
                    [
                        "schema_version,data_source,record_type,created_at,published,sdk_version,oga_version,model_name,base_model,model_type,mode,platform,runner,test_type,profile,status,prompt_tokens,output_tokens,actual_prompt_tokens,actual_output_tokens,repeats,warmups,ttft_s,prefill_tps,decode_tps,e2e_s,memory_gb,run_id,attempt_id,stdout_log,stderr_log,flow_log,notes",
                        "1,automation,summary,2026-08-10T17:40:00,false,1.8.0,0.14.0,amd/Foo,Foo,llm,NPU,Strix Point,model_benchmark,performance,custom,pass,1024,128,1024,128,,,0.5,300,25,2.0,3.25,run-1,attempt-1,,,,",
                    ]
                ),
                encoding="utf-8",
            )

            rows = adapter.read_standard_rows([csv_path])
            records = adapter.convert_standard_rows(rows)
            adapter.write_data_js(output_path, records)

            text = output_path.read_text(encoding="utf-8")
            payload = text.split("const LLM_DATA = { allData: ", 1)[1].split(" };\n", 1)[0]
            self.assertEqual(json.loads(payload)[0]["model"], "amd/Foo")
            self.assertEqual(json.loads(payload)[0]["tokenSpeed"], 25.0)


if __name__ == "__main__":
    unittest.main()
