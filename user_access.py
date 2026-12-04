# user_access.py
# ShikshaPraharin - team def PyTrio()
# login, user roles and activity log (new in Report 3, suggested in the meeting on 4 Nov 2026)
#
# users.csv   -> list of pre-approved users (user_id, password, role, designation, state, district, school)
#                for this first version the password is the same as the user id
#                district = one district, or more districts with ; (KANNUR;KOLLAM), or ALL
#                users.csv is made by tools/make_users.py
# activity_log.csv -> one row for every login, logout and search done in the program
#
# roles:
#   ADMIN     data manager, can use everything (all districts, both modules, validation, users, log)
#   OFFICIAL  Ministry of Education (central), state, Collector, DEO, BEO: district summary and
#             school summary of their own district(s) only, no student level data
#   CLUSTER   cluster coordinator (school visits, teacher support, student monitoring):
#             district summary, school report and student dropout check of their own district
#   SCHOOL    one account for each school (user id = pseudocode): only their own school report
#             and the student dropout check of their own school

import csv
import os
from datetime import datetime

ROLES = ["ADMIN", "OFFICIAL", "CLUSTER", "SCHOOL"]
LOG_COLUMNS = ["user_id", "timestamp", "module_accessed", "search_type", "query", "role", "status"]
MAX_ATTEMPTS = 3


def load_users(path):
    """Reads users.csv and returns a dictionary user_id -> user details.
    Returns None if the file is missing or wrong."""
    users = {}
    try:
        with open(path, newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            row_number = 1
            for row in reader:
                row_number = row_number + 1
                user_id = row["user_id"].strip()
                role = row["role"].strip().upper()
                # skip blank or wrong rows, do not stop the program
                if user_id == "":
                    print("  users.csv row", row_number, "has no user_id, skipped.")
                    continue
                if role not in ROLES:
                    print("  users.csv row", row_number, "has a wrong role (" + role + "), skipped.")
                    continue
                if user_id in users:
                    print("  users.csv row", row_number, "repeats user id", user_id + ", skipped.")
                    continue
                # list of districts this user can open
                districts = []
                for name in row["district"].split(";"):
                    if name.strip() != "":
                        districts.append(name.strip().upper())
                users[user_id] = {
                    "user_id": user_id,
                    "password": row["password"].strip(),
                    "role": role,
                    "designation": row["designation"].strip(),
                    "state": row["state"].strip().upper(),
                    "districts": districts,
                    "school": row["school"].strip(),
                }
    except FileNotFoundError:
        print("  users.csv not found:", os.path.basename(path))
        return None
    except KeyError as error:
        print("  users.csv does not have the column", error)
        return None
    except PermissionError:
        print("  Cannot open users.csv. Close it in Excel and try again.")
        return None
    return users


def write_log(log_path, user_id, role, module, search_type, query, status):
    """Adds one row to the activity log csv. Makes the file with a header if it is new."""
    timestamp = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    row = {"user_id": user_id, "timestamp": timestamp, "module_accessed": module,
           "search_type": search_type, "query": query, "role": role, "status": status}
    try:
        folder = os.path.dirname(log_path)
        if folder != "" and not os.path.isdir(folder):
            os.makedirs(folder)
        new_file = not os.path.isfile(log_path)
        with open(log_path, "a", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=LOG_COLUMNS)
            if new_file:
                writer.writeheader()
            writer.writerow(row)
    except OSError:
        # the program should not stop only because the log could not be saved
        print("  Note: could not write to the activity log (is it open in Excel?).")


def login(users, log_path):
    """Asks user id and password, 3 tries. Returns the user details or None."""
    attempts = 0
    while attempts < MAX_ATTEMPTS:
        user_id = input("User ID: ").strip()
        password = input("Password: ").strip()
        attempts = attempts + 1
        left = MAX_ATTEMPTS - attempts

        # check login
        if user_id == "" or password == "":
            print("  User ID and password cannot be blank. Attempts left:", left)
            write_log(log_path, user_id if user_id != "" else "(blank)", "-", "Login", "Login",
                      "blank user id or password", "Failed")
            continue
        user = users.get(user_id)
        if user is None or user["password"] != password:
            print("  Login failed: user ID or password is wrong. Attempts left:", left)
            write_log(log_path, user_id, "-", "Login", "Login", "wrong user id or password", "Failed")
            continue

        write_log(log_path, user_id, user["role"], "Login", "Login", "login successful", "Success")
        return user

    print("  Too many wrong attempts. Please contact the admin (Data Manager).")
    return None


def show_users(users):
    """Admin only: prints the officials list and the number of school accounts (password is not shown)."""
    print(f"  {'User ID':<22}{'Role':<10}{'Designation':<34}{'State':<11}District")
    school_count = {}
    for user_id in users:
        user = users[user_id]
        district_text = ";".join(user["districts"])
        if user["role"] == "SCHOOL":
            # more than 9000 schools, so only count them by district
            school_count[district_text] = school_count.get(district_text, 0) + 1
            continue
        print(f"  {user_id:<22}{user['role']:<10}{user['designation']:<34}{user['state']:<11}{district_text}")
    print("  School accounts (user id = pseudocode):")
    for district_text in school_count:
        print(f"    {district_text:<20}{school_count[district_text]:>6}")
    print("  Total users:", len(users))


def show_log(log_path, last):
    """Admin only: prints the last few rows of the activity log."""
    try:
        with open(log_path, newline="", encoding="utf-8") as file:
            rows = list(csv.DictReader(file))
    except FileNotFoundError:
        print("  Activity log is empty (no file yet).")
        return
    except OSError:
        print("  Cannot open the activity log. Close it in Excel and try again.")
        return
    print("  Last", min(last, len(rows)), "of", len(rows), "log entries:")
    try:
        for row in rows[-last:]:
            print("  " + row["timestamp"] + " | " + row["user_id"] + " | " + row["module_accessed"] +
                  " | " + row["search_type"] + " | " + row["query"] + " | " + row["status"])
    except (KeyError, TypeError):
        print("  The activity log has wrong columns. Please check logs/activity_log.csv")
