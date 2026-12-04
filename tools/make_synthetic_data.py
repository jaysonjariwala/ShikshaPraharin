# make_synthetic_data.py
# ShikshaPraharin - team def PyTrio()
#
# this is NOT part of the main program. we used it only once to make SYNTHETIC test data:
#   1. optional_data/2025-26/<DISTRICT>_optional_SYNTHETIC.csv
#      = original UDISE+ facility file (fac) of the district + 2 made-up columns
#        kitchen_shed and mdm_served (1 = Yes, 2 = No)
#      (UDISE+ collects these two but does not share them, so we made them up for testing)
#   2. students/2025-26/<DISTRICT>/students_<pseudocode>.csv for 2 real schools in each district
#      (UDISE+ does not share child level data, so all students are made up)
#
# synthetic = made-up data for testing. it is NOT real data of any child or school.
# the original UDISE+ csv files in data/2025-26 are not changed.
#
# run from the ShikshaPraharin folder:  python tools/make_synthetic_data.py

import csv
import os
import random
import sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import data_loader
import rte_checks

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
YEAR = "2025-26"
DISTRICTS = ["RANGAREDDY", "SURAT", "KANNUR", "KOLLAM"]
REFERENCE_DATE = datetime(2025, 6, 1)

# home languages of children in each state (UDISE+ medium codes) with made-up shares
# 2 Bengali, 3 Gujarati, 4 Hindi, 8 Malayalam, 10 Marathi, 12 Odia, 16 Tamil, 17 Telugu, 18 Urdu, 19 English
HOME_LANGUAGES = {
    "TELANGANA": [("17", 68), ("18", 12), ("4", 10), ("10", 3), ("12", 3), ("8", 1), ("3", 1), ("19", 2)],
    "GUJARAT": [("3", 60), ("4", 20), ("10", 8), ("12", 7), ("18", 3), ("8", 1), ("19", 1)],
    "KERALA": [("8", 86), ("16", 3), ("4", 5), ("2", 3), ("12", 1), ("3", 1), ("19", 1)],
}
# languages of local families (not migrant) in each state
LOCAL_LANGUAGES = {"TELANGANA": {"17", "18", "19"}, "GUJARAT": {"3", "19"}, "KERALA": {"8", "16", "19"}}


def pick(choices):
    """random choice with weights from a list of (value, weight)"""
    values = []
    weights = []
    for value, weight in choices:
        values.append(value)
        weights.append(weight)
    return random.choices(values, weights=weights)[0]


def make_optional_files():
    for district in DISTRICTS:
        random.seed("optional-" + district)
        folder = os.path.join(BASE, "data", YEAR, district)
        fac_path = data_loader.find_file(folder, "_fac.csv")
        prof1 = data_loader.load_school_file(data_loader.find_file(folder, "_prof1.csv"))
        out_folder = os.path.join(BASE, "optional_data", YEAR)
        os.makedirs(out_folder, exist_ok=True)
        out_path = os.path.join(out_folder, district + "_optional_SYNTHETIC.csv")

        with open(fac_path, newline="", encoding="utf-8") as fin:
            reader = csv.DictReader(fin)
            columns = reader.fieldnames + ["kitchen_shed", "mdm_served"]
            rows = list(reader)
        with open(out_path, "w", newline="", encoding="utf-8") as fout:
            writer = csv.DictWriter(fout, fieldnames=columns)
            writer.writeheader()
            for row in rows:
                school = prof1.get(row["pseudocode"])
                govt = school is not None and school["managment"] in data_loader.GOVT_AIDED_CODES
                classes = school is not None and data_loader.has_classes_1_to_8(school)
                if govt and classes:
                    # mid-day meal (PM POSHAN) is for govt and aided schools, classes 1-8
                    row["kitchen_shed"] = "1" if random.random() < 0.88 else "2"
                    row["mdm_served"] = "1" if random.random() < 0.95 else "2"
                elif govt:
                    row["kitchen_shed"] = "1" if random.random() < 0.5 else "2"
                    row["mdm_served"] = "2"
                else:
                    row["kitchen_shed"] = "1" if random.random() < 0.25 else "2"
                    row["mdm_served"] = "2"
                writer.writerow(row)
        print("made", out_path, len(rows), "rows")


def choose_schools(district, data, selected):
    """one GREEN school and one RED (Critical) school with classes 1 to 7 or 8"""
    green = None
    red = None
    for code in sorted(selected):
        prof1 = data["prof1"][code]
        if prof1["lowclass"] != "1" or int(prof1["highclass"]) < 7:
            continue
        children = data_loader.children_1_to_8(data["enrol"].get(code))
        if children < 60 or children > 220:
            continue
        school = data_loader.get_school(data, code, None)
        result = rte_checks.run_module_a(school)
        if green is None and result["colour"] == "GREEN":
            green = code
        if red is None and result["colour"] == "RED (Critical)":
            # prefer a school without a working girls' toilet if there is one
            if "Working girls' toilet" in result["mandatory_failed"] or district != "SURAT":
                red = code
        if green is not None and red is not None:
            break
    return [green, red]


def make_students(district, data, code):
    random.seed("students-" + code)
    prof1 = data["prof1"][code]
    state = prof1["state"].strip().upper()
    enrol = data["enrol"][code]
    school_type = prof1["school_type"]
    total = data_loader.children_1_to_8(enrol)
    count = min(total, 150)
    class_weights = []
    for cls in range(1, 9):
        class_weights.append((cls, enrol["c" + str(cls)]))

    # separate random for bpl so the old columns stay the same as Report 2
    bpl_random = random.Random("bpl-" + code)
    rows = []
    for number in range(1, count + 1):
        group = pick([("low", 60), ("some", 27), ("high", 13)])
        cls = pick(class_weights)
        if school_type == "1":
            gender = "1"
        elif school_type == "2":
            gender = "2"
        else:
            gender = random.choice(["1", "2"])
        language = pick(HOME_LANGUAGES[state])
        migrant = (language not in LOCAL_LANGUAGES[state] and random.random() < 0.7) or random.random() < 0.05
        if group == "high" and random.random() < 0.4:
            migrant = True

        repeated = "3" if random.random() < {"low": 0.02, "some": 0.10, "high": 0.30}[group] else "1"
        extra = 0
        if repeated == "3":
            extra = random.choice([1, 2, 2])
        if migrant and random.random() < 0.3:
            extra = extra + 1
        age = cls + 5 + extra
        dob = REFERENCE_DATE - timedelta(days=int(age * 365.25 + random.randint(30, 330)))

        present = {"low": random.uniform(0.86, 0.99), "some": random.uniform(0.70, 0.92),
                   "high": random.uniform(0.35, 0.78)}[group]
        days = []
        for day in range(30):
            days.append("1" if random.random() < present else "0")
        if group == "high" and random.random() < 0.5:
            start = random.randint(5, 20)
            for day in range(start, min(30, start + random.randint(7, 10))):
                days[day] = "0"

        test1 = random.randint(40, 95)
        if random.random() < {"low": 0.02, "some": 0.08, "high": 0.35}[group]:
            test2 = int(test1 * random.uniform(0.3, 0.48))
        else:
            test2 = min(100, int(test1 * random.uniform(0.75, 1.15)))
        first_gen = "6" if random.random() < {"low": 0.12, "some": 0.25, "high": 0.45}[group] else str(random.randint(1, 5))
        far_chance = {"low": 0.15, "some": 0.30, "high": 0.45}[group]
        if cls >= 6:
            far_chance = far_chance + 0.10
        if random.random() < far_chance:
            distance = round(random.uniform(1.2, 5.0), 1)
        else:
            distance = round(random.uniform(0.2, 1.0), 1)
        cwsn = "1" if random.random() < 0.04 else "2"

        row = {"student_id": "S" + str(number).zfill(3), "gender": gender, "dob": dob.strftime("%d/%m/%Y"),
               "class": str(cls), "cwsn": cwsn, "home_language": language, "distance_km": str(distance)}
        for day in range(30):
            row["day" + str(day + 1)] = days[day]
        row["test1"] = str(test1)
        row["test2"] = str(test2)
        row["repeated"] = repeated
        row["first_gen"] = first_gen
        row["migrates"] = "1" if migrant else "2"
        # bpl: 1 = yes, 2 = no (more bpl children in the high risk group)
        bpl_chance = {"low": 0.20, "some": 0.35, "high": 0.60}[group]
        row["bpl"] = "1" if bpl_random.random() < bpl_chance else "2"
        row["entered_by"] = "S" if random.random() < 0.15 else "T"
        row["entry_date"] = "30/09/2025"

        # about 4% blank cells = "Not entered"
        if random.random() < 0.04:
            for day in range(30):
                row["day" + str(day + 1)] = ""
        for column in ["test1", "test2", "repeated", "first_gen", "migrates", "distance_km", "home_language"]:
            if random.random() < 0.04:
                row[column] = ""
        if bpl_random.random() < 0.04:
            row["bpl"] = ""
        if random.random() < 0.02:
            row["dob"] = ""
        rows.append(row)

    # two wrong rows to test the skip rule
    bad = dict(rows[0])
    bad["student_id"] = ""
    rows.append(bad)
    bad2 = dict(rows[1])
    bad2["student_id"] = "S" + str(count + 2).zfill(3)
    bad2["class"] = "9"
    rows.append(bad2)

    columns = ["student_id", "gender", "dob", "class", "cwsn", "home_language", "distance_km"]
    for day in range(1, 31):
        columns.append("day" + str(day))
    columns = columns + ["test1", "test2", "repeated", "first_gen", "migrates", "bpl", "entered_by", "entry_date"]
    out_folder = os.path.join(BASE, "students", YEAR, district)
    os.makedirs(out_folder, exist_ok=True)
    out_path = os.path.join(out_folder, "students_" + code + ".csv")
    with open(out_path, "w", newline="", encoding="utf-8") as fout:
        writer = csv.DictWriter(fout, fieldnames=columns)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
    print("made", out_path, len(rows), "rows")


# same schools as Report 2 (picked by choose_schools() at that time).
# kept fixed because ramp is now mandatory and choose_schools() would pick
# a different RED school in Rangareddy
SCHOOLS_USED = {"RANGAREDDY": ["1180555", "3532992"], "SURAT": ["1019234", "1158274"],
                "KANNUR": ["1038567", "3503985"], "KOLLAM": ["1116922", "7126882"]}


if __name__ == "__main__":
    make_optional_files()
    for district in DISTRICTS:
        data = data_loader.load_district(os.path.join(BASE, "data", YEAR, district))
        for code in SCHOOLS_USED[district]:
            make_students(district, data, code)
