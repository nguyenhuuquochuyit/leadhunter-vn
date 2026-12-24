# LeadHunter VN — Tool Quét Khách Hàng Tiềm Năng & AI Chào Hàng

Tool chạy trên máy cá nhân (vốn 0đ, không cần API trả phí) giúp bạn:
1. **Quét danh sách doanh nghiệp/cửa hàng** theo ngành nghề + quận/thành phố (từ dữ liệu mở OpenStreetMap/Overpass).
2. **Tự động phân tích Website** để lấy thêm Email công khai, Facebook, Zalo và phát hiện điểm yếu (chưa có web, chưa có HTTPS, thiếu SEO, web lỗi).
3. **Chấm điểm tiềm năng (0–100)** để ưu tiên khách hàng dễ chốt nhất.
4. **Soạn sẵn tin nhắn Zalo / Email / Kịch bản gọi điện** cá nhân hóa cho từng khách (dùng mẫu thông minh miễn phí hoặc cắm thêm Gemini API Key).
5. **Xuất file Excel (`.xlsx`) chuẩn agency** (có sẵn sheet Tổng quan, link bấm mở Zalo/Maps/FB và cột tin nhắn gợi ý) để dùng ngay hoặc bán cho khách.

## Cách chạy nhanh (Windows)

Chỉ cần double-click vào file `start.bat`, hoặc chạy lệnh trong PowerShell:

```powershell
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000
```

Sau đó mở trình duyệt tại: `http://127.0.0.1:8000`

---

## 3 Cách Kiếm Tiền Ngay Với Tool Này (Thực Chiến)

### Cách 1: Bán tệp Data Khách hàng Sạch (Ra tiền nhanh nhất — 200k–500k/tệp)
- **Khách mua:** Dân sale B2B, agency marketing, công ty in ấn/bao bì, dịch vụ thiết kế web, bảo hiểm, nội thất trong các group Facebook tuyển dụng/kinh doanh/marketing.
- **Cách làm:** Quét sẵn 2–3 ngành hot (vd: *"100 Nha khoa tại TP.HCM"*, *"150 Spa tại Hà Nội"*), xuất file Excel `.xlsx` (đã có sẵn sheet Tổng quan + phân loại SĐT/Email/Web) rồi đăng mẫu 10 dòng đầu để bán trọn tệp.

### Cách 2: Dùng Tool để đi Chốt Job Làm Web / Landing Page / Bot (1.5tr – 5tr/khách)
- Chọn mục tiêu **Bán Website / Landing Page** → lọc **"Chỉ có SĐT" + "Chưa có Web"**.
- Bấm **Soạn tin** → copy tin nhắn Zalo (đề xuất làm mẫu demo miễn phí) → gửi cho 20–30 chủ shop mỗi ngày.
- Chỉ cần 1–2 người đồng ý xem demo là bạn đã có job **1.5–3 triệu** đầu tiên.

### Cách 3: Đóng gói & Bán chính Tool này (500k – 1.5tr/lượt cài)
- Gửi trọn thư mục dự án (có sẵn `start.bat` chạy 1 click) kèm video quay màn hình 60 giây demo quét lead + xuất Excel cho các đội sale/agency nhỏ.
