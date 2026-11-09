"""Windows module-path handling with unchanged native thread limits."""

import sys
from types import SimpleNamespace

import numpy as np
import pytest
import threadpoolctl
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC

from reviewtrust.training import threading as runtime


def test_invalid_snapshot_paths_use_wide_resolver_and_good_paths_stay(tmp_path, monkeypatch):
    good = tmp_path / "Thư mục đúng" / "native.dll"
    good.parent.mkdir()
    good.write_bytes(b"synthetic")
    bad = str(tmp_path / "Th? m?c sai" / "native.dll")
    seen = []

    class Controller:
        def _snapshot_loaded_modules(self, kernel32):
            seen.append(kernel32)
            return [(11, str(good)), (22, bad), (33, "")]

    library = SimpleNamespace(__version__="3.7.0", ThreadpoolController=Controller)
    monkeypatch.setattr(runtime, "threadpoolctl", library)
    monkeypatch.setattr(runtime.sys, "platform", "win32")
    original = Controller._snapshot_loaded_modules
    runtime.configure_threadpools()
    wrapped = Controller._snapshot_loaded_modules
    assert wrapped is not original
    assert Controller()._snapshot_loaded_modules("kernel") == [(11, str(good)), (22, ""), (33, "")]
    assert seen == ["kernel"]
    runtime.configure_threadpools()
    assert Controller._snapshot_loaded_modules is wrapped
    # Validity is checked each time, without a stale pathname cache.
    good.unlink()
    assert Controller()._snapshot_loaded_modules("kernel") == [(11, ""), (22, ""), (33, "")]


@pytest.mark.parametrize("platform", ["linux", "darwin"])
def test_other_platforms_leave_native_discovery_untouched(platform, monkeypatch):
    monkeypatch.setattr(runtime.sys, "platform", platform)
    monkeypatch.setattr(runtime, "threadpoolctl", object())
    runtime.configure_threadpools()


@pytest.mark.parametrize("version", ["3.6.0", "3.8.0"])
def test_other_versions_do_not_patch_undocumented_interfaces(version, monkeypatch):
    monkeypatch.setattr(runtime.sys, "platform", "win32")
    monkeypatch.setattr(runtime, "threadpoolctl", SimpleNamespace(__version__=version))
    runtime.configure_threadpools()


@pytest.mark.skipif(sys.platform != "win32", reason="Actual Windows native DLL discovery")
def test_actual_windows_linear_models_keep_thread_limits_and_restore_them():
    runtime.configure_threadpools()
    before = {item["filepath"]: item["num_threads"] for item in threadpoolctl.threadpool_info()}
    x = np.array([[0, 1], [1, 0], [0, 2], [2, 0]], dtype=float)
    y = np.array([0, 1, 0, 1])
    with threadpoolctl.threadpool_limits(limits=1):
        inside = threadpoolctl.threadpool_info()
        assert inside and all(item["num_threads"] == 1 for item in inside)
        for model in (LinearSVC(C=1, max_iter=5000), LogisticRegression(C=1, max_iter=2000)):
            model.fit(x, y)
            assert model.predict(x).tolist() == [0, 1, 0, 1]
    after = {item["filepath"]: item["num_threads"] for item in threadpoolctl.threadpool_info()}
    assert before == after
