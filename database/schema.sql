-- ============================================================================
-- SCHEMA CSDL: PC AI ASSISTANT (TUẦN 2)
-- Hệ quản trị: PostgreSQL
-- Mục đích: Lưu trữ dữ liệu linh kiện, quy tắc tương thích, hướng dẫn lắp ráp
--           và chẩn đoán lỗi phần cứng trước khi vào hệ điều hành.
-- ============================================================================

DROP TABLE IF EXISTS troubleshooting_guides CASCADE;
DROP TABLE IF EXISTS cooling_assembly_guides CASCADE;
DROP TABLE IF EXISTS compatibility_rules CASCADE;
DROP TABLE IF EXISTS coolers CASCADE;
DROP TABLE IF EXISTS cases CASCADE;
DROP TABLE IF EXISTS psus CASCADE;
DROP TABLE IF EXISTS ssds CASCADE;
DROP TABLE IF EXISTS gpus CASCADE;
DROP TABLE IF EXISTS rams CASCADE;
DROP TABLE IF EXISTS motherboards CASCADE;
DROP TABLE IF EXISTS cpus CASCADE;

-- 1. Bảng CPU
CREATE TABLE cpus (
    cpu_id VARCHAR(20) PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    brand VARCHAR(50) NOT NULL,
    socket VARCHAR(30) NOT NULL,
    cores INT NOT NULL CHECK (cores > 0),
    threads INT NOT NULL CHECK (threads > 0),
    base_clock_ghz NUMERIC(4,2) CHECK (base_clock_ghz > 0),
    boost_clock_ghz NUMERIC(4,2) CHECK (boost_clock_ghz > 0),
    tdp_w INT NOT NULL CHECK (tdp_w > 0),
    supported_ram_type VARCHAR(50) NOT NULL,
    has_igpu BOOLEAN NOT NULL,
    price_vnd BIGINT NOT NULL CHECK (price_vnd >= 0),
    source_ref TEXT NOT NULL,
    collected_at DATE NOT NULL
);

-- 2. Bảng Mainboard
CREATE TABLE motherboards (
    mb_id VARCHAR(20) PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    brand VARCHAR(50) NOT NULL,
    socket VARCHAR(30) NOT NULL,
    chipset VARCHAR(30) NOT NULL,
    form_factor VARCHAR(20) NOT NULL,
    ram_type VARCHAR(20) NOT NULL,
    ram_slots INT NOT NULL CHECK (ram_slots > 0),
    max_ram_gb INT NOT NULL CHECK (max_ram_gb > 0),
    m2_slots INT NOT NULL CHECK (m2_slots >= 0),
    price_vnd BIGINT NOT NULL CHECK (price_vnd >= 0),
    source_ref TEXT NOT NULL,
    collected_at DATE NOT NULL
);

-- 3. Bảng RAM
CREATE TABLE rams (
    ram_id VARCHAR(20) PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    brand VARCHAR(50) NOT NULL,
    ram_type VARCHAR(20) NOT NULL,
    capacity_gb INT NOT NULL CHECK (capacity_gb > 0),
    modules VARCHAR(30) NOT NULL,
    speed_mhz INT NOT NULL CHECK (speed_mhz > 0),
    price_vnd BIGINT NOT NULL CHECK (price_vnd >= 0),
    source_ref TEXT NOT NULL,
    collected_at DATE NOT NULL
);

-- 4. Bảng GPU
CREATE TABLE gpus (
    gpu_id VARCHAR(20) PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    chip_brand VARCHAR(30) NOT NULL,
    vram_gb INT NOT NULL CHECK (vram_gb > 0),
    length_mm NUMERIC(6,1) NOT NULL CHECK (length_mm > 0),
    tdp_w INT NOT NULL CHECK (tdp_w > 0),
    recommended_psu_w INT NOT NULL CHECK (recommended_psu_w > 0),
    power_connectors VARCHAR(100) NOT NULL,
    price_vnd BIGINT NOT NULL CHECK (price_vnd >= 0),
    source_ref TEXT NOT NULL,
    collected_at DATE NOT NULL
);

-- 5. Bảng SSD
CREATE TABLE ssds (
    ssd_id VARCHAR(20) PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    brand VARCHAR(50) NOT NULL,
    interface_type VARCHAR(50) NOT NULL,
    form_factor VARCHAR(30) NOT NULL,
    capacity_gb INT NOT NULL CHECK (capacity_gb > 0),
    price_vnd BIGINT NOT NULL CHECK (price_vnd >= 0),
    source_ref TEXT NOT NULL,
    collected_at DATE NOT NULL
);

-- 6. Bảng PSU (Nguồn máy tính)
CREATE TABLE psus (
    psu_id VARCHAR(20) PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    brand VARCHAR(50) NOT NULL,
    wattage_w INT NOT NULL CHECK (wattage_w > 0),
    efficiency_rating VARCHAR(50) NOT NULL,
    form_factor VARCHAR(20) NOT NULL,
    pcie_8pin_count INT NOT NULL CHECK (pcie_8pin_count >= 0),
    has_12vhpwr BOOLEAN NOT NULL,
    price_vnd BIGINT NOT NULL CHECK (price_vnd >= 0),
    source_ref TEXT NOT NULL,
    collected_at DATE NOT NULL
);

-- 7. Bảng Case (Vỏ máy tính) - max_cooler_height_mm cho phép NULL để kiểm soát thiếu dữ liệu
CREATE TABLE cases (
    case_id VARCHAR(20) PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    brand VARCHAR(50) NOT NULL,
    supported_form_factors VARCHAR(100) NOT NULL,
    max_gpu_length_mm NUMERIC(6,1) NOT NULL CHECK (max_gpu_length_mm > 0),
    max_cooler_height_mm NUMERIC(6,1) CHECK (max_cooler_height_mm IS NULL OR max_cooler_height_mm > 0),
    supported_radiator_mm VARCHAR(100),
    included_fans INT NOT NULL CHECK (included_fans >= 0),
    price_vnd BIGINT NOT NULL CHECK (price_vnd >= 0),
    source_ref TEXT NOT NULL,
    collected_at DATE NOT NULL
);

-- 8. Bảng Coolers (Tản nhiệt khí / AIO)
CREATE TABLE coolers (
    cooler_id VARCHAR(20) PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    brand VARCHAR(50) NOT NULL,
    cooler_type VARCHAR(20) NOT NULL CHECK (cooler_type IN ('Air', 'AIO')),
    supported_sockets VARCHAR(150) NOT NULL,
    height_mm NUMERIC(6,1) CHECK (height_mm IS NULL OR height_mm > 0),
    radiator_mm INT CHECK (radiator_mm IS NULL OR radiator_mm > 0),
    max_tdp_w INT NOT NULL CHECK (max_tdp_w > 0),
    price_vnd BIGINT NOT NULL CHECK (price_vnd >= 0),
    source_ref TEXT NOT NULL,
    collected_at DATE NOT NULL
);

-- 9. Bảng Quy tắc tương thích
CREATE TABLE compatibility_rules (
    rule_id VARCHAR(20) PRIMARY KEY,
    pair_type VARCHAR(50) NOT NULL UNIQUE,
    rule_name VARCHAR(150) NOT NULL,
    condition_desc TEXT NOT NULL,
    fail_message TEXT NOT NULL,
    missing_data_message TEXT NOT NULL
);

-- 10. Bảng Hướng dẫn tản nhiệt & lắp ráp
CREATE TABLE cooling_assembly_guides (
    guide_id VARCHAR(20) PRIMARY KEY,
    topic VARCHAR(50) NOT NULL,
    title VARCHAR(200) NOT NULL,
    content TEXT NOT NULL,
    safety_warning TEXT NOT NULL,
    source_ref TEXT NOT NULL
);

-- 11. Bảng Hướng dẫn chẩn đoán lỗi trước HĐH (6 bước)
CREATE TABLE troubleshooting_guides (
    symptom_id VARCHAR(20) PRIMARY KEY,
    symptom_code VARCHAR(30) NOT NULL UNIQUE,
    symptom_name VARCHAR(200) NOT NULL,
    possible_causes TEXT NOT NULL,
    step_1 TEXT NOT NULL,
    step_2 TEXT NOT NULL,
    step_3 TEXT NOT NULL,
    step_4 TEXT NOT NULL,
    step_5 TEXT NOT NULL,
    step_6 TEXT NOT NULL,
    safety_warning TEXT NOT NULL,
    source_ref TEXT NOT NULL
);

-- Chỉ mục hỗ trợ tìm kiếm và lọc nhanh
CREATE INDEX idx_cpus_socket_price ON cpus(socket, price_vnd);
CREATE INDEX idx_mb_socket_ram_price ON motherboards(socket, ram_type, price_vnd);
CREATE INDEX idx_rams_type_price ON rams(ram_type, price_vnd);
CREATE INDEX idx_gpus_price ON gpus(price_vnd);
CREATE INDEX idx_psus_wattage_price ON psus(wattage_w, price_vnd);
CREATE INDEX idx_cases_price ON cases(price_vnd);
CREATE INDEX idx_coolers_type_price ON coolers(cooler_type, price_vnd);