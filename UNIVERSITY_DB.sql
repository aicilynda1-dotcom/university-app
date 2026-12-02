CREATE TABLE departments (
    department_id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    description TEXT
);

CREATE TABLE admins (
    admin_id SERIAL PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    password_hash TEXT NOT NULL
);

CREATE TABLE announcements (
    announcement_id SERIAL PRIMARY KEY,
    title VARCHAR(200) NOT NULL,
    content TEXT NOT NULL,
    department_id INTEGER REFERENCES departments(department_id)
        ON DELETE SET NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
INSERT INTO departments (department_id, name, description)
VALUES
(1, 'Computer Science', 'information about the computer science department.'),
(2, 'Mathematics', 'information about the mathematics department.'),
(3, 'Physics', 'information about the physics department.'),
(4, 'Biology', 'information about the biology department.');
INSERT INTO announcements (announcement_id, title, content, department_id)
VALUES
(
    1,
    'Welcome to the University',
    'Stay informed about university news and events.',
    NULL
),
(
    2,
    'Upcoming Exams',
    'Check the university announcements for exam information',
    2
);
SELECT setval(
    pg_get_serial_sequence('departments', 'department_id'),
    (SELECT MAX(department_id) FROM departments)
);

SELECT setval(
    pg_get_serial_sequence('announcements', 'announcement_id'),
    (SELECT MAX(announcement_id) FROM announcements)
);
