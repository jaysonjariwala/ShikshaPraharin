# make_users.py
# ShikshaPraharin - team def PyTrio()
# makes users.csv (list of pre-approved users) for Report 3
# run this again if a new district folder is added in data/2025-26
#
# order in users.csv:
#   admin -> central (Ministry of Education) -> state -> collector -> DEO -> BEO
#   -> cluster coordinators (2 in each district for now) -> one account for every school
# for this first version the password is the same as the user id

import csv
import os
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(BASE)
import data_loader

YEAR = "2025-26"
DATA_FOLDER = os.path.join(BASE, "data", YEAR)
CLUSTERS_PER_DISTRICT = 2


def add_user(rows, user_id, role, designation, state, district, school):
    rows.append({"user_id": user_id, "password": user_id, "role": role, "designation": designation,
                 "state": state, "district": district, "school": school})


def main():
    # read the state and the schools of every district from the prof1 file
    districts = []
    state_of = {}
    schools_of = {}
    for name in sorted(os.listdir(DATA_FOLDER)):
        folder = os.path.join(DATA_FOLDER, name)
        if not os.path.isdir(folder):
            continue
        path = data_loader.find_file(folder, "prof1.csv")
        if path is None:
            print("no prof1 file in", name, "- skipped")
            continue
        prof1 = data_loader.load_school_file(path)
        codes = sorted(prof1.keys())
        districts.append(name)
        state_of[name] = prof1[codes[0]]["state"].strip().upper()
        schools_of[name] = codes

    states = []
    for name in districts:
        if state_of[name] not in states:
            states.append(state_of[name])

    rows = []
    add_user(rows, "admin", "ADMIN", "Data Manager", "ALL", "ALL", "ALL")
    add_user(rows, "moe_central", "OFFICIAL", "Ministry of Education (central)", "ALL", "ALL", "ALL")
    for state in states:
        state_districts = []
        for name in districts:
            if state_of[name] == state:
                state_districts.append(name)
        add_user(rows, "state_" + state.lower(), "OFFICIAL", "State Education Department", state,
                 ";".join(state_districts), "ALL")
    for short, designation in [("collector", "District Collector"), ("deo", "District Education Officer"),
                               ("beo", "Block Education Officer")]:
        for name in districts:
            add_user(rows, short + "_" + name.lower(), "OFFICIAL", designation, state_of[name], name, "ALL")
    for name in districts:
        for number in range(1, CLUSTERS_PER_DISTRICT + 1):
            add_user(rows, "crc" + str(number) + "_" + name.lower(), "CLUSTER",
                     "Cluster Resource Coordinator", state_of[name], name, "ALL")
    for name in districts:
        for code in schools_of[name]:
            add_user(rows, code, "SCHOOL", "School (head teacher / teacher / SMC)", state_of[name], name, code)

    columns = ["user_id", "password", "role", "designation", "state", "district", "school"]
    with open(os.path.join(BASE, "users.csv"), "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
    print("made users.csv with", len(rows), "users")


if __name__ == "__main__":
    main()
