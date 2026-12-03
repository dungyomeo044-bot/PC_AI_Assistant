-- 1. Tư vấn cấu hình: Lọc CPU theo ngân sách và socket
SELECT cpu_id, name, brand, socket, cores, threads, tdp_w, has_igpu, price_vnd
FROM cpus
WHERE price_vnd <= 5000000
ORDER BY price_vnd ASC;

-- 2. Kiểm tra tương thích: Đối chiếu socket CPU và Mainboard
SELECT c.cpu_id, c.name AS cpu_name, c.socket AS cpu_socket,
       m.mb_id, m.name AS motherboard_name, m.socket AS mb_socket
FROM cpus c
CROSS JOIN motherboards m
ORDER BY c.cpu_id, m.mb_id;
-- 3. Chẩn đoán lỗi trước HĐH: Lấy quy trình 6 bước theo mã triệu chứng
SELECT symptom_code, symptom_name, step_1, step_2, step_3, step_4, step_5, step_6, safety_warning
FROM troubleshooting_guides
ORDER BY symptom_id;