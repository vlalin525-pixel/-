-- Схема базы данных информационной системы кофейни (SQLite).
-- Классы из ЛР 9 -> таблицы. Связь «1 ко многим» -> внешний ключ (FK) в таблице «многие».
-- Связь «многие ко многим» (ПозицияМеню — Продукт) -> промежуточная таблица menu_item_products.

CREATE TABLE clients (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    fio   TEXT NOT NULL,
    phone TEXT NOT NULL
);

CREATE TABLE employees (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    fio      TEXT NOT NULL,
    position TEXT NOT NULL
);

CREATE TABLE menu_items (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    name  TEXT NOT NULL,
    size  TEXT NOT NULL,
    price REAL NOT NULL
);

CREATE TABLE products (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    name  TEXT NOT NULL,
    stock REAL NOT NULL
);

CREATE TABLE orders (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id   INTEGER NOT NULL,
    employee_id INTEGER,
    order_date  TEXT NOT NULL,
    total_sum   REAL NOT NULL,
    status      TEXT NOT NULL,
    FOREIGN KEY (client_id)   REFERENCES clients(id),
    FOREIGN KEY (employee_id) REFERENCES employees(id)
);

CREATE TABLE order_items (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id     INTEGER NOT NULL,
    menu_item_id INTEGER NOT NULL,
    quantity     INTEGER NOT NULL,
    notes        TEXT,
    FOREIGN KEY (order_id)     REFERENCES orders(id) ON DELETE CASCADE,
    FOREIGN KEY (menu_item_id) REFERENCES menu_items(id)
);

CREATE TABLE menu_item_products (
    menu_item_id INTEGER NOT NULL,
    product_id   INTEGER NOT NULL,
    PRIMARY KEY (menu_item_id, product_id),
    FOREIGN KEY (menu_item_id) REFERENCES menu_items(id),
    FOREIGN KEY (product_id)   REFERENCES products(id)
);
