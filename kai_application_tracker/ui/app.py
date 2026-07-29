import tkinter as tk
from tkinter import messagebox, ttk
import webbrowser

from kai_application_tracker.config import (
    APP_NAME,
    APPLICATION_STATUSES,
    PRIORITIES,
    TRACKING_TYPES,
)
from kai_application_tracker.repository import (
    delete_application,
    fetch_activity,
    fetch_application,
    fetch_candidate_jobs,
    fetch_tracker_rows,
    save_application,
)
from kai_application_tracker.schema import initialize_database
from kai_application_tracker.settings import load_settings
from kai_application_tracker.theme import apply_kai_theme, load_kai_theme


class ApplicationTrackerApp:
    def __init__(self, root):
        self.root = root
        self.root.title(APP_NAME)
        self.root.geometry("1220x760")
        self.settings = load_settings()
        self.theme = load_kai_theme(self.settings)
        initialize_database(self.settings)
        self.current_application_id = None
        self.job_lookup = {}
        self.tracker_lookup = {}

        self._configure_styles()
        self._build_ui()
        self.load_tracker_rows()
        self.load_candidate_jobs()

    def _configure_styles(self):
        style = ttk.Style()
        apply_kai_theme(self.root, style, self.theme)

    def _build_ui(self):
        self.root.columnconfigure(0, weight=2)
        self.root.columnconfigure(1, weight=3)
        self.root.rowconfigure(1, weight=1)

        toolbar = ttk.Frame(self.root, padding=(10, 8))
        toolbar.grid(row=0, column=0, columnspan=2, sticky="ew")
        toolbar.columnconfigure(2, weight=1)

        ttk.Label(toolbar, text="Status").grid(row=0, column=0, padx=(0, 6))
        self.status_filter = tk.StringVar(value="All")
        ttk.Combobox(
            toolbar,
            textvariable=self.status_filter,
            values=["All"] + APPLICATION_STATUSES,
            state="readonly",
            width=18,
        ).grid(row=0, column=1, padx=(0, 12))

        self.search_var = tk.StringVar()
        search = ttk.Entry(toolbar, textvariable=self.search_var)
        search.grid(row=0, column=2, sticky="ew", padx=(0, 8))
        search.bind("<Return>", lambda _event: self.refresh_all())

        ttk.Button(toolbar, text="Refresh", command=self.refresh_all).grid(row=0, column=3)
        ttk.Button(toolbar, text="New", command=self.new_application).grid(row=0, column=4, padx=(8, 0))
        ttk.Button(toolbar, text="Delete", command=self.delete_current).grid(row=0, column=5, padx=(8, 0))

        left = ttk.Frame(self.root, padding=(10, 0, 5, 10))
        left.grid(row=1, column=0, sticky="nsew")
        left.rowconfigure(1, weight=1)
        left.rowconfigure(3, weight=1)
        left.columnconfigure(0, weight=1)

        ttk.Label(left, text="Tracked Applications and Bids", style="Header.TLabel").grid(row=0, column=0, sticky="w")
        self.tracker_tree = self._make_tree(
            left,
            ("id", "type", "title", "company", "status", "followup"),
            ("ID", "Type", "Title", "Company", "Status", "Follow Up"),
            (50, 90, 240, 130, 110, 95),
        )
        self.tracker_tree.grid(row=1, column=0, sticky="nsew", pady=(6, 14))
        self.tracker_tree.bind("<<TreeviewSelect>>", self.on_tracker_selected)

        ttk.Label(left, text="KaiJobFinder Jobs", style="Header.TLabel").grid(row=2, column=0, sticky="w")
        self.jobs_tree = self._make_tree(
            left,
            ("jobid", "title", "company", "source", "status"),
            ("Job ID", "Title", "Company", "Source", "Status"),
            (95, 250, 130, 95, 90),
        )
        self.jobs_tree.grid(row=3, column=0, sticky="nsew", pady=(6, 0))
        self.jobs_tree.bind("<Double-1>", self.import_selected_job)

        right = ttk.Frame(self.root, padding=(5, 0, 10, 10))
        right.grid(row=1, column=1, sticky="nsew")
        right.columnconfigure(1, weight=1)
        right.rowconfigure(12, weight=1)
        right.rowconfigure(14, weight=1)

        self.fields = {}
        row = 0
        ttk.Label(right, text="Tracker Detail", style="Header.TLabel").grid(row=row, column=0, columnspan=4, sticky="w")
        row += 1

        self._add_combo(right, row, "TrackingType", "Type", TRACKING_TYPES, 0)
        self._add_combo(right, row, "Status", "Status", APPLICATION_STATUSES, 2)
        row += 1
        self._add_entry(right, row, "Title", "Title", 0, colspan=3)
        row += 1
        self._add_entry(right, row, "Company", "Company", 0)
        self._add_entry(right, row, "Source", "Source", 2)
        row += 1
        self._add_entry(right, row, "JobID", "Job ID", 0)
        self._add_combo(right, row, "Priority", "Priority", PRIORITIES, 2)
        row += 1
        self._add_entry(right, row, "JobUrl", "URL", 0, colspan=3)
        row += 1
        self._add_entry(right, row, "AppliedDate", "Applied Date", 0)
        self._add_entry(right, row, "FollowUpDate", "Follow Up", 2)
        row += 1
        self._add_entry(right, row, "BidAmount", "Bid Amount", 0)
        self._add_entry(right, row, "BidCurrency", "Currency", 2)
        row += 1
        self._add_entry(right, row, "ProposedRate", "Rate", 0)
        self._add_entry(right, row, "EstimatedHours", "Hours", 2)
        row += 1
        self._add_entry(right, row, "ContactName", "Contact", 0)
        self._add_entry(right, row, "ContactEmail", "Email", 2)
        row += 1
        self._add_entry(right, row, "NextAction", "Next Action", 0, colspan=3)
        row += 1

        ttk.Label(right, text="Notes").grid(row=row, column=0, sticky="nw", pady=(8, 0))
        self.notes_text = tk.Text(
            right,
            height=8,
            wrap="word",
            bg=self.theme.get("preview_text_background", "#060E1F"),
            fg=self.theme.get("preview_text_foreground", "#EDF2F7"),
            insertbackground=self.theme.get("preview_text_insert", "#EDF2F7"),
            relief="flat",
            borderwidth=0,
            padx=8,
            pady=8,
            font=("Segoe UI", 10),
        )
        self.notes_text.grid(row=row, column=1, columnspan=3, sticky="nsew", pady=(8, 0))
        row += 1

        actions = ttk.Frame(right)
        actions.grid(row=row, column=1, columnspan=3, sticky="ew", pady=(10, 8))
        ttk.Button(actions, text="Save", command=self.save_current).pack(side="left")
        ttk.Button(actions, text="Import Selected Job", command=self.import_selected_job).pack(side="left", padx=(8, 0))
        ttk.Button(actions, text="Open URL", command=self.open_current_url).pack(side="left", padx=(8, 0))
        row += 1

        ttk.Label(right, text="Activity", style="Header.TLabel").grid(row=row, column=0, columnspan=4, sticky="w")
        row += 1
        self.activity_tree = self._make_tree(
            right,
            ("date", "type", "summary"),
            ("Date", "Type", "Summary"),
            (150, 110, 520),
        )
        self.activity_tree.grid(row=row, column=0, columnspan=4, sticky="nsew", pady=(6, 0))

    def _make_tree(self, parent, columns, headings, widths):
        tree = ttk.Treeview(parent, columns=columns, show="headings", selectmode="browse")
        for column, heading, width in zip(columns, headings, widths):
            tree.heading(column, text=heading)
            tree.column(column, width=width, minwidth=40, stretch=True)
        return tree

    def _add_entry(self, parent, row, key, label, column, colspan=1):
        ttk.Label(parent, text=label).grid(row=row, column=column, sticky="w", pady=(8, 0))
        var = tk.StringVar()
        entry = ttk.Entry(parent, textvariable=var)
        entry.grid(row=row, column=column + 1, columnspan=colspan, sticky="ew", pady=(8, 0), padx=(6, 8))
        self.fields[key] = var

    def _add_combo(self, parent, row, key, label, values, column):
        ttk.Label(parent, text=label).grid(row=row, column=column, sticky="w", pady=(8, 0))
        var = tk.StringVar(value=values[0])
        combo = ttk.Combobox(parent, textvariable=var, values=values, state="readonly")
        combo.grid(row=row, column=column + 1, sticky="ew", pady=(8, 0), padx=(6, 8))
        self.fields[key] = var

    def refresh_all(self):
        self.load_tracker_rows()
        self.load_candidate_jobs()

    def load_tracker_rows(self):
        self.tracker_tree.delete(*self.tracker_tree.get_children())
        self.tracker_lookup.clear()
        rows = fetch_tracker_rows(
            self.settings,
            self.status_filter.get(),
            self.search_var.get().strip(),
        )
        for row in rows:
            item_id = str(row["ApplicationID"])
            self.tracker_lookup[item_id] = row
            self.tracker_tree.insert(
                "",
                "end",
                iid=item_id,
                values=(
                    row["ApplicationID"],
                    row["TrackingType"],
                    row["Title"],
                    row.get("Company") or "",
                    row["Status"],
                    row.get("FollowUpDate") or "",
                ),
            )

    def load_candidate_jobs(self):
        self.jobs_tree.delete(*self.jobs_tree.get_children())
        self.job_lookup.clear()
        rows = fetch_candidate_jobs(self.settings, self.search_var.get().strip())
        for row in rows:
            item_id = str(row["JobID"])
            self.job_lookup[item_id] = row
            self.jobs_tree.insert(
                "",
                "end",
                iid=item_id,
                values=(
                    row["JobID"],
                    row["Title"],
                    row.get("Company") or "",
                    row.get("Source") or "",
                    row.get("Status") or "",
                ),
            )

    def on_tracker_selected(self, _event=None):
        selected = self.tracker_tree.selection()
        if not selected:
            return
        self.load_application(int(selected[0]))

    def load_application(self, application_id):
        row = fetch_application(self.settings, application_id)
        if not row:
            return
        self.current_application_id = application_id
        for key, var in self.fields.items():
            value = row.get(key)
            var.set("" if value is None else str(value))
        self.notes_text.delete("1.0", "end")
        self.notes_text.insert("1.0", row.get("Notes") or "")
        self.load_activity(application_id)

    def load_activity(self, application_id):
        self.activity_tree.delete(*self.activity_tree.get_children())
        for index, row in enumerate(fetch_activity(self.settings, application_id)):
            self.activity_tree.insert(
                "",
                "end",
                iid=str(index),
                values=(row["ActivityDate"], row["ActivityType"], row["Summary"]),
            )

    def new_application(self):
        self.current_application_id = None
        for key, var in self.fields.items():
            if key == "TrackingType":
                var.set("Application")
            elif key == "Status":
                var.set("Saved")
            elif key == "Priority":
                var.set("Medium")
            else:
                var.set("")
        self.notes_text.delete("1.0", "end")
        self.activity_tree.delete(*self.activity_tree.get_children())

    def import_selected_job(self, _event=None):
        selected = self.jobs_tree.selection()
        if not selected:
            messagebox.showinfo(APP_NAME, "Select a KaiJobFinder job first.")
            return
        row = self.job_lookup[selected[0]]
        self.new_application()
        self.fields["JobID"].set(row["JobID"])
        self.fields["Title"].set(row["Title"])
        self.fields["Company"].set(row.get("Company") or "")
        self.fields["Source"].set(row.get("Source") or "")
        self.fields["JobUrl"].set(row.get("JobUrl") or "")
        if row.get("BudgetAmount") is not None:
            self.fields["BidAmount"].set(str(row["BudgetAmount"]))
            self.fields["TrackingType"].set("Bid")

    def collect_values(self):
        values = {key: var.get().strip() for key, var in self.fields.items()}
        values["Notes"] = self.notes_text.get("1.0", "end").strip()
        return values

    def save_current(self):
        values = self.collect_values()
        if not values.get("Title"):
            messagebox.showerror(APP_NAME, "Title is required.")
            return

        try:
            saved_id = save_application(self.settings, values, self.current_application_id)
        except Exception as exc:
            messagebox.showerror(APP_NAME, f"Could not save tracker record:\n{exc}")
            return

        self.current_application_id = saved_id
        self.load_tracker_rows()
        self.load_application(saved_id)

    def delete_current(self):
        if not self.current_application_id:
            messagebox.showinfo(APP_NAME, "Select a tracker record first.")
            return
        if not messagebox.askyesno(APP_NAME, "Delete this tracker record?"):
            return
        delete_application(self.settings, self.current_application_id)
        self.new_application()
        self.load_tracker_rows()

    def open_current_url(self):
        url = self.fields["JobUrl"].get().strip()
        if not url:
            messagebox.showinfo(APP_NAME, "No URL is available for this record.")
            return
        webbrowser.open(url)


def main():
    root = tk.Tk()
    try:
        ApplicationTrackerApp(root)
    except Exception as exc:
        messagebox.showerror(APP_NAME, str(exc))
        raise
    root.mainloop()
