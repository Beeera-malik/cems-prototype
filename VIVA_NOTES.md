# Viva notes: CEMS (Python)

## What to say about the work
Say what you did yourself: studied the SRS, understood the roles and workflow, ran and tested the program, and prepared the report. If your course allows AI tools, say that AI helped write the code and that you reviewed and understood it. If you are unsure about the rules, ask your teacher first. Then read `cems.py` until you can explain every class in your own words.

## 30-second summary
"CEMS manages campus events from proposal to certificate. An organizer proposes an event, the advisor and then the admin approve it, students register or join a waiting list, the organizer checks them in with a ticket code, and students give feedback and get certificates. The admin gets semester reports. It is written in Python using classes for each role."

## Questions and answers
**Why is the project not a website like the SRS says?** The SRS describes a full web system. I built a console version in Python, the language we studied, that implements the same rules. A web version with a database and email is the future scope.

**Which OOP concepts did you use?** Inheritance (four roles from User), polymorphism (each role's `menu()`), encapsulation (salted password hashing inside User, rules inside Store and Event), abstraction (`menu()` is abstract, Store hides file handling), composition (Store has the lists, App has a Store).

**Where is polymorphism?** In `main_menu()`. It calls `self.me.menu(self)` without knowing the role. A student gets student options and an admin gets admin options.

**How are passwords protected?** Each password is combined with a random salt and hashed with SHA-256. Only the salt and hash are saved.

**How does the venue clash check work?** `Event.overlaps()` is true when two events use the same venue, their date ranges overlap and their daily times overlap. `Store.clash()` looks for an approved event that overlaps the new one. It runs when a proposal is submitted and again at final approval.

**How does the approval workflow work?** The event has a `status`. A proposal starts as `pending_advisor`. The advisor can move it to `pending_admin`, send it back as `changes`, or reject it. The admin gives final approval, which makes it `approved`. Every decision is added to the log and the organizer is notified.

**What happens when an event is full?** The student gets the status `waitlist`. When someone cancels a confirmed seat, the first waiting student becomes confirmed and is notified.

**How do you stop a ticket being used twice?** Every registration has a unique code. Check-in sets `attended`, and a second try shows a duplicate message.

**Where is the data stored?** In `cems_data.json`, saved after every action and loaded at start. A production system would use a database.

**What is a dataclass?** A class meant to hold data. Python writes the constructor and printing methods for you. I used them for Event, Venue, Registration, Feedback and Notification.

**What are the limitations?** Console only, JSON file instead of a database, simulated email, ticket code instead of a QR scan, and the uptime and load targets need a real server.

**What would you improve?** A web interface, a database, real email, QR codes, and password reset.

## Be ready to show
1. Run the full demo from the README (five minutes).
2. Open `cems.py` and point at: the `User` subclasses, `Event.overlaps()`, `Store.clash()`, `review()` and `register()` / `cancel()`.
3. Show `cems_data.json` after a run to prove the data is saved.
