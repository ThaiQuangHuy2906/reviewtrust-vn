"""Fixed label spaces, seeds and category names shared by every module (IMPLEMENTATION_PLAN §4.1)."""

from __future__ import annotations

LABELS: tuple[str, ...] = ("NO-SPAM", "SPAM-1", "SPAM-2", "SPAM-3")
"""ViSpamReviews classes in the fixed index order 0-3 (DATA_SPEC §3, §4)."""

ASPECTS: tuple[str, ...] = (
    "SCREEN", "CAMERA", "FEATURES", "BATTERY", "PERFORMANCE",
    "STORAGE", "DESIGN", "PRICE", "GENERAL", "SER&ACC",
)
"""UIT-ViSD4SA aspects in the display order of DATA_SPEC §13.2."""

POLARITIES: tuple[str, ...] = ("POSITIVE", "NEUTRAL", "NEGATIVE")

PAIRS: tuple[str, ...] = tuple(f"{a}#{p}" for a in ASPECTS for p in POLARITIES)
"""The 30 ``ASPECT#POLARITY`` labels, aspect-major order."""

SEEDS: tuple[int, ...] = (13, 42, 2026)
PRODUCTION_SEED = 42

CATEGORIES: tuple[str, ...] = (
    "Thời Trang", "Điện Tử", "Khác", "Điện Thoai - Máy Tính", "Sắc Đẹp", "Nhà Cửa - Đời Sống",
    "Đồ Chơi", "Thể Thao", "Máy Ảnh", "Phương Tiện", "Giày Dép", "Sách",
)
"""The 12 ViSpamReviews categories, spelled exactly as in the data (DATA_SPEC §6)."""

EVAL_CATEGORY = "Điện Thoai - Máy Tính"
"""Category of VietTrust-Eval, VietTrust-Anchor and the model input for VietTrust-Live."""

MATCH_LABELS: tuple[str, ...] = ("MATCH", "MISMATCH", "NONE")
"""Product-match label of the annotation guideline §10 (``match_gold`` after adjudication)."""

PRODUCT_TYPES: tuple[str, ...] = (
    "điện thoại", "máy tính bảng, máy đọc sách", "laptop, máy tính để bàn", "màn hình máy tính",
    "tai nghe, loa", "sạc, cáp, pin dự phòng", "ốp lưng, kính cường lực, miếng dán", "giá đỡ, gậy chụp ảnh",
    "chuột, bàn phím", "thẻ nhớ, USB, ổ cứng", "linh kiện máy tính khác", "thiết bị mạng", "máy in, mực in",
    "đĩa CD/DVD", "phần mềm", "đồng hồ thông minh", "khác",
)
"""Fixed product-type list of the annotation guideline §10."""

GUIDELINE_VERSION = "3.3.0"
