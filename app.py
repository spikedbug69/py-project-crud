import tkinter as tk
from tkinter import messagebox, ttk

import database as db

BG = "#f5f3ff"
CARD = "#ffffff"
DARK = "#1f074b"
ACCENT = "#16a34a"
TEXT = "#000000"

def style_setup(root):
    # colors and fonts
    root.configure(bg=BG)
    style = ttk.Style(root)
    style.theme_use("clam") # to allow custome color
    style.configure(".", font=("Arial", 12, "bold" ), background=BG, foreground=TEXT)
    style.configure("Card.TFrame", background=CARD)
    style.configure("Card.TLabel", background=CARD)
    style.configure("Heading.TLabel", background=CARD, font=("Arial", 12, "bold"))
    style.configure("Header.TLabel", background=DARK, foreground="white", font=("Arial", 18, "bold"), padding=(20, 14))
    style.configure("TNotebook.Tab", padding=(18, 8))
    style.map("TNotebook.Tab", background=[("selected", CARD)])
    style.configure("TButton", padding=(10, 6))
    style.configure("Accent.TButton", background=ACCENT, foreground="white")
    style.map("Accent.TButton", background=[("active", "#a61e4d")])
    style.configure("Treeview", rowheight=28, background=CARD, fieldbackground=CARD)
    style.configure("Treeview.Heading", background=DARK, foreground="white", font=("Arial", 10, "bold"), padding=6)
    style.map("Treeview.Heading", background=[("active", DARK)])
    style.map("Treeview", background=[("selected", ACCENT)], foreground=[("selected", "white")])

class BookingApp :
    def __init__(self,root,conn):
        self.conn = conn
        root.title("Ajay Movie Booking")
        root.geometry("1080x720")
        root.minsize(800, 560)
        style_setup(root)
        
        ttk.Label(root, text="Ajay Movie Booking", style="Header.TLabel").pack(fill="x")
        tabs = ttk.Notebook(root)
        tabs.pack(fill="both", expand=True, padx=12, pady=12)
        
        #1. Movies
        movie_tab = ttk.Frame(tabs, padding=10)
        tabs.add(movie_tab, text="Movies")
        side = self.make_side_panel(movie_tab)
        self.search_var = self.make_search_bar(movie_tab)
        self.movies = self.make_table(movie_tab, ("ID", "Title", "Show time", "Available"))
        
        self.customer_var, self.seats_var = self.make_form(
            side, "Book tickets", ("Customer", "Seats"))
        self.make_button(side, "Book selected movie", self.book, "Accent.TButton")
        self.title_var, self.time_var, self.total_var = self.make_form(
            side, "Manage movies", ("Title", "Show time (HH:MM AM/PM)", "Total seats"))
        self.make_button(side, "Add movie", self.add_movie)
        self.make_button(side, "Update selected movie", self.update_movie)
        self.make_button(side, "Delete selected movie", self.delete_movie)
        self.movies.bind("<<TreeviewSelect>>", self.fill_movie_form)
        
        #2. Booking
        booking_tab = ttk.Frame(tabs, padding=10)
        tabs.add(booking_tab, text="Bookings")
        side = self.make_side_panel(booking_tab)
        self.bookings = self.make_table(
            booking_tab, ("ID", "Customer", "Movie", "Show time", "Seats"))

        self.edit_customer_var, self.edit_seats_var = self.make_form(
            side, "Edit booking", ("Customer", "Seats"))
        self.make_button(side, "Update booking", self.update_booking, "Accent.TButton")
        self.make_button(side, "Cancel booking", self.cancel_booking)
        self.bookings.bind("<<TreeviewSelect>>", self.fill_booking_form)

        #3. Summary
        summary_tab = ttk.Frame(tabs, padding=10)
        tabs.add(summary_tab, text="Booking summary")
        self.summary = self.make_table(
            summary_tab, ("ID", "Movie", "Bookings", "Seats booked", "Available"))

        self.refresh()
    
    # Making window and components    
    def make_side_panel(self, parent):
        panel = ttk.Frame(parent, style="Card.TFrame", padding=14)
        panel.pack(side="right", fill="y", padx=(10, 0))
        return panel
    
    def make_form(self, parent, heading, labels):
        ttk.Label(parent, text=heading, style="Heading.TLabel").pack(anchor="w", pady=(6, 4))
        variables = []
        for label in labels:
            variable = tk.StringVar()
            ttk.Label(parent, text=label, style="Card.TLabel").pack(anchor="w")
            ttk.Entry(parent, textvariable=variable, width=26).pack(fill="x", pady=(0, 4))
            variables.append(variable)
        return variables
    
    def make_search_bar(self, parent):
        bar = ttk.Frame(parent)
        bar.pack(side="top", fill="x", pady=(0, 8))
        variable = tk.StringVar()
        ttk.Label(bar, text="Search title:").pack(side="left")
        entry = ttk.Entry(bar, textvariable=variable, width=30)
        entry.pack(side="left", padx=6)
        entry.bind("<Return>", lambda event: self.search())
        ttk.Button(bar, text="Search", command=self.search).pack(side="left", padx=2)
        ttk.Button(bar, text="Show all", command=self.clear_search).pack(side="left", padx=2)
        return variable

    def make_button(self, parent, text, command, style="TButton"):
        ttk.Button(parent, text=text, command=command, style=style).pack(fill="x", pady=2)
    
    
    def make_table(self, parent, columns):
        table = ttk.Treeview(parent, columns=columns, show="headings", selectmode="browse")
        for column in columns:
            table.heading(column, text=column)
            table.column(column, width=50 if column == "ID" else 110, anchor="center")
        table.tag_configure("stripe", background="#eef0f7")
        scrollbar = ttk.Scrollbar(parent, orient="vertical", command=table.yview)
        table.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        table.pack(side="left", fill="both", expand=True)
        return table
    
    
    def refresh(self):
        for table, rows in ((self.movies, db.get_movies(self.conn, self.search_var.get())),
                            (self.bookings, db.get_bookings(self.conn)),
                            (self.summary, db.booking_summary(self.conn))):
            selected = table.selection()
            table.delete(*table.get_children())
            for index, row in enumerate(rows):
                tags = ("stripe",) if index % 2 else ()
                table.insert("", "end", iid=str(row[0]), values=row, tags=tags)
            if selected and table.exists(selected[0]):
                table.selection_set(selected[0])
                
    def select_id(self, table, what):
        selection = table.selection()
        if not selection:
            messagebox.showwarning("No selection", f"Select a {what} first.")
            return None
        return int(selection[0])
    
    def read_number(self, variable):
        try:
            no = int(variable.get())
        except ValueError:
            no = 0
        if no <= 0:
            raise ValueError("Seats must be a number above 0.")
        return no
    
    def read_booking_form(self, customer_var, seats_var):
        customer = customer_var.get().strip()
        if not customer:
            raise ValueError("Enter the customer name.")
        return customer, self.read_number(seats_var)
    
    def fill_booking_form(self, event=None):
        selection = self.bookings.selection()
        if selection:
            booking_id = int(selection[0])
            for row_id, customer, _movie, _time, seats in db.get_bookings(self.conn):
                if row_id == booking_id:
                    self.edit_customer_var.set(customer)
                    self.edit_seats_var.set(str(seats))
                    
    def fill_movie_form(self, event=None):
        selection = self.movies.selection()
        if selection:
            title, show_time, total_seats = db.get_movie(self.conn, int(selection[0]))
            self.title_var.set(title)
            self.time_var.set(show_time)
            self.total_var.set(str(total_seats))

    def read_movie_form(self):
        title = self.title_var.get().strip()
        show_time = self.time_var.get().strip()
        if not title or not show_time:
            raise ValueError("Enter the details ")
        return title, show_time, self.read_number(self.total_var)

    def clear_movie_form(self):
        for variable in (self.title_var, self.time_var, self.total_var):
            variable.set("")

    # button actionss
    def add_movie(self):
        try:
            db.add_movie(self.conn, *self.read_movie_form())
        except ValueError as error:
            messagebox.showwarning("Check input", str(error))
            return
        self.clear_movie_form()
        self.refresh()

    def update_movie(self):
        movie_id = self.select_id(self.movies, "movie")
        if movie_id is None:
            return
        try:
            db.update_movie(self.conn, movie_id, *self.read_movie_form())
        except ValueError as error:
            messagebox.showwarning("Can't update", str(error))
            return
        self.refresh()
        messagebox.showinfo("Updated", "Movie details updated.")

    def search(self):
        self.refresh()
        if self.search_var.get().strip() and not self.movies.get_children():
            messagebox.showinfo("Search", "No movies match that title.")

    def clear_search(self):
        self.search_var.set("")
        self.refresh()
        
    
    def delete_movie(self):
        movie_id = self.select_id(self.movies, "movie")
        if movie_id is not None and messagebox.askyesno("Confirm", "Delete this movie?"):
            db.delete_movie(self.conn, movie_id)
            self.clear_movie_form()
            self.refresh()
            
    def book(self):
        movie_id = self.select_id(self.movies, "movie")
        if movie_id is None:
            return
        try:
            db.book_seats(self.conn, movie_id,
                          *self.read_booking_form(self.customer_var, self.seats_var))
        except ValueError as error:
            messagebox.showwarning("Cannot book", str(error))
            return
        self.customer_var.set("")
        self.seats_var.set("")
        self.refresh()
        messagebox.showinfo("Booked", "Your tickets are booked.")

    def update_booking(self):
        booking_id = self.select_id(self.bookings, "booking")
        if booking_id is None:
            return
        try:
            db.update_booking(self.conn, booking_id,
                              *self.read_booking_form(self.edit_customer_var, self.edit_seats_var))
        except ValueError as error:
            messagebox.showwarning("Can't update", str(error))
            return
        self.refresh()
        
    def cancel_booking(self):
        booking_id = self.select_id(self.bookings, "booking")
        if booking_id is not None and messagebox.askyesno("Confirm", "Cancel this booking?"):
            db.cancel_booking(self.conn, booking_id)
            self.refresh()
            
def main() :
    conn = db.connect()
    root = tk.Tk()
    BookingApp(root, conn)
    root.mainloop()
    conn.close()
        
if __name__== "__main__":
    main()
