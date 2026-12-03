from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
from functools import wraps
from datetime import datetime, date
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "change-this-secret-key-before-deployment"
DB_NAME = "hotel.db"

def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    conn = get_db()
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS customers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        phone TEXT NOT NULL,
        email TEXT,
        address TEXT
    );
    CREATE TABLE IF NOT EXISTS rooms (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        room_number TEXT UNIQUE NOT NULL,
        room_type TEXT NOT NULL,
        price REAL NOT NULL,
        capacity INTEGER NOT NULL,
        status TEXT NOT NULL DEFAULT 'Available'
    );
    CREATE TABLE IF NOT EXISTS bookings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id INTEGER NOT NULL,
        room_id INTEGER NOT NULL,
        check_in TEXT NOT NULL,
        check_out TEXT NOT NULL,
        guests INTEGER NOT NULL,
        total_amount REAL NOT NULL,
        status TEXT NOT NULL DEFAULT 'Booked',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(customer_id) REFERENCES customers(id),
        FOREIGN KEY(room_id) REFERENCES rooms(id)
    );
    CREATE TABLE IF NOT EXISTS payments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        booking_id INTEGER NOT NULL,
        amount REAL NOT NULL,
        payment_method TEXT NOT NULL,
        payment_date TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(booking_id) REFERENCES bookings(id)
    );
    """)
    user = conn.execute("SELECT id FROM users WHERE username='admin'").fetchone()
    if not user:
        conn.execute("INSERT INTO users(username, password_hash) VALUES (?, ?)",
                     ("admin", generate_password_hash("admin123")))
    count = conn.execute("SELECT COUNT(*) AS n FROM rooms").fetchone()["n"]
    if count == 0:
        sample_rooms = [
            ("101", "Single", 1200, 1, "Available"),
            ("102", "Double", 2000, 2, "Available"),
            ("201", "Deluxe", 3000, 3, "Available"),
            ("202", "Suite", 5000, 4, "Available")
        ]
        conn.executemany("INSERT INTO rooms(room_number, room_type, price, capacity, status) VALUES (?, ?, ?, ?, ?)", sample_rooms)
    conn.commit()
    conn.close()

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

@app.route("/")
def home():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
        conn.close()
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            return redirect(url_for("dashboard"))
        flash("Invalid username or password.", "error")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/dashboard")
@login_required
def dashboard():
    conn = get_db()
    stats = {
        "customers": conn.execute("SELECT COUNT(*) n FROM customers").fetchone()["n"],
        "rooms": conn.execute("SELECT COUNT(*) n FROM rooms").fetchone()["n"],
        "bookings": conn.execute("SELECT COUNT(*) n FROM bookings").fetchone()["n"],
        "revenue": conn.execute("SELECT COALESCE(SUM(amount),0) n FROM payments").fetchone()["n"]
    }
    recent = conn.execute("""
        SELECT b.id, c.name customer, r.room_number, b.check_in, b.check_out, b.status
        FROM bookings b JOIN customers c ON c.id=b.customer_id
        JOIN rooms r ON r.id=b.room_id ORDER BY b.id DESC LIMIT 6
    """).fetchall()
    conn.close()
    return render_template("dashboard.html", stats=stats, recent=recent)

@app.route("/customers", methods=["GET", "POST"])
@login_required
def customers():
    conn = get_db()
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        phone = request.form.get("phone", "").strip()
        email = request.form.get("email", "").strip()
        address = request.form.get("address", "").strip()
        if not name or not phone:
            flash("Customer name and phone are required.", "error")
        else:
            conn.execute("INSERT INTO customers(name, phone, email, address) VALUES(?,?,?,?)",
                         (name, phone, email, address))
            conn.commit()
            flash("Customer added successfully.", "success")
        conn.close()
        return redirect(url_for("customers"))
    rows = conn.execute("SELECT * FROM customers ORDER BY id DESC").fetchall()
    conn.close()
    return render_template("customers.html", customers=rows)

@app.route("/customers/delete/<int:customer_id>", methods=["POST"])
@login_required
def delete_customer(customer_id):
    conn = get_db()
    used = conn.execute("SELECT COUNT(*) n FROM bookings WHERE customer_id=?", (customer_id,)).fetchone()["n"]
    if used:
        flash("This customer has bookings and cannot be deleted.", "error")
    else:
        conn.execute("DELETE FROM customers WHERE id=?", (customer_id,))
        conn.commit()
        flash("Customer deleted.", "success")
    conn.close()
    return redirect(url_for("customers"))

@app.route("/rooms", methods=["GET", "POST"])
@login_required
def rooms():
    conn = get_db()
    if request.method == "POST":
        number = request.form.get("room_number", "").strip()
        room_type = request.form.get("room_type", "")
        try:
            price = float(request.form.get("price", "0"))
            capacity = int(request.form.get("capacity", "1"))
            if not number or price <= 0 or capacity < 1:
                raise ValueError()
            conn.execute("INSERT INTO rooms(room_number, room_type, price, capacity) VALUES(?,?,?,?)",
                         (number, room_type, price, capacity))
            conn.commit()
            flash("Room added successfully.", "success")
        except sqlite3.IntegrityError:
            flash("Room number already exists.", "error")
        except ValueError:
            flash("Enter valid room details.", "error")
        conn.close()
        return redirect(url_for("rooms"))
    rows = conn.execute("SELECT * FROM rooms ORDER BY room_number").fetchall()
    conn.close()
    return render_template("rooms.html", rooms=rows)

@app.route("/rooms/status/<int:room_id>", methods=["POST"])
@login_required
def room_status(room_id):
    status = request.form.get("status")
    if status not in ["Available", "Maintenance"]:
        flash("Invalid room status.", "error")
    else:
        conn = get_db()
        conn.execute("UPDATE rooms SET status=? WHERE id=?", (status, room_id))
        conn.commit()
        conn.close()
        flash("Room status updated.", "success")
    return redirect(url_for("rooms"))

@app.route("/bookings", methods=["GET", "POST"])
@login_required
def bookings():
    conn = get_db()
    if request.method == "POST":
        try:
            customer_id = int(request.form["customer_id"])
            room_id = int(request.form["room_id"])
            check_in = date.fromisoformat(request.form["check_in"])
            check_out = date.fromisoformat(request.form["check_out"])
            guests = int(request.form["guests"])
            if check_out <= check_in or check_in < date.today() or guests < 1:
                raise ValueError()
            room = conn.execute("SELECT * FROM rooms WHERE id=?", (room_id,)).fetchone()
            if not room or room["status"] != "Available" or guests > room["capacity"]:
                flash("Selected room is unavailable or does not have enough capacity.", "error")
            else:
                overlap = conn.execute("""
                    SELECT COUNT(*) n FROM bookings
                    WHERE room_id=? AND status IN ('Booked','Checked In')
                    AND NOT (check_out <= ? OR check_in >= ?)
                """, (room_id, check_in.isoformat(), check_out.isoformat())).fetchone()["n"]
                if overlap:
                    flash("This room is already booked for the selected dates.", "error")
                else:
                    nights = (check_out - check_in).days
                    total = nights * room["price"]
                    conn.execute("""INSERT INTO bookings(customer_id,room_id,check_in,check_out,guests,total_amount)
                                    VALUES(?,?,?,?,?,?)""",
                                 (customer_id, room_id, check_in.isoformat(), check_out.isoformat(), guests, total))
                    conn.commit()
                    flash(f"Booking created. Total amount: ₹{total:.2f}", "success")
        except (ValueError, KeyError):
            flash("Please enter valid booking details. Check-out must be after check-in.", "error")
        conn.close()
        return redirect(url_for("bookings"))
    customer_rows = conn.execute("SELECT * FROM customers ORDER BY name").fetchall()
    room_rows = conn.execute("SELECT * FROM rooms WHERE status='Available' ORDER BY room_number").fetchall()
    booking_rows = conn.execute("""
        SELECT b.*, c.name customer, r.room_number, r.room_type
        FROM bookings b JOIN customers c ON c.id=b.customer_id
        JOIN rooms r ON r.id=b.room_id ORDER BY b.id DESC
    """).fetchall()
    conn.close()
    return render_template("bookings.html", customers=customer_rows, rooms=room_rows, bookings=booking_rows)

@app.route("/bookings/status/<int:booking_id>/<action>", methods=["POST"])
@login_required
def booking_status(booking_id, action):
    actions = {"checkin": "Checked In", "checkout": "Checked Out", "cancel": "Cancelled"}
    if action not in actions:
        flash("Invalid booking action.", "error")
        return redirect(url_for("bookings"))
    conn = get_db()
    booking = conn.execute("SELECT * FROM bookings WHERE id=?", (booking_id,)).fetchone()
    if not booking:
        flash("Booking not found.", "error")
    elif action == "checkin" and booking["status"] == "Booked":
        conn.execute("UPDATE bookings SET status='Checked In' WHERE id=?", (booking_id,))
        flash("Guest checked in.", "success")
    elif action == "checkout" and booking["status"] == "Checked In":
        conn.execute("UPDATE bookings SET status='Checked Out' WHERE id=?", (booking_id,))
        flash("Guest checked out.", "success")
    elif action == "cancel" and booking["status"] == "Booked":
        conn.execute("UPDATE bookings SET status='Cancelled' WHERE id=?", (booking_id,))
        flash("Booking cancelled.", "success")
    else:
        flash("This action is not available for the current booking status.", "error")
    conn.commit()
    conn.close()
    return redirect(url_for("bookings"))

@app.route("/payments", methods=["GET", "POST"])
@login_required
def payments():
    conn = get_db()
    if request.method == "POST":
        try:
            booking_id = int(request.form["booking_id"])
            amount = float(request.form["amount"])
            method = request.form["payment_method"]
            booking = conn.execute("SELECT * FROM bookings WHERE id=?", (booking_id,)).fetchone()
            paid = conn.execute("SELECT COALESCE(SUM(amount),0) n FROM payments WHERE booking_id=?", (booking_id,)).fetchone()["n"]
            if not booking or amount <= 0 or amount > booking["total_amount"] - paid + 0.001:
                flash("Invalid payment amount or booking.", "error")
            elif method not in ["Cash", "UPI", "Card", "Bank Transfer"]:
                flash("Choose a valid payment method.", "error")
            else:
                conn.execute("INSERT INTO payments(booking_id,amount,payment_method) VALUES(?,?,?)",
                             (booking_id, amount, method))
                conn.commit()
                flash("Payment recorded successfully.", "success")
        except (ValueError, KeyError):
            flash("Enter valid payment details.", "error")
        conn.close()
        return redirect(url_for("payments"))
    booking_rows = conn.execute("""
        SELECT b.id, c.name customer, r.room_number, b.total_amount,
        COALESCE((SELECT SUM(p.amount) FROM payments p WHERE p.booking_id=b.id),0) paid
        FROM bookings b JOIN customers c ON c.id=b.customer_id
        JOIN rooms r ON r.id=b.room_id
        WHERE b.status != 'Cancelled' ORDER BY b.id DESC
    """).fetchall()
    payment_rows = conn.execute("""
        SELECT p.*, c.name customer, b.id booking_id
        FROM payments p JOIN bookings b ON b.id=p.booking_id
        JOIN customers c ON c.id=b.customer_id ORDER BY p.id DESC
    """).fetchall()
    conn.close()
    return render_template("payments.html", bookings=booking_rows, payments=payment_rows)

@app.route("/reports")
@login_required
def reports():
    conn = get_db()
    rows = conn.execute("""
        SELECT b.id, c.name customer, r.room_number, b.check_in, b.check_out,
        b.total_amount, b.status,
        COALESCE((SELECT SUM(p.amount) FROM payments p WHERE p.booking_id=b.id),0) paid
        FROM bookings b JOIN customers c ON c.id=b.customer_id
        JOIN rooms r ON r.id=b.room_id ORDER BY b.id DESC
    """).fetchall()
    total_revenue = conn.execute("SELECT COALESCE(SUM(amount),0) n FROM payments").fetchone()["n"]
    conn.close()
    return render_template("reports.html", bookings=rows, total_revenue=total_revenue)

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
