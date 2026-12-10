"""Database functions for the movie booking system."""

import re
import sqlite3

# HH:MM AM/PM -> hour 1-12 (a leading 0 is optional), minutes 00-59
TIME_PATTERN = re.compile(r"(0?[1-9]|1[0-2]):([0-5][0-9])\s*(AM|PM)")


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


# ---------- validation ----------

def validate_show_time(show_time):
    """Return the show time as 'HH:MM AM/PM', or raise ValueError."""
    match = TIME_PATTERN.fullmatch(show_time.strip().upper())
    if match is None:
        raise ValueError("Show time must be in HH:MM AM/PM format, e.g. 09:30 PM.")
    hour, minute, period = match.groups()
    return f"{int(hour):02d}:{minute} {period}"   # '9:30 pm' -> '09:30 PM'


def validate_movie(title, show_time, total_seats):
    title = title.strip()
    if not title:
        raise ValueError("Enter the movie title.")
    if total_seats <= 0:
        raise ValueError("Total seats must be more than 0.")
    return title, validate_show_time(show_time), total_seats


# ---------- movies ----------

def add_movie(conn, title, show_time, total_seats):
    title, show_time, total_seats = validate_movie(title, show_time, total_seats)
    with conn:
        return conn.execute(
            "INSERT INTO movies (title, show_time, total_seats) VALUES (?, ?, ?)",
            (title, show_time, total_seats),
        ).lastrowid


def get_movies(conn, search=""):
    """Return each movie with the number of seats still available.

    If search is given, only movies whose title contains it are returned
    (LIKE '%text%' = partial match, case-insensitive for English letters).
    """
    return conn.execute(
        """
        SELECT m.id, m.title, m.show_time,
               m.total_seats - COALESCE(SUM(b.seats), 0)
        FROM movies m LEFT JOIN bookings b ON b.movie_id = m.id
        WHERE m.title LIKE '%' || ? || '%'
        GROUP BY m.id
        ORDER BY m.id
        """,
        (search.strip(),),
    ).fetchall()


def get_movie(conn, movie_id):
    """Return (title, show_time, total_seats) of one movie."""
    row = conn.execute(
        "SELECT title, show_time, total_seats FROM movies WHERE id = ?", (movie_id,)
    ).fetchone()
    if row is None:
        raise ValueError("Movie not found.")
    return row


def booked_seats(conn, movie_id):
    return conn.execute(
        "SELECT COALESCE(SUM(seats), 0) FROM bookings WHERE movie_id = ?", (movie_id,)
    ).fetchone()[0]


def update_movie(conn, movie_id, title, show_time, total_seats):
    title, show_time, total_seats = validate_movie(title, show_time, total_seats)
    get_movie(conn, movie_id)  # raises if the movie doesn't exist
    already_booked = booked_seats(conn, movie_id)
    if total_seats < already_booked:
        raise ValueError(
            f"{already_booked} seats are already booked, so total seats "
            f"cannot be less than {already_booked}."
        )
    with conn:
        conn.execute(
            "UPDATE movies SET title = ?, show_time = ?, total_seats = ? WHERE id = ?",
            (title, show_time, total_seats, movie_id),
        )


def delete_movie(conn, movie_id):
    with conn:  # its bookings are deleted too (ON DELETE CASCADE)
        conn.execute("DELETE FROM movies WHERE id = ?", (movie_id,))


def available_seats(conn, movie_id):
    total_seats = get_movie(conn, movie_id)[2]
    return total_seats - booked_seats(conn, movie_id)


# ---------- bookings ----------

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


# ---------- summary ----------

def booking_summary(conn):
    """One row per movie: id, title, number of bookings, seats booked, seats left.

    LEFT JOIN keeps movies that have no bookings. COUNT(b.id) counts only real
    bookings (it gives 0 for those movies, where COUNT(*) would wrongly give 1).
    """
    return conn.execute(
        """
        SELECT m.id, m.title,
               COUNT(b.id),
               COALESCE(SUM(b.seats), 0),
               m.total_seats - COALESCE(SUM(b.seats), 0)
        FROM movies m LEFT JOIN bookings b ON b.movie_id = m.id
        GROUP BY m.id
        ORDER BY m.title
        """
    ).fetchall()
