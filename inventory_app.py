# inventory_app.py - Inventory Management Desktop App (Tkinter + ttkbootstrap)
import tkinter as tk
from tkinter import ttk, messagebox
import ttkbootstrap as tb
from datetime import datetime
from collections import defaultdict
from calendar import month_name
import json
import os


DATA_FILE = "inventory.json"
TRANSACTION_FILE = "transactions.json"


class Item:
    """Represents an inventory item with full business logic."""
    def __init__(self, sku, name, category, qty, threshold, reorder_amt, price, supplier=""):
        self.sku = sku
        self.name = name
        self.category = category
        self.quantity = int(qty)
        self.reorder_threshold = int(threshold)
        self.reorder_amount = int(reorder_amt)
        self.unit_price = float(price)
        self.supplier = supplier
        self.last_updated = datetime.now().strftime("%Y-%m-%d %H:%M")
        self.on_order = False

    def needs_reorder(self):
        return self.quantity <= self.reorder_threshold and not self.on_order

    def to_dict(self):
        """Convert object to dict for JSON serialization"""
        return {
            "sku": self.sku,
            "name": self.name,
            "category": self.category,
            "quantity": self.quantity,
            "reorder_threshold": self.reorder_threshold,
            "reorder_amount": self.reorder_amount,
            "unit_price": self.unit_price,
            "supplier": self.supplier,
            "last_updated": self.last_updated,
            "on_order": self.on_order  # Persist pending reorder state
        }


class InventoryManager:
    """Core business logic for inventory operations."""
    def __init__(self):
        self.items = {}          # SKU -> Item
        self.transactions = []   # list of buy/sell records

    # ---------- SAVE / LOAD JSON ----------
    def save_to_file(self, filename=DATA_FILE):
        data = {sku: item.to_dict() for sku, item in self.items.items()}
        with open(filename, "w") as f:
            json.dump(data, f, indent=4)

    def load_from_file(self, filename=DATA_FILE):
        if not os.path.exists(filename):
            return

        with open(filename, "r") as f:
            data = json.load(f)

        for sku, item_data in data.items():
            item = Item(
                sku=item_data["sku"],
                name=item_data["name"],
                category=item_data["category"],
                qty=item_data["quantity"],
                threshold=item_data["reorder_threshold"],
                reorder_amt=item_data["reorder_amount"],
                price=item_data["unit_price"],
                supplier=item_data.get("supplier", "")
            )
            item.last_updated = item_data["last_updated"]
            item.on_order = item_data.get("on_order", False)  # Restore pending reorder
            self.items[sku] = item

    def save_transactions(self, filename=TRANSACTION_FILE):
        with open(filename, "w") as f:
            json.dump(self.transactions, f, indent=4)

    def load_transactions(self, filename=TRANSACTION_FILE):
        if not os.path.exists(filename):
            self.transactions = []
            return
        with open(filename, "r") as f:
            self.transactions = json.load(f)

    # ---------- ITEM MANAGEMENT ----------
    def add_item(self, item):
        if item.sku in self.items:
            return False, "SKU already exists."
        self.items[item.sku] = item
        return True, f"Added {item.name}"

    def update_stock(self, sku, delta):
        if sku not in self.items:
            return False, "Item not found."

        item = self.items[sku]
        new_qty = item.quantity + delta

        if new_qty < 0:
            return False, "Stock cannot go below zero."

        item.quantity = new_qty
        item.last_updated = datetime.now().strftime("%Y-%m-%d %H:%M")

        # Log transaction (for summary)
        if delta != 0:
            direction = "BUY" if delta > 0 else "SELL"
            self.transactions.append({
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "sku": sku,
                "name": item.name,
                "quantity": abs(delta),
                "direction": direction,
            })

        if item.needs_reorder():
            item.on_order = True
            return True, f"REORDER pending confirmation for {item.name}."

        return True, f"Stock updated to {new_qty}"

    def search_items(self, query):
        query = query.lower().strip()
        if not query:
            return list(self.items.values())
        return [
            item for item in self.items.values()
            if query in item.sku.lower()
            or query in item.name.lower()
            or query in item.category.lower()
        ]

    def get_low_stock_items(self):
        return [
            item for item in self.items.values()
            if item.needs_reorder() or item.quantity <= item.reorder_threshold
        ]

    # ---------- REORDER WORKFLOW ----------
    def get_pending_reorders(self):
        return [item for item in self.items.values() if item.on_order]

    def confirm_reorder(self, sku):
        if sku not in self.items:
            return False, "Item not found."
        item = self.items[sku]
        if not item.on_order:
            return False, "No pending reorder for this item."
        # Apply the reorder
        item.quantity += item.reorder_amount
        item.on_order = False
        item.last_updated = datetime.now().strftime("%Y-%m-%d %H:%M")
        # Log transaction
        self.transactions.append({
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "sku": sku,
            "name": item.name,
            "quantity": item.reorder_amount,
            "direction": "BUY",
            "note": "AUTO-REORDER CONFIRMED"
        })
        return True, f"Reorder confirmed for {item.name}. New stock: {item.quantity}"

    def cancel_reorder(self, sku):
        if sku not in self.items:
            return False, "Item not found."
        item = self.items[sku]
        if not item.on_order:
            return False, "No pending reorder for this item."
        item.on_order = False
        return True, f"Reorder dismissed for {item.name}."


class InventoryApp(tb.Window):
    """GUI for Inventory Management System."""
    def __init__(self):
        super().__init__(themename="flatly")
        self.title("Book Management System")
        self.geometry("1000x800")

        self.manager = InventoryManager()
        self.manager.load_from_file()
        self.manager.load_transactions()

        self.create_widgets()
        self.center_window()

    def center_window(self):
        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - (self.winfo_width() // 2)
        y = (self.winfo_screenheight() // 2) - (self.winfo_height() // 2)
        self.geometry(f'+{x}+{y}')

    def create_widgets(self):

        # Header
        header = tb.Label(
            self,
            text="BOOK Management System",
            font=("Helvetica", 16, "bold"),
            bootstyle="inverse-primary"
        )
        header.pack(pady=10, fill='x')

        # Input Frame
        input_frame = tb.Labelframe(
            self,
            text="Item Details",
            bootstyle="info",
            padding=10
        )
        input_frame.pack(fill='x', padx=20, pady=5)

        fields = [
            "SKU", "Name", "Category", "Quantity",
            "Reorder Threshold", "Reorder Amount",
            "Unit Price", "Supplier"
        ]

        self.entries = {}
        for i, field in enumerate(fields):
            tb.Label(input_frame, text=f"{field}:").grid(
                row=i, column=0, sticky='e', padx=5, pady=2
            )
            entry = tb.Entry(input_frame, width=25)
            entry.grid(row=i, column=1, padx=5, pady=2, sticky='w')
            self.entries[field] = entry

        # Manual buy/sell quantity
        adjust_row = len(fields)
        tb.Label(input_frame, text="Buy/Sell Quantity:").grid(
            row=adjust_row, column=0, sticky='e', padx=5, pady=2
        )
        self.adjust_var = tk.StringVar(value="1")
        tb.Spinbox(
            input_frame,
            from_=1,
            to=100000,
            textvariable=self.adjust_var,
            width=10
        ).grid(row=adjust_row, column=1, padx=5, pady=2, sticky='w')

        # Buttons
        btn_frame = tb.Frame(input_frame)
        btn_frame.grid(row=adjust_row + 1, column=0, columnspan=2, pady=10)

        tb.Button(
            btn_frame,
            text="Add Item",
            command=self.add_item,
            bootstyle="success"
        ).pack(side='left', padx=5)

        tb.Button(
            btn_frame,
            text="Buy",
            command=self.restock_manual,
            bootstyle="primary"
        ).pack(side='left', padx=5)

        tb.Button(
            btn_frame,
            text="Sell",
            command=self.sell_manual,
            bootstyle="danger"
        ).pack(side='left', padx=5)

        # Search and actions
        action_frame = tb.Frame(self)
        action_frame.pack(fill='x', padx=20, pady=5)

        tb.Label(action_frame, text="Search:").pack(side='left')

        self.search_var = tk.StringVar()
        search_entry = tb.Entry(action_frame, textvariable=self.search_var, width=30)
        search_entry.pack(side='left', padx=5)
        search_entry.bind("<Return>", lambda e: self.search_items())

        tb.Button(
            action_frame,
            text="Search",
            command=self.search_items,
            bootstyle="secondary"
        ).pack(side='left', padx=5)

        # Right-side action buttons
        tb.Button(
            action_frame,
            text="Monthly Summary",
            command=self.open_summary_window,
            bootstyle="info"
        ).pack(side='right', padx=5)

        tb.Button(
            action_frame,
            text="Low Stock Alert",
            command=self.show_low_stock,
            bootstyle="warning"
        ).pack(side='right', padx=5)

        tb.Button(
            action_frame,
            text="Reorder Queue",
            command=self.open_reorder_window,
            bootstyle="danger"
        ).pack(side='right', padx=5)

        # Treeview
        columns = (
            "SKU", "Name", "Category", "Qty",
            "Threshold", "Price", "Supplier", "Last Updated"
        )
        self.tree = ttk.Treeview(
            self,
            columns=columns,
            show='headings',
            height=15,
            selectmode='browse'
        )

        for col in columns:
            self.tree.heading(col, text=col, anchor='center')
            self.tree.column(col, width=110, anchor='center')

        self.tree.pack(fill='both', expand=True, padx=20, pady=10)

        vsb = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        vsb.pack(side='right', fill='y', padx=(0, 20))
        self.tree.configure(yscrollcommand=vsb.set)

        # Highlight style for low stock rows
        self.tree.tag_configure('low_stock', background='#f8d7da', foreground='#8a1c1c')

        # When selecting a row, put SKU into the SKU field (for easy buy/sell)
        self.tree.bind("<<TreeviewSelect>>", self.on_tree_select)

        # Status bar
        self.status = tb.Label(self, text="Ready", bootstyle="secondary", anchor='w')
        self.status.pack(fill='x', padx=20, pady=5)

        self.refresh_table()

    # ---------- UI Handlers ----------
    def on_tree_select(self, event):
        """When a row is selected, copy its SKU into the SKU entry."""
        selected = self.tree.selection()
        if not selected:
            return
        values = self.tree.item(selected[0], 'values')
        sku = values[0]
        self.entries["SKU"].delete(0, tk.END)
        self.entries["SKU"].insert(0, sku)

    def add_item(self):
        try:
            raw = {k: v.get().strip() for k, v in self.entries.items()}

            data = {
                "sku": raw["SKU"],
                "name": raw["Name"],
                "category": raw["Category"],
                "qty": raw["Quantity"],
                "threshold": raw["Reorder Threshold"],
                "reorder_amt": raw["Reorder Amount"],
                "price": raw["Unit Price"],
                "supplier": raw["Supplier"],
            }

            if not all([data["sku"], data["name"], data["category"],
                        data["qty"], data["threshold"],
                        data["reorder_amt"], data["price"]]):
                messagebox.showerror("Input Error", "All fields except Supplier are required.")
                return

            item = Item(**data)
            success, msg = self.manager.add_item(item)
            self.status.config(text=msg)

            if success:
                # If item starts below or at threshold, flag reorder and show red message
                if item.quantity <= item.reorder_threshold:
                    item.on_order = True
                    self.status.config(
                        text=f"{item.name} is at/below its threshold. Reorder pending confirmation.",
                        bootstyle="danger"
                    )
                self.manager.save_to_file()
                self.refresh_table()

                for entry in self.entries.values():
                    entry.delete(0, tk.END)
                self.adjust_var.set("1")
            else:
                # Minimal change: show an error dialog when SKU already exists
                messagebox.showerror(
                    "Item Already Exists",
                    f"Item with SKU '{item.sku}' already exists in the system."
                )

        except ValueError as e:
            messagebox.showerror("Input Error", f"Invalid number format: {e}")

    def restock_manual(self):
        """Increase stock by a user-specified quantity."""
        qty_str = self.adjust_var.get().strip()
        if not qty_str:
            messagebox.showerror("Input Error", "Enter a quantity to buy.")
            return
        try:
            qty = int(qty_str)
            if qty <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Input Error", "Quantity must be a positive integer.")
            return
        self.update_stock(qty)

    def sell_manual(self):
        """Decrease stock by a user-specified quantity."""
        qty_str = self.adjust_var.get().strip()
        if not qty_str:
            messagebox.showerror("Input Error", "Enter a quantity to sell.")
            return
        try:
            qty = int(qty_str)
            if qty <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Input Error", "Quantity must be a positive integer.")
            return
        self.update_stock(-qty)

    def update_stock(self, delta):
        sku = self.entries["SKU"].get().strip()

        if not sku:
            messagebox.showerror("Error", "Enter SKU to update stock.")
            return
        try:
            success, msg = self.manager.update_stock(sku, delta)
            item = self.manager.items.get(sku)
            if success and item and item.on_order:
                self.status.config(text=msg, bootstyle="danger")  # red highlight while pending
            else:
                self.status.config(text=msg, bootstyle="secondary")

            if success:
                self.manager.save_to_file()
                self.manager.save_transactions()
                self.refresh_table()

        except Exception as e:
            messagebox.showerror("Error", str(e))

    def search_items(self):
        query = self.search_var.get()
        results = self.manager.search_items(query)
        self.populate_tree(results)

    def show_low_stock(self):
        low_stock = self.manager.get_low_stock_items()
        self.populate_tree(low_stock)
        self.status.config(text=f"Found {len(low_stock)} low-stock items.")

    def refresh_table(self):
        self.populate_tree(list(self.manager.items.values()))
        self.status.config(text=f"Loaded {len(self.manager.items)} items.", bootstyle="secondary")

    def populate_tree(self, items):
        for row in self.tree.get_children():
            self.tree.delete(row)

        for item in items:
            tags = ()
            if item.quantity <= item.reorder_threshold:
                tags = ('low_stock',)
            self.tree.insert(
                '',
                'end',
                values=(
                    item.sku,
                    item.name,
                    item.category,
                    item.quantity,
                    item.reorder_threshold,
                    f"£{item.unit_price:.2f}",
                    item.supplier,
                    item.last_updated
                ),
                tags=tags
            )

    # ---------- Monthly Summary ----------
    def open_summary_window(self):
        """Open a window showing monthly buy/sell totals."""
        win = tb.Toplevel(self)
        win.title("Monthly Buy/Sell Summary")
        win.geometry("700x450")
        win.grab_set()

        # Top controls (month/year selectors)
        top = tb.Frame(win, padding=10)
        top.pack(fill='x')

        current_year = datetime.now().year
        current_month = datetime.now().month

        tb.Label(top, text="Month:").grid(row=0, column=0, padx=5, pady=5, sticky='e')
        month_values = [f"{i:02d} - {month_name[i][:3]}" for i in range(1, 13)]
        month_var = tk.StringVar(value=f"{current_month:02d} - {month_name[current_month][:3]}")
        month_cb = tb.Combobox(
            top, textvariable=month_var,
            values=month_values, width=12, state="readonly"
        )
        month_cb.grid(row=0, column=1, padx=5, pady=5, sticky='w')

        tb.Label(top, text="Year:").grid(row=0, column=2, padx=5, pady=5, sticky='e')
        year_values = [str(y) for y in range(current_year - 5, current_year + 6)]
        year_var = tk.StringVar(value=str(current_year))
        year_cb = tb.Combobox(
            top, textvariable=year_var,
            values=year_values, width=8, state="readonly"
        )
        year_cb.grid(row=0, column=3, padx=5, pady=5, sticky='w')

        # Treeview for summary
        mid = tb.Frame(win, padding=(10, 0, 10, 10))
        mid.pack(fill='both', expand=True)

        cols = ("SKU", "Name", "Total Bought", "Total Sold", "Net Change")
        tree = ttk.Treeview(mid, columns=cols, show="headings", height=12)
        for col in cols:
            tree.heading(col, text=col, anchor='center')
            width = 120 if col != "Name" else 200
            tree.column(col, width=width, anchor='center')
        tree.pack(side='left', fill='both', expand=True)

        vsb = ttk.Scrollbar(mid, orient="vertical", command=tree.yview)
        vsb.pack(side='right', fill='y')
        tree.configure(yscrollcommand=vsb.set)

        bottom = tb.Frame(win, padding=(10, 0, 10, 10))
        bottom.pack(fill='x')
        totals_label = tb.Label(bottom, text="", anchor='w')
        totals_label.pack(fill='x')

        # Button to generate summary
        tb.Button(
            top,
            text="Show Summary",
            bootstyle="primary",
            command=lambda: self.generate_monthly_summary(
                month_var, year_var, tree, totals_label
            )
        ).grid(row=0, column=4, padx=10, pady=5)

        # Generate summary for current month by default
        self.generate_monthly_summary(month_var, year_var, tree, totals_label)

    def generate_monthly_summary(self, month_var, year_var, tree, totals_label):
        """Compute and display monthly buy/sell summary."""
        month_str = month_var.get().split()[0]
        year_str = year_var.get().strip()

        try:
            month = int(month_str)
            year = int(year_str)
        except ValueError:
            messagebox.showerror("Input Error", "Invalid month or year.")
            return

        for row in tree.get_children():
            tree.delete(row)

        if not self.manager.transactions:
            totals_label.config(text="No transaction data available.")
            return

        summary = defaultdict(lambda: {"name": "", "bought": 0, "sold": 0})

        for tx in self.manager.transactions:
            try:
                tx_dt = datetime.strptime(tx["timestamp"], "%Y-%m-%d %H:%M")
            except (KeyError, ValueError):
                continue

            if tx_dt.year == year and tx_dt.month == month:
                entry = summary[tx["sku"]]
                entry["name"] = tx.get("name", "")
                if tx.get("direction") == "BUY":
                    entry["bought"] += tx.get("quantity", 0)
                elif tx.get("direction") == "SELL":
                    entry["sold"] += tx.get("quantity", 0)

        total_bought = 0
        total_sold = 0

        for sku, data in summary.items():
            net = data["bought"] - data["sold"]
            tree.insert(
                "",
                "end",
                values=(sku, data["name"], data["bought"], data["sold"], net)
            )
            total_bought += data["bought"]
            total_sold += data["sold"]

        if summary:
            totals_label.config(
                text=f"Month total - Bought: {total_bought}   Sold: {total_sold}"
            )
        else:
            totals_label.config(text="No transactions found for the selected month.")

    # ---------- Reorder Queue UI ----------
    def open_reorder_window(self):
        win = tb.Toplevel(self)
        win.title("Pending Reorders")
        win.geometry("700x400")
        win.grab_set()

        tb.Label(
            win,
            text="Items below threshold are pending your confirmation.",
            bootstyle="danger",
            padding=10
        ).pack(fill='x')

        columns = ("SKU", "Name", "Qty", "Threshold", "Reorder Amt", "Supplier")
        tree = ttk.Treeview(win, columns=columns, show="headings", height=12, selectmode='browse')
        for col in columns:
            tree.heading(col, text=col, anchor='center')
            width = 110 if col != "Name" else 200
            tree.column(col, width=width, anchor='center')
        tree.pack(fill='both', expand=True, padx=10, pady=10)

        btnf = tb.Frame(win)
        btnf.pack(pady=5)
        tb.Button(btnf, text="Confirm Reorder", bootstyle="success",
                  command=lambda: self.confirm_reorder_selected(tree)).pack(side='left', padx=5)
        tb.Button(btnf, text="Dismiss", bootstyle="secondary",
                  command=lambda: self.cancel_reorder_selected(tree)).pack(side='left', padx=5)
        tb.Button(btnf, text="Close", bootstyle="secondary",
                  command=win.destroy).pack(side='left', padx=5)

        self.refresh_reorder_tree(tree)

    def refresh_reorder_tree(self, tree):
        for row in tree.get_children():
            tree.delete(row)
        for item in self.manager.get_pending_reorders():
            tree.insert(
                "",
                "end",
                values=(item.sku, item.name, item.quantity, item.reorder_threshold, item.reorder_amount, item.supplier)
            )

    def _get_selected_sku(self, tree):
        sel = tree.selection()
        if not sel:
            messagebox.showwarning("Select Item", "Please select a pending reorder first.")
            return None
        return tree.item(sel[0], "values")[0]

    def confirm_reorder_selected(self, tree):
        sku = self._get_selected_sku(tree)
        if not sku:
            return
        ok, msg = self.manager.confirm_reorder(sku)
        if not ok:
            messagebox.showerror("Error", msg)
            return
        self.manager.save_to_file()
        self.manager.save_transactions()
        self.refresh_table()
        self.refresh_reorder_tree(tree)
        self.status.config(text=msg, bootstyle="success")

    def cancel_reorder_selected(self, tree):
        sku = self._get_selected_sku(tree)
        if not sku:
            return
        ok, msg = self.manager.cancel_reorder(sku)
        if not ok:
            messagebox.showerror("Error", msg)
            return
        self.manager.save_to_file()
        self.refresh_table()
        self.refresh_reorder_tree(tree)
        self.status.config(text=msg, bootstyle="secondary")


if __name__ == "__main__":
    app = InventoryApp()
    app.mainloop()