-- Представлення 1. Каталог книг з авторами та категоріями.
CREATE OR REPLACE VIEW book_catalog AS
SELECT
    b.book_id,
    b.title,
    b.isbn,
    CONCAT(a.first_name, ' ', a.last_name) AS author_name,
    c.name AS category_name,
    b.price,
    b.stock
FROM books AS b
JOIN authors AS a ON a.author_id = b.author_id
JOIN categories AS c ON c.category_id = b.category_id;

-- Представлення 2. Покупець, статус і підсумкова сума замовлення.
CREATE OR REPLACE VIEW order_summary AS
SELECT
    o.order_id,
    c.full_name AS customer_name,
    o.order_date,
    o.status,
    COALESCE(SUM(oi.quantity * oi.unit_price), 0.00) AS order_total
FROM orders AS o
JOIN customers AS c ON c.customer_id = o.customer_id
LEFT JOIN order_items AS oi ON oi.order_id = o.order_id
GROUP BY o.order_id, c.full_name, o.order_date, o.status;