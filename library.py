import re
import tkinter as tk
from tkinter import ttk, messagebox

from database import get_connection

STATUSES = ("To Read", "Currently Reading", "Read")

BG = "#F4F1EA"
DARK = "#4A3328"
BROWN = "#5C4033"
BEIGE = "#D5C6B8"
RED = "#A94A4A"
GREY = "#777777"


def make_button(parent, text, command, kind="primary"):

    colors = {
        "primary": (BROWN, "white"),
        "secondary": (BEIGE, DARK),
        "danger": (RED, "white")
    }

    bg, fg = colors[kind]

    return tk.Button(
        parent,
        text=text,
        command=command,
        bg=bg,
        fg=fg,
        activebackground=bg,
        activeforeground=fg,
        font=("Arial", 11, "bold"),
        relief="flat",
        cursor="hand2"
    )


def make_tree(parent, columns, on_double_click=None):
    """
    columns: λίστα από (key, title, width, anchor)
    Επιστρέφει (frame, tree). Το frame πρέπει να γίνει pack/grid.
    Κλικ στην επικεφαλίδα = ταξινόμηση.
    """

    frame = tk.Frame(parent, bg=BG)

    tree = ttk.Treeview(
        frame,
        columns=[c[0] for c in columns],
        show="headings",
        selectmode="browse"
    )

    scrollbar = ttk.Scrollbar(
        frame,
        orient="vertical",
        command=tree.yview
    )

    tree.configure(yscrollcommand=scrollbar.set)

    scrollbar.pack(side="right", fill="y")
    tree.pack(side="left", expand=True, fill="both")

    for key, title, width, anchor in columns:

        tree.heading(
            key,
            text=title,
            command=lambda k=key: sort_tree(tree, k, False)
        )

        tree.column(key, width=width, anchor=anchor)

    if on_double_click:
        tree.bind("<Double-1>", lambda event: on_double_click())

    return frame, tree


_NUMBER = re.compile(r"-?\d+(\.\d+)?")


def _sort_key(value):

    match = _NUMBER.match(str(value))

    if match:
        return (0, float(match.group()), "")

    return (1, 0, str(value).lower())


def sort_tree(tree, key, reverse):

    rows = [
        (tree.set(item, key), item)
        for item in tree.get_children("")
    ]

    rows.sort(key=lambda row: _sort_key(row[0]), reverse=reverse)

    for index, (_, item) in enumerate(rows):
        tree.move(item, "", index)

    tree.heading(
        key,
        command=lambda: sort_tree(tree, key, not reverse)
    )


def center_window(win, parent):

    win.update_idletasks()

    x = parent.winfo_rootx() + (parent.winfo_width() - win.winfo_width()) // 2
    y = parent.winfo_rooty() + (parent.winfo_height() - win.winfo_height()) // 2

    win.geometry(f"+{max(x, 0)}+{max(y, 0)}")



def book_status_dialog(
    parent,
    title,
    heading,
    status="To Read",
    rating=0,
    current_page=None,
    pages=0
):
    """
    Modal παράθυρο για status / rating (και σελίδα αν current_page != None).
    Επιστρέφει dict ή None αν ακυρωθεί.
    """

    result = {}

    win = tk.Toplevel(parent)
    win.title(title)
    win.configure(bg=BG)
    win.resizable(False, False)
    win.transient(parent)

    tk.Label(
        win,
        text=heading,
        font=("Georgia", 16, "bold"),
        fg=DARK,
        bg=BG,
        wraplength=360,
        justify="left"
    ).grid(
        row=0, column=0, columnspan=2,
        padx=25, pady=(20, 10), sticky="w"
    )

    def label(text, row):
        tk.Label(
            win, text=text, bg=BG, fg=DARK,
            font=("Arial", 11, "bold")
        ).grid(row=row, column=0, padx=(25, 10), pady=8, sticky="w")

    label("Status", 1)

    status_var = tk.StringVar(value=status)

    ttk.Combobox(
        win,
        textvariable=status_var,
        values=list(STATUSES),
        state="readonly",
        width=22
    ).grid(row=1, column=1, padx=(0, 25), pady=8, sticky="w")

    label("Rating (0-5)", 2)

    rating_var = tk.IntVar(value=rating or 0)

    ttk.Spinbox(
        win,
        from_=0,
        to=5,
        textvariable=rating_var,
        width=24
    ).grid(row=2, column=1, padx=(0, 25), pady=8, sticky="w")

    page_var = tk.StringVar(value=str(current_page or 0))

    if current_page is not None:

        label(
            f"Current page (of {pages})" if pages else "Current page",
            3
        )

        tk.Entry(
            win, textvariable=page_var, width=26, font=("Arial", 11)
        ).grid(row=3, column=1, padx=(0, 25), pady=8, sticky="w")

    def save():

        try:
            new_rating = int(rating_var.get())
            if not 0 <= new_rating <= 5:
                raise ValueError
        except (ValueError, tk.TclError):
            messagebox.showerror(
                "Error", "Rating must be a number from 0 to 5.",
                parent=win
            )
            return

        new_page = None

        if current_page is not None:

            try:
                new_page = int(page_var.get().strip() or 0)
                if new_page < 0:
                    raise ValueError
            except ValueError:
                messagebox.showerror(
                    "Error", "Current page must be a positive number.",
                    parent=win
                )
                return

            if pages and new_page > pages:
                messagebox.showerror(
                    "Error",
                    f"This book has only {pages} pages.",
                    parent=win
                )
                return

        result.update(
            status=status_var.get(),
            rating=new_rating,
            current_page=new_page
        )

        win.destroy()

    buttons = tk.Frame(win, bg=BG)

    buttons.grid(row=4, column=0, columnspan=2, pady=(10, 20))

    make_button(buttons, "Save", save).pack(
        side="left", padx=5, ipadx=18, ipady=5
    )

    make_button(buttons, "Cancel", win.destroy, "secondary").pack(
        side="left", padx=5, ipadx=18, ipady=5
    )

    win.bind("<Return>", lambda event: save())
    win.bind("<Escape>", lambda event: win.destroy())

    center_window(win, parent)

    try:
        win.wait_visibility()
        win.grab_set()
    except tk.TclError:
        pass

    parent.wait_window(win)

    return result or None


def normalize_progress(status, current_page, pages):
    """
    Κρατά συνεπή το status και τη σελίδα:
    - Read              -> σελίδα = σύνολο σελίδων
    - To Read + σελίδα  -> Currently Reading
    - Έφτασε το τέλος   -> Read
    """

    pages = pages or 0
    current_page = current_page or 0

    if status == "Read":

        if pages:
            current_page = pages

    elif current_page > 0:

        if pages and current_page >= pages:
            status = "Read"
            current_page = pages
        else:
            status = "Currently Reading"

    return status, current_page


def update_user_book(user_id, book_id, status, rating, current_page):

    conn = get_connection()

    try:

        row = conn.execute(
            "SELECT pages FROM books WHERE id = ?", (book_id,)
        ).fetchone()

        pages = row[0] if row else 0

        status, current_page = normalize_progress(
            status, current_page, pages
        )

        conn.execute("""
            UPDATE user_books
            SET status = ?, rating = ?, current_page = ?
            WHERE user_id = ? AND book_id = ?
        """, (status, rating, current_page, user_id, book_id))

        conn.commit()

    finally:

        conn.close()


class Library:

    def __init__(self, app, status="All"):

        self.app = app
        self.status = status

        self.clear()

        self.create_interface()

        self.load_books()

   

    def clear(self):

        for widget in self.app.root.winfo_children():
            widget.destroy()

  

    def create_interface(self):

       

        top_frame = tk.Frame(self.app.root, bg=BG)

        top_frame.pack(fill="x", padx=35, pady=(25, 5))

        title = (
            "My Library"
            if self.status == "All"
            else self.status
        )

        tk.Label(
            top_frame,
            text=title,
            font=("Georgia", 28, "bold"),
            fg=DARK,
            bg=BG
        ).pack(side="left")

        make_button(
            top_frame,
            "← Back to Main Page",
            self.back,
            "secondary"
        ).pack(side="right", ipadx=10, ipady=6)

        make_button(
            top_frame,
            "➕ Add Book",
            self.add_book,
        ).pack(side="right", padx=10, ipadx=10, ipady=6)

        self.count_label = tk.Label(
            self.app.root,
            text="",
            font=("Arial", 12),
            fg=GREY,
            bg=BG
        )

        self.count_label.pack(anchor="w", padx=35)

      

        search_frame = tk.Frame(self.app.root, bg=BG)

        search_frame.pack(fill="x", padx=35, pady=(12, 5))

        self.search_entry = tk.Entry(
            search_frame,
            width=45,
            font=("Arial", 12)
        )

        self.search_entry.pack(side="left", ipady=7)

        self.search_entry.bind(
            "<KeyRelease>",
            lambda event: self.load_books()
        )

        tk.Label(
            search_frame,
            text="🔎 Search by title, author, genre. To add a book, use ➕ Add Book.",
            font=("Arial", 10),
            fg=GREY,
            bg=BG
        ).pack(side="left", padx=12)

     

        table, self.tree = make_tree(
            self.app.root,
            [
                ("id", "ID", 50, "center"),
                ("title", "Title", 270, "w"),
                ("author", "Author", 190, "w"),
                ("genre", "Genre", 130, "w"),
                ("pages", "Pages", 70, "center"),
                ("status", "Status", 140, "w"),
                ("progress", "Progress", 150, "w"),
                ("rating", "Rating", 100, "w")
            ],
            on_double_click=self.edit_book
        )

        table.pack(expand=True, fill="both", padx=35, pady=10)

     

        buttons = tk.Frame(self.app.root, bg=BG)

        buttons.pack(pady=20)

        make_button(
            buttons, "➕ Add Book", self.add_book
        ).pack(side="left", padx=5, ipadx=10, ipady=6)

        make_button(
            buttons, "✏ Edit Selected", self.edit_book
        ).pack(side="left", padx=5, ipadx=10, ipady=6)

        make_button(
            buttons, "🗑 Remove Selected", self.remove_book, "danger"
        ).pack(side="left", padx=5, ipadx=10, ipady=6)

        make_button(
            buttons, "🔄 Refresh", self.load_books
        ).pack(side="left", padx=5, ipadx=10, ipady=6)


    def load_books(self):

        for item in self.tree.get_children():
            self.tree.delete(item)

        query = """
            SELECT
                books.id,
                books.title,
                books.author,
                books.genre,
                books.pages,
                user_books.status,
                user_books.rating,
                user_books.current_page

            FROM user_books

            JOIN books
            ON user_books.book_id = books.id

            WHERE user_books.user_id = ?
        """

        params = [self.app.current_user_id]

        if self.status != "All":
            query += " AND user_books.status = ?"
            params.append(self.status)

        search = self.search_entry.get().strip()

        if search:
            query += """
                AND (books.title LIKE ?
                  OR books.author LIKE ?
                  OR books.genre LIKE ?)
            """
            params += [f"%{search}%"] * 3

        query += " ORDER BY books.title"

        conn = get_connection()

        try:
            books = conn.execute(query, params).fetchall()
        finally:
            conn.close()

        for (book_id, title, author, genre, pages,
             status, rating, current_page) in books:

            if rating and rating > 0:
                rating_display = "⭐" * rating
            else:
                rating_display = "Not rated"

            if status == "Read":
                done = pages or current_page
            else:
                done = current_page

            if pages and status != "To Read":
                percent = min(100, round(done * 100 / pages))
                progress = f"{done} / {pages}  ({percent}%)"
            elif status != "To Read" and done:
                progress = f"{done} pages"
            else:
                progress = "—"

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
                    status,
                    progress,
                    rating_display
                )
            )

        count = len(books)

        self.count_label.config(
            text=f"{count} book{'s' if count != 1 else ''}"
        )



    def add_book(self):

        from books import Books

        Books(
            self.app,
            open_add=True,
            default_status=(
                self.status if self.status != "All" else "To Read"
            ),
            return_to=self.status
        )


    def selected_book(self):

        selected = self.tree.selection()

        if not selected:

            messagebox.showwarning(
                "No Selection",
                "Please select a book first."
            )

            return None

        book_id = int(selected[0])

        return book_id, self.tree.set(selected[0], "title")

    def edit_book(self):

        picked = self.selected_book()

        if picked is None:
            return

        book_id, title = picked

        conn = get_connection()

        try:
            row = conn.execute("""
                SELECT books.pages,
                       user_books.status,
                       user_books.rating,
                       user_books.current_page
                FROM user_books
                JOIN books ON books.id = user_books.book_id
                WHERE user_books.user_id = ?
                  AND user_books.book_id = ?
            """, (self.app.current_user_id, book_id)).fetchone()
        finally:
            conn.close()

        if row is None:
            return

        pages, status, rating, current_page = row

        result = book_status_dialog(
            self.app.root,
            "Edit Book",
            title,
            status=status,
            rating=rating,
            current_page=current_page,
            pages=pages or 0
        )

        if result is None:
            return

        update_user_book(
            self.app.current_user_id,
            book_id,
            result["status"],
            result["rating"],
            result["current_page"]
        )

        self.load_books()


    def remove_book(self):

        picked = self.selected_book()

        if picked is None:
            return

        book_id, book_title = picked

        answer = messagebox.askyesno(
            "Remove Book",
            f"Remove '{book_title}' from your library?"
        )

        if not answer:
            return

        conn = get_connection()

        try:
            conn.execute(
                """
                DELETE FROM user_books
                WHERE user_id = ?
                AND book_id = ?
                """,
                (
                    self.app.current_user_id,
                    book_id
                )
            )

            conn.commit()
        finally:
            conn.close()

        self.load_books()


    def back(self):

        from dashboard import Dashboard

        Dashboard(self.app)
