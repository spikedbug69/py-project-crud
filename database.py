"""Database functions for the movie booking system."""

import sqlite3


def connect(db_name="movies.db"):
    conn = sqlite3.connect(db_name)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS movies (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            title       TEXT    NOT NULL,
            show_time   TEXT    NOT NULL,
            total_seats INTEGER NOT NULL CHECK (total_seats > 0)
        );
        CREATE TABLE IF NOT EXISTS bookings (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            movie_id INTEGER NOT NULL REFERENCES movies(id) ON DELETE CASCADE,
            customer TEXT    NOT NULL,
            seats    INTEGER NOT NULL CHECK (seats > 0)
        );
        """
    )
    return conn


def add_movie(conn, title, show_time, total_seats):
    with conn:
        return conn.execute(
            "INSERT INTO movies (title, show_time, total_seats) VALUES (?, ?, ?)",
            (title, show_time, total_seats),
        ).lastrowid


def get_movies(conn):
    """Return each movie with the number of seats still available."""
    return conn.execute(
        """
        SELECT m.id, m.title, m.show_time,
               m.total_seats - COALESCE(SUM(b.seats), 0)
        FROM movies m LEFT JOIN bookings b ON b.movie_id = m.id
        GROUP BY m.id
        """
    ).fetchall()


def delete_movie(conn, movie_id):
    with conn:  # its bookings are deleted too (ON DELETE CASCADE)
        conn.execute("DELETE FROM movies WHERE id = ?", (movie_id,))


def available_seats(conn, movie_id):
    for row_id, _title, _time, available in get_movies(conn):
        if row_id == movie_id:
            return available
    raise ValueError("Movie not found.")


def book_seats(conn, movie_id, customer, seats):
    if seats <= 0:
        raise ValueError("Seats must be more than 0.")
    available = available_seats(conn, movie_id)
    if seats > available:
        raise ValueError(f"Only {available} seats available.")
    with conn:
        return conn.execute(
            "INSERT INTO bookings (movie_id, customer, seats) VALUES (?, ?, ?)",
            (movie_id, customer, seats),
        ).lastrowid


def get_bookings(conn):
    return conn.execute(
        """
        SELECT b.id, b.customer, m.title, m.show_time, b.seats
        FROM bookings b JOIN movies m ON m.id = b.movie_id
        ORDER BY b.id
        """
    ).fetchall()


def update_booking(conn, booking_id, customer, seats):
    if seats <= 0:
        raise ValueError("Seats must be more than 0.")
    row = conn.execute(
        "SELECT movie_id, seats FROM bookings WHERE id = ?", (booking_id,)
    ).fetchone()
    if row is None:
        raise ValueError("Booking not found.")
    movie_id, old_seats = row
    # The seats this booking already holds can be reused
    available = available_seats(conn, movie_id) + old_seats
    if seats > available:
        raise ValueError(f"Only {available} seats available.")
    with conn:
        conn.execute(
            "UPDATE bookings SET customer = ?, seats = ? WHERE id = ?",
            (customer, seats, booking_id),
        )


def cancel_booking(conn, booking_id):
    with conn:
        conn.execute("DELETE FROM bookings WHERE id = ?", (booking_id,))
