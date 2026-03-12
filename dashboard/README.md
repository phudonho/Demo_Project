# 📊 DWH Dashboard — Setup Guide

## Cấu trúc sau khi thêm dashboard

```
sql-data-warehouse-project/
├── datasets/
│   ├── source_crm/
│   │   ├── sales_details.csv
│   │   ├── cust_info.csv
│   │   └── prd_info.csv
│   └── source_erp/
│       ├── CUST_AZ12.csv
│       ├── LOC_A101.csv
│       └── PX_CAT_G1V2.csv
├── scripts/
├── tests/
├── dashboard/              ← THƯ MỤC MỚI
│   ├── app.py
│   ├── requirements.txt
│   └── Dockerfile
└── docker-compose.yml      ← FILE CẬP NHẬT
```

---

## 🖥️ Cách 1: Chạy local (VS Code)

```bash
# 1. Vào thư mục dashboard
cd dashboard

# 2. Tạo virtual environment (khuyến nghị)
python -m venv venv

# Windows
venv\Scripts\activate

# Mac/Linux
source venv/bin/activate

# 3. Cài thư viện
pip install -r requirements.txt

# 4. Chạy app
streamlit run app.py
```

✅ Mở trình duyệt: **http://localhost:8501**

---

## 🐳 Cách 2: Chạy bằng Docker (chỉ dashboard)

```bash
# Từ thư mục dashboard/
cd dashboard

# Build image
docker build -t dwh-dashboard .

# Run container (mount datasets từ project gốc)
docker run -p 8501:8501 -v ../datasets:/app/datasets:ro dwh-dashboard
```

✅ Mở trình duyệt: **http://localhost:8501**

---

## 🐳 Cách 3: Docker Compose (cả hệ thống)

Thay file `docker-compose.yml` gốc bằng file mới (đã có thêm service `dashboard`):

```bash
# Từ thư mục gốc project
docker-compose up -d

# Xem logs dashboard
docker-compose logs -f dashboard
```

| Service       | URL                     |
|---------------|-------------------------|
| 🗄️ SQL Server  | localhost:1433          |
| 📊 Metabase   | http://localhost:3000   |
| 🎨 Dashboard  | **http://localhost:8501** |

---

## 📌 Sử dụng app

1. Mở **http://localhost:8501**
2. **Upload CSV** — kéo thả file vào sidebar, hoặc
3. **Load từ datasets/** — nếu chạy Docker thì folder đã được mount sẵn
4. App tự động nhận diện loại data và hiển thị charts phù hợp:
   - 📈 `sales_details.csv` → Revenue trend, Top products, Shipping lag
   - 👥 `cust_info.csv` → Gender, Marital status, Cohort
   - 📦 `prd_info.csv` → Product lines, Cost ranking
   - 🌍 `LOC_A101.csv` → Customers by country
   - 📊 Bất kỳ CSV nào → Custom chart builder

---

## ❓ Troubleshoot

**Port bị chiếm:** `streamlit run app.py --server.port 8502`

**ModuleNotFoundError:** Chắc chắn đã chạy `pip install -r requirements.txt`

**Docker build lỗi "COPY datasets":** Không sao, datasets được mount qua volume
