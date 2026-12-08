"""Synthetic CPU tests for pickle-free export and reload of all 7 classical models."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from reviewtrust.models.classical import CLASSICAL_MODELS, make_classical
from reviewtrust.models.classical_registry import (
    export_classical,
    load_classical,
    verify_classical_manifest,
    verify_classical_parity,
)


def _synthetic_frame() -> tuple[pd.DataFrame, np.ndarray]:
    rows = []
    labels = []
    templates = [
        ("Pin bền màn hình đẹp giao chuẩn", "Pin_bền màn_hình đẹp giao chuẩn", "Điện Tử", 0.12, 0),
        ("Sản phẩm giống hệt mô tả shop copy", "Sản_phẩm giống_hệt mô_tả shop copy", "Thời Trang", 0.88, 1),
        ("Giao hàng nhanh đóng gói cẩn thận", "Giao_hàng nhanh đóng_gói cẩn_thận", "Nhà Cửa", 0.05, 2),
        ("ok ok tot tot aaaaaa !!!!!", "ok ok tot tot aaaaaa !!!!!", "Khác", 0.01, 3),
    ]
    for rep in range(12):
        for light, seg, cat, copy_val, label in templates:
            suffix = f" lần {rep % 4} mẫu {rep % 3}"
            rows.append(
                {
                    "row_id": f"train:{len(rows)}",
                    "review_text": light + suffix,
                    "product_description": f"Mô tả chính hãng {cat} chất lượng cao {rep % 2}",
                    "light_text": light + suffix,
                    "description_light": f"Mô tả chính hãng {cat} chất lượng cao {rep % 2}",
                    "segmented_text": seg + suffix,
                    "product_category": cat,
                    "copy_containment": float(min(1.0, max(0.0, copy_val + 0.005 * (rep % 3)))),
                }
            )
            labels.append(label)
    return pd.DataFrame(rows), np.asarray(labels, dtype=np.int64)


@pytest.mark.parametrize(
    "model_id,c_val",
    [
        ("M0", None),
        ("M1", 2.0),
        ("M1w", 2.0),
        ("M2", 2.0),
        ("M2w", 0.5),
        ("M3", None),
        ("M1c", 2.0),
    ],
)
def test_all_seven_classical_models_roundtrip_without_pickle(tmp_path: Path, model_id: str, c_val: float | None):
    frame, labels = _synthetic_frame()
    pipeline = make_classical(model_id, c_val)
    pipeline.fit(frame, labels)

    # Use a Vietnamese Unicode subdirectory to verify Windows path safety (including LightGBM M3).
    out_dir = tmp_path / "mô hình tiếng Việt" / model_id
    hashes = export_classical(model_id, pipeline, out_dir, {"seed": 42, "train_rows": len(frame)})
    assert hashes
    assert not list(out_dir.rglob("*.pkl"))
    assert not list(out_dir.rglob("*.joblib"))

    # Write-once guard rejects overwriting an existing directory.
    with pytest.raises(FileExistsError):
        export_classical(model_id, pipeline, out_dir, {"seed": 42})

    loaded = load_classical(out_dir, expected_model_id=model_id)
    max_err = verify_classical_parity(model_id, pipeline, loaded, frame)
    assert max_err <= 1e-12

    if model_id in ("M2", "M2w"):
        assert loaded.supports_proba is False
        with pytest.raises(ValueError, match="margin classifier"):
            loaded.predict_proba(frame)
    else:
        assert loaded.supports_proba is True
        probs = loaded.predict_proba(frame)
        assert probs.shape == (len(frame), 4)
        np.testing.assert_allclose(probs.sum(axis=1), 1.0, atol=1e-12)


def test_m1c_handles_unseen_category_identically_to_sklearn(tmp_path: Path):
    frame, labels = _synthetic_frame()
    pipeline = make_classical("M1c", 2.0)
    pipeline.fit(frame, labels)
    out_dir = tmp_path / "M1c"
    export_classical("M1c", pipeline, out_dir, {"seed": 42})
    loaded = load_classical(out_dir, expected_model_id="M1c")

    eval_frame = frame.iloc[:8].copy()
    eval_frame["product_category"] = "Danh Mục Chưa Thấy"
    max_err = verify_classical_parity("M1c", pipeline, loaded, eval_frame)
    assert max_err <= 1e-12


def test_manifest_rejects_tampered_extra_or_wrong_model_id(tmp_path: Path):
    frame, labels = _synthetic_frame()
    pipeline = make_classical("M1", 2.0)
    pipeline.fit(frame, labels)
    out_dir = tmp_path / "M1"
    export_classical("M1", pipeline, out_dir, {"seed": 42})

    with pytest.raises(ValueError, match="identity mismatch"):
        verify_classical_manifest(out_dir, expected_model_id="M1w")

    extra = out_dir / "unexpected.txt"
    extra.write_text("rogue", encoding="utf-8")
    with pytest.raises(ValueError, match="unexpected or missing"):
        load_classical(out_dir, expected_model_id="M1")
    extra.unlink()

    card_path = out_dir / "card.json"
    doc = json.loads(card_path.read_text(encoding="utf-8"))
    doc["seed"] = 99
    card_path.write_text(json.dumps(doc), encoding="utf-8")
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        load_classical(out_dir, expected_model_id="M1")


def test_registry_covers_exact_classical_model_tuple():
    assert CLASSICAL_MODELS == ("M0", "M1", "M1w", "M2", "M2w", "M3", "M1c")
