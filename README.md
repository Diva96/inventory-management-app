# Inventory Management System

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![GUI](https://img.shields.io/badge/GUI-Tkinter%20%2B%20ttkbootstrap-2C3E50)
![License](https://img.shields.io/badge/license-MIT-green)

A desktop stock-control app for a small bookshop. It tracks stock levels, flags low stock, runs a reorder approval workflow and produces monthly buy/sell reports.

![Screenshot of the Inventory Management System](docs/screenshot.png)

## Features

- **Item management**: add items with SKU, category, price, supplier and reorder rules
- **Buy / sell**: stock updates are validated (stock can never go below zero) and every movement is logged
- **Automatic reorder alerts**: when stock falls to its threshold, the item goes into a *Reorder Queue* for a manager to confirm or dismiss
- **Low-stock highlighting**: rows at or below the threshold are shown in red
- **Search**: by SKU, name or category
- **Monthly summary**: total bought and sold per item for any month and year
- **Persistence**: inventory and transaction history are saved to JSON and restored on start-up

## How it works

The code separates business logic from the UI:

| Class | Responsibility |
|---|---|
| `Item` | One stock item and its reorder rule (`needs_reorder()`) |
| `InventoryManager` | All business rules: stock updates, transaction log, reorder workflow, search, JSON save/load |
| `InventoryApp` | The ttkbootstrap GUI, which only calls `InventoryManager` |

Because the rules live in `InventoryManager`, they can be unit-tested without opening a window (see `tests/`).

## Getting started

```bash
git clone https://github.com/Diva96/inventory-management-app.git
cd inventory-management-app
pip install -r requirements.txt
python inventory_app.py
```

The repo includes sample data (`inventory.json`, `transactions.json`), so the app opens with a realistic stock list and history.

## Running the tests

```bash
pip install pytest
pytest -v
```



## Project structure

```
inventory_app.py        # models, business logic and GUI
inventory.json          # sample stock data
transactions.json       # sample buy/sell history
tests/                  # pytest unit tests for the business logic
docs/screenshot.png
```

## Tech stack

Python · Tkinter · ttkbootstrap · JSON · pytest · GitHub Actions

## Author

**Divagar Yogananth**, Computing Science student at Coventry University London
[GitHub](https://github.com/Diva96) · [LinkedIn](https://www.linkedin.com/in/divagar-yogananth)
