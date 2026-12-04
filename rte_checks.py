# rte_checks.py
# ShikshaPraharin - Module A: RTE School Checker (Article 21A)
# Team: def PyTrio()   |   M26CS0.301 Computer Problem Solving
# this file is written by Jayson J. Jariwala
#
# 16 core checks from the RTE Act 2009 (Schedule), RTE Rules 2010 and UDISE+ data
# + 2 optional checks (17_K kitchen shed, 18_M mid-day meal) only when the optional file is given
#
# every check function returns a tuple (status, reason)
#   status is "Pass", "Fail" or "Not checked"
#   "Not checked" means data is missing / not applicable, so that check is not counted
#
# kitchen shed and mid-day meal are optional + desirable (not mandatory).
# when the optional file is given they are counted in the score -> score out of 18
#
# changes after Report 1 (professor's suggestions, 28-29 Oct):
#   - check 17 electricity added (fac.electricity_availability) - check 16 now
#   - checks are now mandatory or desirable
#   - if a mandatory check fails -> school is RED (Critical), score does not matter
#   - children enrolled but zero teachers -> RED (Critical)
# changes for Report 3:
#   - ramp is always mandatory (a CWSN child can join any time in the year) - meeting on 4 Nov 2026
#   team decisions:
#   - toilet fail reason shows the urinal count as a hint (urinals still not counted as toilets)
#   - to_int() is back, so a wrong value in the csv does not stop the program
#   - optional file given -> kitchen shed and mid-day meal are counted, score out of 19 (18 now)
#   - blank toilet cell -> "Not checked" (data missing), not Fail
# changes for the final submission (team decision, 2 Dec 2026):
#   - old check 2 "not a single-teacher school" removed. it is not a separate RTE norm,
#     the minimum 2 teachers is already in Schedule item 1 (check 1), so these schools were
#     counted two times. now 16 core checks, other checks moved up by one number
#   - optional checks numbered 17_K and 18_M (was K and M)
#   - not evaluated rule: fewer than 12 of the 16 core checks (same 75%)

import math
from data_loader import to_int, teachers_1_to_8, children_1_to_8


# ---------- fixed values ----------
COLOUR_LIMITS = (80, 50)       # Green >= 80, Yellow 50-79, Red < 50
MIN_CHECKS_APPLIED = 12        # less than 12 of the 16 core checks applied -> Not evaluated (75%)
                               # (only core checks are used here, so the optional file does not change it)
TOTAL_CORE_CHECKS = 16
TOTAL_WITH_OPTIONAL = 18       # 16 core + kitchen shed + mid-day meal

WALL_PASS_CODES = {"1", "3", "4"}          # 1 pucca, 3 barbed wire fencing, 4 hedges
WALL_ALL_CODES = {"1", "2", "3", "4", "5", "6", "7", "8"}
WATER_COLUMNS = ["tap_fun_yn", "hand_pump_fun_yn", "well_prot_fun_yn", "pack_water_fun_yn", "othsrc_fun_yn"]

# mandatory checks: girls toilet, boys toilet, drinking water, ramp
# (ramp is mandatory for every school, even if no CWSN child is enrolled now)
MANDATORY_CHECKS = {6, 7, 8, 9}


# ---------- small helpers ----------

def has_primary(school):
    """True if the school has any class from 1 to 5"""
    return to_int(school["prof1"]["lowclass"]) <= 5


def has_upper_primary(school):
    """True if the school has any class from 6 to 8"""
    return to_int(school["prof1"]["highclass"]) >= 6


def yes_no(value, name):
    """Most UDISE+ fields use 1 = Yes and 2 = No.
    Any other code is not in the DCF list, so we do not check it."""
    if value == "1":
        return ("Pass", name + " available")
    elif value == "2":
        return ("Fail", "no " + name)
    else:
        return ("Not checked", name + ": code " + str(value) + " is not in the DCF list")


def teachers_needed(children_1_5, children_6_8):
    """Teachers needed as per the RTE Schedule.
    classes 1-5: 2 teachers up to 60 children, 3 up to 90, 4 up to 120, 5 up to 150,
                 6 up to 200 (5 + head teacher), above 200 -> children/40 rounded up + 1 head teacher
    classes 6-8: at least 3, or 1 per 35 children (whichever is more),
                 + 1 head teacher if more than 100 children
    for a school with classes 1-8 both are added"""
    need = 0
    if children_1_5 > 0:
        if children_1_5 <= 60:
            need = 2
        elif children_1_5 <= 90:
            need = 3
        elif children_1_5 <= 120:
            need = 4
        elif children_1_5 <= 150:
            need = 5
        elif children_1_5 <= 200:
            need = 6
        else:
            need = math.ceil(children_1_5 / 40) + 1

    if children_6_8 > 0:
        need_up = max(3, math.ceil(children_6_8 / 35))
        if children_6_8 > 100:
            need_up = need_up + 1
        need = need + need_up
    return need


# ---------- A. teachers and classrooms ----------

def check_teachers(school):
    """Check 1: enough teachers for classes 1-8 (RTE pupil-teacher ratio)"""
    enrol = school["enrol"]
    if enrol is None:
        return ("Not checked", "enrolment not reported")
    children_1_5 = enrol["c1"] + enrol["c2"] + enrol["c3"] + enrol["c4"] + enrol["c5"]
    children_6_8 = enrol["c6"] + enrol["c7"] + enrol["c8"]
    need = teachers_needed(children_1_5, children_6_8)
    have = teachers_1_to_8(school["tch"])
    if have >= need:
        return ("Pass", "need " + str(need) + ", have " + str(have))
    return ("Fail", "need " + str(need) + " teachers, have " + str(have) + " (short by " + str(need - have) + ")")


def check_classrooms(school):
    """Check 2: usable classrooms >= regular + contract teachers (one classroom for every teacher)"""
    fac = school["fac"]
    if fac.get("building_status") == "5":
        return ("Fail", "school has no building")
    if school["enrol"] is None:
        return ("Not checked", "enrolment not reported")
    rooms = to_int(fac["total_class_rooms"])
    if rooms == 0:
        return ("Not checked", "0 classrooms reported but school has a building (data mismatch)")
    usable = rooms - to_int(fac["classrooms_needs_major_repair"])
    teachers = to_int(school["tch"]["regular"]) + to_int(school["tch"]["contract"])
    if usable >= teachers:
        return ("Pass", str(usable) + " usable classrooms for " + str(teachers) + " teachers")
    return ("Fail", "only " + str(usable) + " usable classrooms for " + str(teachers) + " teachers")


def check_trained(school):
    """Check 3: all teachers professionally trained (RTE Sec 23)"""
    untrained = to_int(school["tch"]["none"]) + to_int(school["tch"]["pursuing_rpc"])
    if untrained == 0:
        return ("Pass", "all teachers trained")
    return ("Fail", str(untrained) + " teacher(s) without professional qualification")


# ---------- B. free textbooks and uniform ----------

def check_free_item(school, item, name):
    """Common code for check 5 and 6.
    item is 'free_text_books' or 'free_uniform', we check _pr and/or _up
    depending on the levels the school has."""
    levels = []
    if has_primary(school):
        levels.append(("_pr", "primary"))
    if has_upper_primary(school):
        levels.append(("_up", "upper primary"))

    missing = []
    for ending, level_name in levels:
        value = school["prof2"].get(item + ending, "")
        if value == "2":
            missing.append(level_name)
        elif value != "1":
            return ("Not checked", name + ": code " + str(value) + " is not in the DCF list")
    if len(missing) == 0:
        return ("Pass", name + " given")
    return ("Fail", name + " not given for " + " and ".join(missing))


def check_textbooks(school):
    """Check 4: free textbooks (RTE Sec 3(2), Rules 2010 Rule 9(1))"""
    return check_free_item(school, "free_text_books", "free textbooks")


def check_uniform(school):
    """Check 5: free uniform for primary and upper primary"""
    return check_free_item(school, "free_uniform", "free uniform")


# ---------- C. building and facilities ----------

def check_girls_toilet(school):
    """Check 6 (mandatory): at least one working girls' toilet"""
    if school["prof1"]["school_type"] == "1":
        return ("Not checked", "boys-only school")
    count_text = school["fac"].get("total_girls_func_toilet", "").strip()
    if count_text == "":
        # blank cell = data missing, so we do not call it Fail
        return ("Not checked", "girls' toilet count not reported")
    count = to_int(count_text)
    if count > 0:
        return ("Pass", str(count) + " working girls' toilet(s)")
    # urinals are not toilets, but we show them so the officer knows the school has something
    urinals = to_int(school["fac"].get("urinal_girls", 0))
    if urinals > 0:
        return ("Fail", "no working girls' toilet (school reports " + str(urinals) +
                " girls' urinals; urinals are not counted as toilets)")
    return ("Fail", "no working girls' toilet")


def check_boys_toilet(school):
    """Check 7 (mandatory): at least one working boys' toilet"""
    if school["prof1"]["school_type"] == "2":
        return ("Not checked", "girls-only school")
    count_text = school["fac"].get("total_boys_func_toilet", "").strip()
    if count_text == "":
        return ("Not checked", "boys' toilet count not reported")
    count = to_int(count_text)
    if count > 0:
        return ("Pass", str(count) + " working boys' toilet(s)")
    urinals = to_int(school["fac"].get("urinal_boys", 0))
    if urinals > 0:
        return ("Fail", "no working boys' toilet (school reports " + str(urinals) +
                " boys' urinals; urinals are not counted as toilets)")
    return ("Fail", "no working boys' toilet")


def check_water(school):
    """Check 8 (mandatory): any working safe drinking water source
    unprotected well is not counted as safe"""
    working = []
    for column in WATER_COLUMNS:
        working.append(school["fac"].get(column) == "1")
    if any(working):
        return ("Pass", "safe drinking water available")
    return ("Fail", "no working safe drinking water source")


def check_ramp(school):
    """Check 9 (mandatory): ramp for barrier-free access"""
    return yes_no(school["fac"].get("availability_ramps", ""), "ramp")


def check_playground(school):
    """Check 10: playground"""
    return yes_no(school["fac"].get("playground_available", ""), "playground")


def check_boundary_wall(school):
    """Check 11: boundary wall or fencing. codes 1, 3, 4 pass (DCF 2.4)"""
    code = school["fac"].get("boundary_wall", "")
    if code in WALL_PASS_CODES:
        return ("Pass", "boundary wall / fencing (code " + code + ")")
    if code in WALL_ALL_CODES:
        return ("Fail", "boundary wall missing, broken or partial (code " + code + ")")
    return ("Not checked", "boundary wall: code " + str(code) + " is not in the DCF list")


def check_library(school):
    """Check 12: library"""
    return yes_no(school["fac"].get("library_availability", ""), "library")


# ---------- D. school working ----------

def check_working_days(school):
    """Check 13: 200 days for classes 1-5, 220 days if the school has classes 6-8"""
    days = to_int(school["prof1"]["avg_instr_days"])
    if days == 0:
        return ("Not checked", "working days not reported")
    if has_upper_primary(school):
        need = 220
    else:
        need = 200
    if days >= need:
        return ("Pass", str(days) + " working days (need " + str(need) + ")")
    return ("Fail", "only " + str(days) + " working days (need " + str(need) + ")")


def check_smc(school):
    """Check 14: SMC formed and meeting every month (Rule 3(5)) -> at least 12 meetings"""
    exists = school["prof2"].get("smc_exists", "")
    meetings = to_int(school["prof2"]["smc_smdc_meetings"])
    if exists == "2":
        return ("Fail", "SMC not formed")
    if exists != "1":
        return ("Not checked", "SMC: code " + str(exists) + " is not in the DCF list")
    if meetings >= 12:
        return ("Pass", "SMC met " + str(meetings) + " times")
    return ("Fail", "SMC met only " + str(meetings) + " times (need 12)")


def check_cce(school):
    """Check 15: comprehensive and continuous evaluation (RTE Sec 29(2)(h))"""
    return yes_no(school["prof1"].get("cce_yn", ""), "CCE")


def check_electricity(school):
    """Check 16: electricity available. 1 = Yes, 2 = No, 3 = Yes but not functional"""
    value = school["fac"].get("electricity_availability", "")
    if value == "1":
        return ("Pass", "electricity available")
    elif value == "2":
        return ("Fail", "no electricity")
    elif value == "3":
        return ("Fail", "electricity connection not working")
    return ("Not checked", "electricity: code " + str(value) + " is not in the DCF list")


# ---------- optional checks (only with the optional file) ----------

def check_optional(school, column, name):
    """kitchen shed or mid-day meal from the optional school file"""
    row = school["optional"]
    if row is None or len(row) == 0:
        return ("Not checked", "school not found in the optional file")
    return yes_no(row.get(column, ""), name)


def check_kitchen(school):
    """Optional: kitchen shed (RTE Schedule - kitchen where mid-day meal is cooked)"""
    return check_optional(school, "kitchen_shed", "kitchen shed")


def check_mdm(school):
    """Optional: mid-day meal served (PM POSHAN, not an RTE norm)"""
    return check_optional(school, "mdm_served", "mid-day meal")


# list of tuples -> (number, name, function, basis)
# so all checks can run in one for loop
CORE_CHECKS = [
    (1, "Enough teachers for classes 1-8", check_teachers, "RTE Sec 25 + Schedule item 1"),
    (2, "Enough usable classrooms", check_classrooms, "RTE Schedule item 2(i)"),
    (3, "All teachers professionally trained", check_trained, "RTE Sec 23"),
    (4, "Free textbooks", check_textbooks, "RTE Sec 3(2), Rules 2010 Rule 9(1)"),
    (5, "Free uniform", check_uniform, "RTE Sec 3(2), Rules 2010 Rule 9(1)"),
    (6, "Working girls' toilet", check_girls_toilet, "RTE Schedule item 2(iii)"),
    (7, "Working boys' toilet", check_boys_toilet, "RTE Schedule item 2(iii)"),
    (8, "Safe drinking water", check_water, "RTE Schedule item 2(iv)"),
    (9, "Ramp (barrier-free access)", check_ramp, "RTE Schedule item 2(ii)"),
    (10, "Playground", check_playground, "RTE Schedule item 2(vi)"),
    (11, "Boundary wall or fencing", check_boundary_wall, "RTE Schedule item 2(vii)"),
    (12, "Library", check_library, "RTE Schedule item 6"),
    (13, "Minimum working days", check_working_days, "RTE Schedule item 3"),
    (14, "SMC formed and meeting monthly", check_smc, "RTE Sec 21, Rules 2010 Rule 3(5)"),
    (15, "CCE (evaluation)", check_cce, "RTE Sec 29(2)(h)"),
    (16, "Electricity", check_electricity, "UDISE+ facility (professor's suggestion)"),
]

OPTIONAL_CHECKS = [
    ("17_K", "Kitchen shed", check_kitchen, "RTE Schedule item 2(v)"),
    ("18_M", "Mid-day meal served", check_mdm, "PM POSHAN / NFSA 2013"),
]


def is_mandatory(number, school):
    """girls toilet, boys toilet, water and ramp are mandatory for every school"""
    if number in MANDATORY_CHECKS:
        return True
    return False


def run_module_a(school):
    """Runs all 16 checks (and the 2 optional ones if the optional file is given) for one school.
    Returns a dictionary with every result, the counters, score and colour."""
    results = []          # (number, name, status, reason, mandatory)
    gaps = []
    mandatory_failed = []
    mandatory_not_checked = []
    passed = 0
    applied = 0
    total_checks = TOTAL_CORE_CHECKS

    for number, name, check_function, basis in CORE_CHECKS:
        status, reason = check_function(school)
        mandatory = is_mandatory(number, school)
        results.append((number, name, status, reason, mandatory))

        if status == "Pass":
            applied = applied + 1
            passed = passed + 1
        elif status == "Fail":
            applied = applied + 1
            gaps.append(name + ": " + reason)
            if mandatory:
                mandatory_failed.append(name)
        else:
            # not checked, total is reduced
            if mandatory:
                mandatory_not_checked.append(name)

    # core checks applied, used for the Not evaluated rule
    core_applied = applied

    # optional checks (desirable): counted in the score only when the optional file is given
    optional_results = []
    if school["optional"] is not None:
        total_checks = TOTAL_WITH_OPTIONAL
        for code, name, check_function, basis in OPTIONAL_CHECKS:
            status, reason = check_function(school)
            optional_results.append((code, name, status, reason))
            if status == "Pass":
                applied = applied + 1
                passed = passed + 1
            elif status == "Fail":
                applied = applied + 1
                gaps.append(name + ": " + reason)

    # zero teacher rule: children are there but no teacher at all
    children = children_1_to_8(school["enrol"])
    teachers = teachers_1_to_8(school["tch"])
    zero_teacher = children > 0 and teachers == 0

    score, colour = score_and_colour(passed, applied, core_applied, mandatory_failed, zero_teacher)

    result = {}
    result["results"] = results
    result["optional_results"] = optional_results
    result["passed"] = passed
    result["applied"] = applied
    result["core_applied"] = core_applied
    result["total_checks"] = total_checks
    result["score"] = score
    result["colour"] = colour
    result["gaps"] = gaps
    result["mandatory_failed"] = mandatory_failed
    result["mandatory_not_checked"] = mandatory_not_checked
    result["zero_teacher"] = zero_teacher
    return result


def score_and_colour(passed, applied, core_applied, mandatory_failed, zero_teacher):
    """score = passed / applied x 100
    order of rules:
      1. zero teachers with children -> RED (Critical)
      2. any mandatory check failed -> RED (Critical)
      3. fewer than 12 of the 16 core checks applied -> NOT EVALUATED
      4. Green >= 80, Yellow 50-79, Red < 50"""
    if applied > 0:
        score = round(passed / applied * 100, 1)
    else:
        score = 0.0

    if zero_teacher:
        return score, "RED (Critical)"
    if len(mandatory_failed) > 0:
        return score, "RED (Critical)"
    if core_applied < MIN_CHECKS_APPLIED:
        return score, "NOT EVALUATED"

    green_limit, yellow_limit = COLOUR_LIMITS
    if score >= green_limit:
        return score, "GREEN"
    elif score >= yellow_limit:
        return score, "YELLOW"
    else:
        return score, "RED"


def get_check_status(module_a, number):
    """Returns the status (Pass / Fail / Not checked) of one check number.
    Module B uses this for checks 4 and 5 (free textbooks and uniform)."""
    if module_a is None:
        return None
    for result in module_a["results"]:
        if result[0] == number:
            return result[2]
    return None
