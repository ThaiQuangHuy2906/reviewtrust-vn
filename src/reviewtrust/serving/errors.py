"""Safe API errors that never include submitted text or third-party messages."""

from dataclasses import dataclass
from uuid import uuid4

from fastapi.responses import JSONResponse

MESSAGES = {
    "MALFORMED_JSON": "Nội dung JSON không hợp lệ.",
    "MALFORMED_CSV": "Tệp CSV không đúng định dạng UTF-8 hoặc RFC 4180.",
    "UNKNOWN_FIELD": "Yêu cầu có trường không được hỗ trợ.",
    "INVALID_TYPE": "Kiểu dữ liệu của trường không hợp lệ.",
    "EMPTY_REVIEW": "Review không được để trống sau khi tiền xử lý.",
    "TEXT_TOO_LONG": "Văn bản vượt quá giới hạn cho phép.",
    "PAYLOAD_TOO_LARGE": "Nội dung yêu cầu vượt quá giới hạn cho phép.",
    "TOO_MANY_REVIEWS": "Chỉ hỗ trợ tối đa 100 review mỗi báo cáo.",
    "TOO_MANY_ROWS": "Tệp CSV vượt quá giới hạn 200 dòng dữ liệu.",
    "BAD_HEADER": "Tiêu đề cột CSV không hợp lệ (bắt buộc có review_text, không trùng hoặc thừa cột lạ).",
    "BAD_REVIEW_ID": "Mã review không hợp lệ hoặc bị thiếu.",
    "DUPLICATE_REVIEW_ID": "Các mã review phải khác nhau.",
    "NO_VALID_REVIEW": "Yêu cầu cần có ít nhất một review hợp lệ.",
    "UNSUPPORTED_MEDIA_TYPE": "Định dạng Content-Type không được hỗ trợ.",
    "NOT_READY": "Dịch vụ chưa sẵn sàng.",
    "RATE_LIMITED": "Bạn đã gửi quá nhiều yêu cầu. Vui lòng thử lại sau.",
    "TIMEOUT": "Yêu cầu đã hết thời gian xử lý.",
    "INFERENCE_FAILED": "Không thể hoàn tất suy luận.",
    "UNSUPPORTED_URL": "Liên kết sản phẩm không được hỗ trợ. Hiện chỉ hỗ trợ liên kết sản phẩm Tiki (https://tiki.vn/...).",
    "LOOKUP_FAILED": "Không thể lấy dữ liệu từ trang sản phẩm. Bạn vẫn có thể dán review hoặc tải tệp CSV.",
    "FEATURE_DISABLED": "Tính năng nhập từ link sản phẩm hiện đang tắt.",
}

STATUS_BY_CODE = {
    "MALFORMED_JSON": 400,
    "MALFORMED_CSV": 400,
    "UNSUPPORTED_URL": 400,
    "UNKNOWN_FIELD": 422,
    "INVALID_TYPE": 422,
    "EMPTY_REVIEW": 422,
    "TEXT_TOO_LONG": 422,
    "BAD_HEADER": 422,
    "PAYLOAD_TOO_LARGE": 413,
    "TOO_MANY_REVIEWS": 413,
    "TOO_MANY_ROWS": 413,
    "BAD_REVIEW_ID": 422,
    "DUPLICATE_REVIEW_ID": 422,
    "NO_VALID_REVIEW": 422,
    "UNSUPPORTED_MEDIA_TYPE": 415,
    "FEATURE_DISABLED": 404,
    "NOT_READY": 503,
    "RATE_LIMITED": 429,
    "LOOKUP_FAILED": 502,
    "TIMEOUT": 504,
    "INFERENCE_FAILED": 500,
}


class ReviewInputError(ValueError):
    """An expected client error found after review normalization."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass
class ApiError(Exception):
    """An error with a stable public code and no private details."""

    code: str
    retryable: bool = False
    retry_after: int | None = None

    @property
    def status_code(self) -> int:
        """Return the registered HTTP status."""
        return STATUS_BY_CODE[self.code]


def error_response(error: ApiError, request_id: str | None = None) -> JSONResponse:
    """Build one safe JSON error response."""
    identifier = request_id or str(uuid4())
    headers = {"Retry-After": str(error.retry_after)} if error.retry_after is not None else None
    return JSONResponse(
        status_code=error.status_code,
        content={
            "request_id": identifier,
            "code": error.code,
            "message": MESSAGES[error.code],
            "retryable": error.retryable,
        },
        headers=headers,
    )
