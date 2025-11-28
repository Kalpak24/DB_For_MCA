from flask import Flask, render_template, request, redirect, url_for, session, flash
from config import MONGO_URI, SECRET_KEY, UPLOAD_FOLDER, ALLOWED_EXTENSIONS
from pymongo import MongoClient
from bson import ObjectId
import os, datetime
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = SECRET_KEY
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

client = MongoClient(MONGO_URI)
db = client["library_management"]
users = db["users"]
books = db["books"]
issues = db["issues"]

# Utility to check allowed file type
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route('/')
def index():
    return render_template('index.html')

# ----------- REGISTER -----------
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        data = {
            "name": request.form['name'],
            "email": request.form['email'],
            "password": request.form['password']
        }
        if users.find_one({"email": data["email"]}):
            flash("Email already exists!", "danger")
            return redirect(url_for('register'))
        users.insert_one(data)
        flash("Registration successful! Please login.", "success")
        return redirect(url_for('login'))
    return render_template('register.html')

# ----------- LOGIN -----------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        user = users.find_one({"email": email, "password": password})
        if user:
            session['user_id'] = str(user['_id'])
            session['name'] = user['name']
            return redirect(url_for('dashboard'))
        else:
            flash("Invalid credentials!", "danger")
    return render_template('login.html')

# ----------- LOGOUT -----------
@app.route('/logout')
def logout():
    session.clear()
    flash("Logged out successfully!", "info")
    return redirect(url_for('login'))

# ----------- DASHBOARD -----------
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('dashboard.html', name=session['name'])

# ----------- ADD BOOK (with image) -----------
@app.route('/add_book', methods=['GET', 'POST'])
def add_book():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    if request.method == 'POST':
        title = request.form['title']
        author = request.form['author']
        category = request.form['category']
        quantity = int(request.form['quantity'])
        image_file = request.files.get('image')

        image_filename = None
        if image_file and allowed_file(image_file.filename):
            filename = secure_filename(image_file.filename)
            image_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
            image_file.save(image_path)
            image_filename = filename

        book = {
            "title": title,
            "author": author,
            "category": category,
            "quantity": quantity,
            "image": image_filename
        }

        books.insert_one(book)
        flash("Book added successfully!", "success")
        return redirect(url_for('view_books'))

    return render_template('add_book.html')

# ----------- VIEW BOOKS -----------
@app.route('/view_books')
def view_books():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    all_books = list(books.find())
    return render_template('view_books.html', books=all_books)

# ----------- ISSUE BOOK -----------
@app.route('/issue_book', methods=['GET', 'POST'])
def issue_book():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    if request.method == 'POST':
        book_id = request.form['book_id']
        user_name = request.form['user_name']
        issue_date = datetime.datetime.now().strftime("%Y-%m-%d")

        book = books.find_one({"_id": ObjectId(book_id)})

        if book and book['quantity'] > 0:
            issues.insert_one({
                "book_id": book_id,
                "book_title": book['title'],
                "user_name": user_name,
                "issue_date": issue_date
            })
            books.update_one({"_id": ObjectId(book_id)}, {"$inc": {"quantity": -1}})
            flash("Book issued successfully!", "success")
        else:
            flash("Book not available!", "danger")
        return redirect(url_for('view_issues'))

    all_books = list(books.find({"quantity": {"$gt": 0}}))
    return render_template('issue_book.html', books=all_books)

# ----------- VIEW ISSUES -----------
@app.route('/view_issues')
def view_issues():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    all_issues = list(issues.find())
    return render_template('view_issues.html', issues=all_issues)

# ----------- RETURN BOOK -----------
@app.route('/return_book/<issue_id>')
def return_book(issue_id):
    issue = issues.find_one({"_id": ObjectId(issue_id)})
    if issue:
        books.update_one({"_id": ObjectId(issue['book_id'])}, {"$inc": {"quantity": 1}})
        issues.delete_one({"_id": ObjectId(issue_id)})
        flash("Book returned successfully!", "info")
    return redirect(url_for('view_issues'))


if __name__ == '__main__':
    app.run(debug=True)
