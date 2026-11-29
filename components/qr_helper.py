from io import BytesIO
from urllib.parse import urlencode

import qrcode
import streamlit as st

DEFAULT_APP_URL = "https://co-do-assistant.streamlit.app"


def get_app_base_url() -> str:
    """Lấy URL gốc của ứng dụng từ cấu hình hoặc dùng URL mặc định."""
    configured_url = st.secrets.get("APP_URL", DEFAULT_APP_URL)
    url = str(configured_url or DEFAULT_APP_URL).strip()
    return (url or DEFAULT_APP_URL).rstrip("/")


def build_checkin_url(checkin_code: str) -> str:
    """Tạo đường dẫn tự động điền mã check-in khi quét QR."""
    base = get_app_base_url()
    query = urlencode({"checkin": checkin_code.strip().upper()})
    return f"{base}/?{query}"


@st.cache_data(show_spinner=False)
def generate_qr_png(data: str, box_size: int = 8, border: int = 2) -> bytes:
    """Sinh ảnh mã QR định dạng PNG từ chuỗi dữ liệu."""
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=box_size,
        border=border,
    )
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#065f46", back_color="white")
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()