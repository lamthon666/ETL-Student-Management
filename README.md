# ETL Student Management System

**Chủ đề 02 – Xây dựng quy trình ETL để đồng bộ và chuẩn hóa dữ liệu**  
Học phần: Nhập môn tích hợp hệ thống | Nhóm: 03 thành viên | Phiên bản: V3.1

Hệ thống tích hợp dữ liệu sinh viên từ CSV và dữ liệu thanh toán từ MySQL vào kho dữ liệu tập trung. Dự án hỗ trợ Full ETL, Incremental ETL, quản lý chất lượng dữ liệu, lịch sử đồng bộ, Dashboard và Benchmark độc lập.

## 1. Bắt đầu nhanh (khuyến nghị: Docker)

Thành viên mới chỉ cần Git, Docker Desktop và trình duyệt. Không cần cài Python hoặc MySQL riêng nếu chạy bằng Docker. Các lệnh trong tài liệu sử dụng PowerShell trên Windows.

### 1.1. Tải mã nguồn

Chấp nhận lời mời vào repository GitHub của nhóm nếu repository ở chế độ Private. Sau đó mở PowerShell tại thư mục muốn lưu dự án:

```powershell
git clone https://github.com/lamthon666/ETL-Student-Management.git
cd ETL-Student-Management
```

Nếu đã clone trước đó, chỉ cần vào thư mục dự án và `git pull` (xem mục 8).

### 1.2. Chuẩn bị Docker

- Cài [Docker Desktop](https://www.docker.com/products/docker-desktop/) và sử dụng Linux containers (WSL 2 trên Windows).
- Mở Docker Desktop, kiểm tra Docker Engine đang hoạt động.

```powershell
docker version
docker compose version
```

### 1.3. Cấu hình môi trường Demo

Tạo file cấu hình nếu chưa có:

```powershell
if (-not (Test-Path .env.docker)) {
    Copy-Item .env.docker.example .env.docker
}
```

Mở `.env.docker`, đặt mật khẩu MySQL của riêng bạn (thay giá trị mẫu):

```ini
MYSQL_ROOT_PASSWORD=your_docker_mysql_password
```

Không dùng mật khẩu MySQL của thành viên khác. Không thay đổi mật khẩu này tùy tiện khi MySQL Volume đã được khởi tạo.

Thiết lập môi trường Demo trong Terminal hiện tại:

```powershell
$env:ETL_WORKSPACE = "./docker-work"
$env:DASHBOARD_PORT = "8502"
$env:ETL_BENCH = "0"

New-Item -ItemType Directory -Force docker-work/data, docker-work/output, docker-work/state | Out-Null

docker compose --env-file .env.docker -p etl-demo config --quiet
docker compose --env-file .env.docker -p etl-demo up -d db
docker compose --env-file .env.docker -p etl-demo build app
```

Kiểm tra MySQL:

```powershell
docker compose --env-file .env.docker -p etl-demo ps
```

Chỉ tiếp tục khi service `db` có trạng thái `healthy`. Các file SQL được tự động thực thi khi MySQL khởi tạo volume mới.

### 1.4. Khởi tạo dữ liệu (chỉ lần đầu)

> CẢNH BÁO: `seed.py` ghi lại CSV mẫu và thay thế dữ liệu thanh toán nguồn. Không chạy lại trên môi trường đã có dữ liệu cần giữ.

```powershell
docker compose --env-file .env.docker -p etl-demo run --rm app python seed.py
docker compose --env-file .env.docker -p etl-demo run --rm app python advanced_main.py --mode full
docker compose --env-file .env.docker -p etl-demo run --rm app python advanced_main.py --mode incremental
```

Kết quả dự kiến với dữ liệu mẫu mới và không đổi giữa hai lần chạy: `status: SUCCESS`, `stage: DONE`, `commit_state: YES`, 40 sinh viên và 50 thanh toán hợp lệ, 20 bản ghi bị loại. Incremental có `finance_fetched: 0` và `sent_to_load: 0` cho cả hai bảng nghiệp vụ.

### 1.5. Mở Dashboard

```powershell
docker compose --env-file .env.docker -p etl-demo up -d app
```

Truy cập **http://localhost:8502**.

Các thành viên có thể chạy Full hoặc Incremental trực tiếp từ trang **Đồng bộ ETL**. Không cần chạy lại seed mỗi khi mở web.

### 1.6. Mở và tắt dự án từ Docker Desktop

Sau khi đã triển khai lần đầu:

1. Mở Docker Desktop → Containers.
2. Tìm project `etl-demo`, gồm `etl-demo-db-1` và `etl-demo-app-1`.
3. Start project; nếu khởi động từng container, chạy db trước và đợi healthy rồi chạy app.
4. Mở http://localhost:8502.
5. Nhấn Stop để dừng khi không sử dụng.

Không chọn Run trực tiếp từ mục Images: thao tác đó có thể tạo container độc lập thiếu cấu hình mạng, biến môi trường và volume. Streamlit ghi log cổng 8501 bên trong container là bình thường; cổng trên Windows là 8502.

## 2. Chạy trực tiếp trên Windows (không dùng Docker)

Phương án này phù hợp khi phát triển và debug code. Cần Python 3.13, MySQL Server (khuyến nghị 8.4; cú pháp Upsert row alias yêu cầu từ 8.0.19), Git và MySQL Workbench hoặc MySQL CLI.

### 2.1. Cài thư viện

Tại thư mục gốc dự án:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Nếu PowerShell chặn kích hoạt môi trường ảo, có thể dùng `Set-ExecutionPolicy -Scope Process RemoteSigned` hoặc gọi trực tiếp `.\.venv\Scripts\python.exe` thay cho `python`.

### 2.2. Cấu hình MySQL

```powershell
if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
}
```

Chỉnh file `.env` theo MySQL trên máy của bạn:

```ini
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_mysql_password
```

Khởi động MySQL Server. Dùng MySQL Workbench thực thi lần lượt các script sau trên server dành cho dự án:

1. `database/finance.sql`
2. `database/warehouse.sql`
3. `database/advanced.sql`

### 2.3. Khởi tạo dữ liệu và chạy ETL

Chỉ chạy `seed.py` trên môi trường mới hoặc khi chủ động muốn đặt lại nguồn mẫu:

```powershell
python seed.py
```

Chạy ETL cơ bản (tùy chọn):

```powershell
python main.py
```

Chạy phiên bản nâng cao:

```powershell
python advanced_main.py --mode full
python advanced_main.py --mode incremental
```

Không chạy các pipeline hoặc seed đồng thời trên cùng một database.

### 2.4. Mở Dashboard

```powershell
python -m streamlit run dashboard.py --server.port 8501
```

Truy cập **http://localhost:8501**. Nhấn `Ctrl+C` trong Terminal để dừng.

## 3. Phân biệt hai môi trường

| Thành phần | Windows Native | Docker Demo |
|---|---|---|
| Website | localhost:8501 | localhost:8502 |
| Python | `.venv` | App container |
| MySQL | localhost:3306 | db:3306 (nội bộ) |
| Cấu hình | `.env` | `.env.docker` |
| CSV | `data/` | `docker-work/data/` |
| Kết quả | `output/` | `docker-work/output/` |
| Cache | `.etl_state/` | `docker-work/state/` |
| Kho dữ liệu | MySQL Windows | Named volume MySQL |

Hai môi trường dùng chung mã nguồn nhưng dữ liệu, cache và lịch sử độc lập. Thay đổi dữ liệu ở một môi trường không tự động đồng bộ sang môi trường còn lại. Các thành viên cũng có database riêng trên từng máy.

## 4. Kiến trúc và chức năng

```mermaid
flowchart TD
    CSV[Academic - CSV] --> EX[Extract]
    FIN[(Finance - MySQL)] --> EX
    CACHE[(Finance cache)] --> EX
    EX --> TR[Transform - Data Quality]
    TR --> PLAN[Plan - Delta Detection]
    PLAN --> LOAD[Load - Batch Upsert]
    DW[(Data Warehouse)] --> PLAN
    LOAD --> DW
    TR --> R[Rejected records]
    R --> LOAD
    LOAD --> LOG[(ETL history and rejections)]
    EX --> OUT[CSV and JSON output]
    TR --> OUT
    PLAN --> OUT
    LOAD --> OUT
    OUT --> UI[Streamlit Dashboard]
    DW --> UI
    LOG --> UI
    UI -. Run ETL .-> EX
    LOAD -. After commit and export .-> CACHE
```

### 4.1. ETL cơ bản và nâng cao

- **Extract:** đọc CSV sinh viên và MySQL thanh toán; Incremental so sánh SHA-256 của nguồn với cache, tải chi tiết các dòng mới/thay đổi trong snapshot nhất quán.
- **Transform:** chuẩn hóa mã sinh viên, ngày tháng, số tiền; loại bản ghi sai, trùng và giao dịch thiếu sinh viên tham chiếu.
- **Plan:** so sánh fingerprint dữ liệu chuẩn hóa với kho đích; phân loại inserted, updated, unchanged.
- **Load:** Batch Upsert, transaction và ghi lịch sử; Named Lock bảo vệ các lần chạy nâng cao sử dụng cùng khóa trên cùng MySQL server.
- **Chịu lỗi:** retry có backoff đối với lỗi đọc/kết nối tạm thời; không tự động retry ghi khi không rõ kết quả commit. Cache được cập nhật bằng thay thế file sau commit và export thành công.
- **V3.1:** bản nâng cấp theo nhận xét tập trung vào cleanup kết nối, cú pháp Upsert, tính nhất quán metrics, canonical fingerprint và encoding CSV.

### 4.2. Dashboard

| Trang | Chức năng |
|---|---|
| Tổng quan | Thống kê nguồn, dữ liệu sạch, lỗi, kho đích |
| Đồng bộ ETL | Chạy Full hoặc Incremental |
| Dữ liệu nguồn | Xem CSV và MySQL |
| Chuẩn hóa dữ liệu | Xem Extract, Transform, Delta, Load |
| Data Warehouse | Tìm kiếm sinh viên, thanh toán, tổng hợp học phí |
| Dữ liệu lỗi | Lọc nguyên nhân, xem bản ghi gốc |
| Lịch sử ETL | Theo dõi các lần chạy nâng cao |
| Hiệu năng | So sánh chỉ số Full và Incremental |

Dashboard tập trung vào `advanced_main.py`; lịch sử của `main.py` không được hợp nhất vào lịch sử nâng cao.

### 4.3. Cơ sở dữ liệu

| Schema | Đối tượng | Vai trò |
|---|---|---|
| finance | payments_raw | Thanh toán nguồn |
| data_warehouse | students | Sinh viên chuẩn hóa |
| data_warehouse | payments | Thanh toán hợp lệ |
| data_warehouse | etl_runs | Lịch sử chạy ETL |
| data_warehouse | etl_rejections | Bản ghi bị loại theo run_id |
| data_warehouse | student_payment_summary | View tổng hợp học phí |

### 4.4. Dữ liệu mẫu và kết quả dự kiến

| Chỉ số | Số lượng |
|---|---:|
| Sinh viên nguồn | 50 |
| Thanh toán nguồn | 60 |
| Sinh viên hợp lệ | 40 |
| Thanh toán hợp lệ | 50 |
| Bản ghi bị loại | 20 |
| Tổng học phí hợp lệ | 250.000.000 VNĐ |

| Chỉ số | Full | Incremental (nguồn không đổi, cache đã có) |
|---|---:|---:|
| Finance scanned | 60 | 60 |
| Finance fetched | 60 | 0 |
| Sinh viên gửi Load | 40 | 0 |
| Thanh toán gửi Load | 50 | 0 |
| Sinh viên đích | 40 | 40 |
| Thanh toán đích | 50 | 50 |

Số bản ghi lỗi vẫn được lưu theo từng lần chạy. Incremental giảm khối lượng đọc chi tiết và ghi nghiệp vụ, không có nghĩa là không thực hiện bất kỳ truy vấn hoặc ghi log nào.

## 5. Cấu trúc dự án

```text
ETL-Student-Management/
├── .streamlit/config.toml
├── data/students.csv
├── database/
│   ├── finance.sql
│   ├── warehouse.sql
│   └── advanced.sql
├── etl/
│   ├── __init__.py
│   ├── extract.py
│   ├── transform.py
│   ├── load.py
│   ├── retry.py
│   ├── incremental.py
│   ├── delta.py
│   └── advanced_load.py
├── config.py
├── seed.py
├── main.py
├── advanced_main.py
├── dashboard.py
├── benchmark.py
├── test_extract.py
├── test_transform.py
├── Dockerfile
├── compose.yaml
├── compose.bench.yaml
├── .dockerignore
├── .gitignore
├── .env.example
├── .env.docker.example
├── requirements.txt
└── README.md
```

Các thư mục runtime `output/`, `.etl_state/`, `docker-work/`, `docker-bench/` và `.venv/` được tạo khi cần và không đưa lên GitHub. Mỗi lần chạy nâng cao tạo thư mục `output/v3_<run_id>/` (trong Docker là `docker-work/output/v3_<run_id>/`) chứa các CSV theo giai đoạn và `run_summary.json`. Chế độ `--compact` giảm số file snapshot được xuất.

## 6. Benchmark (chưa cần chạy khi cài đặt)

Benchmark đo thời gian Extract, Transform, Plan, Load và tổng thời gian, đồng thời so sánh số dòng quét, tải chi tiết và gửi Load. Chương trình tạo dữ liệu ở các quy mô 1.000, 10.000 và 100.000 bản ghi, thay đổi khoảng 1% giao dịch, chạy lặp lại và tính trung vị.

**Chỉ chạy trên Compose Benchmark riêng biệt.** Benchmark xóa và tạo lại dữ liệu thử nghiệm, không được chạy trên Demo hoặc MySQL Windows có dữ liệu cần giữ.

```powershell
New-Item -ItemType Directory -Force docker-bench/data, docker-bench/output, docker-bench/state | Out-Null

docker compose --env-file .env.docker -f compose.bench.yaml -p etl-bench run --rm --build app python benchmark.py --sizes 1000 10000 100000 --repeats 3 --confirm-reset
```

Có thể bắt đầu với `--sizes 1000 --repeats 1` khi bước vào giai đoạn đánh giá. Không thay đổi project hoặc thư mục mount sang `etl-demo`/`docker-work`. Nên dừng các tác vụ nặng và không chạy ETL Demo đồng thời khi đo.

Kết quả: `docker-bench/output/benchmark.csv` và `docker-bench/output/benchmark_median.csv`.

Dừng môi trường Benchmark sau khi sử dụng:

```powershell
docker compose --env-file .env.docker -f compose.bench.yaml -p etl-bench stop
```

## 7. Kiểm thử

Bộ kiểm thử chính thức đang trong kế hoạch hoàn thiện. Hai file ban đầu là `test_extract.py` và `test_transform.py`. Không chạy seed hoặc kiểm thử ghi/xóa dữ liệu trên database Demo đang sử dụng.

Kế hoạch: Extract, Transform, Load, Idempotency, Retry, Cache, Delta, Rollback, Named Lock, Dashboard, Docker và Benchmark. Các test phụ thuộc dữ liệu mẫu cần được chạy với fixture hoặc môi trường kiểm thử riêng đã khởi tạo đúng dữ liệu. Kết quả PASS/FAIL và số liệu Benchmark sẽ bổ sung sau khi thực thi.

## 8. Làm việc nhóm với GitHub

### 8.1. Cập nhật phiên bản từ main

Đảm bảo không có thay đổi chưa lưu hoặc đang làm dở trên nhánh hiện tại:

```powershell
git status
git switch main
git pull --ff-only origin main
```

Nếu chạy bằng Docker, cập nhật image sau khi lấy mã nguồn:

```powershell
$env:ETL_WORKSPACE = "./docker-work"
$env:DASHBOARD_PORT = "8502"
docker compose --env-file .env.docker -p etl-demo up -d --build
```

Không cần chạy lại seed. Nếu phiên bản mới có thay đổi schema thì cần migration phù hợp; build lại image không tự chạy lại SQL khởi tạo trên volume cũ.

### 8.2. Tạo nhánh làm việc

| Thành viên | Phạm vi đề xuất | Nhánh |
|---|---|---|
| 1 | Extract, Retry, Incremental, Cache, Benchmark | feature/extract |
| 2 | Transform, Delta, Dashboard | feature/transform |
| 3 | Load, điều phối ETL, Docker | feature/load |

Ví dụ thành viên 1 tạo nhánh từ main mới nhất:

```powershell
git switch main
git pull --ff-only origin main
git switch -c feature/extract
```

Sau khi sửa code:

```powershell
git status
git add <file-da-sua>
git diff --cached
git commit -m "Update extract module"
git push -u origin feature/extract
```

Thay `<file-da-sua>` bằng đường dẫn file thực tế, không gõ nguyên dấu ngoặc nhọn. Nếu nhánh đã tồn tại, dùng `git switch feature/extract` thay cho `git switch -c`. Tạo Pull Request trên GitHub từ nhánh cá nhân vào `main` để nhóm rà soát trước khi merge. Không force-push hoặc ghi đè thay đổi của thành viên khác.

## 9. Lệnh Docker thường dùng

Thực hiện tại thư mục gốc dự án, với biến môi trường Demo ở mục 1.3.

```powershell
# Mở lại hệ thống (không thay đổi mã nguồn)
docker compose --env-file .env.docker -p etl-demo up -d

# Cập nhật mã nguồn mới
docker compose --env-file .env.docker -p etl-demo up -d --build

# Xem trạng thái
docker compose --env-file .env.docker -p etl-demo ps

# Xem nhật ký
docker compose --env-file .env.docker -p etl-demo logs --tail 100 app
docker compose --env-file .env.docker -p etl-demo logs --tail 100 db

# Chạy ETL khi app đang hoạt động
docker compose --env-file .env.docker -p etl-demo exec app python advanced_main.py --mode full
docker compose --env-file .env.docker -p etl-demo exec app python advanced_main.py --mode incremental

# Dừng hệ thống, giữ dữ liệu
docker compose --env-file .env.docker -p etl-demo stop
```

Không dùng `down -v`, Delete Volume hoặc thao tác xóa dữ liệu nếu muốn giữ kho dữ liệu. Không chạy ETL CLI đồng thời với thao tác đồng bộ trên Dashboard.

## 10. Xử lý lỗi thường gặp

| Lỗi | Cách xử lý |
|---|---|
| `docker is not recognized` | Mở lại Terminal/VS Code; tìm đường dẫn bằng `(Get-Command docker).Source` trong PowerShell nhận diện được Docker và kiểm tra PATH |
| Không kết nối Docker Engine | Mở Docker Desktop; kiểm tra `docker version` có Client và Server |
| `couldn't find env file` | Vào thư mục gốc dự án; kiểm tra `Test-Path .env.docker` |
| `health: starting` | Kiểm tra lại `ps`; nếu unhealthy xem logs db |
| `Access denied` | Kiểm tra mật khẩu của môi trường tương ứng; mật khẩu volume đã tạo không tự đổi theo file env |
| `Table doesn't exist` | Kiểm tra các script SQL và schema đã khởi tạo; không tự xóa volume để sửa |
| `Port is already allocated` | Đổi `DASHBOARD_PORT` sang cổng trống rồi chạy lại Compose |
| Log báo localhost:8501 trong Docker | Đây là cổng nội bộ; mở localhost:8502 theo port mapping Demo |
| Container có tên ngẫu nhiên | Dừng container tạo nhầm từ Images, chạy project `etl-demo` trong Containers |
| `CSV_MISSING_COLUMNS` | Kiểm tra CSV có student_code, full_name, birth_date, class_name |
| Không có CSV mẫu trên Docker mới | Chạy seed theo mục 1.4, chỉ trên môi trường mới |
| `ETL_ALREADY_RUNNING` | Kiểm tra lần ETL đang chạy; không khởi chạy đồng thời |
| Dashboard Docker chưa cập nhật code | Chạy `up -d --build` |
| Lỗi cú pháp Upsert trên Windows | Kiểm tra `SELECT VERSION();`, dùng MySQL hỗ trợ row alias |
| `COMMIT_UNKNOWN` | Kiểm tra run_id và trạng thái thực tế trong MySQL trước khi quyết định chạy lại; không retry ghi mù |

## 11. Chính sách dữ liệu và giới hạn

- CSV sinh viên sạch của lần chạy hiện tại là tập tham chiếu kiểm tra giao dịch. Giao dịch của sinh viên không có trong tập này bị loại, kể cả sinh viên từng tồn tại ở đích.
- Phát hiện dữ liệu bị xóa khỏi nguồn nhưng không tự động xóa bản ghi nghiệp vụ đã có tại kho đích.
- Incremental vẫn quét hash toàn bảng thanh toán và Transform toàn bộ snapshot; không phải CDC dựa trên binlog.
- Named Lock không thay thế việc điều phối seed, ETL cơ bản hoặc thao tác SQL thủ công.
- Dashboard dành cho học tập và trình diễn nội bộ, chưa có xác thực/phân quyền production. Không mở cổng ra Internet tùy tiện.
- Không commit `.env`, `.env.docker`, dữ liệu cá nhân, mật khẩu, cache, output, volume hoặc thư mục môi trường ảo. File `.env.example` và `.env.docker.example` chỉ chứa giá trị mẫu.

## 12. Thành viên và trạng thái dự án

Nhóm 03 thành viên. Bổ sung họ tên và mã sinh viên vào bảng sau:


Các chức năng chính đã được triển khai; kiểm thử chính thức và Benchmark thực tế sẽ được hoàn thiện ở giai đoạn đánh giá. Dự án phục vụ mục đích học tập và nghiên cứu.
