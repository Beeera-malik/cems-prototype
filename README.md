# Campus Event Management System (CEMS)

A program that manages a university event from proposal to certificate: proposal, advisor approval,
admin approval, venue clash check, registration with a waiting list, check-in, feedback, certificates
and reports. Four roles: student, organizer, advisor and admin.

## Open it from this page

**Python program (the main prototype)**

[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/Beeera-malik/cems-prototype)

1. Click the button above (or **Code** > **Codespaces** > **Create codespace on main**). Sign in to GitHub if asked.
2. Wait about a minute while the online editor starts.
3. In the terminal at the bottom, type: `python cems.py` and press Enter.
4. Log in with a demo account below.

**Website version of the same system** (opens directly in the browser, nothing to install):
https://beeera-malik.github.io/campus-event-management/

## Demo logins (password: pass123)
| Role | Email |
|---|---|
| Student | student@uni.edu |
| Organizer | organizer@uni.edu |
| Advisor | advisor@uni.edu |
| Admin | admin@uni.edu |

## Run it on your own computer
1. Install Python 3.8 or newer from python.org (tick "Add Python to PATH").
2. Download this repository (**Code** > **Download ZIP**) and extract it.
3. Open a terminal in the folder and run: `python cems.py`

## Files
- `cems.py` the whole program (Python, standard library only)
- `reset_password.py` recovery tool for a forgotten password
- `docs/REPORT.md` project report
- `docs/VIVA_NOTES.md` viva questions and answers

## Forgot a password?
On the login screen choose "Forgot my password", or run `python reset_password.py`.

## Version
v1.0.0 prototype. Data is stored in `cems_data.json`, which is created on first run and is not part of the repository.
