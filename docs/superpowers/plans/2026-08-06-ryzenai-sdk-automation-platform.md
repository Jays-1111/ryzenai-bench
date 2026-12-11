# RyzenAI SDK Automation Platform Implementation Plan

> 历史实施计划快照：本文保留用于追溯 1.8.0 接入过程。当前使用说明以根目录 `README.md`、`docs/QUICKSTART.md`、`docs/DASHBOARD_GUIDE.md`、`docs/SDK_SETUP.md` 和 `docs/MODEL_CATALOG.md` 为准。

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Upgrade the current RyzenAI 1.7.1 benchmark project into a version-aware automation platform that can detect/install SDK versions, discover compatible models, and run text/VLM functional and performance tests.

**Architecture:** Add a configuration-driven SDK registry and manager first, then route dashboard, catalog, and runner behavior through SDK capabilities instead of hard-coded `1.7.1` assumptions. Keep direct RyzenAI SDK sample runners as the primary validation path, with backend abstractions prepared for future ryzenai-server/Lemonade integration.

**Tech Stack:** Python standard library, `unittest`, local SQLite storage, current pure Python dashboard server, Hugging Face model downloads through existing `model_catalog.py`.

## Global Constraints

- Target OS is Windows.
- Existing RyzenAI 1.7.1 tests must keep passing.
- New SDK versions must be added primarily by configuration.
- Do not require RyzenAI 1.8.0 to be installed for unit tests.
- Do not require AMD SDK installer downloads in unit tests.
- Do not make Lemonade a required dependency.
- Do not create git commits unless the user explicitly requests them.

---

## File Structure

- Create `configs/sdk/ryzenai-1.7.1.json`: version descriptor for current SDK.
- Create `configs/sdk/ryzenai-1.8.0.json`: version descriptor for 1.8.0, including VLM runners.
- Create `rai_bench/sdk_registry.py`: load SDK descriptors and expose version registry APIs.
- Create `rai_bench/sdk_manager.py`: detect installed SDKs, installer packages, runner capabilities, and component links.
- Modify `rai_bench/config.py`: widen supported SDK versions/runners while keeping old dataclasses compatible.
- Modify `rai_bench/real_171.py`: use registry defaults where possible while preserving existing API.
- Modify `rai_bench/dashboard_server.py`: expose SDK APIs and use selected SDK version for model lists/runs.
- Modify `rai_bench/model_catalog.py`: support version-specific collection maps and 1.8 VLM seed entries.
- Modify `rai_bench/runners.py`: add VLM command builder and parser fallback.
- Modify `tests/test_config.py`, `tests/test_dashboard_server.py`, `tests/test_model_catalog.py`, `tests/test_runners.py`: add regression coverage.

## Task 1: SDK Registry

**Files:**
- Create: `configs/sdk/ryzenai-1.7.1.json`
- Create: `configs/sdk/ryzenai-1.8.0.json`
- Create: `rai_bench/sdk_registry.py`
- Test: `tests/test_sdk_registry.py`

**Interfaces:**
- Produces: `SdkVersionDescriptor`, `RunnerDescriptor`, `load_sdk_registry(project_root: Path) -> dict[str, SdkVersionDescriptor]`, `get_sdk_descriptor(version: str, project_root: Path) -> SdkVersionDescriptor`
- Consumes: existing `SdkManifest`

- [ ] **Step 1: Write failing tests**

Create `tests/test_sdk_registry.py` with tests that load both versions and assert:

```python
from pathlib import Path
import unittest

from rai_bench.sdk_registry import get_sdk_descriptor, load_sdk_registry


class SdkRegistryTests(unittest.TestCase):
    def test_loads_builtin_171_and_180_descriptors(self):
        registry = load_sdk_registry(Path("."))
        self.assertIn("1.7.1", registry)
        self.assertIn("1.8.0", registry)
        self.assertEqual(registry["1.7.1"].oga_version, "0.11.2")
        self.assertEqual(registry["1.8.0"].oga_version, "0.14.0")

    def test_180_descriptor_declares_vlm_runners(self):
        descriptor = get_sdk_descriptor("1.8.0", Path("."))
        self.assertIn("vlm_run", descriptor.runners)
        self.assertIn("text", descriptor.runners["vlm_run"].modalities)
        self.assertIn("image", descriptor.runners["vlm_run"].modalities)
```

- [ ] **Step 2: Run tests and verify failure**

Run:

```powershell
python -m unittest tests.test_sdk_registry -v
```

Expected: import failure for `rai_bench.sdk_registry`.

- [ ] **Step 3: Implement registry**

Create `rai_bench/sdk_registry.py` with frozen dataclasses and JSON loading. Add built-in config files for `1.7.1` and `1.8.0`.

- [ ] **Step 4: Verify**

Run:

```powershell
python -m unittest tests.test_sdk_registry -v
```

Expected: all tests pass.

## Task 2: SDK Manager Detection

**Files:**
- Create: `rai_bench/sdk_manager.py`
- Test: `tests/test_sdk_manager.py`

**Interfaces:**
- Consumes: `SdkVersionDescriptor`
- Produces: `SdkDetectionSnapshot`, `detect_sdk(project_root: Path, descriptor: SdkVersionDescriptor) -> SdkDetectionSnapshot`, `find_installers(project_root: Path, version: str) -> tuple[Path, ...]`

- [ ] **Step 1: Write failing tests**

Create tests for:

- Missing 1.8.0 returns `status == "missing"`.
- Temporary fake SDK with `LLM/example/model_chat.py` is detected.
- Installer files under `installers/ryzenai/1.8.0` are found.
- Missing `vlm_benchmark.py` marks only that runner as missing, not the whole SDK.

- [ ] **Step 2: Implement minimal manager**

Use filesystem checks only. Do not launch installers yet. Do not require admin rights.

- [ ] **Step 3: Verify**

Run:

```powershell
python -m unittest tests.test_sdk_manager -v
```

Expected: all tests pass.

## Task 3: Dashboard SDK API

**Files:**
- Modify: `rai_bench/dashboard_server.py`
- Modify: `rai_bench/dashboard_static/index.html`
- Modify: `rai_bench/dashboard_static/app.js`
- Modify: `rai_bench/dashboard_static/style.css`
- Test: `tests/test_dashboard_server.py`

**Interfaces:**
- Produces: `GET /api/sdks`, `GET /api/sdks/<version>`, `GET /api/sdks/<version>/installers`
- Reuses: `detect_sdk`, `find_installers`

- [ ] **Step 1: Write failing HTTP API tests**

Add tests that start the dashboard server and call:

```text
GET /api/sdks
GET /api/sdks/1.8.0
GET /api/sdks/1.8.0/installers
```

Assert JSON includes versions, status, runner states, and installer list.

- [ ] **Step 2: Implement API**

Add GET routes without changing existing `/api/environment`, `/api/models`, `/api/runs`.

- [ ] **Step 3: Update UI**

Add an SDK status card showing installed/missing/blocked and local installer discovery.

- [ ] **Step 4: Verify**

Run:

```powershell
python -m unittest tests.test_dashboard_server -v
```

Expected: all dashboard tests pass.

## Task 4: Versioned Catalog and 1.8 VLM Seeds

**Files:**
- Modify: `rai_bench/model_catalog.py`
- Modify: `rai_bench/dashboard_server.py`
- Create: `models/ryzenai/1.8.0/catalog.json`
- Create: `models/ryzenai/1.8.0/catalog.md`
- Test: `tests/test_model_catalog.py`
- Test: `tests/test_dashboard_server.py`

**Interfaces:**
- Produces: version-aware `fetch_all_collections(project_root, version)`
- Produces: 1.8 seed entries for `VideoChat-Flash-Qwen2_5-7B_InternVideo2-1B` and `Qwen3-VL-4B-Instruct`

- [ ] **Step 1: Write failing catalog tests**

Assert 1.8 catalog includes both VLM seed entries and marks them as `model_type == "vlm"` with `input_modalities` containing `text` and `image`.

- [ ] **Step 2: Implement version-aware collections**

Keep existing 1.7.1 behavior unchanged. Add 1.8 collection map and seed entries.

- [ ] **Step 3: Update dashboard model API**

Support query params:

```text
/api/models?version=1.8.0&type=vlm
```

- [ ] **Step 4: Verify**

Run:

```powershell
python -m unittest tests.test_model_catalog tests.test_dashboard_server -v
```

Expected: all tests pass.

## Task 5: VLM Runner

**Files:**
- Modify: `rai_bench/config.py`
- Modify: `rai_bench/runners.py`
- Test: `tests/test_runners.py`

**Interfaces:**
- Produces: `build_vlm_run_command(sdk: SdkManifest, model: ModelManifest, case: BenchmarkCase) -> CommandSpec`
- Produces: `parse_vlm_output(output: str) -> dict[str, float]`

- [ ] **Step 1: Write failing runner tests**

Add test that `vlm_run` builds:

```text
python <sdk>/LLM/example/vlm/vlm_run.py -m <model> -i <image> -p <prompt>
```

Add test that VLM parser accepts generic elapsed timing labels when present.

- [ ] **Step 2: Extend case config conservatively**

Because current `BenchmarkCase` has no `image_file` or `prompt_text`, add optional fields with defaults or introduce a compatible extended dataclass without breaking current tests.

- [ ] **Step 3: Implement command builder**

Wire `build_command` to dispatch `vlm_run`.

- [ ] **Step 4: Verify**

Run:

```powershell
python -m unittest tests.test_runners -v
```

Expected: all tests pass.

## Task 6: Batch and Dashboard Integration

**Files:**
- Modify: `rai_bench/batch_171.py`
- Modify: `rai_bench/dashboard_server.py`
- Modify: `rai_bench/dashboard_static/app.js`
- Test: `tests/test_batch_suite.py`
- Test: `tests/test_dashboard_server.py`

**Interfaces:**
- Consumes: selected SDK version, model type, runner capability
- Produces: version-isolated runs and results

- [ ] **Step 1: Write failing tests**

Add tests that dashboard-triggered run can pass `sdk_version="1.8.0"` and that result `run_id`/`attempt_id` includes unique job identity without overwriting 1.7.1 results.

- [ ] **Step 2: Implement selected version routing**

Use `get_sdk_descriptor` and `detect_sdk` to choose SDK manifest for the run. If SDK missing, mark job `blocked`.

- [ ] **Step 3: Verify**

Run:

```powershell
python -m unittest tests.test_batch_suite tests.test_dashboard_server -v
```

Expected: all tests pass.

## Task 7: Full Verification

**Files:**
- All changed files

- [ ] **Step 1: Run full unit suite**

Run:

```powershell
python -m unittest discover -s tests -v
```

Expected: all tests pass.

- [ ] **Step 2: Run lints**

Use Cursor diagnostics on changed files. Expected: no new linter errors.

- [ ] **Step 3: Manual dashboard smoke**

Run:

```powershell
python -m rai_bench.dashboard_server --project-root . --output-root real_output --no-open
```

Expected: dashboard starts, SDK card shows 1.7.1/1.8.0 status, and 1.8.0 missing does not crash the server.

