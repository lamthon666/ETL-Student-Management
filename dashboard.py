
import json
import pandas as pd
import streamlit as st
import plotly.express as px

from config import ROOT, get_connection
from advanced_main import run
from etl.extract import extract_students, extract_payments


st.set_page_config(
    page_title="ETL Management System",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==========================================
# CAU HINH GIAO DIEN
# ==========================================

st.markdown("""
<style>
    .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
    }

    [data-testid="stMetric"] {
        border: 1px solid rgba(128,128,128,0.25);
        border-radius: 12px;
        padding: 18px;
    }

    [data-testid="stSidebar"] {
        border-right: 1px solid rgba(128,128,128,0.2);
    }

    h1 {
        font-size: 32px !important;
    }

    h2 {
        font-size: 24px !important;
    }
</style>
""", unsafe_allow_html=True)

# ==========================================
# DOC DU LIEU MYSQL
# ==========================================

def query_db(sql, params=()):

    conn = get_connection("data_warehouse")
    cur = conn.cursor(dictionary=True)

    try:
        cur.execute(sql, params)

        rows = cur.fetchall()

        return pd.DataFrame(
            rows,
            columns=cur.column_names
        )

    finally:
        cur.close()
        conn.close()


# ==========================================
# DOC LICH SU ETL TU OUTPUT
# ==========================================

def get_runs():

    runs = []

    output = ROOT / "output"

    for path in output.glob("v3_*/run_summary.json"):

        try:

            data = json.loads(
                path.read_text(encoding="utf-8")
            )

            data["_folder"] = path.parent

            runs.append(data)

        except (OSError, ValueError):
            continue

    return sorted(
        runs,
        key=lambda x: x.get("started_at", ""),
        reverse=True
    )


# ==========================================
# DOC FILE CSV KET QUA
# ==========================================

def read_result(folder, filename):
    path = folder / filename

    if not path.exists():
        return pd.DataFrame()

    try:
        return pd.read_csv(
            path,
            dtype=str,
            keep_default_na=False,
            encoding="utf-8-sig",
        )
    except (pd.errors.EmptyDataError, pd.errors.ParserError, OSError):
        return pd.DataFrame()


# ==========================================
# HIEN THI BANG VA TAI XUONG CSV
# ==========================================

def show_table(df, filename):

    st.caption(f"Tổng số bản ghi: {len(df):,}")

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        label="Tải xuống CSV",
        data=df.to_csv(index=False).encode("utf-8-sig"),
        file_name=filename,
        mime="text/csv",
        key=f"download_{filename}"
    )


# ==========================================
# CHON LAN CHAY ETL
# ==========================================

def select_run(runs):

    if not runs:
        st.warning("Chưa có lịch sử ETL.")
        return None

    options = list(range(len(runs)))

    selected = st.selectbox(
        "Chọn lần đồng bộ",
        options,
        format_func=lambda i: (
            f"{runs[i].get('started_at', '')[:19]}"
            f" | {runs[i].get('mode', '')}"
            f" | {runs[i].get('status', '')}"
        )
    )

    return runs[selected]

# ==========================================
# SIDEBAR
# ==========================================

with st.sidebar:

    st.title("ETL Management")

    st.caption("Student Data Integration System")

    st.divider()

    page = st.radio(
        "Chức năng",
        [
            "Tổng quan",
            "Đồng bộ ETL",
            "Dữ liệu nguồn",
            "Chuẩn hóa dữ liệu",
            "Data Warehouse",
            "Dữ liệu lỗi",
            "Lịch sử ETL",
            "Hiệu năng"
        ]
    )

    st.divider()

    st.caption("Kiểm tra kết nối hệ thống")

    try:

        query_db("SELECT 1 AS connected")

        st.success("MySQL: Connected")

    except Exception:

        st.error("MySQL: Disconnected")

    if st.button(
        "Làm mới dữ liệu",
        use_container_width=True
    ):
        st.rerun()

    st.divider()

    st.caption("Nhập môn tích hợp hệ thống")

    st.caption("Chủ đề 02 — ETL Pipeline")


runs = get_runs()

latest = runs[0] if runs else {}

successful_runs = [
    r for r in runs
    if r.get("status") == "SUCCESS"
]

latest_success = (
    successful_runs[0]
    if successful_runs else {}
)

# ==========================================
# TRANG TONG QUAN
# ==========================================

if page == "Tổng quan":

    st.title("Tổng quan hệ thống ETL")

    st.caption(
        "Giám sát quá trình tích hợp và chuẩn hóa dữ liệu"
    )

    m = latest_success

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Dữ liệu nguồn",
        m.get("source_students", 0)
        + m.get("source_payments", 0)
    )

    c2.metric(
        "Dữ liệu hợp lệ",
        m.get("clean_students", 0)
        + m.get("clean_payments", 0)
    )

    c3.metric(
        "Dữ liệu bị loại",
        m.get("rejected", 0)
    )

    c4.metric(
        "Số lần chạy",
        len(runs)
    )

    st.divider()

    try:

        totals = query_db("""
            SELECT
                (SELECT COUNT(*) FROM students)
                    AS students,

                (SELECT COUNT(*) FROM payments)
                    AS payments,

                (SELECT COALESCE(SUM(amount), 0)
                 FROM payments)
                    AS total_paid
        """).iloc[0]

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Sinh viên trong kho dữ liệu",
            int(totals["students"])
        )

        c2.metric(
            "Giao dịch thanh toán",
            int(totals["payments"])
        )

        c3.metric(
            "Tổng học phí",
            f"{int(totals['total_paid']):,} VND"
        )

    except Exception as exc:

        st.error(f"Không thể đọc Data Warehouse: {exc}")

    st.divider()

    left, right = st.columns(2)

    with left:

        st.subheader("Chất lượng dữ liệu")

        clean = (
            m.get("clean_students", 0)
            + m.get("clean_payments", 0)
        )

        rejected = m.get("rejected", 0)

        if clean + rejected > 0:

            quality = pd.DataFrame({
                "Loại dữ liệu": [
                    "Hợp lệ",
                    "Bị loại"
                ],
                "Số lượng": [
                    clean,
                    rejected
                ]
            })

            fig = px.pie(
                quality,
                names="Loại dữ liệu",
                values="Số lượng",
                hole=0.55,
                color="Loại dữ liệu",
                color_discrete_map={
                    "Hợp lệ": "#16a34a",
                    "Bị loại": "#ef4444"
                }
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        else:
            st.info("Chưa có dữ liệu thống kê.")

    with right:

        st.subheader("Phân loại lỗi")

        reasons = m.get("reasons", {})

        if reasons:

            errors = pd.DataFrame({
                "Nguyên nhân": list(reasons.keys()),
                "Số lượng": list(reasons.values())
            })

            fig = px.bar(
                errors,
                x="Số lượng",
                y="Nguyên nhân",
                orientation="h"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        else:
            st.info("Chưa có thống kê lỗi.")

    st.divider()

    st.subheader("Lần đồng bộ gần nhất")

    if latest:

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Chế độ",
            latest.get("mode", "-").upper()
        )

        c2.metric(
            "Trạng thái",
            latest.get("status", "-")
        )

        c3.metric(
            "Thời gian",
            f"{latest.get('total_s', 0) * 1000:.2f} ms"
        )

    else:

        st.info("Chưa có lần đồng bộ nào.")

# ==========================================
# TRANG DONG BO ETL
# ==========================================

elif page == "Đồng bộ ETL":

    st.title("Điều khiển ETL Pipeline")

    st.info(
        "Chọn chế độ đồng bộ để thực hiện "
        "quá trình Extract - Transform - Load."
    )

    mode = st.radio(
        "Chế độ đồng bộ",
        ["full", "incremental"],
        format_func=lambda x: (
            "Full ETL"
            if x == "full"
            else "Incremental ETL"
        ),
        horizontal=True
    )

    if mode == "full":

        st.write(
            "Trích xuất toàn bộ dữ liệu nguồn "
            "và gửi tất cả bản ghi hợp lệ đến Load."
        )

    else:

        st.write(
            "Phát hiện bản ghi mới hoặc thay đổi "
            "và chỉ ghi những dữ liệu cần cập nhật."
        )

    if st.button(
        "Bắt đầu đồng bộ",
        type="primary",
        use_container_width=True
    ):

        st.session_state.pop("etl_result", None)

        try:

            with st.spinner("Đang thực hiện ETL..."):

                result = run(
                    mode=mode,
                    compact=False
                )

            st.session_state["etl_result"] = result

            st.rerun()

        except Exception as exc:

            st.error(f"Đồng bộ thất bại: {exc}")

            st.info(
                "Kiểm tra Terminal và file "
                "run_summary.json để biết chi tiết."
            )

    result = st.session_state.get("etl_result")

    if result:

        st.success("Đồng bộ hoàn thành")

        c1, c2, c3, c4 = st.columns(4)

        c1.metric(
            "Sinh viên hợp lệ",
            result.get("clean_students", 0)
        )

        c2.metric(
            "Thanh toán hợp lệ",
            result.get("clean_payments", 0)
        )

        c3.metric(
            "Bản ghi bị loại",
            result.get("rejected", 0)
        )

        c4.metric(
            "Thời gian xử lý",
            f"{result.get('total_s', 0)*1000:.2f} ms"
        )

        st.subheader("Kết quả Delta")

        delta = pd.DataFrame([
            {
                "Đối tượng": "Sinh viên",
                **result.get("students", {})
            },
            {
                "Đối tượng": "Thanh toán",
                **result.get("payments", {})
            }
        ])

        st.dataframe(
            delta,
            use_container_width=True,
            hide_index=True
        )

        with st.expander("Xem nhật ký chi tiết"):

            st.json(result)

# ==========================================
# TRANG DU LIEU NGUON
# ==========================================

elif page == "Dữ liệu nguồn":

    st.title("Quản lý dữ liệu nguồn")

    source = st.selectbox(
        "Chọn nguồn dữ liệu",
        [
            "Academic - CSV",
            "Finance - MySQL"
        ]
    )

    try:

        if source == "Academic - CSV":

            rows = extract_students()

            df = pd.DataFrame(rows)

            show_table(df, "source_students.csv")

        else:

            rows = extract_payments()

            df = pd.DataFrame(rows)

            show_table(df, "source_payments.csv")

    except Exception as exc:

        st.error(f"Không thể đọc dữ liệu: {exc}")


# ==========================================
# TRANG CHUAN HOA DU LIEU
# ==========================================

elif page == "Chuẩn hóa dữ liệu":

    st.title("So sánh dữ liệu trước và sau ETL")

    selected = select_run(runs)

    if selected:

        folder = selected["_folder"]

        entity = st.selectbox(
            "Đối tượng dữ liệu",
            ["students", "payments"],
            format_func=lambda x: (
                "Sinh viên"
                if x == "students"
                else "Thanh toán"
            )
        )

        tabs = st.tabs([
            "Extract",
            "Transform",
            "Delta",
            "Load"
        ])

        stages = [
            "extracted",
            "transformed",
            "delta",
            "loaded"
        ]

        for tab, stage in zip(tabs, stages):

            with tab:

                filename = f"{stage}/{entity}.csv"

                path = folder / filename

                if not path.exists():

                    st.warning(
                        "Lần chạy này không có file "
                        "kết quả tương ứng."
                    )

                else:

                    df = read_result(
                        folder,
                        filename
                    )

                    show_table(
                        df,
                        f"{stage}_{entity}.csv"
                    )

        st.caption(
            "Delta là tập bản ghi được gửi đến Load. "
            "Incremental có thể không có bản ghi nào "
            "nếu dữ liệu không thay đổi."
        )

# ==========================================
# TRANG DATA WAREHOUSE
# ==========================================

elif page == "Data Warehouse":

    st.title("Cơ sở dữ liệu tổng hợp")

    tables = {
        "Danh sách sinh viên":
            "SELECT * FROM students ORDER BY student_id",

        "Giao dịch thanh toán":
            "SELECT * FROM payments ORDER BY payment_id",

        "Tổng hợp học phí":
            "SELECT * FROM student_payment_summary "
            "ORDER BY student_id"
    }

    selected = st.selectbox(
        "Chọn bảng dữ liệu",
        list(tables.keys())
    )

    try:

        df = query_db(tables[selected])

        keyword = st.text_input(
            "Tìm kiếm mã sinh viên, họ tên hoặc mã giao dịch"
        )

        if keyword and not df.empty:

            mask = df.astype(str).apply(
                lambda col: col.str.contains(
                    keyword,
                    case=False,
                    regex=False,
                    na=False
                )
            ).any(axis=1)

            df = df[mask]

        show_table(df, "warehouse.csv")

    except Exception as exc:

        st.error(f"Không thể truy vấn: {exc}")


# ==========================================
# TRANG DU LIEU LOI
# ==========================================

elif page == "Dữ liệu lỗi":

    st.title("Quản lý bản ghi bị loại")

    selected = select_run(runs)

    if selected:

        folder = selected["_folder"]

        df = read_result(
            folder,
            "rejected.csv"
        )

        if df.empty:

            st.info("Không có bản ghi lỗi để hiển thị.")

        else:

            reasons = sorted(
                df["reason"].unique().tolist()
            )

            reason = st.selectbox(
                "Lọc theo nguyên nhân",
                ["Tất cả"] + reasons
            )

            if reason != "Tất cả":

                df = df[df["reason"] == reason]

            show_table(
                df,
                "rejected_records.csv"
            )

            st.subheader("Chi tiết bản ghi lỗi")

            selected_row = st.selectbox(
                "Chọn bản ghi",
                df.index.tolist(),
                format_func=lambda i: (
                    f"{df.loc[i, 'source']} | "
                    f"{df.loc[i, 'source_id']} | "
                    f"{df.loc[i, 'reason']}"
                )
            )

            raw = df.loc[
                selected_row,
                "raw_record"
            ]

            try:

                st.json(json.loads(raw))

            except (ValueError, TypeError):

                st.code(str(raw))

            st.info(
                "Để khắc phục lỗi, sửa dữ liệu tại nguồn "
                "sau đó chạy lại Incremental ETL."
            )

# ==========================================
# TRANG LICH SU ETL
# ==========================================

elif page == "Lịch sử ETL":

    st.title("Lịch sử đồng bộ dữ liệu")

    try:

        history = query_db("""
            SELECT
                run_id,
                mode,
                started_at,
                finished_at,
                status,
                error_message
            FROM etl_runs
            ORDER BY started_at DESC
        """)

        status = st.selectbox(
            "Trạng thái",
            ["Tất cả"] + sorted(
                history["status"].unique().tolist()
            )
        )

        if status != "Tất cả":

            history = history[
                history["status"] == status
            ]

        show_table(
            history,
            "etl_history.csv"
        )

    except Exception as exc:

        st.error(f"Không thể đọc lịch sử: {exc}")

    st.divider()

    st.subheader("Nhật ký chi tiết từ Output")

    selected = select_run(runs)

    if selected:

        details = {
            k: v
            for k, v in selected.items()
            if k != "_folder"
        }

        st.json(details)


# ==========================================
# TRANG HIEU NANG
# ==========================================

elif page == "Hiệu năng":

    st.title("Đánh giá hiệu năng ETL")

    full = next(
        (
            r for r in successful_runs
            if r.get("mode") == "full"
            and not r.get("compact", False)
        ),
        None
    )

    incremental = next(
        (
            r for r in successful_runs
            if r.get("mode") == "incremental"
            and not r.get("compact", False)
        ),
        None
    )

    if full and incremental:

        st.caption(
            "So sánh lần chạy thường thành công "
            "gần nhất của mỗi chế độ."
        )

        stages = {
            "Extract": "extract_s",
            "Transform": "transform_s",
            "Plan": "plan_s",
            "Load": "load_s",
            "Tổng thời gian": "total_s"
        }

        rows = []

        for label, key in stages.items():

            rows.append({
                "Giai đoạn": label,
                "Chế độ": "Full",
                "Thời gian (ms)": full.get(key, 0)*1000
            })

            rows.append({
                "Giai đoạn": label,
                "Chế độ": "Incremental",
                "Thời gian (ms)":
                    incremental.get(key, 0)*1000
            })

        df = pd.DataFrame(rows)

        fig = px.bar(
            df,
            x="Giai đoạn",
            y="Thời gian (ms)",
            color="Chế độ",
            barmode="group"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        full_time = full.get("total_s", 0)

        inc_time = incremental.get("total_s", 0)

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Full ETL",
            f"{full_time*1000:.2f} ms"
        )

        c2.metric(
            "Incremental ETL",
            f"{inc_time*1000:.2f} ms"
        )

        if full_time > 0:

            reduction = (
                (full_time-inc_time)
                / full_time
                * 100
            )

            c3.metric(
                "Mức giảm thời gian",
                f"{reduction:.2f}%"
            )

        writes = pd.DataFrame([
            {
                "Chế độ": "Full",
                "Finance fetched":
                    full.get("finance_fetched", 0),
                "Sinh viên gửi Load":
                    full.get("students", {})
                        .get("sent_to_load", 0),
                "Thanh toán gửi Load":
                    full.get("payments", {})
                        .get("sent_to_load", 0)
            },
            {
                "Chế độ": "Incremental",
                "Finance fetched":
                    incremental.get("finance_fetched", 0),
                "Sinh viên gửi Load":
                    incremental.get("students", {})
                        .get("sent_to_load", 0),
                "Thanh toán gửi Load":
                    incremental.get("payments", {})
                        .get("sent_to_load", 0)
            }
        ])

        st.subheader("Khối lượng dữ liệu xử lý")

        st.dataframe(
            writes,
            use_container_width=True,
            hide_index=True
        )

        st.warning(
            "Đây là thống kê từ hai lần chạy, "
            "không phải kết luận Benchmark. "
            "Cần cùng bộ dữ liệu và điều kiện "
            "thử nghiệm để so sánh công bằng."
        )

    else:

        st.info(
            "Cần có ít nhất một lần chạy Full "
            "và một lần chạy Incremental thành công."
        )
