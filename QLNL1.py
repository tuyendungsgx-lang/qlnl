import streamlit as st
import pandas as pd
from datetime import datetime

# Danh sách các thiết bị xuất nhiên liệu theo yêu cầu
DANH_SACH_THIEB_BI = [
    "Xe cuốc", "Xe xúc lật", "Xe ben", "Xe nâng", 
    "Lò đốt", "Máy phun xịt KM", "Máy phun xịt DD", "Khác"
]

# Kết nối tới Database trên Cloud qua st.connection (Chuẩn Streamlit Cloud)
try:
    conn = st.connection("postgresql", type="sql")
except Exception as e:
    st.error("Chưa cấu hình liên kết Database đám mây (Secrets)!")
    st.stop()

# Hàm khởi tạo các bảng trên Cloud nếu chưa có
def khoi_tao_database():
    with conn.session as session:
        session.execute("""
            CREATE TABLE IF NOT EXISTS nhap_kho (
                id SERIAL PRIMARY KEY,
                ngay DATE,
                loai_nl VARCHAR(100),
                sl NUMERIC,
                dvt VARCHAR(20),
                gia NUMERIC,
                vat INT,
                thanh_tien NUMERIC
            );
        """)
        session.execute("""
            CREATE TABLE IF NOT EXISTS xuat_kho (
                id SERIAL PRIMARY KEY,
                ngay DATE,
                thiet_bi VARCHAR(100),
                loai_nl VARCHAR(100),
                sl NUMERIC,
                dvt VARCHAR(20)
            );
        """)
        session.commit()

# Chạy khởi tạo bảng dữ liệu
try:
    khoi_tao_database()
except:
    pass

# Giao diện Streamlit (Tự động co giãn trên cả iPhone và PC)
st.set_page_config(page_title="Quản Lý Nhiên Liệu Cloud", layout="wide")
st.title("⛽ HỆ THỐNG QUẢN LÝ NHIÊN LIỆU ĐỒNG BỘ REALTIME")
st.info("📱 Bạn có thể nhập liệu từ cả PC và iPhone cùng lúc thông qua link web này!")

tab1, tab2, tab3 = st.tabs(["📥 Nhập Kho", "📤 Xuất Kho", "📊 Báo Cáo & Nhật Ký"])

# ----------------------------------------
# TAB 1: NHẬP KHO
# ----------------------------------------
with tab1:
    st.header("Nhập Kho Nhiên Liệu Hàng Ngày")
    with st.form("form_nhap", clear_on_submit=True):
        col1, col2, col3 = st.columns([1, 1, 1])
        with col1:
            ngay_nhap = st.date_input("Ngày nhập", datetime.now())
            loai_nl_nhap = st.text_input("Loại nhiên liệu (VD: Dầu DO, Xăng A95...)", "Dầu DO")
        with col2:
            sl_nhap = st.number_input("Số lượng nhập", min_value=0.0, step=1.0)
            dvt_nhap = st.text_input("Đơn vị tính", "Lít")
        with col3:
            gia_nhap = st.number_input("Giá chưa VAT (VND)", min_value=0.0, step=500.0)
            vat_nhap = st.number_input("VAT (%)", min_value=0, max_value=100, value=10)
            
        submit_nhap = st.form_submit_button("Lưu Phiếu Nhập")
        
        if submit_nhap:
            if sl_nhap > 0 and loai_nl_nhap.strip():
                thanh_tien = sl_nhap * gia_nhap * (1 + vat_nhap / 100)
                
                with conn.session as session:
                    session.execute(
                        "INSERT INTO nhap_kho (ngay, loai_nl, sl, dvt, gia, vat, thanh_tien) VALUES (:ngay, :loai_nl, :sl, :dvt, :gia, :vat, :thanh_tien);",
                        {"ngay": ngay_nhap, "loai_nl": loai_nl_nhap.strip(), "sl": sl_nhap, "dvt": dvt_nhap.strip(), "gia": gia_nhap, "vat": vat_nhap, "thanh_tien": thanh_tien}
                    )
                    session.commit()
                st.success(f"✅ Đã đồng bộ lên Cloud: Nhập {sl_nhap} {dvt_nhap} {loai_nl_nhap}.")
            else:
                st.error("❌ Vui lòng điền đầy đủ thông tin!")

# ----------------------------------------
# TAB 2: XUẤT KHO
# ----------------------------------------
with tab2:
    st.header("Xuất Kho Cho Thiết Bị / Phương Tiện")
    
    try:
        df_nl_hienco = conn.query("SELECT DISTINCT loai_nl FROM nhap_kho;", ttl="1s")
        loai_nl_co_san = df_nl_hienco['loai_nl'].tolist() if not df_nl_hienco.empty else []
    except:
        loai_nl_co_san = []
        
    if not loai_nl_co_san:
        loai_nl_co_san = ["Chưa có nhiên liệu trong kho"]
    
    with st.form("form_xuat", clear_on_submit=True):
        col1, col2 = st.columns([1, 1])
        with col1:
            ngay_xuat = st.date_input("Ngày xuất", datetime.now())
            thiet_bi = st.selectbox("Xuất cho thiết bị/phương tiện:", DANH_SACH_THIEB_BI)
        with col2:
            loai_nl_xuat = st.selectbox("Chọn loại nhiên liệu xuất:", loai_nl_co_san)
            sl_xuat = st.number_input("Số lượng xuất", min_value=0.0, step=1.0)
            dvt_xuat = st.text_input("Đơn vị tính (Xuất)", "Lít")
            
        submit_xuat = st.form_submit_button("Lưu Phiếu Xuất")
        
        if submit_xuat:
            if "Chưa có nhiên liệu" in loai_nl_xuat:
                st.error("❌ Kho trống, không thể xuất!")
            elif sl_xuat > 0:
                with conn.session as session:
                    session.execute(
                        "INSERT INTO xuat_kho (ngay, thiet_bi, loai_nl, sl, dvt) VALUES (:ngay, :thiet_bi, :loai_nl, :sl, :dvt);",
                        {"ngay": ngay_xuat, "thiet_bi": thiet_bi, "loai_nl": loai_nl_xuat, "sl": sl_xuat, "dvt": dvt_xuat.strip()}
                    )
                    session.commit()
                st.success(f"✅ Đã đồng bộ lên Cloud: Xuất {sl_xuat} {dvt_xuat} cho [{thiet_bi}]")
            else:
                st.error("❌ Số lượng xuất phải lớn hơn 0!")

# ----------------------------------------
# TAB 3: BÁO CÁO & NHẬT KÝ (REALTIME)
# ----------------------------------------
with tab3:
    st.header("Báo Cáo Tổng Hợp & Nhật Ký Chi Tiết (Dữ liệu đám mây)")
    
    try:
        df_nhap = conn.query("SELECT ngay as \"Ngày\", loai_nl as \"Loại NL\", sl as \"SL\", dvt as \"ĐVT\", gia as \"Giá thô\", vat as \"VAT %\", thanh_tien as \"Thành tiền\" FROM nhap_kho ORDER BY ngay DESC;", ttl="1s")
        df_xuat = conn.query("SELECT ngay as \"Ngày\", thiet_bi as \"Thiết bị\", loai_nl as \"Loại NL\", sl as \"SL\", dvt as \"ĐVT\" FROM xuat_kho ORDER BY ngay DESC;", ttl="1s")
    except Exception as e:
        df_nhap = pd.DataFrame()
        df_xuat = pd.DataFrame()
    
    st.subheader("📋 Bảng Tổng Hợp Nhập - Xuất - Tồn")
    
    if not df_nhap.empty:
        tong_nhap = df_nhap.groupby('Loại NL').agg(
            Tong_Nhap=('SL', 'sum'),
            Tong_Tien=('Thành tiền', 'sum'),
            DVT=('ĐVT', 'first')
        ).reset_index()
    else:
        tong_nhap = pd.DataFrame(columns=['Loại NL', 'Tong_Nhap', 'Tong_Tien', 'DVT'])
        
    if not df_xuat.empty:
        tong_xuat = df_xuat.groupby('Loại NL').agg(Tong_Xuat=('SL', 'sum')).reset_index()
    else:
        tong_xuat = pd.DataFrame(columns=['Loại NL', 'Tong_Xuat'])
        
    nxt_df = pd.merge(tong_nhap, tong_xuat, on='Loại NL', how='outer').fillna(0)
    nxt_df['Tồn Kho'] = nxt_df['Tong_Nhap'] - nxt_df['Tong_Xuat']
    
    nxt_df.columns = ['Loại Nhiên Liệu', 'Tổng Nhập', 'Tổng Xuất', 'Tồn Kho', 'ĐVT', 'Tổng Chi Phí (gồm VAT)']
    nxt_df = nxt_df[['Loại Nhiên Liệu', 'Tổng Nhập', 'Tổng Xuất', 'Tồn Kho', 'ĐVT', 'Tổng Chi Phí (gồm VAT)']]
    
    st.dataframe(nxt_df.style.format({
        'Tổng Nhập': '{:,.2f}',
        'Tổng Xuất': '{:,.2f}',
        'Tồn Kho': '{:,.2f}',
        'Tổng Chi Phí (gồm VAT)': '{:,.0f} VND'
    }), use_container_width=True)

    st.markdown("---")
    
    col_date1, col_date2 = st.columns([1, 1])
    with col_date1:
        st.markdown("**Nhật ký Nhập Kho**")
        st.dataframe(df_nhap, use_container_width=True) if not df_nhap.empty else st.info("Trống")
            
    with col_date2:
        st.markdown("**Nhật ký Xuất Kho**")
        st.dataframe(df_xuat, use_container_width=True) if not df_xuat.empty else st.info("Trống")
