from flask import Flask, render_template, request, redirect, session
import pandas as pd
from model import detect_fraud
import sqlite3

app = Flask(__name__, template_folder=".")
app.secret_key = "secret123"


@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = request.form["username"]
        pwd = request.form["password"]

        if user and pwd:
            session["user"] = user
            return redirect("/dashboard")
        else:
            return "Please enter username and password"

    return render_template("login.html")


@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect("/")

    # 📊 LOAD DATA
    data = detect_fraud("transactions.csv")

    # 📅 DATE + MONTH
    data['date'] = pd.to_datetime(data['date'])
    data['month'] = data['date'].dt.month_name()

    # 🔍 FILTERS
    department = request.args.get("department")
    date = request.args.get("date")
    month = request.args.get("month")
    fraud_filter = request.args.get("fraud")

    if department:
        data = data[data["department"] == department]

    if date:
        data = data[data["date"].astype(str) == date]

    if month:
        data = data[data["month"] == month]

    if fraud_filter == "yes":
        data = data[data["fraud"] == "Yes"]

    # 🛑 EMPTY CHECK
    is_empty = data.empty

    # 📊 COUNTS
    fraud_count = int((data["fraud"] == "Yes").sum())
    normal_count = int((data["fraud"] == "No").sum())

    # 📊 DEPARTMENT CHART
    dept_counts = {k: int(v) for k, v in data['department'].value_counts().to_dict().items()}

    # 📈 TREND GRAPH
    trend = data.groupby('date')['amount'].sum()

    if trend.empty:
        trend_data = {"dates": [], "amounts": []}
    else:
        trend_data = {
            "dates": trend.index.astype(str).tolist(),
            "amounts": [int(x) for x in trend.values.tolist()]
        }

    # 🔮 PREDICTION
    recent_fraud = data[data["fraud"] == "Yes"]

    if len(data) == 0:
        prediction = "⚠ No data available"
    elif len(recent_fraud) > len(data) * 0.3:
        prediction = "🚨 High risk of future fraud detected"
    else:
        prediction = "✅ Low risk of future fraud"

    # 🎯 FINAL RENDER
    return render_template("dashboard.html",
        data=data.to_dict(orient="records"),
        fraud=fraud_count,
        normal=normal_count,
        prediction=prediction,
        dept_counts=dept_counts,
        trend_data=trend_data,
        is_empty=is_empty
    )


# 🚨 REPORT FUNCTION
@app.route("/notify", methods=["POST"])
def notify():
    txn_id = request.form.get("id")

    data = pd.read_csv("transactions.csv")
    data.loc[data["transaction_id"] == int(txn_id), "reported"] = "Yes"
    data.to_csv("transactions.csv", index=False)

    conn = sqlite3.connect("alerts.db")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS alerts (
            transaction_id TEXT,
            message TEXT
        )
    """)
    conn.execute("INSERT INTO alerts VALUES (?, ?)", 
                 (txn_id, "Suspicious transaction reported"))
    conn.commit()
    conn.close()

    return redirect("/dashboard")


# 📊 ALERT PAGE
@app.route("/alerts")
def alerts():
    conn = sqlite3.connect("alerts.db")
    data = conn.execute("SELECT * FROM alerts").fetchall()
    conn.close()

    return render_template("alerts.html", alerts=data)


# 🚀 RUN
if __name__ == "__main__":
    app.run(debug=True)