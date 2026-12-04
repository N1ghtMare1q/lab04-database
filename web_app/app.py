from decimal import Decimal, InvalidOperation

from flask import Flask, redirect, render_template, request, url_for, abort
from psycopg import errors
from psycopg.rows import dict_row

from console_app.database import connect

app = Flask(__name__)


@app.get("/")
def catalog():
    with connect() as connection:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute("""
                SELECT book_id, title, author_name, category_name, price, stock
                FROM book_catalog
                ORDER BY book_id
            """)
            books = cursor.fetchall()

    return render_template("catalog.html", books=books)

@app.route("/books/new", methods=["GET", "POST"])
def create_book():
    form = request.form
    error = None

    if request.method == "POST":
        try:
            title = form.get("title", "").strip()
            isbn = form.get("isbn", "").strip()
            price = Decimal(form.get("price", "").strip().replace(",", "."))
            stock = int(form.get("stock", ""))
            author_id = int(form.get("author_id", ""))
            category_id = int(form.get("category_id", ""))

            if not 1 <= len(title) <= 200:
                raise ValueError("Назва має містити від 1 до 200 символів.")
            if len(isbn) != 13 or not isbn.isascii() or not isbn.isdigit():
                raise ValueError("ISBN має містити рівно 13 цифр.")
            if not price.is_finite() or not 0 <= price <= Decimal("99999999.99"):
                raise ValueError("Вкажи ціну від 0 до 99 999 999,99 грн.")
            if not 0 <= stock <= 2147483647:
                raise ValueError("Вкажи невід’ємний залишок у межах типу INTEGER.")
            if not all(1 <= value <= 2147483647 for value in (author_id, category_id)):
                raise ValueError("Обери автора й категорію зі списків.")

            with connect() as connection:
                connection.execute("""
                    INSERT INTO books (title, isbn, price, stock, author_id, category_id)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (title, isbn, price, stock, author_id, category_id))

            return redirect(url_for("catalog"), code=303)

        except InvalidOperation:
            error = "Введи ціну числом, наприклад 250 або 250,50."
        except ValueError as exc:
            error = str(exc)
        except errors.UniqueViolation:
            error = "Книга з таким ISBN уже є."
        except errors.ForeignKeyViolation:
            error = "Обери наявного автора й категорію."

    with connect() as connection:
        authors = connection.execute("""
            SELECT author_id, CONCAT(first_name, ' ', last_name)
            FROM authors
            ORDER BY last_name, first_name
        """).fetchall()
        categories = connection.execute("""
            SELECT category_id, name
            FROM categories
            ORDER BY name
        """).fetchall()

    return render_template(
        "book_form.html", authors=authors, categories=categories,
        form=form, error=error,
    ), 400 if error else 200

@app.route("/books/<int:book_id>/edit", methods=["GET", "POST"])
def edit_book(book_id):
    with connect() as connection:
        book = connection.execute("""
            SELECT title, price, stock
            FROM books
            WHERE book_id = %s
        """, (book_id,)).fetchone()

    if book is None:
        abort(404)

    title, current_price, current_stock = book
    price_input = str(current_price)
    stock_input = str(current_stock)
    error = None

    if request.method == "POST":
        price_input = request.form.get("price", "").strip()
        stock_input = request.form.get("stock", "").strip()

        try:
            price = Decimal(price_input.replace(",", "."))
            stock = int(stock_input)

            if not price.is_finite() or not 0 <= price <= Decimal("99999999.99"):
                raise ValueError("Вкажи ціну від 0 до 99 999 999,99 грн.")
            if not 0 <= stock <= 2147483647:
                raise ValueError("Вкажи залишок від 0 до 2 147 483 647.")
        except InvalidOperation:
            error = "Введи ціну числом, наприклад 275 або 275,50."
        except ValueError as exc:
            error = (
                str(exc) if str(exc).startswith("Вкажи")
                else "Введи залишок цілим числом."
            )

        if error is None:
            with connect() as connection:
                result = connection.execute("""
                    UPDATE books
                    SET price = %s, stock = %s
                    WHERE book_id = %s
                """, (price, stock, book_id))
                if result.rowcount == 0:
                    abort(404)

            return redirect(url_for("catalog"), code=303)

    return render_template(
        "edit_book.html",
        book_id=book_id,
        title=title,
        price=price_input,
        stock=stock_input,
        error=error,
    ), (400 if error else 200)

@app.route("/books/<int:book_id>/delete", methods=["GET", "POST"])
def delete_book(book_id):
    with connect() as connection:
        book = connection.execute(
            "SELECT title FROM books WHERE book_id = %s",
            (book_id,),
        ).fetchone()

    if book is None:
        abort(404)

    title = book[0]
    if request.method == "POST":
        try:
            with connect() as connection:
                result = connection.execute(
                    "DELETE FROM books WHERE book_id = %s",
                    (book_id,),
                )
                if result.rowcount == 0:
                    abort(404)
        except errors.ForeignKeyViolation:
            return render_template(
                "delete_book.html",
                book_id=book_id,
                title=title,
                error="Цю книгу не можна видалити, бо вона є в замовленнях.",
            ), 409

        return redirect(url_for("catalog"), code=303)

    return render_template("delete_book.html", book_id=book_id, title=title)