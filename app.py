from flask import Flask, render_template, request, redirect, url_for, session, send_file, flash, g
from models import db, Sale, User
from werkzeug.security import generate_password_hash, check_password_hash
import pandas as pd
import os
from io import BytesIO
from statsmodels.tsa.statespace.sarimax import SARIMAX
import traceback
from datetime import datetime
from models import db

app = Flask(__name__)
app.secret_key = "yoursecretkey"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///sales_data.db"
db.init_app(app)

# Create tables and admin user
with app.app_context():
    db.create_all()
    if not User.query.filter_by(username="admin").first():
        admin_user = User(
            username="admin",
            password=generate_password_hash("admin123"),
            role="admin"
        )
        db.session.add(admin_user)
        db.session.commit()

# --------- REGISTER ---------
@app.route("/", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        role = request.form["role"]

        if User.query.filter_by(username=username).first():
            flash("Username already exists. Please login.", "warning")
            return redirect("/login")

        hashed_password = generate_password_hash(password)
        new_user = User(username=username, password=hashed_password, role=role)
        db.session.add(new_user)
        db.session.commit()

        session["user_id"] = new_user.id
        session["role"] = new_user.role
        session["logged_in"] = True
        return redirect("/dashboard")
    return render_template("register.html")

# --------- LOGIN ---------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password, password):
            session["user_id"] = user.id
            session["role"] = user.role
            session["logged_in"] = True
            return redirect("/dashboard")
        else:
            flash("Invalid username or password", "danger")
            return redirect("/login")
    return render_template("login.html")

# --------- LOGOUT ---------
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

# --------- DASHBOARD ---------
@app.route("/dashboard")
def dashboard():
    if not session.get("user_id") or not session.get("logged_in"):
        return redirect("/login")

    sales = Sale.query.all()
    df = pd.DataFrame([{
        "date": s.date,
        "gross": s.gross_sale,
        "discount": s.discount,
        "rebate": s.rebate,
        "cash_discount": s.cash_discount,
        "net": s.net_sale
    } for s in sales])

    if not df.empty:
        df["date"] = pd.to_datetime(df["date"])
        df["month"] = df["date"].dt.to_period("M").dt.to_timestamp()
        df = df.groupby("month")[["gross", "discount", "rebate", "cash_discount", "net"]].sum().reset_index()
        labels = df["month"].dt.strftime("%b %Y").tolist()
        gross_data = df["gross"].tolist()
        net_data = df["net"].tolist()
        total_gross = sum(df["gross"])
        total_deductions = sum(df["discount"] + df["rebate"] + df["cash_discount"])
        total_net = sum(df["net"])
    else:
        labels, gross_data, net_data = [], [], []
        total_gross, total_deductions, total_net = 0, 0, 0

    return render_template("dashboard.html",
                           gross=total_gross,
                           total_deductions=total_deductions,
                           net=total_net,
                           labels=labels,
                           gross_data=gross_data,
                           net_data=net_data)

# --------- ADD SALE ---------
@app.route('/add_sale', methods=['GET', 'POST'])
def add_sale():
    if request.method == 'POST':
        try:
            # Get data from form
            date_str = request.form['date']  # e.g., '2025-07-18'
            product_name = request.form['product_name']
            gross_sale = float(request.form['gross_sale'])
            discount = float(request.form['discount'])
            rebate = float(request.form['rebate'])
            cash_discount = float(request.form['cash_discount'])
            net_sale = gross_sale - (discount + rebate + cash_discount)

            # Convert string to date
            date_obj = datetime.strptime(date_str, '%Y-%m-%d').date()

            # Create Sale object
            new_sale = Sale(
                date=date_obj,
                product_name=product_name,
                gross_sale=gross_sale,
                discount=discount,
                rebate=rebate,
                cash_discount=cash_discount,
                net_sale=net_sale
            )

            # Add to DB
            db.session.add(new_sale)
            db.session.commit()
            flash('Sale added successfully!')
            return redirect(url_for('sales_history'))

        except Exception as e:
            flash(f'Error: {str(e)}')
            return redirect(url_for('add_sale'))

    return render_template('add_sale.html')

@app.route("/sales_history_filtered", methods=["GET", "POST"])
def filtered_sales_history():
    if not session.get("user_id") or not session.get("logged_in"):
        return redirect("/login")

    query = Sale.query

    if request.method == "POST":
        start_date = request.form.get("start_date")
        product = request.form.get("product")

        if start_date:
            query = query.filter(Sale.date >= start_date)
        if product:
            query = query.filter(Sale.product_name.ilike(f"%{product}%"))

    sales = query.all()
    return render_template("sales_history.html", sales=sales)


# --------- EDIT SALE ---------


@app.route("/edit_sale/<int:id>", methods=["GET", "POST"])
def edit_sale(id):
    sale = Sale.query.get_or_404(id)
    
    if request.method == "POST":
        try:
            # ✅ Convert string to date object
            sale.date = datetime.strptime(request.form['date'], '%Y-%m-%d').date()
            sale.product_name = request.form['product_name']
            sale.gross_sale = float(request.form['gross_sale'])
            sale.discount = float(request.form['discount'])
            sale.rebate = float(request.form['rebate'])
            sale.cash_discount = float(request.form['cash_discount'])

            sale.net_sale = sale.gross_sale - sale.discount - sale.rebate - sale.cash_discount

            db.session.commit()
            flash("Sale updated successfully!", "success")
            return redirect(url_for("sales_history"))
        except Exception as e:
            db.session.rollback()  # Required to clear failed session
            flash(f"Error updating sale: {str(e)}", "danger")

    return render_template("edit_sale.html", sale=sale)



# --------- DELETE SALE ---------
@app.route("/delete_sale/<int:id>")
def delete_sale(id):
    if not session.get("user_id") or not session.get("logged_in"):
        return redirect("/login")
    sale = Sale.query.get_or_404(id)
    db.session.delete(sale)
    db.session.commit()
    return redirect(url_for("sales_history"))

# --------- SALES HISTORY ---------
@app.route("/sales_history", methods=["GET", "POST"])
def sales_history():
    if not session.get("user_id") or not session.get("logged_in"):
        return redirect("/login")

    query = Sale.query
    if request.method == "POST":
        start_date = request.form.get("start_date")
        end_date = request.form.get("end_date")
        product = request.form.get("product")
        if start_date:
            query = query.filter(Sale.date >= start_date)
        if end_date:
            query = query.filter(Sale.date <= end_date)
        if product:
            query = query.filter(Sale.product_name.like(f"%{product}%"))

    sales = query.all()
    return render_template("sales_history.html", sales=sales)

# --------- RESET SALES (Admin) ---------
@app.route("/reset_sales")
def reset_sales():
    if not session.get("user_id") or not session.get("logged_in") or session.get("role") != "admin":
        return "Unauthorized", 403
    db.session.query(Sale).delete()
    db.session.commit()
    return redirect(url_for("dashboard"))

# --------- EXPORT TO EXCEL ---------
@app.route("/export")
def export():
    sales = Sale.query.all()
    data = [{
        "Date": s.date,
        "Product": s.product_name,
        "Gross Sale": s.gross_sale,
        "Discount": s.discount,
        "Rebate": s.rebate,
        "Cash Discount": s.cash_discount,
        "Net Sale": s.net_sale
    } for s in sales]
    df = pd.DataFrame(data)
    os.makedirs("exports", exist_ok=True)
    filename = "exports/sales_data.xlsx"
    df.to_excel(filename, index=False)
    return send_file(filename, as_attachment=True)

# --------- FORECAST ---------
@app.route("/forecast")
def forecast():
    if not session.get("user_id") or not session.get("logged_in"):
        return redirect("/login")
    try:
        # Get all sales records
        sales = Sale.query.all()
        if len(sales) < 3:
            return "Not enough data for forecasting. Please add more records."

        # Build DataFrame
        df = pd.DataFrame([{"date": s.date, "net": s.net_sale} for s in sales])
        df["date"] = pd.to_datetime(df["date"])
        df["month"] = df["date"].dt.to_period("M").dt.to_timestamp()
        df = df.groupby("month")[["net"]].sum().reset_index()
        df.set_index("month", inplace=True)

        if len(df) < 3:
            return "Not enough monthly data."

        # Fit SARIMAX model
        model = SARIMAX(df["net"], order=(1, 1, 1), seasonal_order=(1, 1, 1, 12))
        results = model.fit(disp=False)

        # Forecast next 6 months
        forecast = results.forecast(steps=6)

        # Create datetime index starting from next month
        last_month = df.index[-1]
        forecast_index = pd.date_range(start=last_month + pd.DateOffset(months=1), periods=6, freq='MS')

        # Format labels and data
        labels = [d.strftime("%b %Y") for d in forecast_index]
        forecast_data = forecast.tolist()

        return render_template("forecast.html", labels=labels, forecast_data=forecast_data)
    except Exception:
        return f"<pre>{traceback.format_exc()}</pre>"

# --------- DOWNLOAD FORECAST ---------
@app.route("/download_forecast")
def download_forecast():
    try:
        sales = Sale.query.all()
        df = pd.DataFrame([{"date": s.date, "net": s.net_sale} for s in sales])

        if df.empty:
            return "No data available for forecasting."

        df["date"] = pd.to_datetime(df["date"])
        df["month"] = df["date"].dt.to_period("M").dt.to_timestamp()
        df = df.groupby("month")[["net"]].sum()

        if len(df) < 3:
            return "Not enough monthly data to forecast."

        model = SARIMAX(df["net"], order=(1, 1, 1), seasonal_order=(1, 1, 1, 12))
        results = model.fit(disp=False)
        forecast = results.forecast(steps=6)

        output = BytesIO()
        forecast_df = forecast.to_frame(name="Forecasted Sales")
        forecast_df.index.name = "Month"
        forecast_df.to_excel(output)
        output.seek(0)

        return send_file(output, as_attachment=True, download_name="sales_forecast.xlsx")

    except Exception as e:
        import traceback
        return f"<pre>{traceback.format_exc()}</pre>"

# --------- RUN ---------
if __name__ == "__main__":
    app.run(debug=True)