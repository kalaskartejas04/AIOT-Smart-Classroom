-- ================================================================
-- AIoT Smart Classroom Parent Communication Assistant
-- Relational Database Schema (PostgreSQL / SQLite Compatible)
-- ================================================================

-- 1. Students Table
CREATE TABLE IF NOT EXISTS students (
    student_id SERIAL PRIMARY KEY,
    roll_number INTEGER NOT NULL,
    student_name VARCHAR(100) NOT NULL,
    class_name VARCHAR(50) DEFAULT 'TE' NOT NULL,
    division VARCHAR(10) DEFAULT 'A' NOT NULL,
    parent_name VARCHAR(100) NOT NULL,
    parent_phone VARCHAR(20) NOT NULL,
    preferred_language VARCHAR(20) DEFAULT 'English' NOT NULL,
    active_status BOOLEAN DEFAULT TRUE NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_students_roll ON students(roll_number);

-- 2. Teachers Table (Strict Phone Security: Madhuri Desai Mam)
CREATE TABLE IF NOT EXISTS teachers (
    teacher_id SERIAL PRIMARY KEY,
    teacher_name VARCHAR(100) DEFAULT 'Madhuri Desai Mam' NOT NULL,
    phone_number VARCHAR(20) NOT NULL,
    subject VARCHAR(100) DEFAULT 'Computer Science & IoT' NOT NULL,
    class_name VARCHAR(50) DEFAULT 'TE' NOT NULL,
    division VARCHAR(10) DEFAULT 'A' NOT NULL
);

-- 3. Parent Contacts Table
CREATE TABLE IF NOT EXISTS parent_contacts (
    contact_id SERIAL PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(student_id) ON DELETE CASCADE,
    parent_name VARCHAR(100) NOT NULL,
    phone_number VARCHAR(20) NOT NULL,
    relation VARCHAR(50) DEFAULT 'Parent' NOT NULL,
    is_primary BOOLEAN DEFAULT TRUE NOT NULL
);

-- 4. Attendance Records
CREATE TABLE IF NOT EXISTS attendance (
    attendance_id SERIAL PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(student_id) ON DELETE CASCADE,
    date DATE NOT NULL,
    status VARCHAR(20) DEFAULT 'PRESENT' NOT NULL,
    marked_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    marked_by VARCHAR(50) DEFAULT 'TEACHER_DASHBOARD' NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_attendance_date ON attendance(date);

-- 5. Outbound Calls (Exact 10 Call Statuses)
CREATE TABLE IF NOT EXISTS calls (
    call_id VARCHAR(36) PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(student_id) ON DELETE CASCADE,
    parent_phone VARCHAR(20) NOT NULL,
    language VARCHAR(20) DEFAULT 'English' NOT NULL,
    call_status VARCHAR(50) DEFAULT 'NOT_CALLED' NOT NULL,
    started_at TIMESTAMP WITH TIME ZONE,
    answered_at TIMESTAMP WITH TIME ZONE,
    ended_at TIMESTAMP WITH TIME ZONE,
    duration INTEGER DEFAULT 0 NOT NULL,
    retry_count INTEGER DEFAULT 0 NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_calls_status ON calls(call_status);

-- 6. Call Transcripts
CREATE TABLE IF NOT EXISTS call_transcripts (
    transcript_id SERIAL PRIMARY KEY,
    call_id VARCHAR(36) NOT NULL REFERENCES calls(call_id) ON DELETE CASCADE,
    speaker VARCHAR(20) NOT NULL,
    text TEXT NOT NULL,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL
);

-- 7. Absence Reasons (Verbatim Original + English AI Summary)
CREATE TABLE IF NOT EXISTS absence_reasons (
    reason_id SERIAL PRIMARY KEY,
    call_id VARCHAR(36) UNIQUE NOT NULL REFERENCES calls(call_id) ON DELETE CASCADE,
    reason_status VARCHAR(20) DEFAULT 'NOT_PROVIDED' NOT NULL,
    category VARCHAR(50),
    original_parent_response TEXT,
    original_language VARCHAR(20),
    AI_summary TEXT,
    confidence FLOAT DEFAULT 1.0 NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL
);

-- 8. Teacher Escalation Transfers
CREATE TABLE IF NOT EXISTS teacher_transfers (
    transfer_id SERIAL PRIMARY KEY,
    call_id VARCHAR(36) NOT NULL REFERENCES calls(call_id) ON DELETE CASCADE,
    teacher_id INTEGER NOT NULL REFERENCES teachers(teacher_id) ON DELETE CASCADE,
    requested_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    transfer_status VARCHAR(30) DEFAULT 'PENDING' NOT NULL,
    connected_at TIMESTAMP WITH TIME ZONE
);

-- 9. IoT Devices (ESP32-S3 Hardware State & Virtual OLED Mirror)
CREATE TABLE IF NOT EXISTS iot_devices (
    device_id VARCHAR(50) PRIMARY KEY,
    status VARCHAR(30) DEFAULT 'READY' NOT NULL,
    wifi_status VARCHAR(20) DEFAULT 'CONNECTED' NOT NULL,
    ip_address VARCHAR(50) DEFAULT '192.168.1.105' NOT NULL,
    last_seen TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    current_operation VARCHAR(100) DEFAULT 'Idle / Ready' NOT NULL,
    device_health VARCHAR(20) DEFAULT 'NORMAL' NOT NULL,
    oled_line1 VARCHAR(50) DEFAULT 'AIoT CLASSROOM',
    oled_line2 VARCHAR(50) DEFAULT 'ASSISTANT',
    oled_line3 VARCHAR(50) DEFAULT 'Status: READY',
    oled_line4 VARCHAR(50) DEFAULT 'Wi-Fi: Connected'
);

-- 10. Audit Logs
CREATE TABLE IF NOT EXISTS audit_logs (
    log_id SERIAL PRIMARY KEY,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    actor VARCHAR(100) DEFAULT 'System' NOT NULL,
    action VARCHAR(100) NOT NULL,
    details TEXT
);
