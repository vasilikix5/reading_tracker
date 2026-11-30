import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox

from database import get_connection
from library import (
    BG, DARK, GREY, STATUSES,
    make_button, make_tree, book_status_dialog,
    normalize_progress
)


def _link_book(conn, user_id, book_id, pages, status, rating):


    exists = conn.execute(
        "SELECT 1 FROM user_books WHERE user_id = ? AND book_id = ?",
        (user_id, book_id)
    ).fetchone()

    if exists:
        return "duplicate"

    status, current_page = normalize_progress(status, 0, pages)

    conn.execute("""
        INSERT INTO user_books
            (user_id, book_id, status, rating, current_page)
        VALUES (?, ?, ?, ?, ?)
    """, (user_id, book_id, status, rating, current_page))

    return "ok"


def add_book_for_user(user_id, title, author, genre, pages, status, rating):
 
    conn = get_connection()

    try:

        row = conn.execute("""
            SELECT id, pages
            FROM books
            WHERE title = ? COLLATE NOCASE
              AND IFNULL(author, '') = ? COLLATE NOCASE
        """, (title, author)).fetchone()

        if row:
            book_id = row[0]
            pages = row[1] or pages
        else:
            cursor = conn.execute("""
                INSERT INTO books (title, author, genre, pages)
                VALUES (?, ?, ?, ?)
            """, (title, author, genre, pages))

            book_id = cursor.lastrowid

        result = _link_book(
            conn, user_id, book_id, pages, status, rating
        )

        if result == "ok":
            conn.commit()
        else:
            conn.rollback()

        return result

    finally:

        conn.close()


def add_existing_book_for_user(user_id, book_id, status, rating):

    conn = get_connection()

    try:

        row = conn.execute(
            "SELECT pages FROM books WHERE id = ?", (book_id,)
        ).fetchone()

        if row is None:
            return "missing"

        result = _link_book(
            conn, user_id, book_id, row[0], status, rating
        )

        conn.commit()

        return result

    finally:

        conn.close()


class Books:

    def __init__(self, app, open_add=False, default_status="To Read",
                 return_to=None):

        self.app = app
        self.default_status = default_status
        self.return_to = return_to  # None, ή status της Library που άνοιξε τη φόρμα

        self.clear()

        if open_add:
            self.add_book_screen()
        else:
            self.database_screen()



    def clear(self):

        for widget in self.app.root.winfo_children():
            widget.destroy()

   

    def database_screen(self):

        tk.Label(
            self.app.root,
            text="📚 Book Database",
            font=("Georgia", 28, "bold"),
            fg=DARK,
            bg=BG
        ).pack(anchor="w", padx=35, pady=(30, 10))

        tk.Label(
            self.app.root,
            text="All books stored in the database "
                 "(double-click a book to add it to your library)",
            font=("Arial", 12),
            fg=GREY,
            bg=BG
        ).pack(anchor="w", padx=35)

      

        search_frame = tk.Frame(self.app.root, bg=BG)

        search_frame.pack(fill="x", padx=35, pady=20)

        self.search_entry = tk.Entry(
            search_frame,
            width=45,
            font=("Arial", 12)
        )

        self.search_entry.pack(side="left", ipady=7)

        self.search_entry.bind(
            "<KeyRelease>",
            lambda event: self.search()
        )

        make_button(
            search_frame, "🔎 Search", self.search
        ).pack(side="left", padx=10, ipadx=15, ipady=5)

        make_button(
            search_frame,
            "← Back to Main Page",
            self.back,
            "secondary"
        ).pack(side="right", ipadx=15, ipady=5)

        # TABLE

        table, self.tree = make_tree(
            self.app.root,
            [
                ("id", "ID", 50, "center"),
                ("title", "Title", 340, "w"),
                ("author", "Author", 240, "w"),
                ("genre", "Genre", 170, "w"),
                ("pages", "Pages", 80, "center"),
                ("mine", "In my library", 110, "center")
            ],
            on_double_click=self.add_selected_to_library
        )

        table.pack(expand=True, fill="both", padx=35)

        # BOTTOM BUTTONS

        buttons = tk.Frame(self.app.root, bg=BG)

        buttons.pack(pady=15)

        make_button(
            buttons, "➕ Add New Book", self.add_book_screen
        ).pack(side="left", padx=5, ipadx=10, ipady=6)

        make_button(
            buttons,
            "📥 Add Selected to My Library",
            self.add_selected_to_library
        ).pack(side="left", padx=5, ipadx=10, ipady=6)

        self.load_books()



    def load_books(self, search=""):

        for item in self.tree.get_children():
            self.tree.delete(item)

        query = """
            SELECT
                books.id,
                books.title,
                books.author,
                books.genre,
                books.pages,
                user_books.id IS NOT NULL

            FROM books

            LEFT JOIN user_books
            ON user_books.book_id = books.id
            AND user_books.user_id = ?
        """

        params = [self.app.current_user_id]

        if search:
            query += """
                WHERE books.title LIKE ?
                OR books.author LIKE ?
                OR books.genre LIKE ?
            """
            params += [f"%{search}%"] * 3

        query += " ORDER BY books.title"

        conn = get_connection()

        try:
            books = conn.execute(query, params).fetchall()
        finally:
            conn.close()

        for book_id, title, author, genre, pages, mine in books:

            self.tree.insert(
                "",
                "end",
                iid=str(book_id),
                values=(
                    book_id,
                    title,
                    author or "",
                    genre or "",
                    pages or 0,
                    "✓" if mine else ""
                )
            )


    def search(self):

        text = self.search_entry.get().strip()

        self.load_books(text)

  
    def add_selected_to_library(self):

        selected = self.tree.selection()

        if not selected:

            messagebox.showwarning(
                "No Selection",
                "Please select a book first."
            )

            return

        item = selected[0]

        title = self.tree.set(item, "title")

        if self.tree.set(item, "mine"):

            messagebox.showinfo(
                "Already added",
                f"'{title}' is already in your library."
            )

            return

        result = book_status_dialog(
            self.app.root,
            "Add to My Library",
            title
        )

        if result is None:
            return

        try:

            outcome = add_existing_book_for_user(
                self.app.current_user_id,
                int(item),
                result["status"],
                result["rating"]
            )

        except sqlite3.Error as error:

            messagebox.showerror("Database Error", str(error))

            return

        if outcome == "duplicate":

            messagebox.showinfo(
                "Already added",
                f"'{title}' is already in your library."
            )

        self.load_books(self.search_entry.get().strip())


    def add_book_screen(self):

        self.clear()

        top_frame = tk.Frame(self.app.root, bg=BG)

        top_frame.pack(fill="x", padx=35, pady=(25, 10))

        tk.Label(
            top_frame,
            text="➕ Add Book",
            font=("Georgia", 28, "bold"),
            fg=DARK,
            bg=BG
        ).pack(side="left")

        make_button(
            top_frame,
            "← Back" if self.return_to else "← Back to Main Page",
            self.back,
            "secondary"
        ).pack(side="right", ipadx=15, ipady=5)

        

        frame = tk.Frame(self.app.root, bg="white")

        frame.pack(padx=100, pady=20, fill="x")

        frame.columnconfigure(1, weight=1)

        self.create_entry(frame, "Title *", 0)
        self.create_entry(frame, "Author", 1)
        self.create_entry(frame, "Genre", 2)
        self.create_entry(frame, "Pages", 3)

      

        tk.Label(
            frame,
            text="Status",
            bg="white",
            font=("Arial", 11, "bold")
        ).grid(row=4, column=0, padx=25, pady=15, sticky="w")

        self.status_var = tk.StringVar(value=self.default_status)

        ttk.Combobox(
            frame,
            textvariable=self.status_var,
            values=list(STATUSES),
            state="readonly",
            width=35
        ).grid(row=4, column=1, padx=25, pady=15, sticky="w")

       

        tk.Label(
            frame,
            text="Rating (0-5)",
            bg="white",
            font=("Arial", 11, "bold")
        ).grid(row=5, column=0, padx=25, pady=15, sticky="w")

        self.rating_var = tk.IntVar(value=0)

        ttk.Spinbox(
            frame,
            from_=0,
            to=5,
            textvariable=self.rating_var,
            width=37
        ).grid(row=5, column=1, padx=25, pady=15, sticky="w")

   

        make_button(
            frame, "Add Book", self.add_book
        ).grid(
            row=6, column=0, columnspan=2,
            pady=25, ipadx=30, ipady=8
        )

        self.title_entry.focus_set()



    def create_entry(self, parent, label, row):

        tk.Label(
            parent,
            text=label,
            bg="white",
            font=("Arial", 11, "bold")
        ).grid(row=row, column=0, padx=25, pady=15, sticky="w")

        entry = tk.Entry(
            parent,
            width=40,
            font=("Arial", 11)
        )

        entry.grid(row=row, column=1, padx=25, pady=15, sticky="w")

        entry.bind("<Return>", lambda event: self.add_book())

        name = label.replace(" *", "")

        if name == "Title":
            self.title_entry = entry

        elif name == "Author":
            self.author_entry = entry

        elif name == "Genre":
            self.genre_entry = entry

        elif name == "Pages":
            self.pages_entry = entry

  

    def add_book(self):

        title = self.title_entry.get().strip()
        author = self.author_entry.get().strip()
        genre = self.genre_entry.get().strip()

        pages_text = self.pages_entry.get().strip()

        if not title:

            messagebox.showerror(
                "Error",
                "Title is required."
            )

            return

   

        try:

            pages = int(pages_text) if pages_text else 0

            if pages < 0:
                raise ValueError

        except ValueError:

            messagebox.showerror(
                "Error",
                "Pages must be a positive number."
            )

            return

        status = self.status_var.get()

        try:

            rating = int(self.rating_var.get())

            if not 0 <= rating <= 5:
                raise ValueError

        except (ValueError, tk.TclError):

            messagebox.showerror(
                "Error",
                "Rating must be a number from 0 to 5."
            )

            return

        try:

            result = add_book_for_user(
                self.app.current_user_id,
                title,
                author,
                genre,
                pages,
                status,
                rating
            )

        except sqlite3.Error as error:

            messagebox.showerror(
                "Database Error",
                f"Could not save the book:\n{error}"
            )

            return

        if result == "duplicate":

            messagebox.showerror(
                "Error",
                "This book is already in your library."
            )

            return

        messagebox.showinfo(
            "Success",
            f"'{title}' added successfully!"
        )

        from library import Library

        Library(self.app, self.return_to or "All")




    def back(self):

        if self.return_to:

            from library import Library

            Library(self.app, self.return_to)

            return

        from dashboard import Dashboard

        Dashboard(self.app)
