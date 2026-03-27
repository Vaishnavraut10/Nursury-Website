from flask import Flask, render_template, request, jsonify
import sqlite3, re, os
from werkzeug.security import generate_password_hash

# ---------------- APP CONFIG ----------------
app = Flask(__name__, template_folder="templates", static_folder="static")
DB_PATH = os.path.join(os.path.dirname(__file__), 'database.db')


# ---------------- DATABASE FUNCTIONS ----------------
def get_db():
    """Connect to SQLite database."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create database and users table if they don't exist."""
    if not os.path.exists(DB_PATH):
        print("🔧 Creating new database at:", DB_PATH)
    conn = get_db()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            username TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            phone TEXT,
            address TEXT,
            landmark TEXT,
            pincode TEXT
        )
    ''')
    conn.commit()
    conn.close()
    print("✅ Database initialized successfully.")


# Initialize database at startup
init_db()


# ---------------- ROUTES ----------------
@app.route('/')
def home():
    """Homepage route."""
    return render_template('index.html')


@app.route('/registration')
def registration():
    """Registration page route."""
    return render_template('registration.html')


@app.route('/register', methods=['POST'])
def register_user():
    """Handle form submission and save to SQLite."""
    data = request.form

    # Extract data safely
    first_name = data.get('firstName', '').strip()
    last_name = data.get('lastName', '').strip()
    username = data.get('username', '').strip()
    password = data.get('password', '').strip()
    email = data.get('email', '').strip()
    phone = data.get('phone', '').strip()
    address = data.get('address', '').strip()
    landmark = data.get('landmark', '').strip()
    pincode = data.get('pincode', '').strip()

    # ---------------- VALIDATION ----------------
    errors = {}

    # Required fields
    if not all([first_name, last_name, username, password, email]):
        errors["form"] = "All required fields must be filled."

    # Password length
    if password and len(password) < 8:
        errors["password"] = "Password must be at least 8 characters long."

    # Email format
    if email and not re.match(r"[^@]+@[^@]+\.[^@]+", email):
        errors["email"] = "Invalid email format."

    # Phone (Indian number validation)
    if phone and not re.match(r'^(?:\+91[\-\s]?|0)?[6-9]\d{9}$', phone):
        errors["phone"] = "Invalid Indian phone number."

    # Pincode (6 digits)
    if pincode and not re.match(r'^\d{6}$', pincode):
        errors["pincode"] = "Invalid 6-digit pincode."

    if errors:
        return jsonify({"ok": False, "errors": errors}), 400

    # ---------------- DATABASE INSERTION ----------------
    conn = get_db()
    cur = conn.execute("SELECT id FROM users WHERE email = ?", (email,))
    if cur.fetchone():
        conn.close()
        return jsonify({"ok": False, "errors": {"email": "This email is already registered!"}}), 409

    password_hash = generate_password_hash(password)

    try:
        conn.execute('''
            INSERT INTO users (first_name, last_name, username, password_hash, email, phone, address, landmark, pincode)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (first_name, last_name, username, password_hash, email, phone, address, landmark, pincode))
        conn.commit()
        print(f"✅ New user registered: {email}")
    except sqlite3.Error as e:
        conn.rollback()
        print("❌ Database error:", e)
        return jsonify({"ok": False, "errors": {"database": str(e)}}), 500
    finally:
        conn.close()

    return jsonify({"ok": True, "message": "Registration successful!"}), 201


# ---------------- ADMIN ROUTE (View Registered Users) ----------------
@app.route('/admin/users')
def admin_users():
    """Show all registered users in an HTML table."""
    conn = get_db()
    users = conn.execute("SELECT id, first_name, last_name, email, phone, username FROM users").fetchall()
    conn.close()
    return render_template('admin_users.html', users=users)


# ---------------- CUSTOM ERROR PAGES ----------------
@app.errorhandler(404)
def not_found(e):
    """Custom 404 error page."""
    return render_template('404.html'), 404


@app.errorhandler(500)
def internal_error(e):
    """Custom internal error page."""
    return render_template('500.html'), 500


# ---------------- MAIN ENTRY ----------------
if __name__ == '__main__':
    print("✅ Flask app is running at: http://127.0.0.1:5000")
    print("Available routes:")
    print(app.url_map)
    app.run(debug=True)