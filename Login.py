import sys
import tkinter as tk
from datetime import date
from tkinter import messagebox, ttk

from mysql.connector import Error
from tkcalendar import DateEntry

from database import Expense, ExpenseStore, database_config

CATEGORIES = ("Uncategorized", "Food", "Stationery", "Fees", "Clothing", "Travel", "Other")
PAYMENT_METHODS = ("Cash", "Cheque", "Credit Card", "Debit Card", "Paytm", "Google Pay", "Razorpay")
FORM_COLOR = "#ddd4fc"
ACTIONS_COLOR = "#e9d7e1"
HEADER_COLOR = "#85446c"


class ExpenseTracker:
    def __init__(self, root, store):
        self.root = root
        self.store = store
        self.edit_id = None
        self.chart_window = None

        root.title("Expense Tracker")
        root.geometry("1240x640")
        root.minsize(1060, 520)
        root.columnconfigure(1, weight=1)
        root.rowconfigure(2, weight=1)
        tk.Label(
            root, text="EXPENSE TRACKER", font=("Georgia", 18, "bold"),
            bg=HEADER_COLOR, fg="white", pady=8,
        ).grid(row=0, column=0, columnspan=2, sticky="ew")

        self.build_form()
        self.build_actions()
        self.build_table()
        self.reset_form()
        self.refresh()

    def build_form(self):
        form = tk.Frame(self.root, bg=FORM_COLOR, padx=16, pady=14)
        form.grid(row=1, column=0, rowspan=2, sticky="nsew")
        form.columnconfigure(0, weight=1)

        self.record_date = DateEntry(form, date_pattern="yyyy-mm-dd", width=24)
        self.payee = tk.StringVar()
        self.description = tk.StringVar()
        self.category = tk.StringVar()
        self.amount = tk.StringVar()
        self.payment = tk.StringVar()

        fields = (
            ("Date (YYYY-MM-DD)", self.record_date),
            ("Payee", ttk.Entry(form, textvariable=self.payee, width=29)),
            ("Description (optional)", ttk.Entry(form, textvariable=self.description)),
            ("Category", ttk.Combobox(form, textvariable=self.category, values=CATEGORIES, state="readonly")),
            ("Amount", ttk.Entry(form, textvariable=self.amount)),
            ("Mode of payment", ttk.Combobox(form, textvariable=self.payment, values=PAYMENT_METHODS, state="readonly")),
        )
        for position, (label, field) in enumerate(fields):
            tk.Label(form, text=label, bg=FORM_COLOR, font=("Georgia", 12)).grid(
                row=2 * position, column=0, sticky="w", pady=(6, 2),
            )
            field.grid(row=2 * position + 1, column=0, sticky="ew")

        self.save_button = self.button(form, "Add expense", self.save, "#50c878")
        self.save_button.grid(row=12, column=0, sticky="ew", pady=(18, 4))
        self.button(form, "Preview expense sentence", self.preview_sentence).grid(
            row=13, column=0, sticky="ew",
        )

    def build_actions(self):
        actions = tk.Frame(self.root, bg=ACTIONS_COLOR, padx=12, pady=10)
        actions.grid(row=1, column=1, sticky="ew")
        for column in range(3):
            actions.columnconfigure(column, weight=1, uniform="actions")

        buttons = (
            ("View selected expense", self.view_selected, "linen"),
            ("Edit selected expense", self.start_edit, "linen"),
            ("Delete selected expense", self.delete_selected, "#efdabf"),
            ("Convert selected to sentence", self.selected_sentence, "linen"),
            ("Clear form", self.reset_form, "lightyellow"),
            ("Delete all expenses", self.delete_all, "#efdabf"),
            ("Spending by category", self.show_chart, "#f4e4f2"),
        )
        for index, (label, callback, color) in enumerate(buttons):
            row, column = divmod(index, 3)
            self.button(actions, label, callback, color).grid(
                row=row, column=column, sticky="ew", padx=4, pady=3,
            )

    def build_table(self):
        frame = ttk.Frame(self.root)
        frame.grid(row=2, column=1, sticky="nsew")
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(0, weight=1)

        columns = ("Date", "Payee", "Description", "Category", "Amount", "Mode of payment")
        self.table = ttk.Treeview(frame, columns=columns, show="headings", selectmode="browse")
        for name, width in zip(columns, (105, 150, 190, 120, 105, 140)):
            self.table.heading(name, text=name)
            self.table.column(name, width=width, minwidth=65, anchor="e" if name == "Amount" else "w")
        y_scroll = ttk.Scrollbar(frame, orient="vertical", command=self.table.yview)
        x_scroll = ttk.Scrollbar(frame, orient="horizontal", command=self.table.xview)
        self.table.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)
        self.table.grid(row=0, column=0, sticky="nsew")
        y_scroll.grid(row=0, column=1, sticky="ns")
        x_scroll.grid(row=1, column=0, sticky="ew")

    def button(self, parent, label, callback, color="linen"):
        return tk.Button(
            parent, text=label, bg=color, pady=4,
            command=lambda: self.run_action(callback),
        )

    def run_action(self, action):
        try:
            action()
        except ValueError as error:
            messagebox.showerror("Expense Tracker", str(error), parent=self.root)
        except Error as error:
            messagebox.showerror(
                "Database error", f"Check the database connection and setup.\n\n{error}",
                parent=self.root,
            )

    def refresh(self):
        self.expenses = dict(self.store.list_expenses())
        self.table.delete(*self.table.get_children())
        for record_id, expense in self.expenses.items():
            self.table.insert("", "end", iid=str(record_id), values=(
                expense.date or "", expense.payee, expense.description, expense.category,
                "" if expense.amount is None else f"{expense.amount:.2f}", expense.payment_method,
            ))

    def reset_form(self):
        self.edit_id = None
        self.save_button.configure(text="Add expense")
        self.record_date.set_date(date.today())
        self.payee.set("")
        self.description.set("")
        self.category.set("Uncategorized")
        self.amount.set("")
        self.payment.set("Cash")
        self.table.selection_remove(*self.table.selection())

    def selected_record(self):
        selected = self.table.selection()
        if not selected:
            raise ValueError("Select an expense in the table first.")
        record_id = int(selected[0])
        return record_id, self.expenses[record_id]

    def fill_form(self, expense, record_id=None):
        self.edit_id = record_id
        self.save_button.configure(text="Add expense" if record_id is None else "Save changes")
        self.record_date.set_date(expense.date or date.today())
        self.payee.set(expense.payee)
        self.description.set(expense.description)
        self.category.set(expense.category)
        self.amount.set("" if expense.amount is None else f"{expense.amount:.2f}")
        self.payment.set(expense.payment_method)

    def view_selected(self):
        _, expense = self.selected_record()
        self.fill_form(expense)

    def start_edit(self):
        record_id, expense = self.selected_record()
        self.fill_form(expense, record_id)

    def read_form(self):
        return Expense.from_form(
            self.record_date.get(), self.payee.get(), self.description.get(),
            self.category.get(), self.amount.get(), self.payment.get(),
        )

    def save(self):
        expense = self.read_form()
        if self.edit_id is None:
            self.store.add(expense)
        elif not self.store.update(self.edit_id, expense):
            raise ValueError("This expense was removed before it could be updated.")
        self.reset_form()
        self.refresh()

    def delete_selected(self):
        record_id, expense = self.selected_record()
        if messagebox.askyesno(
            "Delete expense", f"Delete the expense for {expense.payee}?",
            default=messagebox.NO, parent=self.root,
        ):
            if not self.store.delete(record_id):
                raise ValueError("This expense was already removed.")
            self.reset_form()
            self.refresh()

    def delete_all(self):
        if not self.expenses:
            messagebox.showinfo("Delete all expenses", "There are no saved expenses.", parent=self.root)
            return
        if messagebox.askyesno(
            "Delete all expenses",
            "Delete every expense in this database? This cannot be undone.",
            default=messagebox.NO, icon="warning", parent=self.root,
        ):
            self.store.delete_all()
            self.reset_form()
            self.refresh()

    def expense_sentence(self, expense):
        purpose = f" for {expense.description}" if expense.description else ""
        amount = "an unspecified amount" if expense.amount is None else f"{expense.amount:.2f}"
        when = f" on {expense.date:%Y-%m-%d}" if expense.date else ""
        payment = f" via {expense.payment_method}" if expense.payment_method else ""
        return f"You paid {amount} to {expense.payee or 'an unspecified payee'}{purpose}{when}{payment}."

    def selected_sentence(self):
        _, expense = self.selected_record()
        messagebox.showinfo("Expense in words", self.expense_sentence(expense), parent=self.root)

    def preview_sentence(self):
        expense = self.read_form()
        messagebox.showinfo("Expense in words", self.expense_sentence(expense), parent=self.root)

    def show_chart(self):
        totals = self.store.category_totals()
        if self.chart_window is not None and self.chart_window.winfo_exists():
            self.chart_window.destroy()
        if not totals:
            messagebox.showinfo("Spending by category", "Add an expense to see category totals.", parent=self.root)
            return

        from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
        from matplotlib.figure import Figure

        categories, amounts = zip(*totals)
        figure = Figure(figsize=(8, 4.7), layout="constrained")
        axis = figure.add_subplot()
        bars = axis.barh(categories, [float(amount) for amount in amounts], color=HEADER_COLOR)
        axis.bar_label(bars, labels=[f"{amount:,.2f}" for amount in amounts], padding=5)
        axis.invert_yaxis()
        axis.margins(x=0.2)
        axis.set_title("Spending by category", loc="left", fontweight="bold", pad=14)
        axis.set_xlabel("Total amount")
        axis.set_axisbelow(True)
        axis.grid(axis="x", color="#e9e1e7")
        axis.spines[["top", "right", "left"]].set_visible(False)
        axis.tick_params(axis="y", length=0)

        self.chart_window = tk.Toplevel(self.root)
        self.chart_window.title("Spending by category")
        self.chart_window.minsize(550, 360)
        canvas = FigureCanvasTkAgg(figure, master=self.chart_window)
        canvas.get_tk_widget().pack(fill="both", expand=True)
        canvas.draw()


def main():
    root = tk.Tk()
    root.withdraw()
    try:
        ExpenseTracker(root, ExpenseStore(database_config()))
    except (ValueError, Error) as error:
        messagebox.showerror(
            "Cannot open Expense Tracker", f"Check the MySQL setup instructions in the README.\n\n{error}",
            parent=root,
        )
        root.destroy()
        return 1
    root.deiconify()
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
