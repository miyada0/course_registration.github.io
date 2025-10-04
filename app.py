from flask import Flask, render_template, request, redirect, url_for, session, jsonify
import sqlite3
import re

app = Flask(__name__)
app.secret_key = "secret123"

# Centralized course list
COURSES = [
    "Python Programming", "Web Development", "Data Science", "Machine Learning",
    "Cyber Security", "Artificial Intelligence", "Cloud Computing", "Blockchain Technology",
    "Mobile App Development", "DevOps Essentials", "Database Management", "Computer Networks",
    "Operating Systems", "Software Engineering", "Game Development", "Digital Marketing",
    "Internet of Things", "Computer Vision", "UI/UX Design", "Full Stack Development",
    "Ethical Hacking", "Augmented Reality", "Virtual Reality", "Embedded Systems",
    "Big Data Analytics", "Robotics", "Quantum Computing", "Natural Language Processing",
    "Microservices Architecture", "Kubernetes Essentials"
]


def table_name(course):
    """Turn a course name into a safe table name"""
    return re.sub(r'\W', '_', course.replace(' ', '_'))

# ---------------- Database ----------------


def init_db():
    conn = sqlite3.connect('database.db')
    c = conn.cursor()

    # Registration table
    c.execute('''CREATE TABLE IF NOT EXISTS registration (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT,
                    college TEXT,
                    admission_no TEXT,
                    reg_no TEXT,
                    phone TEXT,
                    email TEXT,
                    username TEXT UNIQUE,
                    password TEXT
                )''')

    # Create table for each course (all user details included)
    for course in COURSES:
        table = table_name(course)
        c.execute(f'''CREATE TABLE IF NOT EXISTS "{table}" (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        student_name TEXT,
                        username TEXT,
                        email TEXT,
                        phone TEXT,
                        college TEXT,
                        admission_no TEXT,
                        reg_no TEXT
                    )''')

    conn.commit()
    conn.close()

# ---------------- Routes ----------------


@app.route('/')
def home():
    return redirect(url_for('login'))


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        data = (
            request.form['name'], request.form['college'],
            request.form['admission_no'], request.form['reg_no'],
            request.form['phone'], request.form['email'],
            request.form['username'], request.form['password']
        )
        try:
            conn = sqlite3.connect('database.db')
            c = conn.cursor()
            c.execute('''INSERT INTO registration 
                         (name,college,admission_no,reg_no,phone,email,username,password)
                         VALUES (?,?,?,?,?,?,?,?)''', data)
            conn.commit()
            conn.close()

            # save session & go to courses
            session['username'] = data[6]
            session['name'] = data[0]
            session['email'] = data[5]
            session['admission_no'] = data[2]
            session['reg_no'] = data[3]
            session['phone'] = data[4]
            session['college'] = data[1]

            return redirect(url_for('courses'))
        except sqlite3.IntegrityError:
            return render_template('register.html', error="Username already exists.")
    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    msg = ""
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        conn = sqlite3.connect('database.db')
        c = conn.cursor()
        c.execute("SELECT * FROM registration WHERE username=?", (username,))
        user = c.fetchone()
        conn.close()

        if user is None:
            msg = "User not found."
        elif user[8] != password:
            msg = "Incorrect password."
        else:
            session['username'] = user[7]
            session['name'] = user[1]
            session['email'] = user[6]
            session['admission_no'] = user[3]
            session['reg_no'] = user[4]
            session['phone'] = user[5]
            session['college'] = user[2]
            return redirect(url_for('courses'))
    return render_template('login.html', message=msg)


@app.route('/courses', methods=['GET', 'POST'])
def courses():
    if 'username' not in session:
        return redirect(url_for('login'))

    registered_courses = []
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    for course in COURSES:
        table = table_name(course)
        try:
            c.execute(
                f"SELECT 1 FROM \"{table}\" WHERE email=?", (session['email'],))
            if c.fetchone():
                registered_courses.append(course)
        except sqlite3.OperationalError:
            pass
    conn.close()

    return render_template('courses.html', courses=COURSES, registered_courses=registered_courses)


@app.route('/register_course', methods=['POST'])
def register_course():
    if 'username' not in session:
        return jsonify({"status": "error", "message": "Login required"})

    course = request.form.get('course', '')
    if course not in COURSES:
        return jsonify({"status": "error", "message": "Invalid course selection"})

    table = table_name(course)

    conn = sqlite3.connect('database.db')
    c = conn.cursor()

    try:
        # Check if already registered
        c.execute(
            f'''SELECT 1 FROM "{table}" WHERE email=?''', (session['email'],))
        if c.fetchone():
            conn.close()
            return jsonify({"status": "error", "message": "Already registered for this course"})

        # Insert registration
        c.execute(f'''INSERT INTO "{table}" 
                      (student_name, username, email, phone, college, admission_no, reg_no)
                      VALUES (?, ?, ?, ?, ?, ?, ?)''',
                  (session['name'], session['username'], session['email'], session['phone'],
                   session['college'], session['admission_no'], session['reg_no']))
        conn.commit()
        conn.close()
        return jsonify({"status": "ok", "message": "Registered successfully!"})
    except sqlite3.OperationalError as e:
        conn.close()
        return jsonify({"status": "error", "message": f"Database error: {str(e)}"})


@app.route('/profile')
def profile():
    if 'username' not in session:
        return redirect(url_for('login'))

    registered_courses = []
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    for course in COURSES:
        table = table_name(course)
        try:
            c.execute(
                f"SELECT * FROM \"{table}\" WHERE email=?", (session['email'],))
            if c.fetchone():
                registered_courses.append(course)
        except sqlite3.OperationalError:
            pass
    conn.close()

    return render_template('profile.html', user=session, registered_courses=registered_courses)


@app.route('/reset', methods=['GET', 'POST'])
def reset():
    message = ""
    if request.method == 'POST':
        username = request.form.get('username')
        new_password = request.form.get('new_password')
        conn = sqlite3.connect('database.db')
        c = conn.cursor()
        c.execute("SELECT * FROM registration WHERE username=?", (username,))
        user = c.fetchone()
        if not user:
            message = "User not found."
        else:
            c.execute("UPDATE registration SET password=? WHERE username=?",
                      (new_password, username))
            conn.commit()
            message = "Password updated successfully."
        conn.close()
    return render_template('reset.html', message=message)


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


# ---------------- Run ----------------
if __name__ == '__main__':
    init_db()
    app.run(debug=True)
