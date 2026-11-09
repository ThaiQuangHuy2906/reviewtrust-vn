"""Configure pinned native thread-pool discovery without changing limits."""

import importlib
import os
import sys
from functools import wraps
from typing import Any

threadpoolctl = importlib.import_module("threadpoolctl")


def configure_threadpools() -> None:
    """Use the existing wide-path resolver for invalid Windows snapshot paths.

    threadpoolctl 3.7.0 can receive damaged Unicode paths in Windows snapshots.
    Empty paths make its existing resolver use the module handle and wide APIs.
    This process-local adapter preserves valid paths, handles and thread limits.
    Other platforms and versions keep the library's normal discovery behavior.
    """
    if sys.platform != "win32" or threadpoolctl.__version__ != "3.7.0":
        return
    controller = threadpoolctl.ThreadpoolController
    original = controller._snapshot_loaded_modules
    if getattr(original, "_viettrust_wide_paths_v1", False):
        return

    @wraps(original)
    def snapshot_with_checked_paths(instance: Any, kernel32: Any) -> list[tuple[Any, str]]:
        return [
            (handle, path if path and os.path.exists(path) else "")
            for handle, path in original(instance, kernel32)
        ]

    vars(snapshot_with_checked_paths)["_viettrust_wide_paths_v1"] = True
    controller._snapshot_loaded_modules = snapshot_with_checked_paths
