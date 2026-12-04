from decimal import Decimal, InvalidOperation

import psycopg

from database import connect


def show_books(connection):
    books = connection.execute("""
        SELECT book_id, title, author_name, price, stock
        FROM book_catalog
        ORDER BY book_id
    """).fetchall()

    print("\nКаталог книг")
    for book_id, title, author, price, stock in books:
        print(f"{book_id}. {title} | {author} | {price:.2f} грн | {stock} шт.")

    print(f"Усього книг: {len(books)}")


def add_book(connection):
    print("\nАвтори")
    for author_id, name in connection.execute("""
        SELECT author_id, CONCAT(first_name, ' ', last_name)
        FROM authors
        ORDER BY author_id
    """):
        print(f"{author_id}. {name}")

    print("\nКатегорії")
    for category_id, name in connection.execute("""
        SELECT category_id, name
        FROM categories
        ORDER BY category_id
    """):
        print(f"{category_id}. {name}")

    title = input("\nНазва книги: ").strip()
    isbn = input("ISBN (13 цифр): ").strip()
    price = Decimal(input("Ціна: ").strip().replace(",", "."))
    stock = int(input("Кількість примірників: "))
    author_id = int(input("ID автора: "))
    category_id = int(input("ID категорії: "))

    if not 1 <= len(title) <= 200:
        raise ValueError("Назва має містити від 1 до 200 символів.")
    if len(isbn) != 13 or not isbn.isascii() or not isbn.isdigit():
        raise ValueError("ISBN має містити рівно 13 цифр.")
    if not price.is_finite() or price < 0:
        raise ValueError("Вкажи невід’ємну ціну.")
    if stock < 0:
        raise ValueError("Залишок має бути невід’ємним.")

    book_id, = connection.execute("""
        INSERT INTO books (title, isbn, price, stock, author_id, category_id)
        VALUES (%s, %s, %s, %s, %s, %s)
        RETURNING book_id
    """, (title, isbn, price, stock, author_id, category_id)).fetchone()

    return book_id

def update_book(connection):
    book_id = int(input("ID книги: "))

    book = connection.execute("""
        SELECT title, price, stock
        FROM books
        WHERE book_id = %s
    """, (book_id,)).fetchone()

    if book is None:
        raise ValueError(f"Книгу з ID {book_id} не знайдено.")

    title, current_price, current_stock = book
    print(f"{title} | {current_price:.2f} грн | {current_stock} шт.")

    price = Decimal(input("Нова ціна: ").strip().replace(",", "."))
    stock = int(input("Новий залишок: "))

    if not price.is_finite() or price < 0:
        raise ValueError("Вкажи невід’ємну ціну.")
    if stock < 0:
        raise ValueError("Залишок має бути невід’ємним.")

    updated_book = connection.execute("""
        UPDATE books
        SET price = %s, stock = %s
        WHERE book_id = %s
        RETURNING title, price, stock
    """, (price, stock, book_id)).fetchone()

    if updated_book is None:
        raise ValueError(f"Книгу з ID {book_id} не знайдено.")

    return updated_book

def delete_book(connection):
    book_id = int(input("ID книги для видалення: "))

    book = connection.execute("""
        SELECT title FROM books WHERE book_id = %s
    """, (book_id,)).fetchone()

    if book is None:
        raise ValueError(f"Книгу з ID {book_id} не знайдено.")

    title = book[0]
    answer = input(f"Видалити «{title}»? Введи «так» для підтвердження: ")
    if answer.strip().casefold() != "так":
        return None

    deleted_book = connection.execute("""
        DELETE FROM books
        WHERE book_id = %s
        RETURNING title
    """, (book_id,)).fetchone()

    if deleted_book is None:
        raise ValueError(f"Книгу з ID {book_id} не знайдено.")

    return deleted_book[0]

def main():
    while True:
        print("\n1. Показати каталог")
        print("2. Додати книгу")
        print("3. Змінити ціну та залишок")
        print("4. Видалити книгу")
        print("0. Вийти")
        choice = input("Обери дію: ").strip()

        if choice == "0":
            break
        if choice not in ("1", "2", "3", "4"):
            print("Обери 1, 2, 3, 4 або 0.")
            continue

        try:
            with connect() as connection:
                if choice == "1":
                    show_books(connection)
                elif choice == "2":
                    book_id = add_book(connection)
                elif choice == "3":
                    title, price, stock = update_book(connection)
                else:
                    deleted_title = delete_book(connection)

            if choice == "2":
                print(f"Книгу додано. ID: {book_id}")
            elif choice == "3":
                print(f"Збережено: {title} | {price:.2f} грн | {stock} шт.")
            elif choice == "4":
                if deleted_title is None:
                    print("Видалення скасовано.")
                else:
                    print(f"Видалено: {deleted_title}")

        except KeyError:
            print("Спочатку задай BOOKSTORE_DB_PASSWORD у PowerShell.")
            return
        except InvalidOperation:
            print("Введи ціну числом, наприклад 250 або 250,50.")
        except ValueError as error:
            print(f"Перевір введені дані. {error}")
        except psycopg.errors.UniqueViolation:
            print("Книга з таким ISBN уже є.")
        except psycopg.errors.ForeignKeyViolation:
            if choice == "4":
                print("Цю книгу не можна видалити, бо вона є в замовленнях.")
            else:
                print("Обери ID автора й категорії з показаних списків.")
        except psycopg.Error as error:
            print(f"Помилка PostgreSQL: {error}")


if __name__ == "__main__":
    main()