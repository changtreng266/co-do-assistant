import pandas as pd
import streamlit as st
from components.qr_helper import build_checkin_url, generate_qr_png
from config.settings import DIEM_DEN_DATA, get_checkin_codes
from services.auth_service import claim_green_credits, get_today_claim


def render_green_tab():
    st.header("Điều phối Du lịch Xanh Trục Di sản (Tam Chúc - Hoa Lư - Đền Trần)")
    user = st.session_state.user
    user_id = user["id"]

    data_diem_den = pd.DataFrame(DIEM_DEN_DATA)
    checkin_codes, demo_codes = get_checkin_codes()

    # Xử lý tự động điền nếu du khách vừa quét mã QR tại điểm đến
    pending_code = st.session_state.pop("pending_qr_checkin", None)
    if pending_code:
        st.session_state["green_checkin_code"] = pending_code
        # Tự động tìm và chọn đúng điểm đến tương ứng với mã QR
        for place_name, code_val in checkin_codes.items():
            if code_val.strip().upper() == pending_code:
                st.session_state["green_dest"] = place_name
                break
        st.toast(f"Đã nhận diện mã check-in từ QR: {pending_code}", icon="✅")

    st.subheader("1. Bản đồ nhiệt mật độ khách trên toàn tuyến di sản")
    st.caption(
        "⚠️ **Dữ liệu mô phỏng** dùng để minh họa ý tưởng. Khi triển khai thực tế, số liệu sẽ được lấy "
        "từ hệ thống bán vé / cổng soát vé của các khu du lịch."
    )
    st.dataframe(data_diem_den, width="stretch", hide_index=True)

    st.markdown(
        '<div class="section-icon-heading"><i class="fa-solid fa-chart-column"></i>'
        '<span>Biểu đồ trực quan phân bổ lưu lượng khách (%) - mô phỏng</span></div>',
        unsafe_allow_html=True,
    )
    chart_data = data_diem_den.set_index("Địa điểm")["Mật độ khách (%)"]
    st.bar_chart(chart_data, color="#2d5a40")

    st.subheader("2. Tính toán Lộ trình Xanh & Nhận Tín chỉ")
    st.caption(
        "Quét mã QR đặt tại điểm đến (hệ thống sẽ tự động điền mã) hoặc nhập thủ công mã in trên bảng QR "
        "để xác nhận bạn đã có mặt tại đó."
    )

    if demo_codes:
        st.markdown(
            '<div class="section-icon-heading compact"><i class="fa-solid fa-qrcode"></i>'
            '<span>Chế độ trình diễn: Bảng mã QR & Check-in mẫu tại điểm đến</span></div>',
            unsafe_allow_html=True,
        )
        with st.expander("Xem & Tải mã QR check-in từng điểm đến"):
            st.dataframe(
                pd.DataFrame(
                    {
                        "Điểm đến": list(checkin_codes.keys()),
                        "Mã check-in": list(checkin_codes.values()),
                    }
                ),
                width="stretch",
                hide_index=True,
            )
            st.caption(
                "Quét trực tiếp bằng camera điện thoại hoặc tải ảnh PNG dưới đây để in bảng đặt tại điểm du lịch:"
            )
            qr_cols = st.columns(len(checkin_codes))
            for idx, (place_name, code_val) in enumerate(checkin_codes.items()):
                checkin_url = build_checkin_url(code_val)
                qr_png = generate_qr_png(checkin_url, box_size=6, border=2)
                with qr_cols[idx]:
                    st.image(
                        qr_png,
                        caption=f"{place_name}\n({code_val})",
                        width="stretch",
                    )
                    st.download_button(
                        label=f"Tải QR {code_val}",
                        data=qr_png,
                        file_name=f"QR_Checkin_{code_val}.png",
                        mime="image/png",
                        key=f"dl_qr_{code_val}",
                        width="stretch",
                    )

    today_claim = get_today_claim(user_id)
    if today_claim:
        st.info(
            f"Hôm nay bạn đã xác nhận lộ trình đến **{today_claim['destination']}** "
            f"(tiết kiệm **{today_claim['co2_saved']} kg CO2**, nhận **+{today_claim['credits']} Tín chỉ Xanh**). "
            "Mỗi tài khoản được nhận thưởng lộ trình xanh 1 lần/ngày để đảm bảo công bằng."
        )

    col1, col2, col3 = st.columns(3)
    with col1:
        diem_chon = st.selectbox("Chọn điểm đến:", data_diem_den["Địa điểm"], key="green_dest")
    with col2:
        phuong_tien = st.selectbox(
            "Phương tiện di chuyển:",
            (
                "Xe đạp",
                "Đi bộ / Thuyền nan",
                "Xe điện / Xe buýt liên vùng",
                "Ô tô cá nhân / Xe máy",
            ),
            key="green_vehicle",
        )
    with col3:
        khoang_cach = st.number_input(
            "Quãng đường dự kiến (km):",
            min_value=1,
            max_value=50,
            value=10,
            key="green_dist",
        )

    ma_checkin = st.text_input(
        "Mã check-in tại điểm đến:",
        key="green_checkin_code",
        placeholder="Quét mã QR tại điểm đến hoặc nhập mã thủ công",
    )

    flash = st.session_state.pop("green_flash", None)
    if flash:
        st.success(flash[0])
        st.info(flash[1])

    if st.button("Phân tích & Xác nhận lộ trình", type="primary", key="btn_claim_green"):
        co2_tiet_kiem = 0.0
        diem_cong = 0

        if phuong_tien in ("Xe đạp", "Đi bộ / Thuyền nan"):
            co2_tiet_kiem = round(khoang_cach * 0.15, 2)
            diem_cong += int(khoang_cach * 2)
        elif phuong_tien == "Xe điện / Xe buýt liên vùng":
            co2_tiet_kiem = round(khoang_cach * 0.08, 2)
            diem_cong += int(khoang_cach * 1)

        if diem_cong <= 0:
            st.warning(
                "Phương tiện cá nhân chạy xăng/dầu không phát sinh Tín chỉ Xanh. "
                "Hãy chọn xe đạp, đi bộ/thuyền nan hoặc xe buýt điện để nhận điểm thưởng nhé!"
            )
            return

        ma_dung = checkin_codes.get(diem_chon, "")
        if not ma_dung or ma_checkin.strip().upper() != ma_dung.strip().upper():
            st.error(
                f"Mã check-in không đúng với **{diem_chon}**. Hãy quét/nhập mã trên bảng QR đặt tại điểm đến."
            )
            return

        dong_chon = data_diem_den.loc[data_diem_den["Địa điểm"] == diem_chon]
        trang_thai_diem = str(dong_chon["Trạng thái"].values[0])

        if "🟢" in trang_thai_diem:
            diem_cong += 15
            loi_khuyen = (
                f"Tuyệt vời! **{diem_chon}** đang rất thoáng. Bạn được thưởng thêm **15 điểm** "
                "vì góp phần giãn cách mật độ khách trên trục di sản."
            )
        else:
            loi_khuyen = (
                f"Lưu ý: **{diem_chon}** đang khá đông. Hãy cân nhắc ghé **Đầm Vân Long** hoặc "
                "**Vườn Quốc gia Xuân Thủy** để có trải nghiệm xanh trọn vẹn hơn."
            )

        claimed, actual_points = claim_green_credits(user_id, diem_chon, diem_cong, co2_tiet_kiem)
        if claimed:
            st.session_state.green_flash = (
                f"Kết quả: Bạn giảm được **{co2_tiet_kiem} kg CO2** và nhận được "
                f"**+{actual_points} Tín chỉ Xanh**!",
                loi_khuyen,
            )
            # Xóa param trên URL sau khi đã claim thành công
            st.query_params.clear()
            st.rerun()
        else:
            st.warning(
                "Hôm nay bạn đã nhận điểm thưởng lộ trình xanh rồi. Hãy quay lại vào ngày mai để tiếp tục tích điểm nhé!"
            )
