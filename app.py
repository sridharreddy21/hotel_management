from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3
import os

app = Flask(__name__)
app.secret_key = 'luxury_hotel_secret_key'


# ---------- Initialize Database ----------
def init_db():
    if not os.path.exists('database.db'):
        conn = sqlite3.connect('database.db')
        c = conn.cursor()

        # Create bookings table
        c.execute('''CREATE TABLE bookings (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT NOT NULL,
                        room_type TEXT NOT NULL,
                        nights INTEGER NOT NULL,
                        total REAL NOT NULL
                    )''')

        # Create rooms table
        c.execute('''CREATE TABLE rooms (
                        name TEXT PRIMARY KEY,
                        cost REAL,
                        available INTEGER,
                        image TEXT
                    )''')

        # ✅ 3 working Unsplash image URLs
        rooms = [
            (
                "Single",
                1000,
                5,
                "/static/images/single.jpg"
            ),
            (
                "Double",
                1800,
                5,
                "/static/images/double.jpg"
            ),
            (
                "Suite",
                3000,
                3,
                "/static/images/suite.jpg"
            )
        ]

        c.executemany('INSERT INTO rooms VALUES (?, ?, ?, ?)', rooms)
        conn.commit()
        conn.close()


# ---------- Homepage ----------
@app.route('/')
def index():
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    c.execute('SELECT * FROM rooms')
    rooms = c.fetchall()
    conn.close()
    return render_template('index.html', rooms=rooms)


# ---------- Booking ----------
@app.route('/book', methods=['GET', 'POST'])
def book():
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    c.execute('SELECT * FROM rooms')
    room_options = c.fetchall()
    conn.close()

    room_selected = request.args.get('room')

    if request.method == 'POST':
        name = request.form['name']
        room_type = request.form['room_type']
        nights = int(request.form['nights'])

        conn = sqlite3.connect('database.db')
        c = conn.cursor()
        c.execute('SELECT cost FROM rooms WHERE name = ?', (room_type,))
        cost = c.fetchone()[0]
        total = cost * nights
        c.execute('INSERT INTO bookings (name, room_type, nights, total) VALUES (?, ?, ?, ?)',
                  (name, room_type, nights, total))
        conn.commit()
        conn.close()
        return render_template('receipt.html', name=name, room_type=room_type, nights=nights, total=total)

    return render_template('book.html', room_options=room_options, room_selected=room_selected)


# ---------- Admin Login ----------
@app.route('/admin', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        if username == 'admin' and password == '1234':
            session['admin'] = True
            return redirect(url_for('dashboard'))
        else:
            return render_template('admin_login.html', error='Invalid username or password')

    return render_template('admin_login.html')


# ---------- Admin Dashboard ----------
@app.route('/dashboard')
def dashboard():
    if not session.get('admin'):
        return redirect(url_for('admin_login'))

    conn = sqlite3.connect('database.db')
    c = conn.cursor()

    c.execute('SELECT * FROM bookings')
    bookings = c.fetchall()

    c.execute('SELECT COUNT(*), SUM(total) FROM bookings')
    result = c.fetchone()
    total_bookings = result[0] if result[0] else 0
    total_revenue = result[1] if result[1] else 0

    conn.close()
    return render_template('admin_dashboard.html', bookings=bookings,
                           total_bookings=total_bookings, total_revenue=total_revenue)


# ---------- Edit Booking ----------
@app.route('/edit/<int:id>', methods=['GET', 'POST'])
def edit_booking(id):
    if not session.get('admin'):
        return redirect(url_for('admin_login'))

    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    if request.method == 'POST':
        name = request.form['name']
        room_type = request.form['room_type']
        nights = int(request.form['nights'])
        total = float(request.form['total'])
        c.execute('UPDATE bookings SET name=?, room_type=?, nights=?, total=? WHERE id=?',
                  (name, room_type, nights, total, id))
        conn.commit()
        conn.close()
        return redirect(url_for('dashboard'))
    else:
        c.execute('SELECT * FROM bookings WHERE id=?', (id,))
        booking = c.fetchone()
        conn.close()
        return render_template('edit_booking.html', booking=booking)


# ---------- Delete Booking ----------
@app.route('/delete/<int:id>', methods=['POST'])
def delete_booking(id):
    if not session.get('admin'):
        return redirect(url_for('admin_login'))

    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    c.execute('DELETE FROM bookings WHERE id=?', (id,))
    conn.commit()
    conn.close()
    return redirect(url_for('dashboard'))


# ---------- Logout ----------
@app.route('/logout')
def logout():
    session.pop('admin', None)
    return redirect(url_for('index'))


# ---------- Run App ----------
if __name__ == '__main__':
    init_db()
    app.run(debug=True)
