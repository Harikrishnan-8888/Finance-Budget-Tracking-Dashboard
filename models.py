from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class Income(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.String(20))
    category = db.Column(db.String(100))
    source = db.Column(db.String(100))
    amount = db.Column(db.Float)

class Expense(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.String(20))
    category = db.Column(db.String(100))
    amount = db.Column(db.Float)

class Budget(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    month = db.Column(db.String(7))
    category = db.Column(db.String(100))
    amount = db.Column(db.Float)
