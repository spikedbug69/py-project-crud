# Python Basic Project – Movie Booking System

This project is a simple movie booking application developed using Python to demonstrate my understanding of **CRUD operations** and database integration. It has a Tkinter desktop interface and stores its data in SQLite.

The application is structured into two Python files:

```text
├── app.py
└── database.py
```

- **app.py:** Handles the application's functionality and user interactions (Tkinter window, tabs, forms and buttons).
- **database.py:** Manages database operations and validation, and creates the `movies.db` SQLite database file, which stores the application's data.

## Requirements

- Python 3.8 or newer
- Tkinter (included with Python on Windows and macOS; on Ubuntu/Debian install it with `sudo apt install python3-tk`)
- No other packages are needed; `sqlite3` is part of the Python standard library.

## How to run

```bash
git clone https://github.com/spikedbug69/py-project-crud.git
cd py-project-crud
python3 app.py
```

The `movies.db` file is created automatically the first time the app starts.

## Features

### Movies tab
- **Add a movie** – enter the title, show time and total seats, then click *Add movie*.
- **Update a movie** – click a movie in the table; its details fill the form. Change the title, show time or total seats and click *Update selected movie*. The total seats cannot be set lower than the seats already booked for that movie.
- **Delete a movie** – select it and click *Delete selected movie* (its bookings are deleted too).
- **Search by title** – type all or part of a title in the search box and press *Search* or Enter. The search is partial and case-insensitive (for example `ava` finds `Avatar`). The results show the show time and available seats. *Show all* clears the search.
- **Book tickets** – select a movie, enter the customer name and number of seats, and click *Book selected movie*.

### Bookings tab
- View all bookings, edit the customer name or seats of a booking, or cancel it.

### Booking summary tab
One row per movie with the total number of bookings, total seats booked and remaining available seats. Movies with no bookings are included and show 0 bookings.

### Show time validation
Show times must be entered as `HH:MM AM/PM` (for example `09:30 PM`). Lower-case `am/pm` and a single-digit hour such as `9:30 pm` are accepted and saved in the standard form `09:30 PM`. Invalid times such as `13:00 PM`, `9:5 PM` or `930 PM` are rejected with a message explaining the correct format.

## Implementation notes

- **Update movie:** `update_movie()` sums the movie's booked seats and refuses a capacity lower than that sum.
- **Search:** `get_movies(conn, search)` uses `WHERE title LIKE '%' || ? || '%'`, a parameterised query, so user input is never inserted directly into SQL.
- **Summary:** `booking_summary()` uses a `LEFT JOIN` so movies without bookings still appear, and `COUNT(b.id)` (not `COUNT(*)`) so those movies show 0 bookings instead of 1.
- **Validation:** `validate_show_time()` uses a regular expression and lives in `database.py`, so every add and update is checked whichever screen it comes from.
