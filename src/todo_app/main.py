
import json # Εισάγουμε τη βιβλιοθήκη json για ανάγνωση/εγγραφή δεδομένων σε JSON format
            # Import json library for reading/writing data in JSON format
from datetime import datetime # Εισάγουμε την κλάση datetime για διαχειριση ημερομηνιων / Import daytime class for date handling            
from pathlib import Path # Εισάγουμε την κλάση Path από το pathlib για ευκολότερο χειρισμό διαδρομών αρχείων
                         # Import Path from pathlib for easier file path handling
from rich.console import Console # Εισάγουμε το Console από τη βιβλιοθήκη rich για καλυτερη εμφάνιση στο τερματικό. / Importing Console from rich library for better terminal display.
from rich.panel import Panel # Εισαγωγή Panel απο rich για εμφανιση πλαισιου / Importing Panel from rich for box diplay
from rich.table import Table # Eισαγωγή Table απο rich για εμφάνιση πίνακα / Importing Tablefrom rich for table display
from rich.theme import Theme
from rich import box
console = Console(theme=Theme({
    "title": "bold white on deep_sky_blue4",
    "menu.key": "bold cyan",
    "menu.text": "white",
    "ok": "bold green",
    "warn": "yellow",
    "err": "bold red",
    "muted": "dim"
}))

ICONS = {
    "box_checked": "☑",
    "box_unchecked": "☐",
    "check": "✔",
    "tick": "✅"
}


BASE_DIR = Path(__file__).resolve().parent.parent.parent # Ορίζουμε τον φάκελο βάσης του project (τρεις φορές .parent για να φτάσουμε στη ρίζα)
                                                         # Define the project base directory (three .parent steps to reach the root)
DATA_FILE = BASE_DIR / 'data' / 'tasks.json' # Ορίζουμε τη διαδρομή του αρχείου tasks.json που θα κρατάει τις εργασίες
                                             # Define the path to the tasks.json file where tasks will be stored
HISTORY_FILE = BASE_DIR / 'data' / 'history.jsonl' #Ορίζουμε τη διαδρομή του αρχείο

def load_tasks(): #Φορτώνει τις εργασίες από το αρχείο JSON. #Loads tasks from the JSON file.
    if not DATA_FILE.exists(): # Αν δεν υπάρχει το αρχείο, επιστρέφουμε κενή λίστα
                               # If the file does not exist, return an empty list
        return []
    with open(DATA_FILE, 'r', encoding="utf-8" ) as file: # Ανοίγουμε το αρχείο για ανάγνωση με utf-8 encoding
                                                          # Open the file for reading with utf-8 encoding
        try: json_data = json.load(file) # Διαβάζουμε το περιεχόμενο του JSON και το μετατρέπουμε σε Python αντικείμενο (λίστα)
                                         # Read the JSON content and convert it to a Python object (list)
        except json.JSONDecodeError: json_data = [] # Αν το αρχείο είναι άδειο ή χαλασμένο, επιστρέφουμε κενή λίστα
                                                    # If the file is empty or corrupted, return an empty list
        return json_data # Επιστροφή της λίστας εργασιών / Return the task list

def save_tasks(tasks): ## Αποθηκευει τη λίστα εργασιών στο αρχείο JSON δεχεται σαν ορισμα τη λεξη tasks
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True) # Δημιουργούμε τον φάκελο data αν δεν υπάρχει
                                                        # Create the data folder if it doesnt exist
    with open(DATA_FILE, 'w', encoding="utf-8" ) as file:  # Ανοίγουμε το αρχείο για εγγραφή (overwrite) με utf-8 encoding
                                                           # Open the file for writing (overwrite) with utf-8 encoding
       json.dump(tasks, file, ensure_ascii=False, indent=2)  # Γράφουμε τα δεδομένα σε JSON format με ωραία μορφοποίηση (indent=2) και υποστήριξη ελληνικών
                                                           # Write the data in JSON format with nice formatting (indent=2) and Greek character support
def list_tasks(tasks):
  """
    Εμφανίζει τις εργασίες με αρίθμηση και ένδειξη κατάστασης.
    Displays the tasks with numbering and status indicator.
    """
  # Remove these lines, as they use 'task' before it's defined




  if not tasks: # Αν η λίστα είναι κενή εμφανίζουμε μήνυμα
                # If the list is empty display a message
    console.print("⚠️ [yellow]Δεν υπάρχουν εργασίες στη λίστα.[/] / [yellow]No tasks in the list.[/]")
    return
  table = Table(show_header=True, header_style="bold cyan")
  table.add_column("#", justify="right", style="cyan", no_wrap=True)
  table.add_column("Status", justify="center")
  table.add_column("Title", justify="left")
  for idx, task in enumerate(tasks, start=1): # Διατρεχουμε τη λιστα με αρίθμηση ξεκινώντας απο το 1
                                              # Ιterate through the list with numbering starting from 1           
      done = bool(task.get('done'))
      status = "[green]✔[/]" if done else "[dim]□[/]"
      table.add_row(str(idx), status, task['title'])
  console.print(table)
def add_task(tasks):
    """
    Ζητά τίτλο και προσθέτει νέα εργασία στη λίστα.
    Prompts for a title and appends a new task to the list.
    """
    title = input("Τίτλος εργασίας / Task title: ").strip()
    if not title:
        console.print("❌ Μη έγκυρη επιλογή. / Invalid choice.", style="red")
        return

    tasks.append({'title': title, 'done': False})  # Προσθήκη νέου task / Add new task
    save_tasks(tasks)  # Αποθήκευση στο αρχείο / Save to file
    log_action("add", {"title": title, "count": len(tasks)})
    console.print("✅ Η εργασία προστέθηκε! / Task added!", style="green")



def show_menu_rich():
    tick = ICONS["box_checked"]
    menu_text = (
        f"[menu.key][1][/menu.key] [menu.text]Προσθήκη εργασίας / Add task[/menu.text]\n"
        f"[menu.key][2][/menu.key] [menu.text]Προβολή εργασιών / List tasks[/menu.text]\n"
        f"[menu.key][3][/menu.key] [menu.text]Ολοκλήρωση / Mark as done[/menu.text]\n"
        f"[menu.key][4][/menu.key] [menu.text]Ακύρωση ολοκλήρωσης / Mark as pending[/menu.text]\n"
        f"[menu.key][5][/menu.key] [menu.text]Διαγραφή εργασίας / Delete task[/menu.text]\n"
        f"[menu.key][6][/menu.key] [menu.text]Διαγραφή όλων / Clear all[/menu.text]\n"
        f"[menu.key][7][/menu.key] [menu.text]Προβολή ιστορικού / View history[/menu.text]\n"
        f"[menu.key][8][/menu.key] [menu.text]Ιστορικό: Κράτα τελευταίες N[/menu.text]\n"
        f"[menu.key][9][/menu.key] [menu.text]Ιστορικό: Κράτα actions[/menu.text]\n"
        f"[menu.key][10][/menu.key] [menu.text]Ιστορικό: Κράτα τίτλους που περιέχουν[/menu.text]\n"
        f"[menu.key][11][/menu.key] [menu.text]Έξοδος / Exit[/menu.text]"
    )
    panel = Panel(
        menu_text,
        title=f"{tick} [bold]MENU[/bold]",
        border_style="bright_cyan",
        style="white on deep_sky_blue4",   # μπλε υπόβαθρο
        padding=(1, 2),
        box=box.ROUNDED,
        expand=False
    )
    console.print(panel)

USE_RICH = True  # Set to True to use rich menu, False for plain

def show_menu_plain():
    print("""
=== TO-DO ===
[1] Προσθήκη εργασίας / Add task
[2] Προβολή εργασιών / List tasks
[3] Ολοκλήρωση (tick) / Mark as done
[4] Ακύρωση ολοκλήρωσης / Mark as pending
[5] Διαγραφή εργασίας / Delete task
[6] Διαγραφή όλων / Clear all
[7] Προβολή ιστορικού / View history
[8] Ιστορικό: Κράτα τελευταίες N / History: Keep last N
[9] Ιστορικό: Κράτα actions / History: Keep actions
[10] Ιστορικό: Κράτα τίτλους που περιέχουν / History: Keep title contains
[11] Έξοδος / Exit
""")

def show_menu():
    if USE_RICH:
        show_menu_rich()
    else:
        show_menu_plain()
    

def main(): 
    tasks = load_tasks() # Φορτώνει τις εργασίες απο το αρχείο JSON / Loads tasks from the JSON file
    while True: # βρόχος για συνεχή επανάληψη του μενού / loop for continuous menu repetition
        show_menu()
        choice = input("Επιλογή / Choice: ").strip()
        if choice == '1':
            add_task(tasks)
        elif choice == '2':
            list_tasks(tasks)
        elif choice == '3':
            mark_task_done(tasks)
        elif choice == '4':
            mark_task_pending(tasks)
        elif choice == '5':
            delete_task(tasks)    
        elif choice == '6':
            clear_all_tasks(tasks)
        elif choice == '7':
            view_history()
        elif choice == '8':
            try:
                n_str = input("Πόσες να κρατήσω; / How many to keep? ").strip()
                if not n_str.isdigit():
                    console.print("Πρέπει να δώσετε αριθμό. / You must enter a number.", style="red")
                else:
                    n = int(n_str)
                    history_keep_last_n(n)
            except Exception as e:
                print("Σφάλμα κατά την εισαγωγή αριθμού. / Error entering number:", e)

        elif choice == '9':
            actions_str = input("Δωστε actions χωρισμένα με κόμμα / Provide actions separated by comma: ").strip()
            actions = [a.strip() for a in actions_str.split(",") if a.strip()]
            history_keep_actions(actions)
        elif choice == '10':
            substr = input("Δώστε κείμενο που πρέπει να περιέχεται στον τίτλο / Provide text that must be contained in the title: ").strip()
            history_keep_title_contains(substr)

        elif choice == '11':    
            print("Αποσυνδέεστε.../Exiting...")
            break
        else:
            print("Μη έγκυρη επιλογή. Προσπαθήστε ξανά./Invalid choice . please try again.")








def delete_task(tasks):
    """
    Διαγράφει μια εργασία από τη λίστα / Deletes a task from the list.
    """
    if not tasks:
        console.print(" ❌  Δεν υπάρχουν εργασίες για διαγραφή. / No tasks to delete.", style="red")
        return

    list_tasks(tasks)
    try:
        idx = int(input("Αριθμός εργασίας για διαγραφή / Task number to delete: "))
        if idx < 1 or idx > len(tasks):
            console.print(" ❌   Μη έγκυρος αριθμός εργασίας. / Invalid task number.", style="red")
            return
    except ValueError:
        console.print(" ❌ Πρέπει να δώσετε αριθμό. / You must enter a number.", style="red")
        return

    deleted = tasks.pop(idx - 1)
    save_tasks(tasks)
    log_action("delete", {"title": deleted["title"], "index": idx})
    console.print(f"🗑️ ✅   Η εργασία '{deleted['title']}' διαγράφηκε! / Task deleted!", style="green" )

def clear_all_tasks(tasks):
    """
    Διαγραφει όλες τις εργασίες απο τη λίστα μετά απο επιβεβαίωση  / deletes all tasks from the list after confirmation.
    """
    if not tasks:
        console.print(" ❌ Δεν υπάρχουν εργασίες για διαγραφή. / No tasks to delete.", style="red")
        return
    confirm = input("Είστε σίγουροι ότι θέλετε να διαγράψετε όλες τις εργασίες? (YES/NO) ").strip().lower()
    if confirm in {"yes", "ναι"}:
        tasks.clear()
        save_tasks(tasks)
        log_action("clear_all", {"count": len(tasks)})
        console.print("🧹  Όλα διαγράφηκαν! / All tasks cleared!", style="green")
    else:
        console.print("❌ Ακύρωση / Cancelled", style="red")


def mark_task_done(tasks):
    """
    Σημειώνει μια εργασία ως ολοκληρωμένη.
    Marks a task as done.
    """
    if not tasks:
        console.print(" ❌  Δεν υπάρχουν εργασίες για ενημέρωση. / No tasks to update.", style="red")
        return

    list_tasks(tasks)

    try:
        idx = int(input("Αριθμός εργασίας για ολοκλήρωση / Task number to mark as done: "))
    except ValueError:
        console.print(" ❌ Πρέπει να δώσετε αριθμό. / You must enter a number.", style="red")
        return

    if idx < 1 or idx > len(tasks):
        console.print(" ❌  Μη έγκυρος αριθμός εργασίας. / Invalid task number.", style="red")
        return

    task = tasks[idx - 1]
    if task["done"]:
        print(f"⚠️ Η εργασία '{task['title']}' είναι ήδη ολοκληρωμένη. / Task already marked as done.")
        return

    task["done"] = True
    save_tasks(tasks)
    log_action("done", {"title": task["title"], "index": idx})
    console.print(f"✅ Η εργασία '{task['title']}' σημειώθηκε ως ολοκληρωμένη! / Task marked as done.", style="green")


def mark_task_pending(tasks):
    """
    Σημειώνει μια εργασία ως εκκρεμή.
    Marks a task as pending.
    """
    if not tasks:
        console.print("❌  Δεν υπάρχουν εργασίες για ενημέρωση. / No tasks to update.", style="red")
        return

    list_tasks(tasks)

    try:
        idx = int(input("Αριθμός εργασίας για να γίνει εκκρεμής / Task number to mark as pending: "))
    except ValueError:
        console.print("❌   Πρέπει να δώσετε αριθμό. / You must enter a number.", style="red")
        return

    if idx < 1 or idx > len(tasks):
        console.print("❌  Μη έγκυρος αριθμός εργασίας. / Invalid task number.", style="red")

        return

    task = tasks[idx - 1]
    if not task["done"]:
        console.print(f"⚠️ Η εργασία '{task['title']}' είναι ήδη εκκρεμής. / Task already marked as pending.", style="yellow")
        return

    task["done"] = False
    save_tasks(tasks)
    log_action("pending", {"title": task["title"], "index": idx})
    console.print(f"↩️ Η εργασία '{task['title']}' σημειώθηκε ως εκκρεμής! / Task marked as pending.", style="yellow")
    
def now_iso():
    return  datetime.now().replace(microsecond=0).isoformat()


def log_action(action, details):
    """
    Καταγράφει μια ενέργεια στο αρχειο ιστορικού. / Logs an action to the history file.
    """
    entry = {"ts": now_iso(), "action": action, "details": details}
    HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True) # Δημιουργούμε τον φακελο data αν δεν υπάρχει. / Create the file data folder if it doesnt exist.

    with open(HISTORY_FILE, 'a', encoding="utf-8") as file:
        file.write(json.dumps(entry, ensure_ascii=False) + "\n")


def view_history(limit=100):
    """
    Προβολή ιστορικού ενεργειών από το αρχείο ιστορικού.
    View action history from the history file.
    """
    if not HISTORY_FILE.exists():
        console.print(" ❌ Δεν υπάρχει ιστορικό. / No history found.", style="red")
        return 

    with open(HISTORY_FILE, 'r', encoding="utf-8") as file:
        lines = file.readlines()

    if not lines:
        console.print("❌ Κενό ιστορικό. / History is empty.", style="red")
        return

    lines = lines[-limit:]

    console.print(f"[cyan]--- Τελευταίες {len(lines)} ενέργειες --- / Last {len(lines)} actions ---[/cyan]")

    for line in lines:
        try:
            entry = json.loads(line.strip())
        except json.JSONDecodeError:
            continue

        ts = entry.get("ts", "-")
        action = entry.get("action", "-")
        details = entry.get("details", {})
        console.print(f"[{ts}] [bold]{action}[/bold] — {details}")


def read_history_entries():
    """
    Διαβάζει όλες τις εγγραφές ιστορικού από το αρχείο.
    Reads all history entries from the history file.
    """
    if not HISTORY_FILE.exists():
        return []

    entries = []
    with open(HISTORY_FILE, 'r', encoding="utf-8") as file:
        for line in file:
            try:
                entry = json.loads(line.strip())
                entries.append(entry)
            except json.JSONDecodeError:
                continue

    return entries


def write_history_entries(entries):
    """
    Γράφει όλες τις εγγραφές ιστορικού στο αρχείο.
    Writes all history entries to the history file.
    """
    with open(HISTORY_FILE, 'w', encoding="utf-8") as file:
        for entry in entries:
            file.write(json.dumps(entry, ensure_ascii=False) + "\n")

def history_keep_last_n(n=100):
    """
    Κρατά μόνο τις τελευταίες n εγγραφές στο αρχείο ιστορικού. / Keeps only the last n entries in the history file.
    """
    entries = read_history_entries()
    if not entries:
        print("Δεν υπαρχει ιστορικο. / No history found.")
        return
    total = len(entries)
    kept = entries[-n:]
    write_history_entries(kept)
    print(f"Κρατήθηκαν οι τελευταίες {len(kept)} απο τις {total} εγγραφές. / Kept the last {len(kept)} of {total} entries.")
    deleted = total - len(kept)
    log_action("history_keep_last_n", {"kept": len(kept), "deleted": deleted})
  
def history_keep_actions(allowed):
    """
    Κρατά μόνο τις εγγραφές με συγκεκριμένες ενέργειες στο αρχείο ιστορικού. / Keeps only entries with specific actions in the history file.
    """

    if not allowed:
        console.print(" ❌ Πρέπει να δώσεις τουλάχιστον ένα action. / You must provide at least one action.", style="red")
        return
    allowed_set = {a.strip().lower() for a in allowed if a.strip()}
    if not allowed_set:
        console.print(" ❌ Κενή λίστα actions μετά το φιλτράρισμα. / Empty actions list after filtering.", style="red")
        return
    entries = read_history_entries()
    if not entries:
        console.print("Δεν υπάρχει ιστορικό. / No history found.", style="red")
        return

    filtered = [e for e in entries if str(e.get("action", "")).strip().lower() in allowed_set]
    write_history_entries(filtered)
    print(f"Κρατήθηκαν {len(filtered)} εγγραφές με actions: {', '.join(allowed_set)} / Kept {len(filtered)} entries with actions: {', '.join(allowed_set)}")
    log_action("history_keep_actions", {"kept": len(filtered), "actions": list(allowed_set)})
    

def history_keep_title_contains(substr):
    """
    Κρατά μόνο τις εγγραφές που περιέχουν συγκεκριμένο κείμενο στον τίτλο της εργασίας.. / Keeps only entries that contain specific text in the task title.
    """ 
    entries = read_history_entries()
    if not substr.strip():
        console.print("❌  Το κείμενο δεν μπορει να είναι κενό. / Text cannot be empty.", style="red")
        return
    needle = substr.strip().lower()
    kept = []
    for e in entries:
        details = e.get("details", {})
        title = str(details.get("title", "")).lower()
        if needle in title:
            kept.append(e)
    total = len(entries)
    deleted = total - len(kept)
    write_history_entries(kept)
    print(f"✅ Κρατήθηκαν {len(kept)} εγγραφές από {total}, διαγράφηκαν {deleted}. / Kept {len(kept)} out of {total}, deleted {deleted}.")
    print(f"   Φίλτρο τίτλου / Title filter: '{substr}'")
    log_action("history_keep_title_contains", {"kept": len(kept), "deleted": deleted, "filter": substr})

    


    
if __name__ == "__main__":
    main()
