-- Тестовые данные (ЛР 14, задание 2).

INSERT INTO clients (fio, phone) VALUES
    ('Смирнова Анна', '+7 900 123-45-67'),
    ('Козлов Игорь',  '+7 900 444-55-66'),
    ('Орлова Мария',  '+7 900 777-88-99');

INSERT INTO employees (fio, position) VALUES
    ('Петров Дмитрий',  'бариста'),
    ('Соколова Марина', 'администратор');

INSERT INTO menu_items (name, size, price) VALUES
    ('Капучино', '300 мл', 250.00),
    ('Латте',    '400 мл', 290.00),
    ('Американо','250 мл', 180.00),
    ('Круассан', '1 шт',   150.00);

INSERT INTO products (name, stock) VALUES
    ('Зёрна кофе, г',      5000),
    ('Молоко, мл',        20000),
    ('Овсяное молоко, мл', 6000),
    ('Круассаны, шт',        24);

INSERT INTO menu_item_products (menu_item_id, product_id) VALUES
    (1, 1), (1, 2),
    (2, 1), (2, 2),
    (3, 1),
    (4, 4);

INSERT INTO orders (client_id, employee_id, order_date, total_sum, status) VALUES
    (1, 1, '2026-11-30 08:40', 500.00, 'Оформлен'),
    (2, 1, '2026-11-30 09:15', 440.00, 'Выдан');

INSERT INTO order_items (order_id, menu_item_id, quantity, notes) VALUES
    (1, 1, 2, 'овсяное молоко'),
    (2, 2, 1, NULL),
    (2, 4, 1, NULL);
