# DANH SÁCH NGUỒN DỮ LIỆU & QUY ƯỚC CHUẨN HÓA (TUẦN 2)

## 1. Quy ước đơn vị đo lường thống nhất
- **Giá bán (`price_vnd`):** VNĐ (số nguyên, không dùng dấu chấm/phẩy phân cách, ví dụ: `3500000`).
- **Công suất / TDP (`tdp_w`, `wattage_w`, `max_tdp_w`):** Watt (`W`), số nguyên.
- **Kích thước vật lý (`length_mm`, `height_mm`, `radiator_mm`):** Milimét (`mm`), số nguyên hoặc thập phân.
- **Dung lượng (`capacity_gb`, `vram_gb`, `max_ram_gb`):** Gigabyte (`GB`), số nguyên.
- **Tốc độ bus RAM (`speed_mhz`):** `MHz`, số nguyên.
- **Dữ liệu còn thiếu:** Để trống ô trong CSV (không ghi chữ `N/A` hay `NULL`) để PostgreSQL nhận diện đúng giá trị `NULL`.

## 2. Danh sách nguồn tham khảo chính thức
| Nhóm dữ liệu | Nguồn thông số kỹ thuật (Hãng) | Nguồn giá tham khảo (Bán lẻ VN) | Thời điểm thu thập |
| :--- | :--- | :--- | :--- |
| CPU | Intel ARK (ark.intel.com), AMD Specifications (amd.com) | Phong Vũ, GearVN, An Phát, Hà Nội Computer | 12/2026 |
| Mainboard | ASUS, MSI, Gigabyte Official Specs | Phong Vũ, GearVN, An Phát | 12/2026 |
| GPU | NVIDIA, AMD, ASUS, MSI, Gigabyte Official Specs | GearVN, An Phát, Hà Nội Computer | 12/2026 |
| RAM & SSD | Kingston, Corsair, G.Skill, Samsung Official Specs | Phong Vũ, GearVN, An Phát | 12/2026 |
| PSU, Case, Cooler | Corsair, Cooler Master, DeepCool, Thermalright, NZXT | GearVN, An Phát, Hà Nội Computer | 12/2026 |
| Quy tắc lắp ráp & Lỗi | Tài liệu hướng dẫn lắp đặt của ASUS/MSI/Intel/AMD | Không áp dụng | 12/2026 |

## 3. Phân loại trạng thái dữ liệu & Giới hạn
- **Dữ liệu đã xác minh:** Toàn bộ bản ghi có đầy đủ cột `source_ref` và `collected_at`.
- **Dữ liệu cố tình để trống (`NULL`):** Một số mẫu Case được giữ trống cột `max_cooler_height_mm` (nếu hãng không công bố rõ hoặc phục vụ kiểm thử) nhằm kiểm chứng trạng thái *"Chưa đủ dữ liệu để xác định"* (tương ứng câu hỏi mẫu Q10).
- **Giới hạn dữ liệu:** Dữ liệu ở Tuần 2 tập trung vào 6–10 linh kiện tiêu biểu mỗi nhóm (phân khúc 12–30 triệu VNĐ) để đảm bảo tính chính xác và kiểm thử toàn diện 4 chức năng cốt lõi.# DANH SACH NGUON DU LIEU & QUY UOC CHUAN HOA (TUAN 2)
