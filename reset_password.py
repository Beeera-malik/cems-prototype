"""
Recovery tool: set a new password for any account, even the admin.
Run it in the same folder as cems.py and cems_data.json:   python reset_password.py
"""
import secrets

import cems


def main():
    store = cems.Store()
    print("Accounts:")
    for u in store.users:
        print(f"  {u.email}  ({u.role})")
    email = input("Email to reset: ").strip().lower()
    user = next((u for u in store.users if u.email == email), None)
    if not user:
        return print("No account with that email.")
    password = input("New password (6+ characters): ").strip()
    if len(password) < 6:
        return print("Use a password with at least 6 characters.")
    user.salt = secrets.token_hex(8)
    user.pw_hash = cems.hash_password(user.salt, password)
    user.active = True                      # also re-activates a deactivated account
    store.save()
    print(f"Password for {email} has been reset. You can log in now.")


if __name__ == "__main__":
    main()
