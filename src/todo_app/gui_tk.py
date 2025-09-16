
import json
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, filedialog, simpledialog, scrolledtext
from datetime import datetime, timedelta

# (προαιρετικός) ήχος σε Windows
try:
    import winsound
    HAS_WINSOUND = True
except Exception:
    HAS_WINSOUND = False

# --- Paths: προτίμηση αρχείων δίπλα στο script, αλλιώς ./data ---
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
if (BASE_DIR / "tasks.json").exists():
    DATA_FILE = BASE_DIR / "tasks.json"
    HISTORY_FILE = BASE_DIR / "history.jsonl"
else:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    DATA_FILE = DATA_DIR / "tasks.json"
    HISTORY_FILE = DATA_DIR / "history.jsonl"

# --- Tasks I/O ---
def save_tasks(tasks):
    DATA_FILE.write_text(json.dumps(tasks, ensure_ascii=False, indent=2), encoding="utf-8")

def load_tasks():
    """Διάβασε tasks και συμπλήρωσε όσα πεδία λείπουν (remind_at/notified/pending)."""
    if not DATA_FILE.exists():
        return []
    try:
        tasks = json.loads(DATA_FILE.read_text(encoding="utf-8")) or []
    except json.JSONDecodeError:
        return []
    changed = False
    for t in tasks:
        if "remind_at" not in t:
            t["remind_at"] = None; changed = True
        if "notified" not in t:
            t["notified"] = False; changed = True
        if "done" not in t:
            t["done"] = False; changed = True
        if "pending" not in t:         # ξεχωριστή κατηγορία Εκκρεμές (όχι απλώς "μη done")
            t["pending"] = False; changed = True
    if changed:
        save_tasks(tasks)
    return tasks

# --- History I/O ---
def now_iso():
    return datetime.now().replace(microsecond=0).isoformat()

def log_action(action: str, details: dict):
    entry = {"ts": now_iso(), "action": action, "details": details}
    with HISTORY_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")

def read_history_entries():
    if not HISTORY_FILE.exists():
        return []
    out = []
    with HISTORY_FILE.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return out

def write_history_entries(entries):
    with HISTORY_FILE.open("w", encoding="utf-8") as f:
        for e in entries:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")

# --- Helpers / formatting ---
def format_line(i, task):
    """i is 0-based index; display 1-based."""
    symbol = "☑" if task.get("done") else "☐"
    title = task.get("title", "")
    bell = ""
    ra = task.get("remind_at")
    notified = bool(task.get("notified"))
    if ra and not notified:
        try:
            when = datetime.fromisoformat(ra)
            if when >= datetime.now():
                bell = " 🔔"
        except Exception:
            bell = " [REM]"
    pend = " ⏳" if (task.get("pending") and not task.get("done")) else ""
    return f"{i+1}. {symbol} {title}{pend}{bell}"

def human_history_line(e):
    ts = e.get("ts", "-")
    action = e.get("action", "")
    d = e.get("details", {}) or {}
    if action == "add":
        line = f"Προστέθηκε η εργασία “{d.get('title','')}”."
    elif action == "delete":
        line = f"Διαγράφηκε η εργασία “{d.get('title','')}”."
    elif action == "done":
        line = f"Ολοκληρώθηκε η εργασία “{d.get('title','')}”."
    elif action == "pending":
        line = f"Η εργασία “{d.get('title','')}” σημειώθηκε ως Εκκρεμές."
    elif action == "toggle":
        line = f"Η εργασία “{d.get('title','')}” {'ολοκληρώθηκε' if d.get('done') else 'σημειώθηκε ως μη ολοκληρωμένη'}."
    elif action == "reminder_set":
        m = d.get('minutes_from_now'); when = d.get('when', '')
        if m == 60: time_desc = "1 ώρα"
        elif m == 24*60: time_desc = "24 ώρες"
        else: time_desc = f"{m} λεπτά" if m is not None else ""
        line = f"Ορίστηκε υπενθύμιση για “{d.get('title','')}” σε {time_desc} (στις {when})."
    elif action == "reminder_cancel":
        line = f"Ακυρώθηκε η υπενθύμιση για “{d.get('title','')}”."
    elif action == "reminder_fire":
        titles = d.get('titles', []); joined = ", ".join(f"“{t}”" for t in titles) if titles else "εργασίες"
        line = f"Ήρθε η ώρα για: {joined}."
    elif action == "reload":
        line = f"Επαναφόρτωση από το αρχείο (φορτώθηκαν {d.get('count',0)} εργασίες)."
    elif action == "export_csv":
        line = f"Εξαγωγή σε CSV ({d.get('count',0)} εργασίες)."
    elif action in ("history_manage_keep", "history_manage_delete"):
        line = f"Διαχείριση ιστορικού: {action.replace('history_manage_','')} ({d.get('count',0)} εγγραφές)."
    elif action == "history_keep_last_n":
        line = f"Διατηρήθηκαν οι τελευταίες {d.get('kept',0)} εγγραφές ιστορικού (διαγράφηκαν {d.get('deleted',0)})."
    elif action == "history_keep_actions":
        actions_list = d.get('actions', [])
        line = f"Διατηρήθηκαν {d.get('kept',0)} εγγραφές για actions: {', '.join(actions_list)}."
    elif action == "history_keep_title_contains":
        line = f"Διατηρήθηκαν {d.get('kept',0)} εγγραφές (διαγράφηκαν {d.get('deleted',0)}) με φίλτρο τίτλου: “{d.get('filter','')}”."
    else:
        pairs = ", ".join(f"{k}: {v}" for k, v in (d.items() if isinstance(d, dict) else []))
        line = f"{action} — {pairs}" if pairs else action
    return f"[{ts}] {line}"

def details_title(details):
    if not isinstance(details, dict):
        return ""
    return str(details.get("title", ""))

class TodoApp:
    def __init__(self, root):
        self.root = root
        self.root.title("To-Do")

        # Data
        self.tasks = load_tasks()
        self.display_indices = list(range(len(self.tasks)))
        self.filter_pending_only = False   # Προβολή: Όλα ή ΜΟΝΟ Εκκρεμή
        self.last_selected_task_idx = None # διατήρηση επιλογής μετά από refresh
        self._click_after_id = None

        # ---- Menubar (system) ----
        menubar = tk.Menu(root)
        hist_menu = tk.Menu(menubar, tearoff=0)
        hist_menu.add_command(label="Προβολή ιστορικού…", command=self.view_history_dialog)
        hist_menu.add_command(label="Διαχείριση ιστορικού…", command=self.manage_history_dialog)
        hist_menu.add_separator()
        hist_menu.add_command(label="Κράτα τελευταίες N…", command=self.history_keep_last_n_dialog)
        hist_menu.add_command(label="Κράτα actions…", command=self.history_keep_actions_dialog)
        hist_menu.add_command(label="Κράτα τίτλους που περιέχουν…", command=self.history_keep_title_contains_dialog)
        menubar.add_cascade(label="Ιστορικό", menu=hist_menu)
        root.config(menu=menubar)

        # ---- Header με ΟΡΑΤΟ κουμπί "Ιστορικό ▾" (μέσα στο παράθυρο) ----
        header = tk.Frame(root)
        header.pack(fill="x", padx=10, pady=(10, 6))
        tk.Label(header, text="✅ TO-DO", font=("Segoe UI", 16, "bold")).pack(side="left")

        # popup menu για το κουμπί Ιστορικό
        self.hist_popup = tk.Menu(root, tearoff=0)
        self.hist_popup.add_command(label="Προβολή ιστορικού…", command=self.view_history_dialog)
        self.hist_popup.add_command(label="Διαχείριση ιστορικού…", command=self.manage_history_dialog)
        self.hist_popup.add_separator()
        self.hist_popup.add_command(label="Κράτα τελευταίες N…", command=self.history_keep_last_n_dialog)
        self.hist_popup.add_command(label="Κράτα actions…", command=self.history_keep_actions_dialog)
        self.hist_popup.add_command(label="Κράτα τίτλους που περιέχουν…", command=self.history_keep_title_contains_dialog)

        def show_hist_popup(event=None):
            btn = event.widget if event else hist_btn
            x = btn.winfo_rootx()
            y = btn.winfo_rooty() + btn.winfo_height()
            try:
                self.hist_popup.tk_popup(x, y)
            finally:
                self.hist_popup.grab_release()

        hist_btn = tk.Button(header, text="Ιστορικό ▾", command=show_hist_popup)
        hist_btn.pack(side="right")

        # ---- Search row ----
        search_frame = tk.Frame(root)
        search_frame.pack(fill="x", padx=10, pady=(0, 6))
        tk.Label(search_frame, text="Αναζήτηση:").pack(side="left")
        self.search_var = tk.StringVar()
        self.search_entry = tk.Entry(search_frame, textvariable=self.search_var)
        self.search_entry.pack(side="left", fill="x", expand=True, padx=(6, 6))
        tk.Button(search_frame, text="✖", command=lambda: (self.search_var.set(""), self.apply_filter())).pack(side="left")
        self.search_entry.bind("<KeyRelease>", lambda e: self.apply_filter())

        # ---- Add row ----
        add_frame = tk.Frame(root)
        add_frame.pack(fill="x", padx=10)
        self.entry = tk.Entry(add_frame)
        self.entry.pack(side="left", fill="x", expand=True)
        tk.Button(add_frame, text="➕ Προσθήκη", command=self.on_add).pack(side="left", padx=(6, 0))
        self.entry.bind("<Return>", lambda e: self.on_add())

        # ---- Listbox + scrollbar ----
        list_frame = tk.Frame(root)
        list_frame.pack(fill="both", expand=True, padx=10, pady=10)
        self.listbox = tk.Listbox(list_frame, height=12, font=("Segoe UI Emoji", 10))
        self.listbox.pack(side="left", fill="both", expand=True)
        scrollbar = tk.Scrollbar(list_frame, command=self.listbox.yview)
        scrollbar.pack(side="right", fill="y")
        self.listbox.config(yscrollcommand=scrollbar.set)

        # Κλικ: μονό και διπλό, με διατήρηση επιλογής & context menu
        self.listbox.bind("<Button-1>", self._on_click)
        self.listbox.bind("<Double-Button-1>", self._on_double_click)
        self.listbox.bind("<Button-3>", self._on_right_click)  # context menu

        # ---- Context menu για γρήγορες ενέργειες ----
        self.ctx_menu = tk.Menu(root, tearoff=0)
        self.ctx_menu.add_command(label="✔ Ολοκλήρωση", command=lambda: (self._cancel_pending_single(), self.on_done()))
        self.ctx_menu.add_command(label="↩ Εκκρεμής", command=lambda: (self._cancel_pending_single(), self.on_pending()))
        self.ctx_menu.add_separator()
        self.ctx_menu.add_command(label="🗑 Διαγραφή", command=lambda: (self._cancel_pending_single(), self.on_delete()))

        # ---- Buttons row ----
        btns = tk.Frame(root)
        btns.pack(fill="x", padx=10, pady=(0, 10))
        tk.Button(btns, text="✔ Ολοκλήρωση", command=lambda: (self._cancel_pending_single(), self.on_done())).pack(side="left")
        tk.Button(btns, text="↩ Εκκρεμής", command=lambda: (self._cancel_pending_single(), self.on_pending())).pack(side="left", padx=(6, 0))
        tk.Button(btns, text="🗑 Διαγραφή", command=lambda: (self._cancel_pending_single(), self.on_delete())).pack(side="left", padx=(6, 0))
        tk.Button(btns, text="🔔 Ειδοποίηση", command=self.on_reminder).pack(side="left", padx=(12, 0))
        tk.Button(btns, text="✖ Ακύρωση ειδοποίησης", command=self.on_reminder_cancel).pack(side="left", padx=(6, 0))
        tk.Button(btns, text="⟳ Ανανέωση", command=lambda: (self._cancel_pending_single(), self.on_refresh())).pack(side="right", padx=(6, 0))
        tk.Button(btns, text="Export CSV", command=self.on_export).pack(side="right", padx=(6, 0))
        tk.Button(btns, text="Έξοδος", command=self.root.quit).pack(side="right")

        # ---- Status bar ----
        self.status = tk.Label(root, text="", anchor="w")
        self.status.pack(fill="x", padx=10, pady=(0, 10))

        # Initial paint
        self.refresh_list(keep_filter=False, clear_entry=True)

        # Shortcuts
        self.listbox.bind("<Delete>", lambda e: (self._cancel_pending_single(), self.on_delete()))
        self.listbox.bind("<space>",  lambda e: self.on_toggle_done())
        self.root.bind("<Control-Return>", lambda e: self.on_add())

        # Reminder loop
        self._reminder_timer_ms = 5000
        self._start_reminder_loop()

    # ---------- Selection helpers ----------
    def _index_from_y(self, event):
        i = self.listbox.nearest(event.y)
        if 0 <= i < len(self.display_indices):
            return i
        return None

    def _mark_selection(self, lb_idx):
        if lb_idx is None:
            return
        self.listbox.selection_clear(0, tk.END)
        self.listbox.selection_set(lb_idx)
        self.listbox.activate(lb_idx)
        self.listbox.see(lb_idx)
        # αποθήκευσε τον αντίστοιχο task index (όχι lb index)
        self.last_selected_task_idx = self.display_indices[lb_idx]

    def _restore_selection_if_possible(self):
        if self.last_selected_task_idx is None:
            return
        if self.last_selected_task_idx in self.display_indices:
            lb_idx = self.display_indices.index(self.last_selected_task_idx)
            self.listbox.selection_set(lb_idx)
            self.listbox.activate(lb_idx)
            self.listbox.see(lb_idx)

    def _cancel_pending_single(self):
        if self._click_after_id:
            try:
                self.root.after_cancel(self._click_after_id)
            except Exception:
                pass
            self._click_after_id = None

    # ---------- Click handling ----------
    def _on_click(self, event):
        lb_idx = self._index_from_y(event)
        self._mark_selection(lb_idx)
        # προγραμμάτισε toggle σε μονό κλικ (θα ακυρωθεί αν πατηθεί κουμπί/διπλό κλικ)
        self._cancel_pending_single()
        self._click_after_id = self.root.after(220, self.on_toggle_done)

    def _on_double_click(self, event):
        self._cancel_pending_single()
        lb_idx = self._index_from_y(event)
        self._mark_selection(lb_idx)
        self.on_toggle_done()

    def _on_right_click(self, event):
        lb_idx = self._index_from_y(event)
        self._mark_selection(lb_idx)
        try:
            self.ctx_menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.ctx_menu.grab_release()

    # ---------- Rendering / Filtering ----------
    def _base_indices_by_mode(self):
        if self.filter_pending_only:
            return [i for i, t in enumerate(self.tasks) if t.get("pending")]
        return list(range(len(self.tasks)))

    def render_list(self, clear_entry: bool = False):
        self.listbox.delete(0, tk.END)
        for i in self.display_indices:
            self.listbox.insert(tk.END, format_line(i, self.tasks[i]))
        if clear_entry:
            self.entry.delete(0, tk.END)
        self.entry.focus_set()
        self.update_status()
        self._restore_selection_if_possible()

    def apply_filter(self):
        q = self.search_var.get().strip().lower()
        base = self._base_indices_by_mode()
        if not q:
            self.display_indices = base
        else:
            self.display_indices = [i for i in base if q in str(self.tasks[i].get("title","")).lower()]
        self.render_list()

    def refresh_list(self, keep_filter: bool = True, clear_entry: bool = False):
        if keep_filter:
            self.apply_filter()
        else:
            self.display_indices = self._base_indices_by_mode()
            self.render_list(clear_entry=clear_entry)

    # ---------- Status ----------
    def update_status(self):
        total = len(self.tasks)
        done = sum(1 for t in self.tasks if t.get("done"))
        pending_marked = sum(1 for t in self.tasks if t.get("pending"))
        active_rem = sum(1 for t in self.tasks if t.get("remind_at") and not t.get("notified"))
        view = "Εκκρεμή μόνο" if self.filter_pending_only else "Όλα"
        self.status.config(text=f"{total} σύνολο • {done} ολοκληρωμένα • {pending_marked} μαρκαρισμένα εκκρεμή • {active_rem} υπενθυμίσεις • Προβολή: {view}")

    def flash_status(self, msg, ms: int = 2200):
        old = self.status.cget("text")
        self.status.config(text=msg)
        self.root.after(ms, lambda: self.status.config(text=old))

    # ---------- Selection ----------
    def selected_task_index(self):
        sel = self.listbox.curselection()
        if sel:
            lb_idx = sel[0]
            if 0 <= lb_idx < len(self.display_indices):
                self.last_selected_task_idx = self.display_indices[lb_idx]
                return self.display_indices[lb_idx]
        # fallback στη μνήμη
        if self.last_selected_task_idx in self.display_indices:
            return self.last_selected_task_idx
        return None

    # ---------- Actions ----------
    def on_add(self):
        title = self.entry.get().strip()
        if not title:
            messagebox.showwarning("Προσοχή", "Δώσε τίτλο.")
            return
        self.tasks.append({"title": title, "done": False, "pending": False, "remind_at": None, "notified": False})
        save_tasks(self.tasks)
        log_action("add", {"title": title, "count": len(self.tasks)})
        self.refresh_list(keep_filter=True, clear_entry=True)
        self.flash_status(f"✅ Προστέθηκε: “{title}”")

    def on_toggle_done(self):
        self._cancel_pending_single()
        idx = self.selected_task_index()
        if idx is None:
            return
        new_done = not self.tasks[idx].get("done", False)
        self.tasks[idx]["done"] = new_done
        if new_done:
            self.tasks[idx]["pending"] = False  # ολοκληρώθηκε -> δεν είναι Εκκρεμές
        save_tasks(self.tasks)
        log_action("toggle", {"title": self.tasks[idx].get("title",""), "done": self.tasks[idx].get("done", False), "index": idx+1})
        self.refresh_list(keep_filter=True)
        title = self.tasks[idx].get("title", "")
        self.flash_status(f"{'✅ Ολοκληρώθηκε' if self.tasks[idx]['done'] else '↩️ Μη ολοκληρωμένη'}: “{title}”")

    def on_done(self):
        self._cancel_pending_single()
        idx = self.selected_task_index()
        if idx is None:
            messagebox.showinfo("Προσοχή", "Διάλεξε μια εργασία από τη λίστα.")
            return
        self.tasks[idx]["done"] = True
        self.tasks[idx]["pending"] = False
        save_tasks(self.tasks)
        log_action("done", {"title": self.tasks[idx].get("title",""), "index": idx+1})
        self.refresh_list(keep_filter=True)
        self.flash_status(f"✅ Ολοκληρώθηκε: “{self.tasks[idx].get('title','')}”")

    def on_pending(self):
        self._cancel_pending_single()
        idx = self.selected_task_index()
        if idx is not None:
            self.tasks[idx]["done"] = False
            self.tasks[idx]["pending"] = True
            save_tasks(self.tasks)
            log_action("pending", {"title": self.tasks[idx].get("title",""), "index": idx+1})
            self.flash_status(f"↩️ Σημειώθηκε ως Εκκρεμές: “{self.tasks[idx].get('title','')}”")
        # Προβολή ΜΟΝΟ Εκκρεμή
        self.filter_pending_only = True
        self.search_var.set("")
        self.refresh_list(keep_filter=False, clear_entry=False)

    def on_delete(self):
        self._cancel_pending_single()
        idx = self.selected_task_index()
        if idx is None:
            messagebox.showinfo("Προσοχή", "Διάλεξε μια εργασία από τη λίστα.")
            return
        title = self.tasks[idx].get("title", "")
        if not messagebox.askyesno("Επιβεβαίωση", f"Να διαγραφεί η εργασία;\n\n• {title}"):
            return
        self.tasks.pop(idx)
        save_tasks(self.tasks)
        log_action("delete", {"title": title, "index": idx+1})
        # κράτα ως last_selected το προηγούμενο index-1 αν υπάρχει
        self.last_selected_task_idx = max(0, idx-1) if self.tasks else None
        self.refresh_list(keep_filter=True)
        self.flash_status(f"🗑️ Διαγράφηκε: “{title}”")

    def on_refresh(self):
        """Επαναφόρτωση από το αρχείο και εμφάνιση ΟΛΩΝ (καθαρίζει αναζήτηση & mode)."""
        self._cancel_pending_single()
        try:
            self.tasks = load_tasks()
        except Exception as e:
            messagebox.showerror("Σφάλμα", f"Αδυναμία ανάγνωσης αρχείου:\n{e}")
            return
        self.filter_pending_only = False
        self.search_var.set("")
        self.refresh_list(keep_filter=False)
        self.flash_status(f"⟳ Φόρτωσα {len(self.tasks)} εργασίες από το αρχείο.")
        log_action("reload", {"count": len(self.tasks)})

    # ---------- Export ----------
    def on_export(self):
        try:
            path = filedialog.asksaveasfilename(
                defaultextension=".csv",
                filetypes=[("CSV", "*.csv")],
                initialfile="tasks.csv",
            )
            if not path:
                return
            import csv
            with open(path, "w", newline="", encoding="utf-8-sig") as f:
                w = csv.writer(f)
                w.writerow(["title", "done", "pending", "remind_at"])
                for t in self.tasks:
                    w.writerow([t.get("title", ""), 1 if t.get("done") else 0, 1 if t.get("pending") else 0, t.get("remind_at", "")])
            log_action("export_csv", {"path": str(path), "count": len(self.tasks)})
            messagebox.showinfo("OK", "Έγινε export σε CSV.")
        except Exception as e:
            messagebox.showerror("Σφάλμα", str(e))

    # ---------- Reminders ----------
    def on_reminder(self):
        self._cancel_pending_single()
        idx = self.selected_task_index()
        if idx is None:
            messagebox.showinfo("Προσοχή", "Διάλεξε μια εργασία από τη λίστα.")
            return

        top = tk.Toplevel(self.root)
        top.title("Υπενθύμιση")
        top.resizable(False, False)
        tk.Label(top, text="Πότε να ειδοποιηθώ;").pack(padx=12, pady=(12, 6))
        row = tk.Frame(top); row.pack(padx=12, pady=(0, 12))

        def set_minutes(m):
            when = datetime.now() + timedelta(minutes=m)
            iso = when.replace(microsecond=0).isoformat()
            self.tasks[idx]["remind_at"] = iso
            self.tasks[idx]["notified"] = False
            save_tasks(self.tasks)
            log_action("reminder_set", {"title": self.tasks[idx].get("title",""), "minutes_from_now": m, "when": iso})
            self.refresh_list(keep_filter=True)
            top.destroy()
            msg = "Θα ειδοποιηθείς σε "
            msg += f"{m} λεπτά." if m < 60 else ("1 ώρα." if m == 60 else "24 ώρες.")
            messagebox.showinfo("ΟΚ", msg)

        tk.Button(row, text="15 λεπτά", width=12, command=lambda: set_minutes(15)).pack(side="left", padx=(0, 6))
        tk.Button(row, text="1 ώρα",   width=12, command=lambda: set_minutes(60)).pack(side="left", padx=(0, 6))
        tk.Button(row, text="24 ώρες", width=12, command=lambda: set_minutes(24*60)).pack(side="left")
        tk.Button(top, text="Άκυρο", command=top.destroy).pack(pady=(0, 10))

        top.update_idletasks()
        x = self.root.winfo_x() + (self.root.winfo_width() - top.winfo_width()) // 2
        y = self.root.winfo_y() + (self.root.winfo_height() - top.winfo_height()) // 2
        top.geometry(f"+{x}+{y}")
        top.transient(self.root); top.grab_set()
        self.root.wait_window(top)

    def on_reminder_cancel(self):
        self._cancel_pending_single()
        idx = self.selected_task_index()
        if idx is None:
            messagebox.showinfo("Προσοχή", "Διάλεξε μια εργασία από τη λίστα.")
            return
        t = self.tasks[idx]
        if not t.get("remind_at"):
            messagebox.showinfo("Πληροφορία", "Δεν υπάρχει ενεργή υπενθύμιση για αυτή την εργασία.")
            return
        t["remind_at"] = None
        t["notified"] = False
        save_tasks(self.tasks)
        log_action("reminder_cancel", {"title": t.get("title","")})
        self.refresh_list(keep_filter=True)
        messagebox.showinfo("ΟΚ", "Η υπενθύμιση ακυρώθηκε.")

    def _start_reminder_loop(self):
        self._check_reminders()
        self.root.after(self._reminder_timer_ms, self._start_reminder_loop)

    def _check_reminders(self):
        now = datetime.now()
        updated = False
        to_notify = []
        for t in self.tasks:
            ra = t.get("remind_at")
            if not ra or t.get("notified"):
                continue
            try:
                when = datetime.fromisoformat(ra)
            except Exception:
                continue
            if when <= now:
                to_notify.append(t)

        if to_notify:
            if HAS_WINSOUND:
                try:
                    winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
                except Exception:
                    pass
            msg = "Ήρθε η ώρα για:\n\n" + "\n".join(f"• {t.get('title','')}" for t in to_notify)
            messagebox.showinfo("Υπενθύμιση", msg)
            titles = []
            for t in to_notify:
                t["notified"] = True
                t["remind_at"] = None
                titles.append(t.get("title",""))
                updated = True
            log_action("reminder_fire", {"titles": titles})

        if updated:
            save_tasks(self.tasks)
            self.refresh_list(keep_filter=True)

    # ---------- History dialogs ----------
    def view_history_dialog(self):
        entries = read_history_entries()
        if not entries:
            messagebox.showinfo("Ιστορικό", "Δεν υπάρχει ιστορικό.")
            return
        top = tk.Toplevel(self.root)
        top.title("Ιστορικό ενεργειών")
        top.geometry("700x420")
        txt = scrolledtext.ScrolledText(top, wrap="word")
        txt.pack(fill="both", expand=True)
        for e in entries[-400:]:
            txt.insert("end", human_history_line(e) + "\n")
        txt.configure(state="disabled")
        top.transient(self.root)
        top.grab_set()
        self.root.wait_window(top)

    def manage_history_dialog(self):
        entries = read_history_entries()
        if not entries:
            messagebox.showinfo("Ιστορικό", "Δεν υπάρχει ιστορικό.")
            return

        top = tk.Toplevel(self.root)
        top.title("Διαχείριση ιστορικού")
        top.geometry("800x460")

        lb = tk.Listbox(top, selectmode="extended")
        lb.pack(fill="both", expand=True, padx=10, pady=10)

        for e in entries:
            lb.insert("end", human_history_line(e))

        def keep_selected():
            sel = set(lb.curselection())
            if not sel:
                messagebox.showinfo("Ιστορικό", "Δεν επέλεξες εγγραφές.")
                return
            kept = [e for i, e in enumerate(entries) if i in sel]
            write_history_entries(kept)
            log_action("history_manage_keep", {"count": len(kept)})
            messagebox.showinfo("OK", f"Διατηρήθηκαν {len(kept)} εγγραφές.")
            top.destroy()

        def delete_selected():
            sel = set(lb.curselection())
            if not sel:
                messagebox.showinfo("Ιστορικό", "Δεν επέλεξες εγγραφές.")
                return
            kept = [e for i, e in enumerate(entries) if i not in sel]
            deleted = len(entries) - len(kept)
            write_history_entries(kept)
            log_action("history_manage_delete", {"count": deleted})
            messagebox.showinfo("OK", f"Διαγράφηκαν {deleted} εγγραφές.")
            top.destroy()

        btn_row = tk.Frame(top); btn_row.pack(fill="x", padx=10, pady=(0,10))
        tk.Button(btn_row, text="Διατήρηση επιλεγμένων", command=keep_selected).pack(side="left")
        tk.Button(btn_row, text="Διαγραφή επιλεγμένων", command=delete_selected).pack(side="left", padx=(6,0))
        tk.Button(btn_row, text="Κλείσιμο", command=top.destroy).pack(side="right")

        top.transient(self.root)
        top.grab_set()
        self.root.wait_window(top)

    def history_keep_last_n_dialog(self):
        n = simpledialog.askinteger("Κράτα τελευταίες N", "Πόσες να κρατήσω;", minvalue=1, parent=self.root)
        if not n:
            return
        entries = read_history_entries()
        if not entries:
            messagebox.showinfo("Ιστορικό", "Δεν υπάρχει ιστορικό.")
            return
        kept = entries[-n:]
        write_history_entries(kept)
        log_action("history_keep_last_n", {"kept": len(kept), "deleted": len(entries)-len(kept)})
        messagebox.showinfo("OK", f"Κρατήθηκαν οι τελευταίες {len(kept)} εγγραφές.")

    def history_keep_actions_dialog(self):
        s = simpledialog.askstring("Κράτα actions", "Δώσε actions χωρισμένα με κόμμα:", parent=self.root)
        if not s:
            return
        allowed = {a.strip().lower() for a in s.split(",") if a.strip()}
        if not allowed:
            messagebox.showwarning("Προσοχή", "Κενή λίστα actions.")
            return
        entries = read_history_entries()
        if not entries:
            messagebox.showinfo("Ιστορικό", "Δεν υπάρχει ιστορικό.")
            return
        filtered = [e for e in entries if str(e.get("action","")).strip().lower() in allowed]
        write_history_entries(filtered)
        log_action("history_keep_actions", {"kept": len(filtered), "actions": sorted(list(allowed))})
        messagebox.showinfo("OK", f"Κρατήθηκαν {len(filtered)} εγγραφές.")

    def history_keep_title_contains_dialog(self):
        substr = simpledialog.askstring("Κράτα τίτλους που περιέχουν", "Κείμενο:", parent=self.root)
        if substr is None:
            return
        needle = substr.strip().lower()
        entries = read_history_entries()
        if not entries:
            messagebox.showinfo("Ιστορικό", "Δεν υπάρχει ιστορικό.")
            return
        kept = []
        for e in entries:
            d = e.get("details", {}) or {}
            title = str(d.get("title", "")).lower()
            if needle and needle in title:
                kept.append(e)
        write_history_entries(kept)
        log_action("history_keep_title_contains", {"kept": len(kept), "deleted": len(entries)-len(kept), "filter": substr})
        messagebox.showinfo("OK", f"Κρατήθηκαν {len(kept)} εγγραφές.")

if __name__ == "__main__":
    root = tk.Tk()
    root.rowconfigure(2, weight=1)
    root.columnconfigure(0, weight=1)
    app = TodoApp(root)
    root.mainloop()
