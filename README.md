# Electric Store – Inventory & Order Management System

A complete backend system for a small electrical appliances store, built with **Python**, **FastAPI** and **SQLite**.
The system manages products, customers, orders and inventory, and produces sales reports and charts.

**Author:** Miryam Zitzerman

---

## Purpose

The store owner needs one system to:

- manage the product catalog and stock levels,
- manage customers,
- create orders and follow them from creation to delivery,
- keep a full history of every stock change,
- analyze sales and export data to CSV / Excel.

The project demonstrates a full backend workflow in Python: data and class design, a relational database, a REST API, error handling and data analysis.

---

## Main Features

| Module | Features |
|---|---|
| **Products** | Create, read, update, delete · search by name · filter by category and price range · sort by price / quantity / name · low-stock list |
| **Customers** | Create, read, update, delete · search by name · view a customer's orders · email validation (Regex) · Israeli phone validation |
| **Orders** | Create orders with several products · automatic total calculation · status workflow · cancel with stock return · filter by status, customer and date range |
| **Inventory** | Add / remove stock with a required reason · current stock status · out-of-stock and low-stock filters · full movement history |
| **Reports** | Total sales · orders by status · top-selling and top-revenue products · monthly sales · revenue by category · average and median order value · 3 charts |
| **Import / Export** | Import products from CSV · import customers from JSON · export products to CSV · export orders to Excel · export sales reports to CSV |

---

## Technologies

| Technology | Used for |
|---|---|
| Python 3.14 | Language |
| FastAPI + Uvicorn | REST API and web server |
| Pydantic | Request / response validation |
| SQLite (`sqlite3`) | Database |
| Pandas | Data analysis and CSV / Excel export |
| NumPy | Statistical calculations |
| Matplotlib | Charts |
| openpyxl | Writing Excel files |

---

## Project Structure

```text
inventory_management/
├── main.py                  # FastAPI app, routers, exception handlers
├── seed_data.py             # Fills the database with sample data
├── requirements.txt
├── README.md
│
├── database/                # Database access only (SQL)
│   ├── connection.py        # Connection + transaction context manager
│   ├── database_setup.py    # Creates the tables on startup
│   └── queries.py           # All SQL queries (parameterized)
│
├── models/                  # Domain classes (OOP)
│   ├── product.py           # Product, ProductCategory (Enum)
│   ├── customer.py          # Customer
│   ├── order.py             # Order, OrderStatus (Enum), status transitions
│   ├── order_item.py        # OrderItem
│   └── inventory_transaction.py  # InventoryTransaction, TransactionType (Enum)
│
├── schemas/                 # Pydantic models (API input / output)
├── services/                # Business logic
│   ├── product_service.py   # ProductService
│   ├── customer_service.py  # CustomerService
│   ├── order_service.py     # OrderManager
│   ├── inventory_service.py # InventoryManager
│   ├── report_service.py    # ReportGenerator
│   └── data_transfer_service.py  # Import / export
│
├── routers/                 # API endpoints
├── analytics/
│   ├── data_analyzer.py     # Pandas + NumPy analysis
│   └── charts.py            # Matplotlib charts
├── utils/
│   ├── exceptions.py        # Custom exceptions
│   ├── validators.py        # Validation helpers (Regex)
│   └── logger.py            # Logging + execution-time decorator
│
├── data/
│   ├── inventory.db         # SQLite database
│   └── import/              # Sample files for import (CSV, JSON)
├── exports/                 # Exported files and charts
└── logs/
    └── app.log
```

**Layers:** `routers` → `services` → `database`. Each layer only calls the layer below it.

---

## Installation (Windows)

```powershell
# 1. Open the project folder in a terminal (PowerShell)
cd inventory_management

# 2. Create and activate a virtual environment
python -m venv venv
venv\Scripts\activate

# 3. Install the dependencies
python -m pip install -r requirements.txt
```

> If PowerShell blocks the activation script, run once:
> `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

---

## Running

```powershell
# Optional: fill the database with sample data
# (delete data/inventory.db first if it already has data)
python seed_data.py

# Start the server
python -m uvicorn main:app --reload
```

Open the interactive API documentation (Swagger): **http://127.0.0.1:8000/docs**

The database tables are created automatically when the server starts, and the data is kept after the server is stopped.

---

## API Endpoints

### Products
| Method | Endpoint | Description |
|---|---|---|
| GET | `/products` | All products |
| GET | `/products/{product_id}` | One product |
| POST | `/products` | Create a product (initial stock is recorded in the inventory history) |
| PUT | `/products/{product_id}` | Partial update (quantity is changed only through the inventory) |
| DELETE | `/products/{product_id}` | Delete (blocked if the product is in an active order) |
| GET | `/products/search` | Search by `name`, filter by `category`, `min_price`, `max_price`, sort by `sort_by` + `descending` |
| GET | `/products/low-stock` | Products below their minimum stock |

### Customers
| Method | Endpoint | Description |
|---|---|---|
| GET | `/customers` | All customers, or search with `?name=` |
| GET | `/customers/{customer_id}` | One customer |
| POST | `/customers` | Create a customer |
| PUT | `/customers/{customer_id}` | Partial update |
| DELETE | `/customers/{customer_id}` | Delete (blocked if the customer has orders) |
| GET | `/customers/{customer_id}/orders` | The customer's orders |

### Orders
| Method | Endpoint | Description |
|---|---|---|
| GET | `/orders` | All orders · filters: `status`, `customer_id`, `date_from`, `date_to` (YYYY-MM-DD) |
| GET | `/orders/{order_id}` | One order with its items |
| POST | `/orders` | Create an order (stock is reduced, total is calculated by the server) |
| PATCH | `/orders/{order_id}/status` | Change status (only valid transitions) |
| POST | `/orders/{order_id}/cancel` | Cancel and return the stock |

### Inventory
| Method | Endpoint | Description |
|---|---|---|
| GET | `/inventory` | Stock status · filter: `?status=in_stock / low_stock / out_of_stock` |
| POST | `/inventory/{product_id}/add` | Add stock (reason required) |
| POST | `/inventory/{product_id}/remove` | Remove stock (reason required) |
| GET | `/inventory/transactions` | Movement history · filters: `product_id`, `transaction_type` |

### Reports
| Method | Endpoint | Description |
|---|---|---|
| GET | `/reports/summary` | Total sales, number of orders, average / median order, orders by status |
| GET | `/reports/top-products` | Top-selling (units) and top-revenue products · `?limit=` |
| GET | `/reports/monthly-sales` | Sales per month |
| GET | `/reports/categories` | Revenue per category with percentage |
| GET | `/reports/low-stock` | Products below minimum stock |
| GET | `/reports/charts/top-products` | Bar chart (PNG) |
| GET | `/reports/charts/monthly-sales` | Line chart (PNG) |
| GET | `/reports/charts/categories` | Pie chart (PNG) |

### Import / Export
| Method | Endpoint | Description |
|---|---|---|
| POST | `/import/products` | Import products from a CSV file in `data/import` |
| POST | `/import/customers` | Import customers from a JSON file in `data/import` |
| GET | `/export/products` | Download products as CSV |
| GET | `/export/orders` | Download orders as Excel (2 sheets: orders, items) |
| GET | `/export/reports/{report_name}` | Download a sales report as CSV (`monthly-sales`, `categories`, `top-products`) |

---

## API Request Examples

**Create a product** – `POST /products`
```json
{
  "name": "Electric Kettle",
  "description": "1.7L stainless steel kettle",
  "category": "Kitchen",
  "price": 189.90,
  "quantity": 15,
  "minimum_stock": 5
}
```

**Create a customer** – `POST /customers`
```json
{
  "full_name": "Sara Cohen",
  "email": "sara.cohen@example.com",
  "phone": "050-1234567"
}
```

**Create an order** – `POST /orders`
```json
{
  "customer_id": 1,
  "items": [
    {"product_id": 1, "quantity": 2},
    {"product_id": 3, "quantity": 1}
  ]
}
```
Response (shortened):
```json
{
  "id": 1,
  "customer_id": 1,
  "status": "PENDING",
  "total_price": 629.7,
  "items": [
    {"product_id": 1, "product_name": "Electric Kettle", "quantity": 2, "unit_price": 189.9, "subtotal": 379.8},
    {"product_id": 3, "product_name": "Blender", "quantity": 1, "unit_price": 249.9, "subtotal": 249.9}
  ]
}
```

**Change order status** – `PATCH /orders/1/status`
```json
{"status": "CONFIRMED"}
```

**Add stock** – `POST /inventory/1/add`
```json
{"quantity": 10, "description": "New shipment from supplier"}
```

**Search products** – `GET /products/search?category=Kitchen&min_price=100&max_price=300&sort_by=price&descending=true`

**Orders in a date range** – `GET /orders?date_from=2026-11-01&date_to=2026-11-30`

---

## Business Rules

**Products**
- Price and quantity cannot be negative.
- Product names are unique (case-insensitive).
- Category must be one of: `Kitchen`, `Cleaning`, `Lighting`, `Climate`, `Accessories`.
- Quantity cannot be changed through a product update – only through inventory actions, so every change is recorded.
- A product in an active order (`PENDING`, `CONFIRMED`, `SHIPPED`) cannot be deleted.

**Customers**
- Email must have a valid structure and is unique (case-insensitive).
- Phone is required and must be a valid Israeli number (e.g. `050-1234567`).
- A customer with orders cannot be deleted, to keep the order history.

**Orders**
- The customer and every product must exist.
- An order cannot exceed the available stock; creating an order reduces the stock.
- Product name and price are saved at the time of the order – later price changes do not affect old orders.
- The total price is always calculated by the server and cannot be sent by the user.
- The same product sent twice in one order is merged into one line.
- Allowed status changes:

```text
PENDING   → CONFIRMED / CANCELLED
CONFIRMED → SHIPPED   / CANCELLED
SHIPPED   → DELIVERED
DELIVERED, CANCELLED → final
```
- Cancelling returns all quantities to stock. Shipped or delivered orders cannot be cancelled.
- Order creation and cancellation run inside a single database **transaction** – if any step fails, nothing is saved.

**Reports**
- Sales include all orders except cancelled ones.

---

## Error Handling

| Code | When |
|---|---|
| 200 | Success |
| 201 | Resource created |
| 204 | Deleted (no content) |
| 400 | Invalid data or action (e.g. not enough stock, invalid status change, invalid email) |
| 404 | Product / customer / order / file not found |
| 409 | Conflict (duplicate name or email, blocked delete, file open in another program) |
| 422 | Request does not match the schema (missing field, wrong type, unknown field) |

All errors return a clear message in the format `{"detail": "..."}`, and the server never crashes on bad input. Every action and error is written to `logs/app.log`.

---

## Import / Export Notes

- Place import files in `data/import/` and send the file name (sample files are included).
- Invalid rows are **skipped**, and the response lists each skipped row with the reason:
```json
{
  "file": "products.csv",
  "imported": 6,
  "skipped": 3,
  "errors": [
    {"row": 8, "reason": "A product named 'Electric Kettle' already exists"},
    {"row": 9, "reason": "price: Input should be greater than or equal to 0"}
  ]
}
```
- Missing file → 404 · wrong file type or broken format → 400.
- Exported files are saved in `exports/` and can also be downloaded from Swagger.

---

## Advanced Python Topics Used

| Topic | Where |
|---|---|
| OOP – encapsulation, properties, composition | `models/` (an `Order` contains `OrderItem` objects) |
| Class methods / static methods | `from_row()` in all models · helper methods in services |
| Magic methods | `__str__`, `__repr__`, `__len__` |
| Enum | `ProductCategory`, `OrderStatus`, `TransactionType`, `StockStatus` |
| Decorator | `@log_execution_time` in `utils/logger.py` |
| Generator | `iter_transactions()` in `database/queries.py` (reads history in batches) |
| Lambda | Sorting in `DataAnalyzer` · report export map |
| List / dict comprehensions | Throughout the services and analytics |
| Regular expressions | Email and phone validation in `utils/validators.py` |
| Logging | `utils/logger.py` → `logs/app.log` |
| Type hints | All functions and methods |
| `collections.Counter` | Top-selling products |
| `datetime` | Dates, monthly grouping, date filters |
| Context manager | `db_transaction()` – commit / rollback |

---

## Charts

![Top selling products](exports/charts/top_products.png)
![Monthly sales](exports/charts/monthly_sales.png)
![Revenue by category](exports/charts/category_sales.png)