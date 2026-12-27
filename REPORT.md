# Campus Event Management System (CEMS)

Course: Object-Oriented Programming and SDLC (Python)  
Prepared by: [Your Name]   Roll No: [Your Roll No]   Teacher: [Teacher's Name]

## 1. Introduction
Universities run many events such as workshops, competitions and cultural nights. Proposals, approvals, venue booking, registration and reporting are often done on paper or in chat groups, which causes double-booked venues, lost approvals and no record of attendance. CEMS is a program that manages the whole life of an event: proposal, two-step approval, venue clash checking, registration with a waiting list, check-in, feedback, certificates and reports. It follows the Software Requirements Specification (SRS) given for this assignment.

## 2. Problem statement
There is no single, reliable system to propose, approve, schedule and track campus events. The system must stop venue clashes, give every proposal a clear approval trail, control registration capacity, record attendance, and report on events per semester.

## 3. Objectives
- Provide separate access for students, organizers, faculty advisors and administrators.
- Run a proposal, advisor approval, admin approval workflow with comments.
- Prevent two events using the same venue at the same time.
- Let students find events, register, join a waiting list and cancel.
- Record attendance with unique ticket codes and prevent double use.
- Collect feedback, issue certificates and produce semester reports.

## 4. Scope and limitations (be honest about these in the viva)
The SRS describes a web system on a Linux server with a MySQL or PostgreSQL database, HTTPS, email and camera QR scanning. This project is a console version in Python that shows all the functional rules. Differences:
- Data is saved in a JSON file, not a database server.
- Emails are simulated as in-app notifications.
- A ticket is a unique code. The organizer types or pastes it at check-in. There is no QR image or camera.
- Availability, load and backup targets (99% uptime, 500 users, daily backups) need a real server, so they are design targets only.

## 5. Users and roles
| Role | Can do |
|---|---|
| Student | Register an account, browse and search events, register, cancel, view tickets, give feedback, get certificates |
| Organizer | Submit proposals (one or several days), edit and resubmit after changes are requested, see participants, check people in, read feedback, export participants |
| Faculty advisor | Review proposals from their own society: approve, request changes or reject, with comments |
| Admin | Give final approval, manage venues, manage users and roles, activate or deactivate accounts, view and export reports |

## 6. Requirements mapped to the code
| SRS requirement | Where it is in `cems.py` |
|---|---|
| FR-1 Users, roles, login | `User` and its four subclasses, `register_account()`, `login()`, `users()` |
| FR-2 Proposal and approval | `proposal_form()`, `review()`, event `status` field and `log` |
| FR-3 Browse and search | `browse()`, `detail()` |
| FR-4 Venue management and clash check | `venues()`, `Event.overlaps()`, `Store.clash()` |
| FR-5 Registration and tickets | `register()`, `cancel()`, `my_tickets()` |
| FR-6 Capacity and waiting list | `Store.seats_left()`, waiting-list logic in `register()` and `cancel()` |
| FR-7 Check-in | `manage_event()` option 2 |
| FR-8 Feedback | `give_feedback()`, summary in `manage_event()` |
| FR-9 Notifications and reminders | `Store.notify()`, `show_notes()`, reminders inside `login()` |
| FR-10 Certificates | `certificates()` |
| FR-11 Reports | `reports()`, `write_csv()` |
| Security | SHA-256 salted password hashes, role-based menus, 30-minute idle timeout, CSV formula-injection guard |

## 7. System design
### 7.1 Classes
| Class | Responsibility |
|---|---|
| `User` (base) | Name, email, salted password hash, society, active flag. `check_password()`. Abstract `menu()` |
| `Student`, `Organizer`, `Advisor`, `Admin` | Each overrides `menu()` to give that role's options |
| `Venue` | Name and capacity |
| `Event` | All event details, status, approval log. `when()`, `overlaps()` |
| `Registration` | One student's place in an event: confirmed, waitlist or cancelled, ticket code, attended |
| `Feedback`, `Notification` | Records |
| `Store` | Holds every list, loads and saves the JSON file, seats and clash rules |
| `App` | The menus and workflow, using a `Store` |

### 7.2 Class diagram
```
                  User (base)
                  - id, name, email
                  - salt, pw_hash, society, active
                  + check_password()
                  + menu(app)   <- overridden in each subclass
                       ^
     +-----------+-----+-------+-----------+
     |           |             |           |
  Student    Organizer      Advisor       Admin

   Store ---------------------------------------------+
   + users[]   + venues[]   + events[]                |
   + regs[]    + feedback[] + notes[]                 |
   + load(), save(), seats_left(), clash(), notify()  |
        |  has many              |                    |
        v                        v                    v
     Venue                    Event               Registration
     - name, capacity         - dates, times      - status, code
                              - status, log       - attended
                              + overlaps()

   App (uses Store)  -> browse, register, proposal_form, review, reports ...
```
Redraw this in draw.io with standard UML boxes for the final submission.

### 7.3 Event workflow
```
Organizer submits -> [Awaiting advisor] --approve--> [Awaiting admin] --approve--> [Approved]
                          |   |                           |   |
                          |   +--request changes--+       |   +--request changes--+
                          |                       v       |                       v
                          +--reject--> [Rejected]  [Changes requested] -> organizer edits and resubmits
```
The venue is checked when a proposal is submitted and again at final approval.

### 7.4 Data storage
One file, `cems_data.json`, with six lists: users, venues, events, regs (registrations), feedback and notes. It is written after every action and read when the program starts. A damaged file is detected and replaced with fresh demo data.

## 8. OOP concepts used
| Concept | Where |
|---|---|
| Inheritance | `Student`, `Organizer`, `Advisor` and `Admin` inherit from `User` |
| Polymorphism | `main_menu()` calls `self.me.menu(self)` and each role returns its own options |
| Encapsulation | Passwords are stored only as salted hashes and checked inside `User.check_password()`. Venue and seat rules live in `Store` and `Event`, not scattered in menus |
| Abstraction | `User.menu()` is an abstract method that subclasses must provide. `Store` hides file handling |
| Composition | `Store` has lists of `Event`, `Registration` and others. An `App` has a `Store` |
| Dataclasses | `Event`, `Venue`, `Registration`, `Feedback` and `Notification` are simple record classes |
| File handling and exceptions | JSON load and save with error handling, CSV export, `ValueError` handling in all input functions |

## 9. Sample session (student view)
```
--- Ayesha Student (student) ---
1. Browse and search events
2. My tickets
3. Give feedback
4. My certificates
5. Notifications
0. Log out
```
Registering for an event prints: `Registered. Your ticket code is CEMS-xxxxxx-XXXXXX`

## 10. Testing
The program was run end to end with scripted input. Results observed:

| ID | Test | Expected | Result |
|---|---|---|---|
| T1 | Register with a university email | Account created | Pass |
| T2 | Register with a non-university email | Rejected with a message | Pass |
| T3 | Log in with a wrong email or password | "incorrect" message | Pass |
| T4 | Organizer submits a valid proposal | Sent to the advisor | Pass |
| T5 | Proposal at the same venue and overlapping time as an approved event | Refused with the clashing event named | Pass |
| T6 | Last day before first day | Refused | Pass |
| T7 | Capacity above the venue's capacity | Refused | Pass |
| T8 | Advisor then admin approve | Event becomes Approved and appears in browse | Pass |
| T9 | Student registers | Confirmed, ticket code shown | Pass |
| T10 | Check in with a wrong code | "Invalid ticket code" | Pass |
| T11 | Check in with the right code | Attendance recorded | Pass |
| T12 | Use the same code again | "Duplicate" message | Pass |
| T13 | Feedback after attending | Saved; summary shows average | Pass |
| T14 | Certificate after attending | Shown and saved to a text file | Pass |
| T15 | Participants export | participants.csv created | Pass |
| T16 | Admin deactivates a user | Account marked deactivated | Pass |
| T17 | Admin changes a user's role | The user gets the new role's menu | Pass |
| T18 | Data kept after restart | Same data after closing and reopening | Pass |
| T19 | Waiting list, then a cancellation | First waiting student is confirmed and notified | Pass |
| T20 | 30-minute idle timeout | User logged out | Not tested (needs a 30-minute wait) |

Repeat any test yourself and take screenshots of your own runs for the report. To see the waiting list: Admin > Venues, add a venue with capacity 1, create and approve an event there with capacity 1, register two students, then cancel the first.

## 11. Future scope
Web version with a database server (as the SRS describes), real email, QR image generation and camera scanning, password reset by email, payment for paid events, and mobile app.

## 12. Conclusion
CEMS turns the SRS into a working program. The class hierarchy gives each role its own menu, the Store keeps all rules and data in one place, and the approval workflow and venue clash check remove the main problems of manual event management.
