from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta

app = Flask(__name__)
app.secret_key = "secret"
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///bookstore.db'
db = SQLAlchemy(app)

# ----------------- MODELS -----------------
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(50), default="user")  # admin / user

class Book(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    author = db.Column(db.String(200), nullable=False)
    category = db.Column(db.String(100))
    year = db.Column(db.Integer)
    price = db.Column(db.Float)
    status = db.Column(db.String(50), default="available")  # available / rented / sold

class Rental(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    book_id = db.Column(db.Integer, db.ForeignKey('book.id'))
    start_date = db.Column(db.DateTime, default=datetime.utcnow)
    end_date = db.Column(db.DateTime)
    type = db.Column(db.String(50))  # rent / buy

# ----------------- ROUTES -----------------
@app.route('/')
def index():
    sort_by = request.args.get("sort_by")
    if sort_by == "author":
        books = Book.query.order_by(Book.author).all()
    elif sort_by == "category":
        books = Book.query.order_by(Book.category).all()
    elif sort_by == "year":
        books = Book.query.order_by(Book.year).all()
    else:
        books = Book.query.all()
    return render_template("index.html", books=books)

@app.route('/register', methods=["GET","POST"])
def register():
    if request.method == "POST":
        username = request.form['username']
        password = generate_password_hash(request.form['password'])
        user = User(username=username, password=password)
        db.session.add(user)
        db.session.commit()
        flash("Регистрация успешна!")
        return redirect(url_for('login'))
    return render_template("register.html")

@app.route('/login', methods=["GET","POST"])
def login():
    if request.method == "POST":
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            session['user_id'] = user.id
            session['role'] = user.role
            return redirect(url_for("index"))
        else:
            flash("Неверные данные")
    return render_template("login.html")

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for("index"))

@app.route('/admin')
def admin():
    if session.get("role") != "admin":
        return redirect(url_for("index"))
    books = Book.query.all()
    return render_template("admin.html", books=books)

@app.route('/admin/add', methods=["GET","POST"])
def add_book():
    if session.get("role") != "admin":
        return redirect(url_for("index"))
    if request.method == "POST":
        book = Book(
            title=request.form["title"],
            author=request.form["author"],
            category=request.form["category"],
            year=int(request.form["year"]),
            price=float(request.form["price"]),
            status="available"
        )
        db.session.add(book)
        db.session.commit()
        return redirect(url_for("admin"))
    return render_template("add_book.html")

@app.route('/rent/<int:book_id>/<period>')
def rent(book_id, period):
    if "user_id" not in session:
        return redirect(url_for("login"))
    book = Book.query.get_or_404(book_id)
    if book.status != "available":
        flash("Книга недоступна")
        return redirect(url_for("index"))

    if period == "2w":
        end = datetime.utcnow() + timedelta(weeks=2)
    elif period == "1m":
        end = datetime.utcnow() + timedelta(days=30)
    elif period == "3m":
        end = datetime.utcnow() + timedelta(days=90)
    else:
        end = None  # покупка

    rental = Rental(user_id=session["user_id"], book_id=book.id, end_date=end, type="rent" if end else "buy")
    book.status = "rented" if end else "sold"
    db.session.add(rental)
    db.session.commit()
    flash("Операция успешно выполнена!")
    return redirect(url_for("index"))

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
