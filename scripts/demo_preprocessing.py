"""Inspect D05 on self-written examples without reading a corpus or a model's weights."""

import argparse
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reviewtrust.text.clauses import clauses_v1
from reviewtrust.text.copy_signal import copy_containment
from reviewtrust.text.normalize import project_light_v2
from reviewtrust.text.segment import CachedSegmenter, SegmentedRow, Segmenter, write_segmented_cache
from reviewtrust.text.units import prepare_text, word_units
from reviewtrust.text.windows import encode_description, encode_review, pack_windows


def show_normalization(text: str | None) -> None:
    """Show one-pass decoding, NFC, preserved symbols and control removal."""
    examples = (
        [text]
        if text is not None
        else [
            "  Pin &amp; sa\u0323c   TỐT\t👩‍💻!!!  ",
            "&amp;amp;",
            "kooo 5 sao!!! https://example.invalid",
            "a \x00 b",
        ]
    )
    print("\nCHUẨN HÓA — repr giúp nhìn thấy khoảng trắng và ký tự điều khiển")
    for raw in examples:
        print("Gốc: ", repr(raw))
        print("V2:  ", repr(project_light_v2(raw)))


def show_clauses(text: str | None) -> None:
    """Show normalized clauses and their original code-point slices."""
    raw = text if text is not None else "  Pin &amp; sa\u0323c   tốt,\nnhưng màn hình mờ! 123 😃;"
    light = project_light_v2(raw)
    print("\nMỆNH ĐỀ — offset [start, end) theo code point Python")
    print("Gốc:", repr(raw))
    print("V2: ", repr(light))
    for clause in clauses_v1(raw):
        print(f"  V2[{clause.start}:{clause.end}] = {clause.text!r}")
        print(f"  Gốc[{clause.raw_start}:{clause.raw_end}] = {raw[clause.raw_start : clause.raw_end]!r}")
        assert light[clause.start : clause.end] == clause.text


def show_copy(text: str | None, description: str | None) -> None:
    """Show containment values, including a short review and partial overlap."""
    examples = (
        [(text, description)]
        if text is not None and description is not None
        else [
            ("Pin sạc tốt", "Thiết bị có pin sạc tốt và bền."),
            ("abcdef", "abcde"),
            ("tốt", "Sản phẩm tốt"),
        ]
    )
    print("\nCOPY CONTAINMENT — tín hiệu tập 5-gram, không kết luận spam")
    for review, context in examples:
        score = copy_containment(project_light_v2(review), project_light_v2(context))
        print(f"  Review={review!r}; mô tả={context!r} -> {score:.3f}")


def show_windows() -> None:
    """Use an explicit character-token toy encoder to make packing visible."""
    # This encoder is for illustration only. Production uses the pinned tokenizer.
    encode = lambda text: [ord(char) for char in text]
    units = ["aaaa", "bbbb", "cccc", "dddd", "eeee", "ffff"]
    windows = pack_windows(units, len, L=6)
    result = encode_description(units, encode, L=6, K=3)
    print("\nCỬA SỔ MINH HỌA — 1 ký tự = 1 token giả lập, L=6, K=3")
    print("Đơn vị từ:", units)
    print("Cửa sổ:  ", windows)
    print("Chỉ số:  ", list(result.indices))
    print(f"Tổng={result.windows_total}; dùng={result.windows_used}; coverage={result.token_coverage:.3f}")
    review = encode_review(["abcdefghij", "bbbb"], encode, L=6)
    print("Từ quá dài:", "abcdefghij", "->", "".join(map(chr, review.input_ids)))
    print("Cảnh báo:", list(review.warnings))


def show_cache() -> None:
    """Round-trip a self-written fixture in a temporary cache, without Java."""
    fixture = "Điện_thoại có màn_hình đẹp ."
    print("\nCACHE TẠM — văn bản đã tách dưới đây là fixture tự viết")
    with TemporaryDirectory(prefix="viettrust-demo-") as directory:
        path = Path(directory) / "synthetic.parquet"
        digest = write_segmented_cache(path, [SegmentedRow("synthetic:0", fixture)], {})
        cache = CachedSegmenter(path, expected_sha256=digest)
        print("Đọc lại:", cache.segment("synthetic:0"))
        print("Khớp fixture:", cache.segment("synthetic:0") == fixture)
        try:
            cache.segment("synthetic:missing")
        except KeyError:
            print("Khóa thiếu -> KeyError; không tự gọi Java.")
        else:
            raise AssertionError("A missing cache key must raise KeyError.")
    print("Cache tạm đã xóa; cache corpus giữ nguyên.")


def show_backbones(text: str | None) -> None:
    """Compare preprocessing paths through the actual pinned Java segmenter."""
    raw = text if text is not None else "Điện thoại có màn hình đẹp, âm thanh hòa hợp! 👩‍💻"
    print("\nBA BACKBONE — dùng Segmenter Java thật, không tải trọng số")
    segmenter = Segmenter()
    print("Gốc:", repr(raw))
    for backbone in ("phobert", "visobert", "bamibert"):
        prepared = prepare_text(raw, backbone, segmenter)
        print(f"{backbone}: {prepared}")
        print("  Đơn vị từ:", word_units(prepared, backbone))


def main() -> None:
    """Select demonstrations and optionally accept a self-written sentence."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--case",
        choices=["all", "normalize", "clauses", "copy", "windows", "cache", "backbones"],
        default="all",
    )
    parser.add_argument(
        "--java", action="store_true", help="Add the actual Java/backbone example to --case all."
    )
    parser.add_argument("--text", help="Your self-written sentence; do not paste corpus rows.")
    parser.add_argument("--description", help="Self-written product description for --case copy.")
    args = parser.parse_args()
    if args.case == "copy" and ((args.text is None) != (args.description is None)):
        parser.error("For a custom copy example, provide both --text and --description.")
    demonstrations = {
        "normalize": lambda: show_normalization(args.text),
        "clauses": lambda: show_clauses(args.text),
        "copy": lambda: show_copy(args.text, args.description),
        "windows": show_windows,
        "cache": show_cache,
    }
    print("D05 demo: chỉ ví dụ tự viết; không đọc train/dev/test, không ghi log hoặc dự đoán.")
    if args.case == "all":
        for demo in demonstrations.values():
            demo()
        if args.java:
            show_backbones(args.text)
        else:
            print("\nChạy thêm --case backbones để xem RDRSegmenter Java thật.")
    elif args.case == "backbones":
        show_backbones(args.text)
    else:
        demonstrations[args.case]()


if __name__ == "__main__":
    main()
