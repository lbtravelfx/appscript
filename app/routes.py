from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP
import pandas as pd
from flask import (
    Blueprint,
    Response,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    send_from_directory,
    url_for,
)
from flask_login import current_user, login_required
from sqlalchemy import extract, func

from . import db
from .models import Budget, Category, Transaction, TRANSACTION_TYPES


main_bp = Blueprint("main", __name__)


def _ensure_category(user_id: int, name: str, category_type: str) -> Category:
    category_type = category_type if category_type in TRANSACTION_TYPES else "expense"
    category = Category.query.filter_by(user_id=user_id, name=name).first()
    if category:
        if category.type != category_type:
            category.type = category_type
    else:
        category = Category(user_id=user_id, name=name, type=category_type)
        db.session.add(category)
    return category


@main_bp.route("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    return redirect(url_for("auth.login"))


@main_bp.route("/dashboard")
@login_required
def dashboard():
    month_str = request.args.get("month")
    if month_str:
        try:
            selected_month = datetime.strptime(month_str, "%Y-%m")
        except ValueError:
            flash("Nieprawidłowy format miesiąca. Oczekiwano YYYY-MM.", "warning")
            selected_month = datetime.utcnow()
    else:
        selected_month = datetime.utcnow()

    month_start = date(selected_month.year, selected_month.month, 1)
    month_end = date(
        selected_month.year + (1 if selected_month.month == 12 else 0),
        1 if selected_month.month == 12 else selected_month.month + 1,
        1,
    )

    monthly_totals = {
        t: db.session.query(func.coalesce(func.sum(Transaction.amount), 0))
        .join(Category)
        .filter(
            Transaction.user_id == current_user.id,
            Category.type == t,
            Transaction.date >= month_start,
            Transaction.date < month_end,
        )
        .scalar()
        for t in TRANSACTION_TYPES
    }

    overall_totals = {
        t: db.session.query(func.coalesce(func.sum(Transaction.amount), 0))
        .join(Category)
        .filter(Transaction.user_id == current_user.id, Category.type == t)
        .scalar()
        for t in TRANSACTION_TYPES
    }

    monthly_budgets = {
        t: db.session.query(Budget)
        .filter_by(user_id=current_user.id, month=month_start.strftime("%Y-%m"), type=t)
        .first()
        for t in TRANSACTION_TYPES
    }

    category_breakdown = (
        db.session.query(Category.name, Category.type, func.sum(Transaction.amount))
        .join(Transaction)
        .filter(
            Transaction.user_id == current_user.id,
            Transaction.date >= month_start,
            Transaction.date < month_end,
        )
        .group_by(Category.id)
        .order_by(Category.type, func.sum(Transaction.amount).desc())
        .all()
    )

    monthly_history = (
        db.session.query(
            extract("year", Transaction.date),
            extract("month", Transaction.date),
            Category.type,
            func.sum(Transaction.amount),
        )
        .join(Category)
        .filter(Transaction.user_id == current_user.id)
        .group_by(
            extract("year", Transaction.date),
            extract("month", Transaction.date),
            Category.type,
        )
        .order_by(
            extract("year", Transaction.date),
            extract("month", Transaction.date),
            Category.type,
        )
        .all()
    )

    history_map: dict[str, dict[str, float]] = defaultdict(dict)
    for year, month, t_type, total in monthly_history:
        key = f"{int(year):04d}-{int(month):02d}"
        history_map[key][t_type] = float(total or 0)

    return render_template(
        "dashboard/index.html",
        selected_month=month_start,
        monthly_totals=monthly_totals,
        overall_totals=overall_totals,
        monthly_budgets=monthly_budgets,
        category_breakdown=category_breakdown,
        history_map=history_map,
    )


@main_bp.route("/dashboard/budget", methods=["POST"])
@login_required
def update_budget():
    month = request.form.get("month")
    budget_type = request.form.get("type")
    amount_raw = request.form.get("amount", "0")

    if not month:
        flash("Brak wybranego miesiąca.", "danger")
        return redirect(url_for("main.dashboard"))

    if budget_type not in TRANSACTION_TYPES:
        flash("Nieprawidłowy rodzaj budżetu.", "danger")
        return redirect(url_for("main.dashboard", month=month))

    try:
        amount = Decimal(amount_raw.replace(",", ".")).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    except Exception:  # noqa: BLE001
        flash("Nieprawidłowa kwota budżetu.", "danger")
        return redirect(url_for("main.dashboard", month=month))

    if amount < 0:
        flash("Kwota budżetu nie może być ujemna.", "danger")
        return redirect(url_for("main.dashboard", month=month))

    budget = Budget.query.filter_by(
        user_id=current_user.id, month=month, type=budget_type
    ).first()
    if not budget:
        budget = Budget(user_id=current_user.id, month=month, type=budget_type, amount=amount)
        db.session.add(budget)
    else:
        budget.amount = amount

    budget.normalize_type()
    db.session.commit()
    flash("Budżet został zapisany.", "success")
    return redirect(url_for("main.dashboard", month=month))


@main_bp.route("/transactions")
@login_required
def transactions():
    filter_type = request.args.get("type")
    if filter_type not in TRANSACTION_TYPES:
        filter_type = None

    query = (
        Transaction.query.join(Category)
        .filter(Transaction.user_id == current_user.id)
        .order_by(Transaction.date.desc(), Transaction.id.desc())
    )
    if filter_type:
        query = query.filter(Category.type == filter_type)

    transactions_list = query.all()
    categories_by_type = {
        t: Category.query.filter_by(user_id=current_user.id, type=t).order_by(Category.name).all()
        for t in TRANSACTION_TYPES
    }

    return render_template(
        "transactions/index.html",
        transactions=transactions_list,
        filter_type=filter_type,
        categories_by_type=categories_by_type,
    )


@main_bp.route("/transactions/add", methods=["POST"])
@login_required
def add_transaction():
    description = request.form.get("description", "").strip()
    amount_raw = request.form.get("amount", "0").replace(",", ".")
    date_raw = request.form.get("date")
    category_type = request.form.get("type", "expense")
    category_name = request.form.get("category", "").strip()
    subcategory = request.form.get("subcategory", "").strip()

    if not description or not date_raw or not category_name:
        flash("Opis, data i kategoria są wymagane.", "danger")
        return redirect(url_for("main.transactions"))

    try:
        amount = Decimal(amount_raw).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    except Exception:  # noqa: BLE001
        flash("Nieprawidłowa kwota.", "danger")
        return redirect(url_for("main.transactions"))

    try:
        transaction_date = datetime.strptime(date_raw, "%Y-%m-%d").date()
    except ValueError:
        flash("Nieprawidłowy format daty.", "danger")
        return redirect(url_for("main.transactions"))

    category = _ensure_category(current_user.id, category_name, category_type)
    category.normalize_type()

    transaction = Transaction(
        user_id=current_user.id,
        category=category,
        description=description,
        amount=amount,
        date=transaction_date,
        subcategory=subcategory,
    )
    db.session.add(transaction)
    db.session.commit()
    flash("Transakcja została dodana.", "success")
    return redirect(url_for("main.transactions", type=category_type))


@main_bp.route("/transactions/<int:transaction_id>/delete", methods=["POST"])
@login_required
def delete_transaction(transaction_id: int):
    transaction = Transaction.query.filter_by(id=transaction_id, user_id=current_user.id).first()
    if not transaction:
        flash("Nie znaleziono transakcji.", "warning")
    else:
        category_type = transaction.type
        db.session.delete(transaction)
        db.session.commit()
        flash("Transakcja została usunięta.", "info")
        return redirect(url_for("main.transactions", type=category_type))

    return redirect(url_for("main.transactions"))


@main_bp.route("/transactions/upload", methods=["POST"])
@login_required
def upload_transactions():
    if "file" not in request.files:
        flash("Nie przesłano pliku.", "danger")
        return redirect(url_for("main.transactions"))

    file = request.files["file"]
    if file.filename == "":
        flash("Nie wybrano pliku.", "danger")
        return redirect(url_for("main.transactions"))

    extension = file.filename.rsplit(".", 1)[-1].lower()
    if extension not in current_app.config["ALLOWED_EXTENSIONS"]:
        flash("Obsługiwane są tylko pliki Excel (.xls, .xlsx).", "danger")
        return redirect(url_for("main.transactions"))

    try:
        dataframe = pd.read_excel(file)
    except Exception:  # noqa: BLE001
        flash("Nie udało się wczytać pliku. Upewnij się, że to poprawny arkusz Excel.", "danger")
        return redirect(url_for("main.transactions"))

    required_columns = {"data", "transakcja", "kwota", "kategoria", "podkategoria"}
    missing = required_columns - {col.strip().lower() for col in dataframe.columns}
    if missing:
        flash(
            "Brak wymaganych kolumn w arkuszu: " + ", ".join(sorted(missing)),
            "danger",
        )
        return redirect(url_for("main.transactions"))

    column_map = {col.strip().lower(): col for col in dataframe.columns}
    imported = 0
    newly_created_categories: set[str] = set()

    for _, row in dataframe.iterrows():
        try:
            raw_date = row[column_map["data"]]
            transaction_date = pd.to_datetime(raw_date).date()
            raw_description = row[column_map["transakcja"]]
            description = (
                str(raw_description).strip()
                if raw_description is not None and not pd.isna(raw_description)
                else "Bez opisu"
            )
            amount = Decimal(str(row[column_map["kwota"]]).replace(",", ".")).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            raw_category = row[column_map["kategoria"]]
            category_name = (
                str(raw_category).strip()
                if raw_category is not None and not pd.isna(raw_category)
                else ""
            )
            raw_subcategory = row[column_map["podkategoria"]]
            subcategory = (
                str(raw_subcategory).strip()
                if raw_subcategory is not None and not pd.isna(raw_subcategory)
                else ""
            )
        except Exception:  # noqa: BLE001
            continue

        if not description:
            description = "Bez opisu"

        if not category_name:
            category_name = "Pozostałe"

        category = Category.query.filter_by(
            user_id=current_user.id, name=category_name
        ).first()
        if not category:
            category = Category(user_id=current_user.id, name=category_name, type="expense")
            db.session.add(category)
            newly_created_categories.add(category_name)

        transaction = Transaction(
            user_id=current_user.id,
            category=category,
            description=description or "Bez opisu",
            amount=amount,
            date=transaction_date,
            subcategory=subcategory,
        )
        db.session.add(transaction)
        imported += 1

    if imported:
        db.session.commit()
        message = f"Zaimportowano {imported} transakcji."
        if newly_created_categories:
            message += (
                " Utworzono nowe kategorie: "
                + ", ".join(sorted(newly_created_categories))
                + ". Dostosuj ich typy na liście kategorii, jeśli to konieczne."
            )
        flash(message, "success")
    else:
        db.session.rollback()
        flash("Nie udało się zaimportować żadnej transakcji.", "warning")

    return redirect(url_for("main.transactions"))


@main_bp.route("/categories", methods=["GET", "POST"])
@login_required
def categories():
    if request.method == "POST":
        category_id = request.form.get("category_id")
        new_type = request.form.get("type")
        if not category_id or not category_id.isdigit():
            flash("Nieprawidłowe żądanie.", "danger")
            return redirect(url_for("main.categories"))
        category = Category.query.filter_by(id=int(category_id), user_id=current_user.id).first()
        if not category:
            flash("Nie znaleziono kategorii.", "warning")
            return redirect(url_for("main.categories"))
        if new_type not in TRANSACTION_TYPES:
            flash("Nieprawidłowy typ kategorii.", "danger")
            return redirect(url_for("main.categories"))
        category.type = new_type
        db.session.commit()
        flash("Kategoria została zaktualizowana.", "success")
        return redirect(url_for("main.categories"))

    categories_list = Category.query.filter_by(user_id=current_user.id).order_by(Category.name).all()
    usage = {
        c.id: db.session.query(func.count(Transaction.id))
        .filter(Transaction.category_id == c.id)
        .scalar()
        for c in categories_list
    }
    return render_template(
        "categories/index.html",
        categories=categories_list,
        usage=usage,
    )


@main_bp.route("/uploads/<path:filename>")
@login_required
def uploaded_file(filename: str) -> Response:
    return send_from_directory(current_app.config["UPLOAD_FOLDER"], filename)
