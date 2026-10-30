"""Fixed label orders from the VietTrust specifications."""

LABELS = ("NO-SPAM", "SPAM-1", "SPAM-2", "SPAM-3")
ASPECTS = (
    "SCREEN",
    "CAMERA",
    "FEATURES",
    "BATTERY",
    "PERFORMANCE",
    "STORAGE",
    "DESIGN",
    "PRICE",
    "GENERAL",
    "SER&ACC",
)
POLARITIES = ("POSITIVE", "NEUTRAL", "NEGATIVE")
PAIRS = tuple(f"{aspect}#{polarity}" for aspect in ASPECTS for polarity in POLARITIES)
SEEDS = (13, 42, 2026)
PRODUCTION_SEED = 42
CATEGORIES = (
    "Thời Trang",
    "Điện Tử",
    "Khác",
    "Điện Thoai - Máy Tính",
    "Sắc Đẹp",
    "Nhà Cửa - Đời Sống",
    "Đồ Chơi",
    "Thể Thao",
    "Máy Ảnh",
    "Phương Tiện",
    "Giày Dép",
    "Sách",
)
PRODUCT_TYPES = (
    "điện thoại",
    "máy tính bảng, máy đọc sách",
    "laptop, máy tính để bàn",
    "màn hình máy tính",
    "tai nghe, loa",
    "sạc, cáp, pin dự phòng",
    "ốp lưng, kính cường lực, miếng dán",
    "giá đỡ, gậy chụp ảnh",
    "chuột, bàn phím",
    "thẻ nhớ, USB, ổ cứng",
    "linh kiện máy tính khác",
    "thiết bị mạng",
    "máy in, mực in",
    "đĩa CD/DVD",
    "phần mềm",
    "đồng hồ thông minh",
    "khác",
)
