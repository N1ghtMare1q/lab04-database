-- Процедура 1. Створити замовлення з однією позицією.
CREATE OR REPLACE PROCEDURE create_order_with_book(
    p_customer_id INTEGER,
    p_book_id INTEGER,
    p_quantity INTEGER
)
LANGUAGE plpgsql
AS $$
DECLARE
    v_order_id INTEGER;
    v_price NUMERIC(10, 2);
    v_stock INTEGER;
BEGIN
    IF p_quantity IS NULL OR p_quantity <= 0 THEN
        RAISE EXCEPTION 'Кількість примірників має бути більшою за нуль';
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM customers WHERE customer_id = p_customer_id
    ) THEN
        RAISE EXCEPTION 'Покупця з ID % не знайдено', p_customer_id;
    END IF;

    SELECT price, stock
    INTO v_price, v_stock
    FROM books
    WHERE book_id = p_book_id
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Книгу з ID % не знайдено', p_book_id;
    END IF;

    IF v_stock < p_quantity THEN
        RAISE EXCEPTION 'Недостатньо примірників. У наявності %, замовлено %',
            v_stock, p_quantity;
    END IF;

    INSERT INTO orders (customer_id, status)
    VALUES (p_customer_id, 'pending')
    RETURNING order_id INTO v_order_id;

    INSERT INTO order_items (order_id, book_id, quantity, unit_price)
    VALUES (v_order_id, p_book_id, p_quantity, v_price);

    UPDATE books
    SET stock = stock - p_quantity
    WHERE book_id = p_book_id;
END;
$$;

-- Процедура 2. Додати книгу до відкритого замовлення.
CREATE OR REPLACE PROCEDURE add_book_to_order(
    p_order_id INTEGER,
    p_book_id INTEGER,
    p_quantity INTEGER
)
LANGUAGE plpgsql
AS $$
DECLARE
    v_status VARCHAR(20);
    v_price NUMERIC(10, 2);
    v_stock INTEGER;
BEGIN
    IF p_quantity IS NULL OR p_quantity <= 0 THEN
        RAISE EXCEPTION 'Кількість примірників має бути більшою за нуль';
    END IF;

    SELECT status
    INTO v_status
    FROM orders
    WHERE order_id = p_order_id
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Замовлення з ID % не знайдено', p_order_id;
    END IF;

    IF v_status <> 'pending' THEN
        RAISE EXCEPTION 'Книги можна додавати лише до відкритого замовлення';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM order_items
        WHERE order_id = p_order_id AND book_id = p_book_id
    ) THEN
        RAISE EXCEPTION 'Книга з ID % уже є в замовленні', p_book_id;
    END IF;

    SELECT price, stock
    INTO v_price, v_stock
    FROM books
    WHERE book_id = p_book_id
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Книгу з ID % не знайдено', p_book_id;
    END IF;

    IF v_stock < p_quantity THEN
        RAISE EXCEPTION 'Недостатньо примірників. У наявності %, замовлено %',
            v_stock, p_quantity;
    END IF;

    INSERT INTO order_items (order_id, book_id, quantity, unit_price)
    VALUES (p_order_id, p_book_id, p_quantity, v_price);

    UPDATE books
    SET stock = stock - p_quantity
    WHERE book_id = p_book_id;
END;
$$;

-- Процедура 3. Завершити відкрите замовлення з позиціями.
CREATE OR REPLACE PROCEDURE complete_order(p_order_id INTEGER)
LANGUAGE plpgsql
AS $$
DECLARE
    v_status VARCHAR(20);
BEGIN
    SELECT status
    INTO v_status
    FROM orders
    WHERE order_id = p_order_id
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Замовлення з ID % не знайдено', p_order_id;
    END IF;

    IF v_status <> 'pending' THEN
        RAISE EXCEPTION 'Завершити можна лише відкрите замовлення';
    END IF;

    IF NOT EXISTS (
        SELECT 1
        FROM order_items
        WHERE order_id = p_order_id
    ) THEN
        RAISE EXCEPTION 'Замовлення без позицій завершити неможливо';
    END IF;

    UPDATE orders
    SET status = 'completed'
    WHERE order_id = p_order_id;
END;
$$;