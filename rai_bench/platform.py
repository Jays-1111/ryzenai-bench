"""Operating-system details for running the same RyzenAI bench.

Dashboard, model download, batch suites, SQLite history, and runners stay in
the other modules. A new machine replaces this file when conda layout, process
memory, or device enumeration differ. The function results on Windows match
the original project.
"""

from __future__ import annotations

import ctypes
import os
import subprocess
from pathlib import Path


def os_family_name() -> str:
    return "windows"


def host_name() -> str:
    return os.environ.get("COMPUTERNAME", "local")


def normalize_cpu_name(value: str) -> str:
    return " ".join(value.split())


_CPU_NAME: str | None = None


def read_cpu_name() -> str:
    """Processor name from the firmware string, with repeated spaces collapsed."""
    global _CPU_NAME
    if _CPU_NAME is not None:
        return _CPU_NAME
    name = ""
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
            raw, _ = winreg.QueryValueEx(key, "ProcessorNameString")
            name = normalize_cpu_name(str(raw))
    except OSError:
        name = ""
    _CPU_NAME = name
    return name


def default_conda_root() -> Path:
    conda_exe = os.environ.get("CONDA_EXE")
    if conda_exe:
        return Path(conda_exe).resolve().parents[1]
    return Path.home() / "miniconda3"


def resolve_conda_python(conda_env: str, conda_root: Path | None = None) -> Path:
    root = conda_root or default_conda_root()
    return root / "envs" / conda_env / "python.exe"


def project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def python_env_root() -> Path:
    override = os.environ.get("RAI_PYTHON_ENV_ROOT")
    if override:
        return Path(override)
    return project_root() / "python_env"


def venv_python(conda_env: str, env_root: Path | None = None) -> Path:
    base = (env_root or python_env_root()) / conda_env
    if os.name == "nt":
        candidate = base / "Scripts" / "python.exe"
        dot_python = project_root() / ".venv" / "Scripts" / "python.exe"
    else:
        candidate = base / "bin" / "python"
        dot_python = project_root() / ".venv" / "bin" / "python"
    if candidate.is_file() or env_root is not None:
        return candidate
    if dot_python.is_file():
        return dot_python
    return candidate


def select_runtime_python(conda_python: Path, bundled_python: Path) -> Path | None:
    if conda_python.is_file():
        return conda_python
    if bundled_python.is_file():
        return bundled_python
    return None


def rewrite_python_argv(argv: list[str], conda_env: str) -> list[str]:
    if not argv or argv[0].lower() != "python":
        return argv
    selected = select_runtime_python(resolve_conda_python(conda_env), venv_python(conda_env))
    if selected is None:
        return argv
    return [str(selected), *argv[1:]]


def conda_env_vars(conda_env: str) -> dict[str, str]:
    conda_python = resolve_conda_python(conda_env)
    if conda_python.is_file():
        return prefix_env_vars(conda_python.parent, conda_env, conda_layout=True)
    bundled = venv_python(conda_env)
    if bundled.is_file():
        return prefix_env_vars(bundled.parents[1], conda_env, conda_layout=False)
    return prefix_env_vars(conda_python.parent, conda_env, conda_layout=True)


def prefix_env_vars(prefix: Path, conda_env: str, conda_layout: bool) -> dict[str, str]:
    if conda_layout:
        path_parts = [
            str(prefix),
            str(prefix / "Library" / "mingw-w64" / "bin"),
            str(prefix / "Library" / "usr" / "bin"),
            str(prefix / "Library" / "bin"),
            str(prefix / "Scripts"),
            str(prefix / "bin"),
            os.environ.get("PATH", ""),
        ]
    else:
        scripts = prefix / ("Scripts" if os.name == "nt" else "bin")
        path_parts = [str(scripts), str(prefix), os.environ.get("PATH", "")]
    return {
        "CONDA_DEFAULT_ENV": conda_env,
        "CONDA_PREFIX": str(prefix),
        "PATH": os.pathsep.join(path_parts),
        "PYTHONUTF8": "1",
        "PYTHONIOENCODING": "utf-8",
    }


def read_pci_device_ids() -> str:
    completed = subprocess.run(
        ["pnputil", "/enum-devices", "/bus", "PCI", "/deviceids"],
        capture_output=True,
        text=True,
        errors="ignore",
        check=False,
    )
    return completed.stdout


def process_memory_mb(pid: int) -> dict[str, float | None]:
    if os.name != "nt":
        return {"working_set_mb": None, "private_bytes_mb": None}
    return _windows_process_memory_mb(pid)


def _windows_process_memory_mb(pid: int) -> dict[str, float | None]:
    class ProcessMemoryCountersEx(ctypes.Structure):
        _fields_ = [
            ("cb", ctypes.c_ulong),
            ("PageFaultCount", ctypes.c_ulong),
            ("PeakWorkingSetSize", ctypes.c_size_t),
            ("WorkingSetSize", ctypes.c_size_t),
            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
            ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
            ("PagefileUsage", ctypes.c_size_t),
            ("PeakPagefileUsage", ctypes.c_size_t),
            ("PrivateUsage", ctypes.c_size_t),
        ]

    process_query_information = 0x0400
    process_vm_read = 0x0010
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    psapi = ctypes.WinDLL("psapi", use_last_error=True)

    handle = kernel32.OpenProcess(process_query_information | process_vm_read, False, pid)
    if not handle:
        return {"working_set_mb": None, "private_bytes_mb": None}

    counters = ProcessMemoryCountersEx()
    counters.cb = ctypes.sizeof(ProcessMemoryCountersEx)
    try:
        ok = psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb)
        if not ok:
            return {"working_set_mb": None, "private_bytes_mb": None}
        return {
            "working_set_mb": round(counters.WorkingSetSize / (1024 * 1024), 3),
            "private_bytes_mb": round(counters.PrivateUsage / (1024 * 1024), 3),
        }
    finally:
        kernel32.CloseHandle(handle)
