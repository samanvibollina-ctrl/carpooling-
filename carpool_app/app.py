from datetime import datetime
import sqlite3

from flask import Flask, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash


app = Flask(__name__)
app.secret_key = "change-this-secret-key"


def get_db():
    conn = sqlite3.connect("carpool.db")
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS rides (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            from_location TEXT NOT NULL,
            to_location TEXT NOT NULL,
            ride_date TEXT NOT NULL,
            ride_time TEXT NOT NULL,
            seats INTEGER NOT NULL,
            price INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
        """
    )
    conn.commit()
    conn.close()


@app.before_request
def setup_database():
    init_db()


def is_logged_in():
    return "user_id" in session


@app.route("/")
def home():
    if is_logged_in():
        return redirect(url_for("dashboard"))
    return redirect(url_for("signin"))


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        name = request.form["name"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        if not name or not email or not password:
            flash("All fields are required.")
            return redirect(url_for("signup"))

        try:
            conn = get_db()
            conn.execute(
                "INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
                (name, email, generate_password_hash(password)),
            )
            conn.commit()
            conn.close()
        except sqlite3.IntegrityError:
            flash("That email is already registered.")
            return redirect(url_for("signup"))

        flash("Account created. Please sign in.")
        return redirect(url_for("signin"))

    return render_template("signup.html")


@app.route("/signin", methods=["GET", "POST"])
def signin():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        conn.close()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            return redirect(url_for("dashboard"))

        flash("Invalid email or password.")
        return redirect(url_for("signin"))

    return render_template("signin.html")


@app.route("/dashboard")
def dashboard():
    if not is_logged_in():
        return redirect(url_for("signin"))

    conn = get_db()
    rides = conn.execute(
        """
        SELECT *
        FROM rides
        WHERE user_id = ?
        ORDER BY ride_date, ride_time
        """,
        (session["user_id"],),
    ).fetchall()
    conn.close()

    return render_template("dashboard.html", rides=rides)


@app.route("/rides")
def rides():
    if not is_logged_in():
        return redirect(url_for("signin"))

    conn = get_db()
    all_rides = conn.execute(
        """
        SELECT rides.*, users.name
        FROM rides
        JOIN users ON rides.user_id = users.id
        ORDER BY ride_date, ride_time
        """
    ).fetchall()
    conn.close()

    return render_template("rides.html", rides=all_rides)


@app.route("/post-ride", methods=["GET", "POST"])
def post_ride():
    if not is_logged_in():
        return redirect(url_for("signin"))

    if request.method == "POST":
        conn = get_db()
        conn.execute(
            """
            INSERT INTO rides
            (user_id, from_location, to_location, ride_date, ride_time, seats, price, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                session["user_id"],
                request.form["from_location"].strip(),
                request.form["to_location"].strip(),
                request.form["ride_date"],
                request.form["ride_time"],
                int(request.form["seats"]),
                int(request.form["price"]),
                datetime.now().isoformat(timespec="seconds"),
            ),
        )
        conn.commit()
        conn.close()

        flash("Ride posted successfully.")
        return redirect(url_for("dashboard"))

    return render_template("post_ride.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("signin"))


if __name__ == "__main__":
    app.run(debug=True, use_reloader=False)
