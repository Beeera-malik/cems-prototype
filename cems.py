"""
Campus Event Management System (CEMS) - console application in Python.

Roles: student, organizer, advisor, admin.
Workflow: organizer proposes -> advisor approves -> admin gives final approval ->
students register (or join a waiting list) -> organizer checks people in ->
students give feedback and get a certificate -> admin reads reports.

OOP used: inheritance + polymorphism (User subclasses each give their own menu),
encapsulation (password hashing inside User), composition (Store holds all
entities), dataclasses for records, exceptions and file handling (JSON).
Only the Python standard library is needed.
"""
import csv
import hashlib
import json
import os
import secrets
import sys
import time
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timedelta

DATA_FILE = "cems_data.json"
TIMEOUT_SECONDS = 30 * 60                      # auto log-out after 30 minutes idle
CATEGORIES = ["Technical", "Sports", "Cultural", "Academic"]
STATUS = {"pending_advisor": "Awaiting advisor", "pending_admin": "Awaiting admin",
          "approved": "Approved", "rejected": "Rejected", "changes": "Changes requested"}
_last_input = [time.time()]


# ---------------------------------------------------------------- input helpers
def ask(prompt):
    try:
        text = input(prompt).strip()
    except EOFError:
        print("\nInput ended. Goodbye!")
        sys.exit(0)
    _last_input[0] = time.time()
    return text


def ask_date(prompt, optional=False):
    while True:
        text = ask(prompt)
        if optional and not text:
            return None
        try:
            return datetime.strptime(text, "%Y-%m-%d").date().isoformat()
        except ValueError:
            print("  Enter a date like 2026-12-01.")


def ask_time(prompt):
    while True:
        try:
            return datetime.strptime(ask(prompt), "%H:%M").strftime("%H:%M")
        except ValueError:
            print("  Enter a time like 09:30.")


def ask_int(prompt, low=1, high=10 ** 9):
    while True:
        try:
            value = int(ask(prompt))
            if low <= value <= high:
                return value
        except ValueError:
            pass
        print(f"  Enter a whole number from {low} to {high}.")


def pick(items, label, title="Choose one"):
    """Show a numbered list and return the chosen item, or None for Back."""
    if not items:
        print("  Nothing to show.")
        return None
    for i, item in enumerate(items, 1):
        print(f"  {i}. {label(item)}")
    print("  0. Back")
    n = ask_int(f"{title}: ", 0, len(items))
    return items[n - 1] if n else None


def new_id():
    return secrets.token_hex(3)


def hash_password(salt, password):
    return hashlib.sha256((salt + password).encode()).hexdigest()


# ---------------------------------------------------------------- records
@dataclass
class Venue:
    id: str
    name: str
    capacity: int


@dataclass
class Event:
    id: str
    title: str
    description: str
    category: str
    society: str
    start_date: str
    end_date: str
    start_time: str
    end_time: str
    venue_id: str
    capacity: int
    expected: int
    budget: int
    organizer_id: str
    status: str = "pending_advisor"
    log: list = field(default_factory=list)

    def when(self):
        days = self.start_date if self.start_date == self.end_date else f"{self.start_date} to {self.end_date}"
        return f"{days}, {self.start_time}-{self.end_time}"

    def overlaps(self, other):
        """Same venue, overlapping dates and overlapping daily times."""
        return (self.venue_id == other.venue_id and self.start_date <= other.end_date
                and other.start_date <= self.end_date and self.start_time < other.end_time
                and other.start_time < self.end_time)


@dataclass
class Registration:
    id: str
    event_id: str
    user_id: str
    status: str                     # confirmed, waitlist or cancelled
    code: str
    attended: bool = False
    reminded: bool = False


@dataclass
class Feedback:
    event_id: str
    user_id: str
    rating: int
    comment: str


@dataclass
class Notification:
    user_id: str
    message: str
    time: str


# ---------------------------------------------------------------- users (inheritance + polymorphism)
class User:
    role = "user"

    def __init__(self, id, name, email, salt, pw_hash, society="", active=True):
        self.id, self.name, self.email = id, name, email
        self.salt, self.pw_hash = salt, pw_hash        # the password itself is never stored
        self.society, self.active = society, active

    def check_password(self, password):
        return hash_password(self.salt, password) == self.pw_hash

    def to_dict(self):
        return {"id": self.id, "name": self.name, "email": self.email, "salt": self.salt,
                "pw_hash": self.pw_hash, "society": self.society, "active": self.active, "role": self.role}

    def menu(self, app):
        """Each role returns its own list of (label, action). This is polymorphism."""
        raise NotImplementedError


class Student(User):
    role = "student"

    def menu(self, app):
        return [("Browse and search events", app.browse), ("My tickets", app.my_tickets),
                ("Give feedback", app.give_feedback), ("My certificates", app.certificates),
                ("Notifications", app.show_notes)]


class Organizer(User):
    role = "organizer"

    def menu(self, app):
        return [("Browse events", app.browse), ("New event proposal", app.proposal_form),
                ("My events (edit after changes requested)", app.my_events),
                ("Manage event (participants, check-in, feedback)", app.manage_event),
                ("Notifications", app.show_notes)]


class Advisor(User):
    role = "advisor"

    def menu(self, app):
        return [("Browse events", app.browse), ("Review proposals", app.review),
                ("Notifications", app.show_notes)]


class Admin(User):
    role = "admin"

    def menu(self, app):
        return [("Browse events", app.browse), ("Final approvals", app.review),
                ("Venues", app.venues), ("Users and roles", app.users),
                ("Reports", app.reports), ("Notifications", app.show_notes)]


ROLES = {c.role: c for c in (Student, Organizer, Advisor, Admin)}


def make_user(data):
    data = dict(data)
    return ROLES[data.pop("role")](**data)


# ---------------------------------------------------------------- storage (composition + file handling)
class Store:
    def __init__(self, path=DATA_FILE):
        self.path = path
        self.users, self.venues, self.events = [], [], []
        self.regs, self.feedback, self.notes = [], [], []
        self.load()

    def load(self):
        if os.path.exists(self.path):
            try:
                with open(self.path, encoding="utf-8") as f:
                    d = json.load(f)
                self.users = [make_user(u) for u in d["users"]]
                self.venues = [Venue(**v) for v in d["venues"]]
                self.events = [Event(**e) for e in d["events"]]
                self.regs = [Registration(**r) for r in d["regs"]]
                self.feedback = [Feedback(**x) for x in d["feedback"]]
                self.notes = [Notification(**n) for n in d["notes"]]
                return
            except (ValueError, KeyError, TypeError):
                print("Saved data could not be read. Starting with fresh demo data.")
        self.seed()

    def save(self):
        d = {"users": [u.to_dict() for u in self.users], "venues": [asdict(v) for v in self.venues],
             "events": [asdict(e) for e in self.events], "regs": [asdict(r) for r in self.regs],
             "feedback": [asdict(x) for x in self.feedback], "notes": [asdict(n) for n in self.notes]}
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(d, f, indent=2)

    def add_user(self, name, email, password, role="student", society=""):
        salt = secrets.token_hex(8)
        user = ROLES[role](new_id(), name, email.lower(), salt, hash_password(salt, password), society)
        self.users.append(user)
        return user

    def seed(self):
        self.add_user("Ayesha Student", "student@uni.edu", "pass123", "student")
        org = self.add_user("Omar Organizer", "organizer@uni.edu", "pass123", "organizer", "CS Society")
        self.add_user("Dr. Hina Advisor", "advisor@uni.edu", "pass123", "advisor", "CS Society")
        self.add_user("Student Affairs Admin", "admin@uni.edu", "pass123", "admin")
        self.venues = [Venue("v1", "Main Auditorium", 300), Venue("v2", "Seminar Hall", 120),
                       Venue("v3", "CS Lab 1", 40), Venue("v4", "Sports Ground", 500)]

        def day(n):
            return (date.today() + timedelta(days=n)).isoformat()
        demo = [("Hackathon 2026", "Technical", 5, 5, "09:00", "17:00", "v1", 200, "approved"),
                ("AI Workshop", "Academic", 9, 9, "11:00", "13:00", "v3", 30, "approved"),
                ("Cultural Night", "Cultural", 14, 14, "18:00", "21:00", "v2", 100, "pending_advisor")]
        for title, cat, d1, d2, t1, t2, venue, cap, status in demo:
            self.events.append(Event(new_id(), title, "Open to all students. Bring your university ID.", cat,
                                     "CS Society", day(d1), day(d2), t1, t2, venue, cap, cap, 15000, org.id, status))

    # ---- finders and rules
    def user(self, uid):
        return next((u for u in self.users if u.id == uid), None)

    def venue(self, vid):
        return next((v for v in self.venues if v.id == vid), None)

    def confirmed(self, event):
        return [r for r in self.regs if r.event_id == event.id and r.status == "confirmed"]

    def seats_left(self, event):
        return event.capacity - len(self.confirmed(event))

    def clash(self, event):
        return next((e for e in self.events if e.id != event.id and e.status == "approved"
                     and event.overlaps(e)), None)

    def notify(self, user_id, message):
        self.notes.insert(0, Notification(user_id, message, datetime.now().strftime("%Y-%m-%d %H:%M")))


# ---------------------------------------------------------------- the application
class App:
    def __init__(self, store):
        self.s = store
        self.me = None

    # ---- start, login, register
    def run(self):
        print("=" * 50 + "\n  CAMPUS EVENT MANAGEMENT SYSTEM (CEMS)\n" + "=" * 50)
        print("Demo logins (password pass123): student@uni.edu, organizer@uni.edu, advisor@uni.edu, admin@uni.edu")
        while True:
            if self.me is None:
                if not self.auth_menu():
                    break
            else:
                self.main_menu()
        self.s.save()
        print("Data saved. Goodbye!")

    def auth_menu(self):
        print("\n1. Log in\n2. Register as a student\n3. Forgot my password\n4. Exit")
        choice = ask("Choose: ")
        if choice == "1":
            self.login()
        elif choice == "2":
            self.register_account()
        elif choice == "3":
            print("Ask your administrator to reset it (Users and roles > Reset password).")
            print("If you are the administrator, run reset_password.py in this folder.")
        elif choice == "4":
            return False
        else:
            print("Please choose 1, 2, 3 or 4.")
        return True

    def register_account(self):
        name, email = ask("Full name: "), ask("University email: ").lower()
        if not name:
            return print("Enter your name.")
        if not (("@" in email) and (email.endswith(".edu") or email.endswith(".edu.pk"))):
            return print("Use your university email (ending in .edu or .edu.pk).")
        if any(u.email == email for u in self.s.users):
            return print("This email is already registered.")
        password = ask("Password (6+ characters): ")
        if len(password) < 6:
            return print("Use a password with at least 6 characters.")
        self.s.add_user(name, email, password)
        self.s.save()
        print("Account created. You can log in now.")

    def login(self):
        email, password = ask("Email: ").lower(), ask("Password: ")
        user = next((u for u in self.s.users if u.email == email), None)
        if not user or not user.check_password(password):
            return print("Email or password is incorrect.")
        if not user.active:
            return print("This account is deactivated. Contact the administrator.")
        self.me = user
        print(f"\nWelcome, {user.name} ({user.role}).")
        for r in self.s.regs:                                  # 24-hour reminders
            ev = self.event(r.event_id)
            if r.user_id == user.id and r.status == "confirmed" and not r.reminded and ev:
                start = datetime.strptime(f"{ev.start_date} {ev.start_time}", "%Y-%m-%d %H:%M")
                if timedelta(0) < start - datetime.now() < timedelta(hours=24):
                    r.reminded = True
                    self.s.notify(user.id, f"Reminder: '{ev.title}' starts within 24 hours at {self.s.venue(ev.venue_id).name}.")

    def main_menu(self):
        options = self.me.menu(self)                           # polymorphic call
        print(f"\n--- {self.me.name} ({self.me.role}) ---")
        for i, (label, _) in enumerate(options, 1):
            print(f"{i}. {label}")
        print("0. Log out")
        before = _last_input[0]
        choice = ask_int("Choose: ", 0, len(options))
        if time.time() - before > TIMEOUT_SECONDS:
            self.me = None
            return print("Session expired after 30 minutes of inactivity. Please log in again.")
        if choice == 0:
            self.me = None
            self.s.save()
            return print("Logged out.")
        options[choice - 1][1]()
        self.s.save()

    def event(self, eid):
        return next((e for e in self.s.events if e.id == eid), None)

    def show_notes(self):
        mine = [n for n in self.s.notes if n.user_id == self.me.id]
        print(f"\nNotifications ({len(mine)})")
        for n in mine[:15]:
            print(f"  [{n.time}] {n.message}")

    # ---- browsing (FR-3)
    def browse(self):
        print("\nSearch (leave a filter empty to skip it)")
        word, cat = ask("Keyword: ").lower(), ask(f"Category {CATEGORIES}: ").title()
        venue, day = ask("Venue name contains: ").lower(), ask_date("Date (YYYY-MM-DD): ", optional=True)
        today = date.today().isoformat()
        found = [e for e in self.s.events if e.status == "approved" and e.end_date >= today
                 and (not word or word in (e.title + e.description).lower()) and (not cat or e.category == cat)
                 and (not venue or venue in self.s.venue(e.venue_id).name.lower())
                 and (not day or e.start_date <= day <= e.end_date)]
        found.sort(key=lambda e: e.start_date)
        event = pick(found, lambda e: f"{e.title} [{e.category}] {e.when()} at {self.s.venue(e.venue_id).name} "
                                      f"({max(self.s.seats_left(e), 0)} seats left)", "Open an event")
        if event:
            self.detail(event)

    def detail(self, e):
        print(f"\n{e.title} [{e.category}] - {e.society}\n  {e.description}\n  When: {e.when()}\n"
              f"  Venue: {self.s.venue(e.venue_id).name}\n  Seats left: {self.s.seats_left(e)} of {e.capacity}")
        if self.me.role != "student":
            return
        mine = next((r for r in self.s.regs if r.event_id == e.id and r.user_id == self.me.id and r.status != "cancelled"), None)
        if mine:
            print(f"  You are {'registered' if mine.status == 'confirmed' else 'on the waiting list'}.")
            if ask("Cancel your registration? (y/n): ").lower() == "y":
                self.cancel(mine)
        elif ask("Register for this event? (y/n): ").lower() == "y":
            self.register(e)

    # ---- registration, waiting list, cancellation (FR-5, FR-6)
    def register(self, e):
        status = "confirmed" if self.s.seats_left(e) > 0 else "waitlist"
        reg = Registration(new_id(), e.id, self.me.id, status, f"CEMS-{e.id}-{secrets.token_hex(3).upper()}")
        self.s.regs.append(reg)
        if status == "confirmed":
            self.s.notify(self.me.id, f"Email sent: registration confirmed for '{e.title}'. Ticket code {reg.code}.")
            print(f"Registered. Your ticket code is {reg.code}")
        else:
            self.s.notify(self.me.id, f"You are on the waiting list for '{e.title}'.")
            print("The event is full. You were added to the waiting list.")

    def cancel(self, reg):
        was = reg.status
        reg.status = "cancelled"
        e = self.event(reg.event_id)
        if was == "confirmed":                                 # first person on the waiting list moves up
            nxt = next((r for r in self.s.regs if r.event_id == e.id and r.status == "waitlist"), None)
            if nxt:
                nxt.status = "confirmed"
                self.s.notify(nxt.user_id, f"A seat opened. You are now registered for '{e.title}'. Ticket code {nxt.code}.")
        print("Registration cancelled.")

    def my_tickets(self):
        mine = [r for r in self.s.regs if r.user_id == self.me.id and r.status != "cancelled"]
        reg = pick(mine, lambda r: f"{self.event(r.event_id).title} | {r.status} | "
                                   f"{'attended' if r.attended else 'ticket ' + r.code}", "Select to cancel")
        if reg and ask("Cancel this registration? (y/n): ").lower() == "y":
            self.cancel(reg)

    # ---- feedback and certificate (FR-8, FR-10)
    def attended(self):
        return [r for r in self.s.regs if r.user_id == self.me.id and r.attended]

    def give_feedback(self):
        todo = [r for r in self.attended() if not any(f.event_id == r.event_id and f.user_id == self.me.id for f in self.s.feedback)]
        reg = pick(todo, lambda r: self.event(r.event_id).title, "Event to review")
        if reg:
            rating = ask_int("Rating (1-5): ", 1, 5)
            self.s.feedback.append(Feedback(reg.event_id, self.me.id, rating, ask("Comment: ")))
            print("Thank you for your feedback.")

    def certificates(self):
        reg = pick(self.attended(), lambda r: self.event(r.event_id).title, "Certificate for")
        if reg:
            e = self.event(reg.event_id)
            text = (f"{'=' * 50}\n{'CERTIFICATE OF PARTICIPATION':^50}\n{'=' * 50}\nThis certifies that\n\n    {self.me.name}\n\n"
                    f"attended '{e.title}'\norganised by {e.society}, {e.when()}.\n{'=' * 50}\n")
            print("\n" + text)
            with open(f"certificate_{reg.code}.txt", "w", encoding="utf-8") as f:
                f.write(text)
            print(f"Saved as certificate_{reg.code}.txt")

    # ---- organizer: proposals and event management (FR-2, FR-4, FR-7)
    def proposal_form(self, old=None):
        print("\nEdit and resubmit" if old else "\nNew event proposal")
        title = ask("Title: ")
        description = ask("Description: ")
        category = ask(f"Category {CATEGORIES}: ").title()
        print("Venues:")
        venue = pick(self.s.venues, lambda v: f"{v.name} (holds {v.capacity})", "Venue")
        if not venue or not title or category not in CATEGORIES:
            return print("A title, a category from the list and a venue are required. Proposal not saved.")
        first = ask_date("First day (YYYY-MM-DD): ")
        last = ask_date("Last day (YYYY-MM-DD, same as first for one day): ")
        start, end = ask_time("Daily start time (HH:MM): "), ask_time("Daily end time (HH:MM): ")
        capacity, expected = ask_int("Capacity: "), ask_int("Expected attendance: ")
        budget = ask_int("Budget (Rs): ", 0)
        if first < date.today().isoformat():
            return print("Pick a future date.")
        if last < first:
            return print("The last day cannot be before the first day.")
        if start >= end:
            return print("End time must be after start time.")
        if capacity > venue.capacity:
            return print(f"This venue holds only {venue.capacity} people.")
        ev = Event(old.id if old else new_id(), title, description, category, self.me.society, first, last,
                   start, end, venue.id, capacity, expected, budget, self.me.id)
        clash = self.s.clash(ev)
        if clash:
            return print(f"Venue not available: '{clash.title}' already uses it ({clash.when()}).")
        ev.log = (old.log if old else []) + [f"{self.me.name}: Submitted"]
        if old:
            self.s.events[self.s.events.index(old)] = ev
        else:
            self.s.events.append(ev)
        for u in self.s.users:
            if u.role == "advisor" and u.society == self.me.society:
                self.s.notify(u.id, f"New proposal '{ev.title}' is waiting for your review.")
        print("Proposal submitted to the faculty advisor.")

    def my_events(self):
        mine = [e for e in self.s.events if e.organizer_id == self.me.id]
        e = pick(mine, lambda e: f"{e.title} | {e.when()} | {STATUS[e.status]}" + (f" | note: {e.log[-1]}" if e.log else ""), "Open")
        if e and e.status == "changes":
            if ask("Edit and resubmit this proposal? (y/n): ").lower() == "y":
                self.proposal_form(e)

    def manage_event(self):
        mine = [e for e in self.s.events if e.organizer_id == self.me.id and e.status == "approved"]
        e = pick(mine, lambda e: f"{e.title} | {e.when()}", "Manage which event")
        while e:
            regs = [r for r in self.s.regs if r.event_id == e.id and r.status != "cancelled"]
            print(f"\n{e.title}: {len(self.s.confirmed(e))} registered, {sum(r.attended for r in regs)} attended")
            print("1. Participants\n2. Check in a ticket\n3. Feedback summary\n4. Export participants (CSV)\n0. Back")
            c = ask("Choose: ")
            if c == "1":
                for r in regs:
                    u = self.s.user(r.user_id)
                    print(f"  {u.name:<22}{u.email:<26}{'attended' if r.attended else r.status}")
            elif c == "2":
                code = ask("Enter the ticket code: ")
                r = next((x for x in regs if x.code == code and x.status == "confirmed"), None)
                if not r:
                    print("Invalid ticket code for this event.")
                elif r.attended:
                    print("Duplicate: this ticket was already used.")
                else:
                    r.attended = True
                    print(f"Checked in: {self.s.user(r.user_id).name}")
            elif c == "3":
                fb = [f for f in self.s.feedback if f.event_id == e.id]
                print(f"  {len(fb)} reviews, average {sum(f.rating for f in fb) / len(fb):.1f}" if fb else "  No feedback yet.")
                for f in fb:
                    print(f"  {'*' * f.rating} {f.comment}")
            elif c == "4":
                rows = [(self.s.user(r.user_id).name, self.s.user(r.user_id).email, r.status, "Yes" if r.attended else "No") for r in regs]
                self.write_csv("participants.csv", ["Name", "Email", "Status", "Attended"], rows)
            elif c == "0":
                break

    @staticmethod
    def write_csv(path, header, rows):
        def safe(v):                                           # stop spreadsheet formula injection
            v = str(v)
            return "'" + v if v[:1] in "=+-@" else v
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows([[safe(v) for v in row] for row in rows])
        print(f"Saved {path}")

    # ---- advisor and admin: approvals (FR-2)
    def review(self):
        stage = "pending_advisor" if self.me.role == "advisor" else "pending_admin"
        queue = [e for e in self.s.events if e.status == stage and (self.me.role == "admin" or e.society == self.me.society)]
        e = pick(queue, lambda e: f"{e.title} | {e.society} | {e.when()}", "Review which proposal")
        if not e:
            return
        clash = self.s.clash(e)
        print(f"\n{e.title} [{e.category}] by {self.s.user(e.organizer_id).name}\n  {e.description}\n  {e.when()} at {self.s.venue(e.venue_id).name}\n"
              f"  Capacity {e.capacity}, expected {e.expected}, budget Rs {e.budget}")
        print(f"  Venue clash with '{clash.title}'!" if clash else "  Venue is available.")
        c = ask("1 Approve, 2 Request changes, 3 Reject, 0 Back: ")
        if c not in ("1", "2", "3"):
            return
        comment = ask("Comment: ")
        if c != "1" and not comment:
            return print("A comment is required to reject or request changes.")
        if c == "1":
            if self.me.role == "admin":
                if clash:
                    return print("Cannot approve: venue clash.")
                e.status = "approved"
            else:
                e.status = "pending_admin"
                for u in self.s.users:
                    if u.role == "admin":
                        self.s.notify(u.id, f"Proposal '{e.title}' passed advisor review.")
        else:
            e.status = "changes" if c == "2" else "rejected"
        e.log.append(f"{self.me.name}: {['Approved', 'Requested changes', 'Rejected'][int(c) - 1]} {comment}".strip())
        self.s.notify(e.organizer_id, f"Email sent: '{e.title}' is now {STATUS[e.status].lower()}. {comment}")
        print("Decision recorded.")

    # ---- admin: venues, users, reports (FR-1, FR-4, FR-11)
    def venues(self):
        for v in self.s.venues:
            print(f"  {v.name} (capacity {v.capacity})")
        if ask("Add a venue? (y/n): ").lower() == "y":
            name = ask("Venue name: ")
            if name:
                self.s.venues.append(Venue(new_id(), name, ask_int("Capacity: ")))
                print("Venue added.")

    def users(self):
        u = pick(self.s.users, lambda u: f"{u.name:<22}{u.email:<24}{u.role:<10}{u.society or '-':<12}{'active' if u.active else 'DEACTIVATED'}", "Select a user")
        if not u:
            return
        c = ask("1 Change role, 2 Change society, 3 Activate or deactivate, 4 Reset password, 0 Back: ")
        if c == "1":
            role = ask(f"New role {list(ROLES)}: ").lower()
            if role in ROLES:
                new = make_user({**u.to_dict(), "role": role})  # rebuild as the new subclass
                self.s.users[self.s.users.index(u)] = new
                self.me = new if u is self.me else self.me
                print("Role changed.")
        elif c == "2":
            u.society = ask("Society name: ")
        elif c == "3":
            if u is self.me:
                print("You cannot deactivate your own account.")
            else:
                u.active = not u.active
                print("Account is now " + ("active." if u.active else "deactivated."))
        elif c == "4":
            password = ask(f"New password for {u.email} (6+ characters): ")
            if len(password) < 6:
                return print("Use a password with at least 6 characters.")
            u.salt = secrets.token_hex(8)                     # new salt, new hash
            u.pw_hash = hash_password(u.salt, password)
            self.s.notify(u.id, "Your password was reset by an administrator.")
            print("Password reset. Tell the user the new password.")

    def reports(self):
        today, table = date.today().isoformat(), {}
        for e in self.s.events:
            if e.status == "approved" and e.end_date <= today:
                key = (f"{e.end_date[:4]} {'Spring' if int(e.end_date[5:7]) < 7 else 'Fall'}", e.society)
                regs = self.s.confirmed(e)
                row = table.setdefault(key, [0, 0, 0])
                row[0] += 1
                row[1] += len(regs)
                row[2] += sum(r.attended for r in regs)
        print(f"\n{'Semester':<14}{'Society':<16}{'Events':>7}{'Registered':>12}{'Attended':>10}")
        rows = [(k[0], k[1], *v) for k, v in sorted(table.items())]
        for r in rows:
            print(f"{r[0]:<14}{r[1]:<16}{r[2]:>7}{r[3]:>12}{r[4]:>10}")
        if not rows:
            print("  No events have been held yet.")
        elif ask("Export to CSV? (y/n): ").lower() == "y":
            self.write_csv("report.csv", ["Semester", "Society", "Events held", "Registrations", "Attendance"], rows)


if __name__ == "__main__":
    App(Store()).run()
