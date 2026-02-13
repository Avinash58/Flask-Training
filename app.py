from flask import Flask, render_template
from flask_sqlalchemy import SQLAlchemy


app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///test.db"
db = SQLAlchemy(app)

class User(db.Model):
    id = db.Column(db.Integer , primary_key = True)
    name = db.Column(db.String(20))
    role = db.Column(db.String(20))

@app.route("/")
def hello_world():
    return "<p> hello world </p>"


@app.route("/add")
def add():
    student= User(name = "avinash" , role = "student")
    db.session.add(student)
    db.session.commit()

    return "<p>avinash added</p>"

@app.route("/show")
def show():
    users = User.query.get(1)
    

    return "<p>{user.name}!</p>"

@app.route("/update/<name>")
def update(name):
    users = User.query.get(3)
    users.name = name
    db.session.commit()

    return f"<p>update is done</p>"


@app.route("/delete/<int:id>")
def delete(id):
    users = User.query.get(id)
    users.name = name = None
    db.session.commit()

    return f"<p>delete is done</p>"

@app.route("/show_all")
def show_all():
   student = User.query.all()  # Fixed: lowercase 'user' and 'users'
   
   return render_template('index.html', User = student)
    

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug = True)
