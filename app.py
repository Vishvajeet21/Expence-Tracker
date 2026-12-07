import csv
import json
import os
import calendar
from datetime import datetime, timedelta
from flask import Flask, render_template, request, redirect, url_for, send_file, jsonify

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Configure Flask with both templates and static paths
app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, "templates"),
    static_folder=os.path.join(BASE_DIR, "static")
)

CSV_FILE = os.path.join(BASE_DIR, "expenses.csv")
BUDGET_FILE = os.path.join(BASE_DIR, "budget.json")

DEFAULT_CATEGORIES = [
    "Food",
    "Travel",
    "Shopping",
    "Bills",
    "Entertainment",
    "Education",
    "Health",
    "Other"
]

CATEGORY_ICONS = {
    "Food": "",
    "Travel": "",
    "Shopping": "",
    "Bills": "",
    "Entertainment": "",
    "Education": "",
    "Health": "",
    "Other": ""
}

CATEGORY_COLORS = {
    "Food": "#6366F1",       # Indigo
    "Travel": "#0EA5E9",     # Sky Blue
    "Shopping": "#EC4899",   # Pink
    "Bills": "#F59E0B",      # Amber
    "Entertainment": "#8B5CF6", # Purple
    "Education": "#10B981",  # Emerald
    "Health": "#EF4444",     # Rose
    "Other": "#64748B"       # Slate
}

# --------------------------------------------------
# CREATE / MIGRATE FILES
# --------------------------------------------------
def create_files():
    if not os.path.exists(CSV_FILE):
        with open(CSV_FILE, "w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(["id", "Date", "Description", "Category", "Amount", "PaymentMethod", "Notes"])
    else:
        try:
            rows = []
            with open(CSV_FILE, "r", newline="", encoding="utf-8") as file:
                reader = csv.reader(file)
                headers = next(reader, None)
                if headers and "id" not in headers:
                    for idx, row in enumerate(reader):
                        if len(row) >= 4:
                            rows.append({
                                "id": f"exp_{int(datetime.now().timestamp())}_{idx}",
                                "Date": row[0],
                                "Description": row[1],
                                "Category": row[2],
                                "Amount": row[3],
                                "PaymentMethod": "UPI",
                                "Notes": ""
                            })
                    with open(CSV_FILE, "w", newline="", encoding="utf-8") as outfile:
                        writer = csv.DictWriter(outfile, fieldnames=["id", "Date", "Description", "Category", "Amount", "PaymentMethod", "Notes"])
                        writer.writeheader()
                        writer.writerows(rows)
        except Exception:
            pass

    if not os.path.exists(BUDGET_FILE):
        default_budget = {
            "budget": 15000.0,
            "category_budgets": {
                "Food": 4000.0,
                "Travel": 2500.0,
                "Shopping": 2000.0,
                "Bills": 3000.0,
                "Entertainment": 1500.0,
                "Education": 1000.0,
                "Health": 1000.0,
                "Other": 1000.0
            }
        }
        with open(BUDGET_FILE, "w", encoding="utf-8") as file:
            json.dump(default_budget, file, indent=2)


# --------------------------------------------------
# GET / SAVE BUDGET
# --------------------------------------------------
def get_budget_data():
    create_files()
    try:
        with open(BUDGET_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)
            budget = float(data.get("budget", 0))
            category_budgets = data.get("category_budgets", {})
            cleaned_cat_budgets = {}
            for cat in DEFAULT_CATEGORIES:
                cleaned_cat_budgets[cat] = float(category_budgets.get(cat, 0))
            for cat, val in category_budgets.items():
                if cat not in cleaned_cat_budgets:
                    try:
                        cleaned_cat_budgets[cat] = float(val)
                    except (ValueError, TypeError):
                        cleaned_cat_budgets[cat] = 0.0
            return {
                "budget": budget,
                "category_budgets": cleaned_cat_budgets
            }
    except Exception:
        return {
            "budget": 0.0,
            "category_budgets": {cat: 0.0 for cat in DEFAULT_CATEGORIES}
        }


def save_budget_data(data):
    create_files()
    with open(BUDGET_FILE, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2)


# --------------------------------------------------
# GET / SAVE EXPENSES
# --------------------------------------------------
def get_expenses():
    create_files()
    expenses = []
    if not os.path.exists(CSV_FILE):
        return expenses

    with open(CSV_FILE, "r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        for idx, row in enumerate(reader):
            try:
                amt_str = row.get("Amount", "0").replace(",", "").strip()
                amount = float(amt_str) if amt_str else 0.0
                item_id = row.get("id") or f"exp_{idx}"
                date = row.get("Date", "").strip() or datetime.now().strftime("%Y-%m-%d")
                description = row.get("Description", "").strip() or "Untitled"
                category = row.get("Category", "").strip() or "Other"
                payment_method = row.get("PaymentMethod", "").strip() or "UPI"
                notes = row.get("Notes", "").strip()

                expenses.append({
                    "id": item_id,
                    "Date": date,
                    "Description": description,
                    "Category": category,
                    "Amount": amount,
                    "PaymentMethod": payment_method,
                    "Notes": notes,
                    "icon": CATEGORY_ICONS.get(category, ""),
                    "color": CATEGORY_COLORS.get(category, "#64748B")
                })
            except Exception:
                continue

    return expenses


def save_all_expenses(expenses):
    create_files()
    with open(CSV_FILE, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=["id", "Date", "Description", "Category", "Amount", "PaymentMethod", "Notes"])
        writer.writeheader()
        for exp in expenses:
            writer.writerow({
                "id": exp.get("id", ""),
                "Date": exp.get("Date", ""),
                "Description": exp.get("Description", ""),
                "Category": exp.get("Category", "Other"),
                "Amount": exp.get("Amount", 0),
                "PaymentMethod": exp.get("PaymentMethod", "UPI"),
                "Notes": exp.get("Notes", "")
            })


# --------------------------------------------------
# REAL-TIME ANALYTICS COMPUTATION ENGINE
# --------------------------------------------------
def calculate_analytics(all_expenses, budget_data, selected_filter=None):
    now = datetime.now()
    current_month_key = now.strftime("%Y-%m")

    # Available months
    month_set = {current_month_key}
    for e in all_expenses:
        if len(e["Date"]) >= 7:
            month_set.add(e["Date"][:7])
    available_months = sorted(list(month_set), reverse=True)

    filter_val = selected_filter or current_month_key

    # Date range filtering
    filtered_expenses = []
    display_title = "Current Month"

    if filter_val == "all":
        filtered_expenses = list(all_expenses)
        display_title = "All Time"
    elif filter_val == "7days":
        cutoff = (now - timedelta(days=7)).strftime("%Y-%m-%d")
        filtered_expenses = [e for e in all_expenses if e["Date"] >= cutoff]
        display_title = "Last 7 Days"
    elif filter_val == "30days":
        cutoff = (now - timedelta(days=30)).strftime("%Y-%m-%d")
        filtered_expenses = [e for e in all_expenses if e["Date"] >= cutoff]
        display_title = "Last 30 Days"
    else:
        # Standard Month string YYYY-MM
        filtered_expenses = [e for e in all_expenses if e["Date"].startswith(filter_val)]
        try:
            dt = datetime.strptime(filter_val, "%Y-%m")
            display_title = dt.strftime("%B %Y")
        except ValueError:
            display_title = filter_val

    # Budget info
    budget = float(budget_data.get("budget", 0.0))
    category_budgets = budget_data.get("category_budgets", {})

    total_spent = sum(e["Amount"] for e in filtered_expenses)
    remaining = budget - total_spent
    percentage = (total_spent / budget * 100) if budget > 0 else 0
    progress_percentage = min(percentage, 100)

    # Days in current month & velocity
    days_in_month = calendar.monthrange(now.year, now.month)[1]
    day_of_month = now.day
    days_left = max(1, days_in_month - day_of_month + 1)

    daily_avg_spent = (total_spent / max(1, day_of_month)) if (day_of_month > 0 and total_spent > 0) else 0.0
    daily_allowance = (max(0.0, remaining) / days_left) if (budget > 0 and remaining > 0) else 0.0
    projected_total = daily_avg_spent * days_in_month if (filter_val == current_month_key) else total_spent

    # Runway estimation: how many days remaining until budget is exhausted at current pace?
    if daily_avg_spent > 0 and remaining > 0:
        runway_days = round(remaining / daily_avg_spent, 1)
    elif remaining <= 0:
        runway_days = 0.0
    else:
        runway_days = float(days_left)

    # Category breakdown
    categories = {}
    for cat in DEFAULT_CATEGORIES:
        categories[cat] = {
            "name": cat,
            "icon": CATEGORY_ICONS.get(cat, ""),
            "color": CATEGORY_COLORS.get(cat, "#64748B"),
            "spent": 0.0,
            "limit": float(category_budgets.get(cat, 0.0)),
            "count": 0,
            "percentage_of_total": 0.0,
            "budget_percentage": 0.0,
            "status": "normal"
        }

    for exp in filtered_expenses:
        cat = exp["Category"]
        if cat not in categories:
            categories[cat] = {
                "name": cat,
                "icon": CATEGORY_ICONS.get(cat, ""),
                "color": CATEGORY_COLORS.get(cat, "#64748B"),
                "spent": 0.0,
                "limit": float(category_budgets.get(cat, 0.0)),
                "count": 0,
                "percentage_of_total": 0.0,
                "budget_percentage": 0.0,
                "status": "normal"
            }
        categories[cat]["spent"] += exp["Amount"]
        categories[cat]["count"] += 1

    active_categories = {}
    for cat, info in categories.items():
        if total_spent > 0:
            info["percentage_of_total"] = round((info["spent"] / total_spent) * 100, 1)
        if info["limit"] > 0:
            info["budget_percentage"] = round((info["spent"] / info["limit"]) * 100, 1)
            if info["spent"] > info["limit"]:
                info["status"] = "exceeded"
            elif info["budget_percentage"] >= 80:
                info["status"] = "warning"
            else:
                info["status"] = "healthy"
        else:
            info["status"] = "unlimited"

        if info["spent"] > 0 or info["limit"] > 0:
            active_categories[cat] = info

    sorted_categories = dict(sorted(active_categories.items(), key=lambda item: item[1]["spent"], reverse=True))

    # Payment method breakdown
    payment_methods = {}
    for exp in filtered_expenses:
        pm = exp.get("PaymentMethod") or "Other"
        payment_methods[pm] = payment_methods.get(pm, 0.0) + exp["Amount"]

    # Daily Spending Timeline (for interactive SVG graph)
    daily_map = {}
    for exp in filtered_expenses:
        d = exp["Date"]
        daily_map[d] = daily_map.get(d, 0.0) + exp["Amount"]

    # Sort chronological for graph
    timeline = []
    for d in sorted(daily_map.keys()):
        timeline.append({
            "date": d,
            "amount": round(daily_map[d], 2),
            "label": d[5:] if len(d) >= 10 else d
        })

    # Recurring Expense Detection
    # Look for repeating descriptions across all expenses or tagged keywords
    desc_occurrences = {}
    recurring_keywords = ["bill", "rent", "wifi", "subscription", "netflix", "spotify", "gym", "recharge", "electricity", "insurance", "cloud"]
    for exp in all_expenses:
        d_lower = exp["Description"].strip().lower()
        if d_lower not in desc_occurrences:
            desc_occurrences[d_lower] = {
                "title": exp["Description"].strip(),
                "category": exp["Category"],
                "amounts": [],
                "dates": set()
            }
        desc_occurrences[d_lower]["amounts"].append(exp["Amount"])
        desc_occurrences[d_lower]["dates"].add(exp["Date"])

    recurring_candidates = []
    total_recurring_monthly = 0.0
    for d_lower, item in desc_occurrences.items():
        is_keyword = any(kw in d_lower for kw in recurring_keywords)
        is_repeated = len(item["dates"]) >= 2
        if is_keyword or is_repeated:
            avg_amt = sum(item["amounts"]) / len(item["amounts"])
            recurring_candidates.append({
                "title": item["title"],
                "category": item["category"],
                "icon": "",
                "avg_amount": round(avg_amt, 2),
                "frequency": "Monthly" if len(item["dates"]) >= 2 else "Periodic",
                "occurrences": len(item["amounts"])
            })
            total_recurring_monthly += avg_amt

    # Financial Health Score (0 - 100)
    health_score = 100
    if budget <= 0:
        health_score = 75
        health_status = "Not Set"
        health_badge = "neutral"
    else:
        # Expected percentage spent so far this month
        expected_pct = (day_of_month / days_in_month) * 100
        pct_diff = percentage - expected_pct
        if remaining < 0:
            # Over budget
            over_pct = (abs(remaining) / budget) * 100
            health_score = max(15, int(50 - over_pct))
            health_status = "Deficit"
            health_badge = "danger"
        elif pct_diff > 15:
            health_score = max(40, int(100 - (pct_diff * 1.5)))
            health_status = "High Spend"
            health_badge = "warning"
        elif pct_diff > 0:
            health_score = max(70, int(100 - pct_diff))
            health_status = "Moderate"
            health_badge = "info"
        else:
            health_score = min(100, int(100 + abs(pct_diff) * 0.3))
            health_status = "Optimal"
            health_badge = "success"

    # Burn rate pace text
    if daily_avg_spent == 0:
        pace_text = "No spend recorded"
        pace_color = "neutral"
    elif daily_allowance > 0 and daily_avg_spent <= daily_allowance:
        pace_text = f"Safe: ₹{daily_avg_spent:,.0f}/day vs ₹{daily_allowance:,.0f}/day cap"
        pace_color = "success"
    elif daily_allowance > 0 and daily_avg_spent <= daily_allowance * 1.25:
        pace_text = f"Notice: ₹{daily_avg_spent:,.0f}/day slightly elevated"
        pace_color = "warning"
    else:
        pace_text = f"Alert: ₹{daily_avg_spent:,.0f}/day exceeds safe limit"
        pace_color = "danger"

    # Smart Real-Time Insights
    insights = []
    if sorted_categories:
        top_cat_name, top_cat_data = list(sorted_categories.items())[0]
        insights.append(f"Top expenditure is <strong>{top_cat_data['icon']} {top_cat_name}</strong> totaling <strong>₹{top_cat_data['spent']:,.2f}</strong> ({top_cat_data['percentage_of_total']}% of spending).")

    if budget > 0:
        if remaining > 0:
            insights.append(f"At current rate, remaining funds will sustain for approximately <strong>{runway_days:.0f} days</strong>.")
        else:
            insights.append(f"Monthly limit is exceeded by <strong>₹{abs(remaining):,.2f}</strong>. Cap non-essential spending.")

    if total_recurring_monthly > 0:
        insights.append(f"Identified <strong>₹{total_recurring_monthly:,.2f}</strong> in recurring/regular commitments.")

    # Highest single expense
    highest_expense = max(filtered_expenses, key=lambda x: x["Amount"]) if filtered_expenses else None
    if highest_expense:
        insights.append(f"Largest single purchase: <strong>{highest_expense['Description']}</strong> (₹{highest_expense['Amount']:,.2f}).")

    return {
        "filtered_expenses": filtered_expenses,
        "all_expenses": all_expenses,
        "total_spent": total_spent,
        "budget": budget,
        "category_budgets": category_budgets,
        "remaining": remaining,
        "percentage": percentage,
        "progress_percentage": progress_percentage,
        "categories": sorted_categories,
        "payment_methods": payment_methods,
        "timeline": timeline,
        "daily_avg_spent": daily_avg_spent,
        "daily_allowance": daily_allowance,
        "days_left": days_left,
        "projected_total": projected_total,
        "runway_days": runway_days,
        "health_score": health_score,
        "health_status": health_status,
        "health_badge": health_badge,
        "pace_text": pace_text,
        "pace_color": pace_color,
        "insights": insights,
        "recurring_candidates": recurring_candidates,
        "total_recurring_monthly": total_recurring_monthly,
        "highest_expense": highest_expense,
        "display_title": display_title,
        "filter_val": filter_val,
        "available_months": available_months
    }


# --------------------------------------------------
# HOME DASHBOARD ROUTE
# --------------------------------------------------
@app.route("/")
def home():
    all_expenses = get_expenses()
    budget_data = get_budget_data()

    now = datetime.now()
    current_month_key = now.strftime("%Y-%m")
    selected_filter = request.args.get("month", current_month_key)

    analytics = calculate_analytics(all_expenses, budget_data, selected_filter)

    # Budget status pill in topbar
    budget = analytics["budget"]
    remaining = analytics["remaining"]
    percentage = analytics["percentage"]

    if budget == 0:
        budget_status = "unconfigured"
        budget_status_text = "No Budget Configured"
        budget_color_class = "neutral"
    elif remaining < 0:
        budget_status = "exceeded"
        budget_status_text = f"Exceeded by ₹{abs(remaining):,.2f}"
        budget_color_class = "danger"
    elif percentage >= 85:
        budget_status = "critical"
        budget_status_text = f"High Spending ({percentage:.0f}% Used)"
        budget_color_class = "warning"
    elif percentage >= 60:
        budget_status = "moderate"
        budget_status_text = f"Moderate Pace ({percentage:.0f}% Used)"
        budget_color_class = "info"
    else:
        budget_status = "healthy"
        budget_status_text = "Healthy Spending Pace"
        budget_color_class = "success"

    # Display transactions in reverse chronological order
    display_expenses = list(reversed(analytics["filtered_expenses"]))

    return render_template(
        "index.html",
        expenses=display_expenses,
        all_expenses=all_expenses,
        total=analytics["total_spent"],
        budget=analytics["budget"],
        category_budgets=analytics["category_budgets"],
        remaining=analytics["remaining"],
        percentage=analytics["percentage"],
        progress_percentage=analytics["progress_percentage"],
        categories=analytics["categories"],
        all_default_categories=DEFAULT_CATEGORIES,
        category_icons=CATEGORY_ICONS,
        category_colors=CATEGORY_COLORS,
        payment_methods=analytics["payment_methods"],
        highest_expense=analytics["highest_expense"],
        timeline=analytics["timeline"],
        health_score=analytics["health_score"],
        health_status=analytics["health_status"],
        health_badge=analytics["health_badge"],
        daily_avg_spent=analytics["daily_avg_spent"],
        daily_allowance=analytics["daily_allowance"],
        projected_total=analytics["projected_total"],
        runway_days=analytics["runway_days"],
        pace_text=analytics["pace_text"],
        pace_color=analytics["pace_color"],
        insights=analytics["insights"],
        recurring_candidates=analytics["recurring_candidates"],
        total_recurring_monthly=analytics["total_recurring_monthly"],
        selected_month=analytics["filter_val"],
        display_month_name=analytics["display_title"],
        available_months=analytics["available_months"],
        days_left=analytics["days_left"],
        budget_status=budget_status,
        budget_status_text=budget_status_text,
        budget_color_class=budget_color_class,
        today_date=now.strftime("%Y-%m-%d")
    )


# --------------------------------------------------
# ADD EXPENSE (FORM & JSON API)
# --------------------------------------------------
@app.route("/add", methods=["POST"])
def add_expense():
    # Support both JSON payload and standard form submit
    is_json = request.is_json
    data = request.get_json() if is_json else request.form

    description = data.get("description", "").strip()
    category = data.get("category", "Other").strip()
    amount_str = str(data.get("amount", "")).strip()
    date_val = data.get("date", "").strip() or datetime.now().strftime("%Y-%m-%d")
    payment_method = data.get("payment_method", "UPI").strip() or "UPI"
    notes = data.get("notes", "").strip()

    if not description or not category or not amount_str:
        if is_json:
            return jsonify({"success": False, "error": "Missing required fields"}), 400
        return redirect(url_for("home"))

    try:
        amount = float(amount_str)
        if amount <= 0:
            if is_json:
                return jsonify({"success": False, "error": "Amount must be positive"}), 400
            return redirect(url_for("home"))
    except ValueError:
        if is_json:
            return jsonify({"success": False, "error": "Invalid amount number"}), 400
        return redirect(url_for("home"))

    create_files()
    item_id = f"exp_{int(datetime.now().timestamp() * 1000)}"

    with open(CSV_FILE, "a", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow([
            item_id,
            date_val,
            description,
            category,
            amount,
            payment_method,
            notes
        ])

    new_item = {
        "id": item_id,
        "Date": date_val,
        "Description": description,
        "Category": category,
        "Amount": amount,
        "PaymentMethod": payment_method,
        "Notes": notes,
        "icon": CATEGORY_ICONS.get(category, ""),
        "color": CATEGORY_COLORS.get(category, "#64748B")
    }

    if is_json:
        all_exp = get_expenses()
        analytics = calculate_analytics(all_exp, get_budget_data(), data.get("current_month_filter"))
        return jsonify({
            "success": True,
            "expense": new_item,
            "analytics": {
                "total_spent": analytics["total_spent"],
                "remaining": analytics["remaining"],
                "percentage": analytics["percentage"],
                "health_score": analytics["health_score"],
                "daily_avg_spent": analytics["daily_avg_spent"],
                "runway_days": analytics["runway_days"],
                "categories": analytics["categories"],
                "timeline": analytics["timeline"],
                "payment_methods": analytics["payment_methods"],
                "insights": analytics["insights"]
            }
        })

    month_param = request.form.get("current_month_filter", "")
    if month_param:
        return redirect(url_for("home", month=month_param))
    return redirect(url_for("home"))


# --------------------------------------------------
# EDIT EXPENSE (NEW FEATURE)
# --------------------------------------------------
@app.route("/edit/<path:target>", methods=["POST"])
def edit_expense(target):
    is_json = request.is_json
    data = request.get_json() if is_json else request.form

    description = data.get("description", "").strip()
    category = data.get("category", "Other").strip()
    amount_str = str(data.get("amount", "")).strip()
    date_val = data.get("date", "").strip()
    payment_method = data.get("payment_method", "UPI").strip()
    notes = data.get("notes", "").strip()

    try:
        amount = float(amount_str)
    except ValueError:
        amount = None

    expenses = get_expenses()
    updated = False

    for exp in expenses:
        if exp.get("id") == target:
            if description:
                exp["Description"] = description
            if category:
                exp["Category"] = category
            if amount is not None and amount > 0:
                exp["Amount"] = amount
            if date_val:
                exp["Date"] = date_val
            if payment_method:
                exp["PaymentMethod"] = payment_method
            exp["Notes"] = notes
            updated = True
            break

    if updated:
        save_all_expenses(expenses)

    if is_json:
        if updated:
            analytics = calculate_analytics(expenses, get_budget_data(), data.get("current_month_filter"))
            return jsonify({"success": True, "analytics": analytics})
        return jsonify({"success": False, "error": "Expense not found"}), 404

    month_param = request.form.get("current_month_filter", "")
    if month_param:
        return redirect(url_for("home", month=month_param))
    return redirect(url_for("home"))


# --------------------------------------------------
# SET OVERALL BUDGET
# --------------------------------------------------
@app.route("/set-budget", methods=["POST"])
def set_budget():
    budget_val = request.form.get("budget", "").strip()
    try:
        budget = float(budget_val)
        if budget < 0:
            budget = 0.0
        data = get_budget_data()
        data["budget"] = budget
        save_budget_data(data)
    except ValueError:
        pass

    month_param = request.form.get("current_month_filter", "")
    if month_param:
        return redirect(url_for("home", month=month_param))
    return redirect(url_for("home"))


# --------------------------------------------------
# SET CATEGORY BUDGETS
# --------------------------------------------------
@app.route("/set-category-budgets", methods=["POST"])
def set_category_budgets():
    data = get_budget_data()
    category_budgets = data.get("category_budgets", {})

    for cat in DEFAULT_CATEGORIES:
        field_name = f"cat_budget_{cat}"
        val = request.form.get(field_name, "").strip()
        if val != "":
            try:
                num_val = float(val)
                category_budgets[cat] = max(0.0, num_val)
            except ValueError:
                pass
        else:
            category_budgets[cat] = 0.0

    data["category_budgets"] = category_budgets
    save_budget_data(data)

    month_param = request.form.get("current_month_filter", "")
    if month_param:
        return redirect(url_for("home", month=month_param))
    return redirect(url_for("home"))


# --------------------------------------------------
# DELETE EXPENSE
# --------------------------------------------------
@app.route("/delete/<path:target>", methods=["GET", "POST"])
def delete_expense(target):
    expenses = get_expenses()
    removed = False

    for i, exp in enumerate(expenses):
        if exp.get("id") == target:
            expenses.pop(i)
            removed = True
            break

    if not removed and target.isdigit():
        idx = int(target)
        now_month = datetime.now().strftime("%Y-%m")
        monthly = [e for e in expenses if e["Date"].startswith(now_month)]
        monthly.reverse()
        if 0 <= idx < len(monthly):
            selected = monthly[idx]
            for i, exp in enumerate(expenses):
                if exp.get("id") == selected.get("id"):
                    expenses.pop(i)
                    removed = True
                    break

    if removed:
        save_all_expenses(expenses)

    if request.is_json:
        analytics = calculate_analytics(expenses, get_budget_data())
        return jsonify({"success": removed, "analytics": analytics})

    month_param = request.args.get("month", "")
    if month_param:
        return redirect(url_for("home", month=month_param))
    return redirect(url_for("home"))


# --------------------------------------------------
# EXPORT CSV
# --------------------------------------------------
@app.route("/export")
@app.route("/export-csv")
def export_csv():
    create_files()
    filename = f"expense_tracker_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    return send_file(
        CSV_FILE,
        mimetype="text/csv",
        as_attachment=True,
        download_name=filename
    )


# --------------------------------------------------
# CLEAR ALL DATA
# --------------------------------------------------
@app.route("/clear-all", methods=["POST"])
def clear_all():
    create_files()
    with open(CSV_FILE, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["id", "Date", "Description", "Category", "Amount", "PaymentMethod", "Notes"])
    return redirect(url_for("home"))


# --------------------------------------------------
# REAL-TIME JSON ANALYTICS API
# --------------------------------------------------
@app.route("/api/analytics")
def api_analytics():
    filter_val = request.args.get("filter") or request.args.get("month") or datetime.now().strftime("%Y-%m")
    expenses = get_expenses()
    budget_data = get_budget_data()
    analytics = calculate_analytics(expenses, budget_data, filter_val)

    return jsonify({
        "success": True,
        "total_spent": analytics["total_spent"],
        "budget": analytics["budget"],
        "remaining": analytics["remaining"],
        "percentage": analytics["percentage"],
        "progress_percentage": analytics["progress_percentage"],
        "categories": analytics["categories"],
        "payment_methods": analytics["payment_methods"],
        "timeline": analytics["timeline"],
        "daily_avg_spent": analytics["daily_avg_spent"],
        "daily_allowance": analytics["daily_allowance"],
        "days_left": analytics["days_left"],
        "projected_total": analytics["projected_total"],
        "runway_days": analytics["runway_days"],
        "health_score": analytics["health_score"],
        "health_status": analytics["health_status"],
        "health_badge": analytics["health_badge"],
        "pace_text": analytics["pace_text"],
        "pace_color": analytics["pace_color"],
        "insights": analytics["insights"],
        "recurring_candidates": analytics["recurring_candidates"],
        "total_recurring_monthly": analytics["total_recurring_monthly"],
        "highest_expense": analytics["highest_expense"],
        "display_title": analytics["display_title"],
        "filter_val": analytics["filter_val"],
        "expenses": analytics["filtered_expenses"]
    })


@app.route("/api/summary")
def api_summary():
    expenses = get_expenses()
    budget_data = get_budget_data()
    return jsonify({
        "expenses": expenses,
        "budget": budget_data.get("budget", 0),
        "category_budgets": budget_data.get("category_budgets", {})
    })


# --------------------------------------------------
# RUN APPLICATION
# --------------------------------------------------
if __name__ == "__main__":
    create_files()
    print("[ExpenseFlow] Running with Real-Time Analytics on http://127.0.0.1:5000")
    app.run(
        debug=True,
        use_reloader=False
    )