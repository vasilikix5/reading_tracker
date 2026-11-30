import sqlite3
import hashlib


import os

DB_NAME = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "reading_tracker.db"
)


def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def migrate_users_table(cursor):

    cursor.execute("PRAGMA table_info(users)")

    columns = [row[1] for row in cursor.fetchall()]

    if columns and (
        "email" not in columns or "password" not in columns
    ):
        cursor.execute("DROP TABLE IF EXISTS users_old")
        cursor.execute("ALTER TABLE users RENAME TO users_old")


def hash_password(password):
    return hashlib.sha256(
        password.encode("utf-8")
    ).hexdigest()


def create_database():

    conn = get_connection()
    cursor = conn.cursor()

    
    migrate_users_table(cursor)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT,
            genre TEXT,
            pages INTEGER DEFAULT 0
        )
    """)

  
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            book_id INTEGER NOT NULL,
            status TEXT NOT NULL,
            rating INTEGER DEFAULT 0,
            current_page INTEGER DEFAULT 0,

            FOREIGN KEY(user_id)
            REFERENCES users(id),

            FOREIGN KEY(book_id)
            REFERENCES books(id),

            UNIQUE(user_id, book_id)
        )
    """)

    conn.commit()
    conn.close()


def create_user(email, username, password):

    conn = get_connection()
    cursor = conn.cursor()

    try:

        hashed_password = hash_password(password)

        cursor.execute("""
            INSERT INTO users
            (email, username, password)
            VALUES (?, ?, ?)
        """, (
            email,
            username,
            hashed_password
        ))

        conn.commit()

        user_id = cursor.lastrowid

        conn.close()

        return user_id

    except sqlite3.IntegrityError:

        conn.close()

        return None


def login_user(login, password):

    conn = get_connection()
    cursor = conn.cursor()

    hashed_password = hash_password(password)

    cursor.execute("""
        SELECT id, username, email
        FROM users
        WHERE
            (username = ? OR email = ?)
            AND password = ?
    """, (
        login,
        login,
        hashed_password
    ))

    user = cursor.fetchone()

    conn.close()

    return user
