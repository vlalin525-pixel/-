-- Пользователи и роли (ЛР 19). Пароли хранятся хешем SHA-256.
-- admin / admin123 (роль admin), client1 / client123 (роль client).

CREATE TABLE users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    login         TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role          TEXT NOT NULL
);

INSERT INTO users (login, password_hash, role) VALUES
    ('admin',   '240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9', 'admin'),
    ('client1', '186474c1f2c2f735a54c2cf82ee8e87f2a5cd30940e280029363fecedfc5328c', 'client');
