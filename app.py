from flask import Flask, request, jsonify, session, redirect, send_from_directory
import psycopg2
from psycopg2.extras import RealDictCursor
from werkzeug.security import check_password_hash, generate_password_hash
from functools import wraps
from dotenv import load_dotenv
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env", override=True)

app = Flask(__name__)

app.secret_key = os.getenv("SECRET_KEY")

if not app.secret_key:
    raise RuntimeError("SECRET_KEY is missing")

def get_database_connection():

    database_url = os.getenv("DATABASE_URL")

    if database_url:
        return psycopg2.connect(database_url)

    return psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        database=os.getenv("DB_NAME", "UNIVERSITY_DB"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD"),
        port=os.getenv("DB_PORT", "5432")
    )

def execute_query(query, params=None, fetch="all"):
    conn = get_database_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, params or ())

            if fetch == "one":
                result = cur.fetchone()
                conn.commit()
                return dict(result) if result else None

            if fetch == "all":
                result = cur.fetchall()
                conn.commit()
                return [dict(row) for row in result]

            conn.commit()
            return None

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def create_default_admin():
    username = os.getenv("ADMIN_USERNAME")
    password = os.getenv("ADMIN_PASSWORD")

    if not username or not password:
        raise RuntimeError("Admin credentials missing")

    username = username.strip()

    if len(username) > 50:
        raise RuntimeError("Admin username is too long.")

    if len(password) < 8:
        raise RuntimeError("Admin password must contain at least 8 characters.")

    password_hash = generate_password_hash(password)

    conn = get_database_connection()

    try:
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE admins
                SET password_hash = %s
                WHERE username = %s
            """, (password_hash, username))

            if cur.rowcount == 0:
                cur.execute("""
                    INSERT INTO admins (username, password_hash)
                    VALUES (%s, %s)
                """, (username, password_hash))

        conn.commit()
        print("Administrator credentials synchronized successfully.")

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def login_required(route):
    @wraps(route)
    def wrapper(*args, **kwargs):
        if session.get("admin_id") is None:
            return jsonify({
                "success": False,
                "message": "Please login first."
            }), 401

        return route(*args, **kwargs)

    return wrapper


ANNOUNCEMENT_QUERY = """
    SELECT a.announcement_id, a.title, a.content,
           a.department_id, d.name AS department_name, a.created_at
    FROM announcements a
    LEFT JOIN departments d
    ON a.department_id = d.department_id
"""


@app.route("/")
def home():
    return send_from_directory(str(BASE_DIR / "templates"), "index.html")


@app.route("/departments")
def departments_page():
    return send_from_directory(str(BASE_DIR / "templates"), "departments.html")


@app.route("/announcements")
def announcements_page():
    return send_from_directory(str(BASE_DIR / "templates"), "announcements.html")


@app.route("/login")
def login_page():
    if session.get("admin_id") is not None:
        return redirect("/admin")

    return send_from_directory(str(BASE_DIR / "templates"), "login.html")


@app.route("/admin")
def admin_page():
    if session.get("admin_id") is None:
        return redirect("/login")

    return send_from_directory(str(BASE_DIR / "templates"), "admin.html")


@app.route("/api/home")
def home_api():
    announcements = execute_query(
        ANNOUNCEMENT_QUERY + """
            ORDER BY a.created_at DESC
            LIMIT 3
        """
    )
    return jsonify(announcements)


@app.route("/api/departments")
def departments_api():
    departments = execute_query("""
        SELECT department_id, name, description
        FROM departments
        ORDER BY name ASC
    """)
    return jsonify(departments)


@app.route("/api/announcements")
def announcements_api():
    announcements = execute_query(
        ANNOUNCEMENT_QUERY + """
            ORDER BY a.created_at DESC
        """
    )
    return jsonify(announcements)


@app.route("/api/login", methods=["POST"])
def login_api():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "success": False,
            "message": "Invalid request."
        }), 400

    username = data.get("username")
    password = data.get("password")

    if not isinstance(username, str) or not isinstance(password, str):
        return jsonify({
            "success": False,
            "message": "Invalid username or password."
        }), 400

    admin = execute_query("""
        SELECT admin_id, username, password_hash
        FROM admins
        WHERE username = %s
    """, (username.strip(),), "one")

    if admin is None:
        return jsonify({
            "success": False,
            "message": "Invalid username or password."
        }), 401

    try:
        valid_password = check_password_hash(
            admin["password_hash"], password
        )
    except (ValueError, TypeError):
        valid_password = False

    if not valid_password:
        return jsonify({
            "success": False,
            "message": "Invalid username or password."
        }), 401

    session.clear()
    session["admin_id"] = admin["admin_id"]
    session.permanent = True

    return jsonify({
        "success": True,
        "message": "Login successful."
    })


@app.route("/api/session")
def session_api():
    return jsonify({
        "logged_in": session.get("admin_id") is not None
    })


@app.route("/api/logout", methods=["POST"])
def logout_api():
    session.clear()

    return jsonify({
        "success": True,
        "message": "Logged out successfully."
    })


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


@app.route("/api/admin")
@login_required
def admin_api():
    announcements = execute_query(
        ANNOUNCEMENT_QUERY + """
            ORDER BY a.created_at DESC
        """
    )
    return jsonify(announcements)


def validate_announcement(data):
    if not isinstance(data, dict):
        return None, None, None, "Invalid announcement information."

    title = data.get("title")
    content = data.get("content")
    department_id = data.get("department_id")

    if not isinstance(title, str) or not isinstance(content, str):
        return None, None, None, "Invalid announcement information."

    title = title.strip()
    content = content.strip()

    if not title or not content:
        return None, None, None, "Title and content are required."

    if len(title) > 200:
        return None, None, None, "Title must not exceed 200 characters."

    if department_id in (None, ""):
        return None, None, None, "Please select a department."

    try:
        department_id = int(department_id)

        if department_id <= 0:
            raise ValueError

    except (ValueError, TypeError):
        return None, None, None, "Invalid department."

    department = execute_query("""
        SELECT department_id
        FROM departments
        WHERE department_id = %s
    """, (department_id,), "one")

    if department is None:
        return None, None, None, "Department not found."

    return title, content, department_id, None


@app.route("/api/admin/add", methods=["POST"])
@login_required
def add_announcement():
    data = request.get_json(silent=True)

    title, content, department_id, error = validate_announcement(data)

    if error:
        return jsonify({
            "success": False,
            "message": error
        }), 400

    execute_query("""
        INSERT INTO announcements (title, content, department_id)
        VALUES (%s, %s, %s)
    """, (title, content, department_id), "none")

    return jsonify({
        "success": True,
        "message": "Announcement added successfully."
    })


@app.route("/api/admin/edit/<int:id>", methods=["GET"])
@login_required
def get_announcement(id):
    announcement = execute_query(
        ANNOUNCEMENT_QUERY + """
            WHERE a.announcement_id = %s
        """,
        (id,),
        "one"
    )

    if announcement is None:
        return jsonify({
            "success": False,
            "message": "Announcement not found."
        }), 404

    return jsonify(announcement)


@app.route("/api/admin/edit/<int:id>", methods=["POST"])
@login_required
def update_announcement(id):
    data = request.get_json(silent=True)

    title, content, department_id, error = validate_announcement(data)

    if error:
        return jsonify({
            "success": False,
            "message": error
        }), 400

    conn = get_database_connection()

    try:
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE announcements
                SET title = %s,
                    content = %s,
                    department_id = %s
                WHERE announcement_id = %s
            """, (title, content, department_id, id))

            if cur.rowcount == 0:
                conn.rollback()
                return jsonify({
                    "success": False,
                    "message": "Announcement not found."
                }), 404

            conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()

    return jsonify({
        "success": True,
        "message": "Announcement updated successfully."
    })


@app.route("/api/admin/delete/<int:id>", methods=["POST"])
@login_required
def delete_announcement(id):
    conn = get_database_connection()

    try:
        with conn.cursor() as cur:
            cur.execute("""
                DELETE FROM announcements
                WHERE announcement_id = %s
            """, (id,))

            if cur.rowcount == 0:
                conn.rollback()
                return jsonify({
                    "success": False,
                    "message": "Announcement not found."
                }), 404

            conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()

    return jsonify({
        "success": True,
        "message": "Announcement deleted successfully."
    })


if __name__ == "__main__":
    create_default_admin()

    app.run(
        debug=os.getenv("FLASK_DEBUG", "false").lower() == "true"
    )
