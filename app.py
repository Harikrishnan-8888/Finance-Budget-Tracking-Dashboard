from flask import Flask, render_template, request, redirect, url_for, send_file
from models import db, Income, Expense, Budget
from sqlalchemy import func
from openpyxl import Workbook
import io

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///finance.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

with app.app_context():
    db.create_all()

# ================= DASHBOARD =================

@app.route('/')
def index():
    incomes = Income.query.all()
    expenses = Expense.query.all()
    budgets = Budget.query.all()

    total_income = sum(i.amount for i in incomes)
    total_expenses = sum(e.amount for e in expenses)
    remaining = total_income - total_expenses

    # ---- Expense Category Chart ----
    expense_data = db.session.query(
        Expense.category, func.sum(Expense.amount)
    ).group_by(Expense.category).all()

    expense_labels = [x[0] for x in expense_data]
    expense_values = [float(x[1]) for x in expense_data]

    # ---- Income Category Chart ----
    income_data = db.session.query(
        Income.category, func.sum(Income.amount)
    ).group_by(Income.category).all()

    income_labels = [x[0] for x in income_data]
    income_values = [float(x[1]) for x in income_data]

    # ---- Budget Summary ----
    budget_summary = []

    for b in budgets:
        spent = db.session.query(func.sum(Expense.amount)).filter(
            Expense.category == b.category,
            Expense.date.like(f"{b.month}%")
        ).scalar() or 0

        remaining_budget = b.amount - spent
        status = "OK" if remaining_budget >= 0 else "OVER BUDGET"

        budget_summary.append({
            "id": b.id,
            "month": b.month,
            "category": b.category,
            "budget": b.amount,
            "spent": spent,
            "remaining": remaining_budget,
            "status": status
        })

    return render_template(
        "index.html",
        incomes=incomes,
        expenses=expenses,
        budgets=budgets,
        total_income=total_income,
        total_expenses=total_expenses,
        remaining=remaining,
        expense_labels=expense_labels,
        expense_values=expense_values,
        income_labels=income_labels,
        income_values=income_values,
        budget_summary=budget_summary
    )

# ================= ADD DATA =================

@app.route('/add_income', methods=['POST'])
def add_income():
    income = Income(
        date=request.form['date'],
        category=request.form['category'],
        amount=float(request.form['amount'])
    )
    db.session.add(income)
    db.session.commit()
    return redirect(url_for('index'))


@app.route('/add_expense', methods=['POST'])
def add_expense():
    expense = Expense(
        date=request.form['date'],
        category=request.form['category'],
        amount=float(request.form['amount'])
    )
    db.session.add(expense)
    db.session.commit()
    return redirect(url_for('index'))


@app.route('/add_budget', methods=['POST'])
def add_budget():
    budget = Budget(
        month=request.form['month'],
        category=request.form['category'],
        amount=float(request.form['amount'])
    )
    db.session.add(budget)
    db.session.commit()
    return redirect(url_for('index'))

# ================= DELETE =================

@app.route('/delete_income/<int:id>', methods=['POST'])
def delete_income(id):
    income = Income.query.get(id)
    if income:
        db.session.delete(income)
        db.session.commit()
    return redirect(url_for('index'))


@app.route('/delete_expense/<int:id>', methods=['POST'])
def delete_expense(id):
    expense = Expense.query.get(id)
    if expense:
        db.session.delete(expense)
        db.session.commit()
    return redirect(url_for('index'))


@app.route('/delete_budget/<int:id>')
def delete_budget(id):
    budget = Budget.query.get(id)
    if budget:
        db.session.delete(budget)
        db.session.commit()
    return redirect(url_for('index'))

# ================= EDIT BUDGET =================

@app.route('/edit_budget/<int:id>')
def edit_budget(id):
    budget = Budget.query.get(id)
    return render_template('edit_budget.html', budget=budget)


@app.route('/update_budget/<int:id>', methods=['POST'])
def update_budget(id):
    budget = Budget.query.get(id)
    if budget:
        budget.amount = float(request.form['amount'])
        db.session.commit()
    return redirect(url_for('index'))

# ================= MONTHLY SUMMARY =================

@app.route('/monthly_summary', methods=['GET', 'POST'])
def monthly_summary():
    selected_month = None
    total_income = 0
    total_expenses = 0
    category_summary = []

    if request.method == 'POST':
        selected_month = request.form['month']  # YYYY-MM

        total_income = db.session.query(
            func.sum(Income.amount)
        ).filter(
            Income.date.like(f"{selected_month}%")
        ).scalar() or 0

        total_expenses = db.session.query(
            func.sum(Expense.amount)
        ).filter(
            Expense.date.like(f"{selected_month}%")
        ).scalar() or 0

        category_summary = db.session.query(
            Expense.category,
            func.sum(Expense.amount)
        ).filter(
            Expense.date.like(f"{selected_month}%")
        ).group_by(Expense.category).all()

    savings = total_income - total_expenses

    return render_template(
        "monthly_summary.html",
        selected_month=selected_month,
        total_income=total_income,
        total_expenses=total_expenses,
        savings=savings,
        category_summary=category_summary
    )

# ================= CLEAR ALL =================

@app.route('/clear')
def clear():
    db.session.query(Income).delete()
    db.session.query(Expense).delete()
    db.session.query(Budget).delete()
    db.session.commit()
    return redirect(url_for('index'))

# ================= EXCEL DOWNLOAD =================

@app.route('/download_excel')
def download_excel():
    incomes = Income.query.all()
    expenses = Expense.query.all()

    wb = Workbook()

    ws1 = wb.active
    ws1.title = "Income Details"
    ws1.append(["Date", "Category", "Amount"])

    for i in incomes:
        ws1.append([i.date, i.category, i.amount])

    ws2 = wb.create_sheet(title="Expense Details")
    ws2.append(["Date", "Category", "Amount"])

    for e in expenses:
        ws2.append([e.date, e.category, e.amount])

    file_stream = io.BytesIO()
    wb.save(file_stream)
    file_stream.seek(0)

    return send_file(
        file_stream,
        as_attachment=True,
        download_name="Finance_Report.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

# ================= RUN =================

if __name__ == "__main__":
    app.run(debug=True)
