from io import BytesIO
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")  # ציור בלי לפתוח חלון - חובה כשמציירים בתוך שרת
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import MaxNLocator  # noqa: E402

BASE_DIR = Path(__file__).resolve().parent.parent
CHARTS_DIR = BASE_DIR / "exports" / "charts"

PRIMARY_COLOR = "#2a6fb0"


def _finish(fig: plt.Figure, filename: str) -> bytes:
    """שומרת את הגרף כקובץ PNG בתיקיית exports/charts, ומחזירה אותו גם כ-bytes."""
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(CHARTS_DIR / filename, dpi=120)

    buffer = BytesIO()
    fig.savefig(buffer, format="png", dpi=120)
    plt.close(fig)  # משחררת את הזיכרון של הגרף
    return buffer.getvalue()


def top_products_chart(top_products: list[dict[str, Any]]) -> bytes:
    """גרף 1: עמודות - המוצרים הנמכרים ביותר."""
    names = [item["product_name"] for item in top_products]
    quantities = [item["quantity_sold"] for item in top_products]

    fig, ax = plt.subplots(figsize=(9, 5))
    bars = ax.bar(names, quantities, color=PRIMARY_COLOR)
    ax.bar_label(bars, padding=3)

    ax.set_title("Top Selling Products")
    ax.set_ylabel("Units sold")
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    plt.setp(ax.get_xticklabels(), rotation=25, ha="right")
    ax.spines[["top", "right"]].set_visible(False)

    return _finish(fig, "top_products.png")


def monthly_sales_chart(monthly: list[dict[str, Any]]) -> bytes:
    """גרף 2: קו - המכירות לפי חודשים."""
    months = [row["month"] for row in monthly]
    totals = [row["total_sales"] for row in monthly]

    fig, ax = plt.subplots(figsize=(9, 5))
    ax.plot(months, totals, marker="o", linewidth=2, color=PRIMARY_COLOR)
    for month, total in zip(months, totals):
        ax.annotate(f"{total:,.0f}", (month, total), textcoords="offset points", xytext=(0, 8), ha="center")

    ax.set_title("Monthly Sales")
    ax.set_ylabel("Total sales (ILS)")
    ax.set_ylim(bottom=0)
    ax.grid(axis="y", alpha=0.3)
    ax.spines[["top", "right"]].set_visible(False)

    return _finish(fig, "monthly_sales.png")


def category_sales_chart(categories: list[dict[str, Any]]) -> bytes:
    """גרף 3: עוגה - התפלגות ההכנסות לפי קטגוריות."""
    labels = [row["category"] for row in categories]
    revenues = [row["revenue"] for row in categories]

    fig, ax = plt.subplots(figsize=(7, 7))
    ax.pie(
        revenues,
        labels=labels,
        autopct="%1.1f%%",
        startangle=90,
        wedgeprops={"edgecolor": "white"},
    )
    ax.set_title("Revenue by Category")
    ax.axis("equal")  # עיגול ולא אליפסה

    return _finish(fig, "category_sales.png")