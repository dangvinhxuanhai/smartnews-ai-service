
# os cho phép đọc biến môi trường cấu hình dịch vụ.
import os

# logging dùng để ghi nhận lỗi trong server, không in HTML hay API key.
import logging

# secrets cung cấp cách so sánh API key hạn chế rò rỉ thông tin qua timing.
import secrets

# Literal giới hạn các chuỗi status được phép trả về.
from typing import Literal

# Trafilatura thực hiện trích xuất nội dung chính từ HTML.
import trafilatura

# FastAPI tạo API; Header đọc header; Depends chạy xác thực; HTTPException trả lỗi.
from fastapi import FastAPI, Header, Depends, HTTPException

# BaseModel định nghĩa dữ liệu JSON; Field áp dụng validation; HttpUrl kiểm tra URL.
from pydantic import BaseModel, Field, HttpUrl


# Tạo logger để ghi lỗi nội bộ của Python service.
logger = logging.getLogger(__name__)

# Đọc secret từ biến môi trường, không ghi trực tiếp vào source code.
INTERNAL_API_KEY = os.environ.get("SMARTNEWS_AI_KEY", "").strip()

# Không cho service khởi động khi thiếu khóa bảo vệ.
if not INTERNAL_API_KEY:
    raise RuntimeError("SMARTNEWS_AI_KEY is required")


# Nội dung dưới 300 ký tự tạm coi là không đủ để sử dụng.
MIN_CONTENT_CHARS = 300

# Giới hạn kích thước chuỗi HTML nhận vào để giảm tải bộ nhớ.
MAX_HTML_CHARS = 1_200_000

# Khởi tạo ứng dụng FastAPI và khai báo thông tin API.
app = FastAPI(
    title="SmartNews AI Service",
    version="1.0.0"
)


# Định nghĩa cấu trúc JSON Java sẽ gửi sang Python.
class ExtractRequest(BaseModel):

    # URL bài báo, dùng làm ngữ cảnh phân tích, không dùng để gửi HTTP request.
    url: HttpUrl

    # HTML do Java tải về; phải có dữ liệu và không vượt giới hạn.
    html: str = Field(
        min_length=1,
        max_length=MAX_HTML_CHARS
    )


# Định nghĩa cấu trúc JSON Python trả về cho Java.
class ExtractResponse(BaseModel):

    # Nội dung được trích xuất, có thể null nếu không thành công.
    content: str | None

    # Số ký tự của văn bản tìm được.
    characterCount: int

    # SUCCESS: lấy được nội dung; INSUFFICIENT: thiếu nội dung đạt ngưỡng.
    status: Literal["SUCCESS", "INSUFFICIENT"]


# Dependency được FastAPI gọi trước endpoint yêu cầu xác thực.
def verify_internal_key(
        # Lấy giá trị từ HTTP header X-Internal-API-Key.
        supplied_key: str | None = Header(
            default=None,
            alias="X-Internal-API-Key"
        )
):

    # Thiếu header hoặc key không đúng thì từ chối truy cập.
    if not supplied_key or not secrets.compare_digest(
            supplied_key,
            INTERNAL_API_KEY
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid internal API key"
        )


# Endpoint dùng để kiểm tra Python server còn hoạt động.
@app.get("/health")
def health():

    # Không cần truy cập database hoặc khởi tạo model AI.
    return {"status": "ok"}


# Đăng ký API POST /v1/extract.
@app.post(
    "/v1/extract",

    # FastAPI dùng model này để kiểm tra và chuẩn hóa response.
    response_model=ExtractResponse,

    # Bắt buộc kiểm tra internal API key trước khi xử lý HTML.
    dependencies=[Depends(verify_internal_key)]
)
def extract_article(request: ExtractRequest):

    # Chỉ hỗ trợ URL HTTPS, nhất quán với SafeNewsPageFetcher.
    if request.url.scheme != "https":
        raise HTTPException(
            status_code=422,
            detail="Only HTTPS article URLs are supported"
        )

    try:
        # Trafilatura đọc trực tiếp HTML Java đã gửi.
        # KHÔNG gọi fetch_url(), requests.get() hoặc urllib.
        content = trafilatura.extract(

            # Nội dung HTML đầu vào.
            request.html,

            # URL nguồn để xử lý các tham chiếu khi cần.
            url=str(request.url),

            # Trả văn bản thuần, phù hợp cho AI xử lý.
            output_format="txt",

            # Không đưa bình luận người đọc vào nội dung chính.
            include_comments=False,

            # Giữ bảng dữ liệu, có thể chứa thông tin quan trọng.
            include_tables=True,

            # Ưu tiên ít nội dung thừa hơn.
            favor_precision=True
        )

    except Exception:
        # Ghi lỗi ở server nhưng không ghi nội dung HTML ra log.
        logger.exception("Trafilatura extraction failed")

        # Trả HTTP 500 để Java phân biệt lỗi service với thiếu content.
        raise HTTPException(
            status_code=500,
            detail="Content extraction failed"
        )

    # Trafilatura có thể trả None nếu không tìm được nội dung.
    if content is None:
        return ExtractResponse(
            content=None,
            characterCount=0,
            status="INSUFFICIENT"
        )

    # Loại bỏ khoảng trắng thừa ở đầu và cuối văn bản.
    content = content.strip()

    # Đếm số ký tự nội dung sau khi làm sạch.
    character_count = len(content)

    # Văn bản quá ngắn chưa đủ tiêu chuẩn của pipeline thử nghiệm.
    if character_count < MIN_CONTENT_CHARS:
        return ExtractResponse(
            content=None,
            characterCount=character_count,
            status="INSUFFICIENT"
        )

    # Nội dung đạt ngưỡng tối thiểu, trả lại cho Java.
    return ExtractResponse(
        content=content,
        characterCount=character_count,
        status="SUCCESS"
    )
