-- Запит 1. Книги в наявності, від найбільшого залишку до найменшого.
SELECT title, price, stock
FROM books
WHERE stock > 0
ORDER BY stock DESC, title ASC;

-- Запит 2. Каталог книг з іменами авторів і назвами категорій.
SELECT
    b.title AS book_title,
    CONCAT(a.first_name, ' ', a.last_name) AS author_name,
    c.name AS category_name,
    b.price
FROM books AS b
JOIN authors AS a ON b.author_id = a.author_id
JOIN categories AS c ON b.category_id = c.category_id
ORDER BY b.title;

-- Запит 3. Кількість найменувань книг у кожній категорії.
SELECT
    c.name AS category_name,
    COUNT(b.book_id) AS book_count
FROM categories AS c
LEFT JOIN books AS b ON b.category_id = c.category_id
GROUP BY c.category_id, c.name
ORDER BY book_count DESC, category_name ASC;

-- Запит 4. Книги, ціна яких вища за середню ціну в каталозі.
SELECT title, price
FROM books
WHERE price > (
    SELECT AVG(price)
    FROM books
)
ORDER BY price DESC, title ASC;

-- Запит 5. Сума кожного замовлення з іменем покупця.
SELECT
    o.order_id,
    c.full_name AS customer_name,
    o.status,
    COALESCE(SUM(oi.quantity * oi.unit_price), 0.00) AS order_total
FROM orders AS o
JOIN customers AS c ON c.customer_id = o.customer_id
LEFT JOIN order_items AS oi ON oi.order_id = o.order_id
GROUP BY o.order_id, c.full_name, o.status
ORDER BY o.order_id;

-- Аналітичний запит 1. Виторг за категоріями з виконаних замовлень.
SELECT
    c.name AS category_name,
    SUM(oi.quantity) AS copies_sold,
    SUM(oi.quantity * oi.unit_price) AS revenue
FROM order_items AS oi
JOIN orders AS o ON o.order_id = oi.order_id
JOIN books AS b ON b.book_id = oi.book_id
JOIN categories AS c ON c.category_id = b.category_id
WHERE o.status = 'completed'
GROUP BY c.category_id, c.name
ORDER BY revenue DESC, c.name ASC;

-- Аналітичний запит 2. П'ять книг із найбільшою кількістю продажів.
SELECT
    b.title AS book_title,
    SUM(oi.quantity) AS copies_sold
FROM order_items AS oi
JOIN books AS b ON b.book_id = oi.book_id
JOIN orders AS o ON o.order_id = oi.order_id
WHERE o.status = 'completed'
GROUP BY b.book_id, b.title
ORDER BY copies_sold DESC, b.title ASC, b.book_id ASC
LIMIT 5;

-- Аналітичний запит 3. Середній чек виконаних замовлень.
WITH order_totals AS (
    SELECT
        o.order_id,
        SUM(oi.quantity * oi.unit_price) AS order_total
    FROM orders AS o
    JOIN order_items AS oi ON oi.order_id = o.order_id
    WHERE o.status = 'completed'
    GROUP BY o.order_id
)
SELECT
    COUNT(*) AS completed_orders,
    SUM(order_total) AS total_revenue,
    ROUND(AVG(order_total), 2) AS average_check
FROM order_totals;