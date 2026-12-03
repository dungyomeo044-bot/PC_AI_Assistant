# TỪ ĐIỂN DỮ LIỆU (DATA DICTIONARY) – PC AI ASSISTANT (TUẦN 2)

## 1. Phân hệ Linh kiện phần cứng (8 bảng)
- **cpus**: Lưu thông tin CPU (`cpu_id` PK, `name`, `brand`, `socket`, `cores`, `threads`, `base_clock_ghz`, `boost_clock_ghz`, `tdp_w` [W], `supported_ram_type`, `has_igpu`, `price_vnd` [VNĐ], `source_ref`, `collected_at`).
- **motherboards**: Lưu thông tin Mainboard (`mb_id` PK, `name`, `brand`, `socket`, `chipset`, `form_factor`, `ram_type`, `ram_slots`, `max_ram_gb` [GB], `m2_slots`, `price_vnd` [VNĐ], `source_ref`, `collected_at`).
- **rams**: Lưu thông tin RAM (`ram_id` PK, `name`, `brand`, `ram_type`, `capacity_gb` [GB], `modules`, `speed_mhz` [MHz], `price_vnd` [VNĐ], `source_ref`, `collected_at`).
- **gpus**: Lưu thông tin GPU (`gpu_id` PK, `name`, `chip_brand`, `vram_gb` [GB], `length_mm` [mm], `tdp_w` [W], `recommended_psu_w` [W], `power_connectors`, `price_vnd` [VNĐ], `source_ref`, `collected_at`).
- **ssds**: Lưu thông tin SSD (`ssd_id` PK, `name`, `brand`, `interface_type`, `form_factor`, `capacity_gb` [GB], `price_vnd` [VNĐ], `source_ref`, `collected_at`).
- **psus**: Lưu thông tin PSU (`psu_id` PK, `name`, `brand`, `wattage_w` [W], `efficiency_rating`, `form_factor`, `pcie_8pin_count`, `has_12vhpwr`, `price_vnd` [VNĐ], `source_ref`, `collected_at`).
- **cases**: Lưu thông tin Case (`case_id` PK, `name`, `brand`, `supported_form_factors`, `max_gpu_length_mm` [mm], `max_cooler_height_mm` [mm, cho phép NULL], `supported_radiator_mm`, `included_fans`, `price_vnd` [VNĐ], `source_ref`, `collected_at`).
- **coolers**: Lưu thông tin Tản nhiệt (`cooler_id` PK, `name`, `brand`, `cooler_type` ['Air'|'AIO'], `supported_sockets`, `height_mm` [mm], `radiator_mm` [mm], `max_tdp_w` [W], `price_vnd` [VNĐ], `source_ref`, `collected_at`).

## 2. Phân hệ Nghiệp vụ & Hướng dẫn (3 bảng)
- **compatibility_rules**: Lưu quy tắc kiểm tra tương thích & thông điệp khi lỗi / thiếu dữ liệu (`rule_id` PK, `pair_type` UNIQUE, `rule_name`, `condition_desc`, `fail_message`, `missing_data_message`).
- **cooling_assembly_guides**: Lưu hướng dẫn tản khí/AIO, luồng gió, checklist lắp ráp và cảnh báo an toàn (`guide_id` PK, `topic`, `title`, `content`, `safety_warning`, `source_ref`).
- **troubleshooting_guides**: Lưu chẩn đoán lỗi trước HĐH theo quy trình 6 bước (`symptom_id` PK, `symptom_code` UNIQUE, `symptom_name`, `possible_causes`, `step_1`..`step_6`, `safety_warning`, `source_ref`).