-- Функція записує поточний час у рядок книги перед збереженням.
CREATE OR REPLACE FUNCTION set_book_updated_at()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    NEW.updated_at := clock_timestamp();
    RETURN NEW;
END;
$$;

-- Тригер викликає функцію для кожного оновленого рядка.
CREATE OR REPLACE TRIGGER trg_books_updated_at
BEFORE UPDATE ON books
FOR EACH ROW
EXECUTE FUNCTION set_book_updated_at();

-- Забороняє зберігати замовлення без позицій зі статусом completed.
CREATE OR REPLACE FUNCTION check_completed_order_items()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    IF NEW.status = 'completed' AND NOT EXISTS (
        SELECT 1
        FROM order_items
        WHERE order_id = NEW.order_id
    ) THEN
        RAISE EXCEPTION USING
            ERRCODE = '23514',
            MESSAGE = 'Замовлення без позицій не можна позначити як виконане';
    END IF;

    RETURN NEW;
END;
$$;

CREATE OR REPLACE TRIGGER trg_orders_require_items
BEFORE INSERT OR UPDATE OF status ON orders
FOR EACH ROW
EXECUTE FUNCTION check_completed_order_items();