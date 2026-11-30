import tkinter as tk

import traceback
from tkinter import ttk, messagebox

from database import create_database, get_connection
from login import LoginScreen
from library import BEIGE, DARK, BROWN


USER_BOOKS_SQL = """
    CREATE TABLE {name} (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        book_id INTEGER NOT NULL,
        status TEXT NOT NULL,
        rating INTEGER DEFAULT 0,
        current_page INTEGER DEFAULT 0,

        FOREIGN KEY(user_id)
        REFERENCES users(id) ON DELETE CASCADE,

        FOREIGN KEY(book_id)
        REFERENCES books(id) ON DELETE CASCADE,

        UNIQUE(user_id, book_id)
    )
"""


def repair_user_books_table(conn):
  

    references = [
        row[2] for row in
        conn.execute("PRAGMA foreign_key_list(user_books)")
    ]

    if "users_old" not in references:
        return

    conn.commit()
    conn.execute("PRAGMA foreign_keys = OFF")

    try:

        conn.execute("DROP TABLE IF EXISTS user_books_new")
        conn.execute(USER_BOOKS_SQL.format(name="user_books_new"))

        conn.execute("""
            INSERT INTO user_books_new
                (id, user_id, book_id, status, rating, current_page)
            SELECT id, user_id, book_id, status, rating, current_page
            FROM user_books
            WHERE user_id IN (SELECT id FROM users)
        """)

        conn.execute("DROP TABLE user_books")
        conn.execute("ALTER TABLE user_books_new RENAME TO user_books")

        conn.commit()

    finally:
        conn.execute("PRAGMA foreign_keys = ON")


def setup_styles(root):

    style = ttk.Style(root)

    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    style.configure(
        "Treeview",
        rowheight=30,
        font=("Arial", 11),
        background="white",
        fieldbackground="white",
        borderwidth=0
    )

    style.configure(
        "Treeview.Heading",
        font=("Arial", 11, "bold"),
        background=BEIGE,
        foreground=DARK,
        relief="flat",
        padding=6
    )

    style.map(
        "Treeview",
        background=[("selected", BROWN)],
        foreground=[("selected", "white")]
    )

    style.map(
        "Treeview.Heading",
        background=[("active", "#C8B5A3")]
    )

    style.configure(
        "Reading.Horizontal.TProgressbar",
        troughcolor=BEIGE,
        background=BROWN,
        thickness=14,
        borderwidth=0
    )


class ReadingTrackerApp:

    def __init__(self, root):

        self.root = root

        self.root.title("Reading Tracker")
        self.root.geometry("1200x750")
        self.root.minsize(1000, 650)

        self.root.configure(
            bg="#F4F1EA"
        )

        setup_styles(self.root)

        self.root.report_callback_exception = self.show_error

        self.current_user = None
        self.current_user_id = None

        create_database()

        conn = get_connection()
        repair_user_books_table(conn)
        conn.close()

        self.login_screen()


    def show_error(self, exc_type, exc_value, exc_tb):

        traceback.print_exception(exc_type, exc_value, exc_tb)

        messagebox.showerror(
            "Unexpected error",
            f"{exc_type.__name__}: {exc_value}"
        )

    def login_screen(self):

        for widget in self.root.winfo_children():
            widget.destroy()

        LoginScreen(self)



if __name__ == "__main__":

    root = tk.Tk()

    app = ReadingTrackerApp(root)

    root.mainloop()
