# data_loader.py
# ShikshaPraharin - RTE School Checker and Dropout Early Warning System
# Team: def PyTrio()   |   M26CS0.301 Computer Problem Solving
# this file is written by Devika Byju
#
# what this file does:
#   - reads the UDISE+ 2025-26 csv files of one district (prof1, prof2, fac, tch, enr1, enr2)
#   - reads the optional school file (kitchen shed and mid-day meal)
#   - reads the student file of one school and the weights file for Module B
#   - selects the schools we check (government + aided, classes 1 to 8)
#
# note: we never change the csv files, we only read them
# Report 3: to_int() and to_float() are back, with try-except, so a wrong or blank value
#           does not crash the program

import csv
import os


# management codes of government and government aided schools (UDISE+ DCF)
# 1, 2, 3, 6, 89, 90, 91 = government type, 4 and 7 = aided
GOVT_AIDED_CODES = {"1", "2", "3", "6", "89", "90", "91", "4", "7"}

# these 5 columns of the teacher file together give teachers who teach classes 1-8
# (pre-primary only and classes 9-12 only teachers are not counted)
TEACHER_COLUMNS_1_TO_8 = ["class_taught_pr", "class_taught_upr", "class_taught_pr_upr",
                          "class_taught_pr_and_pre_pri", "class_taught_upr_sec"]


def to_int(value):
    """csv text -> whole number. blank or wrong value gives 0"""
    try:
        return int(float(str(value).strip()))
    except ValueError:
        return 0


def to_float(value):
    """csv text -> decimal number (used for distance in km). blank or wrong value gives None"""
    try:
        return float(str(value).strip())
    except ValueError:
        return None


def find_file(folder, ending):
    """UDISE+ file names are long, for example ProfileData-1_KOLLAM_2025-26_3213_prof1.csv
    so we only match the end of the name like '_prof1.csv'."""
    try:
        names = os.listdir(folder)
    except FileNotFoundError:
        return None
    for name in names:
        if name.endswith(ending):
            return os.path.join(folder, name)
    return None


def load_school_file(path):
    """Reads one school level file (prof1, prof2, fac or tch).
    Returns a dictionary -> {pseudocode: row}, row is also a dictionary of column: value."""
    schools = {}
    with open(path, newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        for row in reader:
            schools[row["pseudocode"]] = row
    return schools


def load_enrolment(path):
    """Reads enr1 (it is in long format, many rows for one school).
    item_group 1 = social category (General, SC, ST, OBC) -> we use it as total enrolment
    item_group 3 = BPL children
    item_group 4 = children with disability (CWSN)
    item_group 5 = repeaters
    Returns nested dict -> enrol[pseudocode] = {"c1": n, ..., "c8": n, "bpl": n, "cwsn": n, "repeaters": n}"""
    enrol = {}
    with open(path, newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        for row in reader:
            code = row["pseudocode"]
            if code not in enrol:
                enrol[code] = {"c1": 0, "c2": 0, "c3": 0, "c4": 0, "c5": 0, "c6": 0, "c7": 0, "c8": 0,
                               "bpl": 0, "cwsn": 0, "repeaters": 0}
            group = row["item_group"]
            for cls in range(1, 9):
                # boys + girls + transgender of this class
                count = to_int(row["c" + str(cls) + "_b"]) + to_int(row["c" + str(cls) + "_g"]) + to_int(row["c" + str(cls) + "_t"])
                if group == "1":
                    enrol[code]["c" + str(cls)] += count
                elif group == "3":
                    enrol[code]["bpl"] += count
                elif group == "4":
                    enrol[code]["cwsn"] += count
                elif group == "5":
                    enrol[code]["repeaters"] += count
    return enrol


def load_age_enrolment(path):
    """Reads enr2 (age wise enrolment). item_id is the age of the child.
    For the school context in Module B we need how many children of classes 1-8
    are 2 or more years over-age (age >= class + 7).
    Returns dict -> {pseudocode: {"overage": n, "total": n}}"""
    ages = {}
    with open(path, newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        for row in reader:
            code = row["pseudocode"]
            if code not in ages:
                ages[code] = {"overage": 0, "total": 0}
            age = to_int(row["item_id"])
            for cls in range(1, 9):
                count = to_int(row["c" + str(cls) + "_b"]) + to_int(row["c" + str(cls) + "_g"]) + to_int(row["c" + str(cls) + "_t"])
                ages[code]["total"] += count
                if age >= cls + 7:
                    ages[code]["overage"] += count
    return ages


def load_district(folder):
    """Loads all the UDISE+ files of one district folder.
    Returns one dictionary with all the data, or None if a file is missing."""
    endings = {"prof1": "_prof1.csv", "prof2": "_prof2.csv", "fac": "_fac.csv",
               "tch": "_tch.csv", "enr1": "_enr1.csv", "enr2": "_enr2.csv"}
    paths = {}
    for key in endings:
        path = find_file(folder, endings[key])
        if path is None:
            print("  File for", key, "not found in the folder", os.path.basename(folder))
            return None
        paths[key] = path

    print("  Reading UDISE+ files, please wait...")
    data = {}
    try:
        data["prof1"] = load_school_file(paths["prof1"])
        data["prof2"] = load_school_file(paths["prof2"])
        data["fac"] = load_school_file(paths["fac"])
        data["tch"] = load_school_file(paths["tch"])
        data["enrol"] = load_enrolment(paths["enr1"])
        data["ages"] = load_age_enrolment(paths["enr2"])
    except PermissionError:
        print("  Cannot open a UDISE+ file. Close it in Excel and try again.")
        return None
    except KeyError as error:
        print("  A UDISE+ file does not have the column", error, "- please check the file.")
        return None
    except UnicodeDecodeError:
        print("  A UDISE+ file is not in UTF-8 format. Please download it again.")
        return None
    return data


def load_optional_file(path):
    """Optional school file with two extra columns: kitchen_shed and mdm_served (1 = Yes, 2 = No).
    These two are collected by UDISE+ but not shared in the csv, so they come from a separate file.
    If the user does not give the file, Module A just runs the 17 core checks.
    Returns dict -> {pseudocode: {"kitchen_shed": .., "mdm_served": ..}} or None"""
    path = path.strip().strip('"')
    if path == "":
        return None
    optional = {}
    try:
        with open(path, newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            for row in reader:
                optional[row["pseudocode"]] = {"kitchen_shed": row.get("kitchen_shed", "").strip(),
                                               "mdm_served": row.get("mdm_served", "").strip()}
    except FileNotFoundError:
        print("  Optional file not found:", os.path.basename(path))
        print("  Continuing without kitchen shed and mid-day meal checks.")
        return None
    except KeyError:
        print("  Optional file has no pseudocode column. Continuing without it.")
        return None
    except PermissionError:
        print("  Cannot open the optional file (is it open in Excel?). Continuing without it.")
        return None
    return optional


def load_students(path):
    """Reads students_<pseudocode>.csv into a list of dictionaries (one dict = one child).
    Returns None if the school does not have a student file."""
    students = []
    try:
        with open(path, newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            for row in reader:
                # remove extra spaces around every value
                clean_row = {}
                for key in row:
                    clean_row[key.strip()] = str(row[key]).strip()
                students.append(clean_row)
    except FileNotFoundError:
        return None
    except PermissionError:
        print("  Cannot open the student file (is it open in Excel?).")
        return None
    return students


def load_weights(path, default_weights):
    """weights.csv has two columns: indicator, weight
    teachers or education officers can change the weights in this file without touching the code.
    If the file is missing we use the default weights from risk_score.py"""
    weights = dict(default_weights)      # copy, so the default dict is not changed
    try:
        with open(path, newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            for row in reader:
                key = row["indicator"].strip()
                weight = to_float(row["weight"])
                if key in weights and weight is not None:
                    weights[key] = weight
                elif key in weights:
                    print("  Wrong weight for", key, "in weights.csv, default is used.")
    except FileNotFoundError:
        print("  weights.csv not found, using default weights.")
    except KeyError:
        print("  weights.csv needs the columns indicator and weight. Using default weights.")
    return weights


def teachers_1_to_8(tch_row):
    """Adds the 5 class-taught columns -> teachers for classes 1-8 (regular + contract)."""
    total = 0
    for column in TEACHER_COLUMNS_1_TO_8:
        total = total + to_int(tch_row.get(column, 0))
    return total


def children_1_to_8(enrol_row):
    """Total children in classes 1-8 from the enr1 dictionary of one school."""
    if enrol_row is None:
        return 0
    total = 0
    for cls in range(1, 9):
        total = total + enrol_row["c" + str(cls)]
    return total


def has_classes_1_to_8(prof1_row):
    """True if the school has at least one of classes 1 to 8 (lowclass and highclass from prof1)."""
    low = to_int(prof1_row["lowclass"])
    high = to_int(prof1_row["highclass"])
    if high < 1 or low > 8:
        return False
    return True


def select_schools(data):
    """Keeps government and aided schools with classes 1-8.
    Some selected schools are skipped fully (with reason):
      - smc_exists = 9 (this code is not defined in the DCF)
      - no children and no teachers for classes 1-8 (school may not be working)
    Returns (selected list, skipped list of (pseudocode, reason))"""
    selected = []
    skipped = []
    for code in data["prof1"]:
        prof1_row = data["prof1"][code]
        if prof1_row["managment"] not in GOVT_AIDED_CODES:
            continue          # private school, not in our scope now
        if not has_classes_1_to_8(prof1_row):
            continue          # only pre-primary or only classes 9-12

        prof2_row = data["prof2"].get(code)
        tch_row = data["tch"].get(code)
        if prof2_row is None or tch_row is None or code not in data["fac"]:
            skipped.append((code, "school is missing in prof2, fac or tch file"))
            continue
        if prof2_row["smc_exists"] == "9":
            skipped.append((code, "SMC code 9 (not defined in DCF)"))
            continue
        children = children_1_to_8(data["enrol"].get(code))
        teachers = teachers_1_to_8(tch_row)
        if children == 0 and teachers == 0:
            skipped.append((code, "no children and no teachers reported for classes 1-8"))
            continue
        selected.append(code)
    return selected, skipped


def get_school(data, code, optional):
    """Puts all rows of one school together in one dictionary,
    so the check functions get everything in one place."""
    school = {}
    school["pseudocode"] = code
    school["prof1"] = data["prof1"][code]
    school["prof2"] = data["prof2"].get(code, {})
    school["fac"] = data["fac"].get(code, {})
    school["tch"] = data["tch"].get(code, {})
    school["enrol"] = data["enrol"].get(code)        # can be None (enrolment not reported)
    school["ages"] = data["ages"].get(code)
    if optional is None:
        school["optional"] = None                     # optional file not given at all
    else:
        school["optional"] = optional.get(code, {})   # {} = file given but school not in it
    return school
