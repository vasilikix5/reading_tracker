import tkinter as tk
from tkinter import messagebox

from database import create_user, login_user
from dashboard import Dashboard


class LoginScreen:

    def __init__(self, app):

        self.app = app

        self.show_login()


    def show_login(self):

        self.clear()

        frame = tk.Frame(
            self.app.root,
            bg="#F4F1EA"
        )

        frame.pack(
            expand=True
        )

        tk.Label(
            frame,
            text="📚",
            font=("Arial", 55),
            bg="#F4F1EA"
        ).pack()

        tk.Label(
            frame,
            text="Reading Tracker",
            font=("Georgia", 30, "bold"),
            fg="#5C4033",
            bg="#F4F1EA"
        ).pack(pady=5)

        tk.Label(
            frame,
            text="Welcome back!",
            font=("Arial", 13),
            fg="#777777",
            bg="#F4F1EA"
        ).pack(
            pady=(0, 30)
        )

    

        tk.Label(
            frame,
            text="Username or Email",
            font=("Arial", 11, "bold"),
            bg="#F4F1EA"
        ).pack(anchor="w")

        self.login_entry = tk.Entry(
            frame,
            width=38,
            font=("Arial", 12)
        )

        self.login_entry.pack(
            ipady=8,
            pady=7
        )

        tk.Label(
            frame,
            text="Password",
            font=("Arial", 11, "bold"),
            bg="#F4F1EA"
        ).pack(anchor="w")

        self.login_password = tk.Entry(
            frame,
            width=38,
            font=("Arial", 12),
            show="*"
        )

        self.login_password.pack(
            ipady=8,
            pady=7
        )

        self.login_entry.bind("<Return>", lambda event: self.login())
        self.login_password.bind("<Return>", lambda event: self.login())
        self.login_entry.focus_set()

        tk.Button(
            frame,
            text="Login",
            command=self.login,
            bg="#5C4033",
            fg="white",
            font=("Arial", 12, "bold"),
            width=28,
            relief="flat",
            cursor="hand2"
        ).pack(
            pady=12,
            ipady=6
        )

        tk.Button(
            frame,
            text="Create Account",
            command=self.show_signup,
            bg="#C8A27A",
            fg="white",
            font=("Arial", 12, "bold"),
            width=28,
            relief="flat",
            cursor="hand2"
        ).pack(
            ipady=6
        )



    def show_signup(self):

        self.clear()

        frame = tk.Frame(
            self.app.root,
            bg="#F4F1EA"
        )

        frame.pack(
            expand=True
        )

        tk.Label(
            frame,
            text="📚",
            font=("Arial", 45),
            bg="#F4F1EA"
        ).pack()

        tk.Label(
            frame,
            text="Create Account",
            font=("Georgia", 28, "bold"),
            fg="#5C4033",
            bg="#F4F1EA"
        ).pack(pady=5)

        tk.Label(
            frame,
            text="Join your reading journey",
            font=("Arial", 12),
            fg="#777777",
            bg="#F4F1EA"
        ).pack(
            pady=(0, 20)
        )

      

        tk.Label(
            frame,
            text="Email",
            font=("Arial", 11, "bold"),
            bg="#F4F1EA"
        ).pack(anchor="w")

        self.email_entry = tk.Entry(
            frame,
            width=38,
            font=("Arial", 12)
        )

        self.email_entry.pack(
            ipady=7,
            pady=5
        )

        
        tk.Label(
            frame,
            text="Username",
            font=("Arial", 11, "bold"),
            bg="#F4F1EA"
        ).pack(anchor="w")

        self.username_entry = tk.Entry(
            frame,
            width=38,
            font=("Arial", 12)
        )

        self.username_entry.pack(
            ipady=7,
            pady=5
        )

       

        tk.Label(
            frame,
            text="Password",
            font=("Arial", 11, "bold"),
            bg="#F4F1EA"
        ).pack(anchor="w")

        self.password_entry = tk.Entry(
            frame,
            width=38,
            font=("Arial", 12),
            show="*"
        )

        self.password_entry.pack(
            ipady=7,
            pady=5
        )

        for entry in (
            self.email_entry,
            self.username_entry,
            self.password_entry
        ):
            entry.bind("<Return>", lambda event: self.signup())

        self.email_entry.focus_set()

       

        tk.Button(
            frame,
            text="Create Account",
            command=self.signup,
            bg="#5C4033",
            fg="white",
            font=("Arial", 12, "bold"),
            width=28,
            relief="flat",
            cursor="hand2"
        ).pack(
            pady=12,
            ipady=6
        )

        # BACK

        tk.Button(
            frame,
            text="← Back to Login",
            command=self.show_login,
            bg="#D5C6B8",
            fg="#4A3328",
            font=("Arial", 11, "bold"),
            width=28,
            relief="flat",
            cursor="hand2"
        ).pack(
            ipady=5
        )


    def login(self):

        login = self.login_entry.get().strip()
        password = self.login_password.get()

        if not login or not password:

            messagebox.showerror(
                "Error",
                "Please enter your username/email and password."
            )

            return

        user = login_user(
            login,
            password
        )

        if user is None:

            messagebox.showerror(
                "Login Error",
                "Incorrect username/email or password."
            )

            return

        self.app.current_user_id = user[0]
        self.app.current_user = user[1]

        Dashboard(self.app)



    def signup(self):

        email = self.email_entry.get().strip()
        username = self.username_entry.get().strip()
        password = self.password_entry.get()

        if not email or not username or not password:

            messagebox.showerror(
                "Error",
                "Please fill in all fields."
            )

            return

        if len(username) < 3:

            messagebox.showerror(
                "Error",
                "Username must contain at least 3 characters."
            )

            return

        local, _, domain = email.partition("@")

        if not local or "." not in domain or " " in email:

            messagebox.showerror(
                "Error",
                "Please enter a valid email."
            )

            return

        if len(password) < 6:

            messagebox.showerror(
                "Error",
                "Password must contain at least 6 characters."
            )

            return

        user_id = create_user(
            email,
            username,
            password
        )

        if user_id is None:

            messagebox.showerror(
                "Error",
                "Username or email already exists."
            )

            return

        self.app.current_user_id = user_id
        self.app.current_user = username

        messagebox.showinfo(
            "Success",
            "Account created successfully!"
        )

        Dashboard(self.app)


    def clear(self):

        for widget in self.app.root.winfo_children():
            widget.destroy()
