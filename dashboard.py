import tkinter as tk
from tkinter import ttk

from database import get_connection
from library import Library
from books import Books
from library import BG, DARK, BROWN, BEIGE, GREY


def get_stats(user_id):

    conn = get_connection()

    try:

        row = conn.execute("""
            SELECT
                COUNT(*),
                COALESCE(SUM(user_books.status = 'To Read'), 0),
                COALESCE(SUM(user_books.status = 'Currently Reading'), 0),
                COALESCE(SUM(user_books.status = 'Read'), 0),
                COALESCE(SUM(
                    CASE WHEN user_books.status = 'Read'
                         THEN books.pages
                         ELSE user_books.current_page END
                ), 0),
                AVG(CASE WHEN user_books.rating > 0
                         THEN user_books.rating END)
            FROM user_books
            JOIN books ON books.id = user_books.book_id
            WHERE user_books.user_id = ?
        """, (user_id,)).fetchone()

    finally:

        conn.close()

    return {
        "total": row[0],
        "to_read": row[1],
        "reading": row[2],
        "read": row[3],
        "pages_read": row[4],
        "avg_rating": row[5]
    }


def get_currently_reading(user_id, limit=5):

    conn = get_connection()

    try:

        return conn.execute("""
            SELECT books.title, books.author, books.pages,
                   user_books.current_page
            FROM user_books
            JOIN books ON books.id = user_books.book_id
            WHERE user_books.user_id = ?
              AND user_books.status = 'Currently Reading'
            ORDER BY books.title
            LIMIT ?
        """, (user_id, limit)).fetchall()

    finally:

        conn.close()


class Dashboard:

    def __init__(self, app):

        self.app = app

        self.clear()

        self.create_interface()

        self.show_dashboard()


    def clear(self):

        for widget in self.app.root.winfo_children():
            widget.destroy()



    def create_interface(self):

        

        self.sidebar = tk.Frame(
            self.app.root,
            bg=DARK,
            width=250
        )

        self.sidebar.pack(
            side="left",
            fill="y"
        )

        self.sidebar.pack_propagate(False)

        tk.Label(
            self.sidebar,
            text="📚 Reading\nTracker",
            font=("Georgia", 22, "bold"),
            fg="white",
            bg=DARK,
            justify="left"
        ).pack(
            pady=30,
            padx=25,
            anchor="w"
        )

        tk.Label(
            self.sidebar,
            text=f"Hello, {self.app.current_user}!",
            font=("Arial", 12),
            fg="#DCC9B9",
            bg=DARK
        ).pack(
            padx=25,
            pady=(0, 25),
            anchor="w"
        )

   

        self.button("🏠  Main Page", self.show_dashboard)

        self.button("📖  My Library", lambda: Library(self.app, "All"))

        self.button("📚  To Read", lambda: Library(self.app, "To Read"))

        self.button(
            "📕  Currently Reading",
            lambda: Library(self.app, "Currently Reading")
        )

        self.button("✅  Read", lambda: Library(self.app, "Read"))

        self.button("🔎  Book Database", lambda: Books(self.app))

        self.button(
            "➕  Add Book",
            lambda: Books(self.app, open_add=True)
        )

 

        tk.Button(
            self.sidebar,
            text="Logout",
            command=self.logout,
            bg="#36251E",
            fg="white",
            activebackground=BROWN,
            activeforeground="white",
            font=("Arial", 11),
            relief="flat",
            cursor="hand2"
        ).pack(
            side="bottom",
            fill="x",
            padx=20,
            pady=20,
            ipady=8
        )


        self.content = tk.Frame(
            self.app.root,
            bg=BG
        )

        self.content.pack(
            side="right",
            expand=True,
            fill="both"
        )



    def button(self, text, command):

        tk.Button(
            self.sidebar,
            text=text,
            command=command,
            anchor="w",
            bg=DARK,
            fg="white",
            activebackground="#6D4C3D",
            activeforeground="white",
            font=("Arial", 12),
            relief="flat",
            bd=0,
            cursor="hand2"
        ).pack(
            fill="x",
            padx=15,
            pady=3,
            ipady=9
        )



    def clear_content(self):

        for widget in self.content.winfo_children():
            widget.destroy()

    

    def show_dashboard(self):

        self.clear_content()

        stats = get_stats(self.app.current_user_id)

      

        tk.Label(
            self.content,
            text="Main Page",
            font=("Georgia", 28, "bold"),
            fg=DARK,
            bg=BG
        ).pack(anchor="w", padx=35, pady=(30, 5))

        tk.Label(
            self.content,
            text="Welcome to your reading journey!",
            font=("Arial", 13),
            fg=GREY,
            bg=BG
        ).pack(anchor="w", padx=35)

        

        tk.Frame(
            self.content,
            height=2,
            bg=BEIGE
        ).pack(fill="x", padx=35, pady=25)

     

        cards = tk.Frame(self.content, bg=BG)

        cards.pack(fill="x", padx=35)

        self.card(
            cards, "📚", stats["total"], "My Library",
            lambda: Library(self.app, "All")
        )

        self.card(
            cards, "📖", stats["reading"], "Currently Reading",
            lambda: Library(self.app, "Currently Reading")
        )

        self.card(
            cards, "✅", stats["read"], "Books Read",
            lambda: Library(self.app, "Read")
        )

        self.card(
            cards, "🔖", stats["to_read"], "To Read",
            lambda: Library(self.app, "To Read")
        )

      

        summary = f"📄 {stats['pages_read']:,} pages read"

        if stats["avg_rating"]:
            summary += f"     ⭐ {stats['avg_rating']:.1f} average rating"

        tk.Label(
            self.content,
            text=summary,
            font=("Arial", 13),
            fg=DARK,
            bg=BG
        ).pack(anchor="w", padx=35, pady=(25, 5))

       

        self.show_currently_reading()

    

    def show_currently_reading(self):

        books = get_currently_reading(self.app.current_user_id)

        tk.Label(
            self.content,
            text="Currently reading",
            font=("Georgia", 18, "bold"),
            fg=DARK,
            bg=BG
        ).pack(anchor="w", padx=35, pady=(20, 8))

        if not books:

            tk.Label(
                self.content,
                text="Nothing in progress. Pick a book from "
                     "the Book Database or add a new one!",
                font=("Arial", 12),
                fg=GREY,
                bg=BG
            ).pack(anchor="w", padx=35)

            return

        for title, author, pages, current_page in books:

            row = tk.Frame(self.content, bg="white")

            row.pack(fill="x", padx=35, pady=4)

            text = title + (f"  —  {author}" if author else "")

            tk.Label(
                row,
                text=text,
                font=("Arial", 12, "bold"),
                fg=DARK,
                bg="white",
                anchor="w"
            ).pack(fill="x", padx=15, pady=(10, 4))

            if pages:

                percent = min(100, round(current_page * 100 / pages))

                bar = ttk.Progressbar(
                    row,
                    style="Reading.Horizontal.TProgressbar",
                    maximum=100,
                    value=percent
                )

                bar.pack(fill="x", padx=15)

                info = f"{current_page} / {pages} pages  ({percent}%)"

            else:

                info = f"Page {current_page}"

            tk.Label(
                row,
                text=info,
                font=("Arial", 10),
                fg=GREY,
                bg="white",
                anchor="w"
            ).pack(fill="x", padx=15, pady=(4, 10))

   

    def card(self, parent, icon, number, text, command):

        frame = tk.Frame(
            parent,
            bg="white",
            width=200,
            height=150,
            cursor="hand2"
        )

        frame.pack(
            side="left",
            expand=True,
            fill="both",
            padx=8
        )

        frame.pack_propagate(False)

        widgets = [frame]

        widgets.append(tk.Label(
            frame,
            text=icon,
            font=("Arial", 26),
            bg="white"
        ))

        widgets[-1].pack(pady=(14, 0))

        widgets.append(tk.Label(
            frame,
            text=str(number),
            font=("Georgia", 26, "bold"),
            fg=DARK,
            bg="white"
        ))

        widgets[-1].pack()

        widgets.append(tk.Label(
            frame,
            text=text,
            font=("Arial", 12, "bold"),
            fg=BROWN,
            bg="white"
        ))

        widgets[-1].pack(pady=(0, 10))

        # όλη η κάρτα είναι clickable
        for widget in widgets:
            widget.bind("<Button-1>", lambda event: command())

   

    def logout(self):

        self.app.current_user = None
        self.app.current_user_id = None

        self.app.login_screen()
