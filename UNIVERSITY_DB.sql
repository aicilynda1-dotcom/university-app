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
(1, 'Computer Science', 'The Department of Computer Science focuses on the study of programming, software development, databases, artificial intelligence, and computer system'),
(2, 'Mathematics', 'The Department of Mathematics focuses on numbers, algebra, geometry, statistics, and mathematical analysis. It helps students develop logical thinking and problem-solving abilities.'),
(3, 'Physics', 'The Department of Physics focuses on studying matter, energy, motion, and the laws of nature. It develops students' scientific knowledge, analytical thinking, and problem-solving skills.'),
(4, 'Biology', 'The Department of Biology focuses on the study of living organisms, their environment, and biological processes');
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
