# risk_score.py
# ShikshaPraharin - Module B: Dropout Early Warning System (Article 21A read with Article 51A(k))
# Team: def PyTrio()   |   M26CS0.301 Computer Problem Solving
# this file is written by M Amal Raj
#
# in Report 1 we used points (LOW 0-3, MEDIUM 4-7, HIGH 8+)
# from Report 2 we use a weighted risk score in percent:
#
#   risk score % = weights of risk signs found / weights of indicators that apply to this child x 100
#
#   NA (not applicable, e.g. a boy for the girls' toilet indicator) -> left out of the total
#   NE (not entered, blank cell) -> stays in the total as 0, so missing data does not raise the score
#
# levels: LOW up to 15%, MEDIUM above 15% up to 30%, HIGH above 30%
# extra rule: attendance below 50% is always HIGH
# note: this is a risk score, not a probability (we have no past dropout data to learn from)
#
# Report 3 (team decision): new indicator "BPL family" (weight 4, column bpl in the
# student file). attendance below 50% weight 20 -> 16 so the total is still 100
# (a child below 50% is HIGH anyway, so this does not change any level)

from datetime import datetime
from data_loader import to_int, to_float
from rte_checks import get_check_status


# default weights (they add to 100 when every indicator applies, attendance counted once at 16)
# can be changed with weights.csv
DEFAULT_WEIGHTS = {
    "attendance_below_50": 16,
    "attendance_50_to_74": 12,
    "absent_7_days": 8,
    "marks_fell": 8,
    "repeated_class": 8,
    "family_migrates": 12,
    "bpl_family": 4,
    "distance_over_1km": 8,
    "first_generation": 4,
    "over_age": 4,
    "language_mismatch": 4,
    "girl_no_toilet": 8,
    "cwsn_not_accessible": 8,
    "mdm_not_served": 4,
    "no_free_textbooks": 2,
    "no_free_uniform": 2,
}

LEVEL_LIMITS = (15, 30)                     # LOW up to 15, MEDIUM up to 30, HIGH above 30
REFERENCE_DATE = datetime(2025, 6, 1)       # age is counted on 1 June 2025 (start of year 2025-26)
DISTANCE_LIMIT_KM = 1.0                     # RTE neighbourhood limit for primary is 1 km

# main language of each state (UDISE+ medium codes)
STATE_LANGUAGE = {"TELANGANA": "17", "KERALA": "8", "GUJARAT": "3"}

# names only for printing (UDISE+ medium of instruction codes, to be confirmed with the DCF)
LANGUAGE_NAMES = {"2": "Bengali", "3": "Gujarati", "4": "Hindi", "5": "Kannada", "8": "Malayalam",
                  "10": "Marathi", "12": "Odia", "16": "Tamil", "17": "Telugu", "18": "Urdu",
                  "19": "English"}

SUGGESTED_ACTION = {
    "HIGH": "class teacher meets the parents within a week, SMC makes a home visit",
    "MEDIUM": "teacher talks to the child and parents, watches attendance every week",
    "LOW": "normal follow-up",
}


# ---------- small functions for one child ----------

def get_age(dob_text):
    """age in completed years on the reference date. dob is DD/MM/YYYY.
    returns None if the date is blank"""
    if dob_text == "":
        return None
    try:
        dob = datetime.strptime(dob_text, "%d/%m/%Y")
    except ValueError:
        # wrong date like 31/02/2015 or 2015-02-01 -> treat as not entered
        return None
    age = REFERENCE_DATE.year - dob.year
    # birthday not yet come in that year
    if (REFERENCE_DATE.month, REFERENCE_DATE.day) < (dob.month, dob.day):
        age = age - 1
    return age


def get_days(student):
    """attendance of last 30 working days -> list of 1 (present) and 0 (absent)
    blank days are not added"""
    days = []
    for day in range(1, 31):
        value = student.get("day" + str(day), "")
        if value == "1":
            days.append(1)
        elif value == "0":
            days.append(0)
    return days


def attendance_percent(days):
    """days present / days entered x 100"""
    if len(days) == 0:
        return None
    return round(sum(days) / len(days) * 100, 1)


def longest_absence(days):
    """longest run of 0 (absent days in a row)"""
    longest = 0
    current = 0
    for day in days:
        if day == 0:
            current = current + 1
            if current > longest:
                longest = current
        else:
            current = 0
    return longest


def marks_fell(test1, test2):
    """True if test2 is less than half of test1. None if marks are not entered"""
    if test1 == "" or test2 == "":
        return None
    first = to_int(test1)
    second = to_int(test2)
    if first == 0:
        return None
    return second < first / 2


def school_languages(school):
    """medium of instruction codes of the school + main language of the state"""
    languages = set()
    for column in ["medium_instr1", "medium_of_instr2", "medium_of_instr3", "medium_of_instr4"]:
        value = school["prof1"].get(column, "").strip()
        if value != "" and value != "0" and value != "99":
            languages.add(value)
    state = school["prof1"].get("state", "").strip().upper()
    if state in STATE_LANGUAGE:
        languages.add(STATE_LANGUAGE[state])
    return languages


def language_name(code):
    """code -> language name for the report (for example 17 -> Telugu)"""
    return LANGUAGE_NAMES.get(code, "code " + code)


def school_context(school, module_a):
    """[U] school values shown at the top of the Module B report (not scored)"""
    fac = school["fac"]
    context = []
    girls_toilets = to_int(fac["total_girls_func_toilet"])
    context.append("Working girls' toilets: " + str(girls_toilets))

    textbooks = get_check_status(module_a, 4)
    uniform = get_check_status(module_a, 5)
    context.append("Free textbooks: " + str(textbooks) + " | Free uniform: " + str(uniform))

    ramp = "Yes" if fac.get("availability_ramps") == "1" else "No"
    handrails = "Yes" if fac.get("availability_of_handrails") == "1" else "No"
    context.append("Ramp: " + ramp + " | Handrails: " + handrails +
                   " | CWSN toilets (boys/girls): " + str(to_int(fac["func_boys_cwsn_friendly"])) +
                   "/" + str(to_int(fac["func_girls_cwsn_friendly"])))

    ages = school["ages"]
    if ages is not None and ages["total"] > 0:
        overage = round(ages["overage"] / ages["total"] * 100, 1)
        context.append("Over-age children (classes 1-8, enr2): " + str(overage) + "%")
    enrol = school["enrol"]
    total = 0
    if enrol is not None:
        for cls in range(1, 9):
            total = total + enrol["c" + str(cls)]
    if total > 0:
        repeaters = round(enrol["repeaters"] / total * 100, 1)
        context.append("Repeaters (classes 1-8, enr1): " + str(repeaters) + "%")
        bpl = round(enrol["bpl"] / total * 100, 1)
        context.append("BPL children (classes 1-8, enr1): " + str(bpl) + "%")

    languages = []
    for code in sorted(school_languages(school)):
        languages.append(language_name(code))
    context.append("Languages of school (medium + state): " + ", ".join(languages))

    if school["optional"] is not None and len(school["optional"]) > 0:
        mdm = school["optional"].get("mdm_served", "")
        if mdm == "1":
            mdm_text = "Yes"
        elif mdm == "2":
            mdm_text = "No"
        else:
            mdm_text = "not known"
        context.append("Mid-day meal served (optional file): " + mdm_text)
    return context


# ---------- risk score of one child ----------

# short names used in the "Not entered" line of the report
SHORT_NAMES = {
    "absent_7_days": "attendance days", "marks_fell": "test marks", "repeated_class": "repeated a class",
    "family_migrates": "family migrates", "distance_over_1km": "distance from home",
    "first_generation": "parent education", "bpl_family": "BPL", "over_age": "date of birth", "language_mismatch": "home language",
    "girl_no_toilet": "gender", "cwsn_not_accessible": "disability (cwsn)",
}


def add_indicator(result, key, value, tag, text, weights):
    """value can be True (risk sign found), False (not found), "NA" or "NE"
    NA -> not added to the total, NE -> added to the total but no weight found"""
    weight = weights[key]
    if value == "NA":
        return
    result["applicable"] = result["applicable"] + weight
    if value == "NE":
        name = SHORT_NAMES.get(key, key)
        if name not in result["not_entered"]:
            result["not_entered"].append(name)
    elif value is True:
        result["found"] = result["found"] + weight
        result["reasons"].append((tag, text, weight))


def check_student(student, school, module_a, weights):
    """Finds the risk score % and the level of one child.
    Returns a dictionary with the score, level and reasons."""
    result = {"id": student.get("student_id", ""), "found": 0, "applicable": 0,
              "reasons": [], "not_entered": []}

    gender = student.get("gender", "")
    cls = to_int(student["class"])       # class is checked in run_module_b before this
    age = get_age(student.get("dob", ""))
    result["class"] = cls
    result["gender"] = {"1": "Boy", "2": "Girl", "3": "Transgender"}.get(gender, "-")
    result["age"] = age

    # 1. attendance (counted once, at the higher weight)
    days = get_days(student)
    attendance = attendance_percent(days)
    result["attendance"] = attendance
    result["applicable"] = result["applicable"] + weights["attendance_below_50"]
    if attendance is None:
        result["not_entered"].append("attendance days")
    elif attendance < 50:
        result["found"] = result["found"] + weights["attendance_below_50"]
        result["reasons"].append(("[S]", "Attendance " + str(attendance) + "% in last 30 days (below 50%)", weights["attendance_below_50"]))
    elif attendance < 75:
        result["found"] = result["found"] + weights["attendance_50_to_74"]
        result["reasons"].append(("[S]", "Attendance " + str(attendance) + "% in last 30 days", weights["attendance_50_to_74"]))

    # 2. absent 7 or more days in a row
    if len(days) == 0:
        value = "NE"
    else:
        value = longest_absence(days) >= 7
    add_indicator(result, "absent_7_days", value, "[S]", "Absent " + str(longest_absence(days)) + " days in a row", weights)

    # 3. marks fell by more than 50%
    fell = marks_fell(student.get("test1", ""), student.get("test2", ""))
    if fell is None:
        fell = "NE"
    add_indicator(result, "marks_fell", fell, "[S]",
                  "Marks fell from " + student.get("test1", "") + " to " + student.get("test2", ""), weights)

    # 4. repeated a class (DCF result code 3 or 6)
    repeated = student.get("repeated", "")
    if repeated == "":
        value = "NE"
    else:
        value = repeated in ("3", "6")
    add_indicator(result, "repeated_class", value, "[S]", "Repeated a class", weights)

    # 5. family migrates for work
    migrates = student.get("migrates", "")
    if migrates == "":
        value = "NE"
    else:
        value = migrates == "1"
    add_indicator(result, "family_migrates", value, "[S]", "Family migrates for work", weights)

    # 6. distance from home more than 1 km
    distance_text = "Distance from home"
    distance = to_float(student.get("distance_km", ""))
    if distance is None:
        value = "NE"                     # blank or wrong value
    else:
        value = distance > DISTANCE_LIMIT_KM
        distance_text = "Lives " + str(distance) + " km from school"
    add_indicator(result, "distance_over_1km", value, "[S]", distance_text, weights)

    # 7. first generation learner (parent education code 6 = no schooling)
    first_gen = student.get("first_gen", "")
    if first_gen == "":
        value = "NE"
    else:
        value = first_gen == "6"
    add_indicator(result, "first_generation", value, "[S]", "First-generation learner", weights)

    # 7b. BPL family (below poverty line, DCF student item 4.1.15) - new in Report 3
    # money problems at home can make a child leave school to work
    bpl = student.get("bpl", "")
    if bpl == "":
        value = "NE"
    else:
        value = bpl == "1"
    add_indicator(result, "bpl_family", value, "[S]", "BPL family (financial problem at home)", weights)

    # 8. over-age by 2 or more years (normal age = class + 5)
    if age is None:
        value = "NE"
    else:
        value = age >= cls + 7
    add_indicator(result, "over_age", value, "[D]", "Over-age: age " + str(age) + " in class " + str(cls), weights)

    # 9. home language not used in the school
    home_language = student.get("home_language", "")
    if home_language == "":
        value = "NE"
    else:
        value = home_language not in school_languages(school)
    add_indicator(result, "language_mismatch", value, "[D]",
                  "Home language " + language_name(home_language) + " not used in school", weights)

    # 10. girl (any age) and school has no working girls' toilet
    # (changed on 4 Nov: earlier only girls aged 11+, now every girl)
    if gender != "2":
        value = "NA"          # boys and transgender children
    else:
        value = to_int(school["fac"]["total_girls_func_toilet"]) == 0
    add_indicator(result, "girl_no_toilet", value, "[D]", "Girl and school has no working girls' toilet", weights)

    # 11. child with disability and school not fully accessible
    cwsn = student.get("cwsn", "")
    fac = school["fac"]
    if cwsn == "":
        value = "NE"
    elif cwsn != "1":
        value = "NA"
    else:
        gaps = []
        if fac.get("availability_ramps") == "2":
            gaps.append("no ramp")
        elif fac.get("availability_ramps") == "1" and fac.get("availability_of_handrails") == "2":
            gaps.append("ramp without handrails")
        if gender == "1":
            cwsn_toilets = to_int(fac["func_boys_cwsn_friendly"])
        elif gender == "2":
            cwsn_toilets = to_int(fac["func_girls_cwsn_friendly"])
        else:
            cwsn_toilets = to_int(fac["func_boys_cwsn_friendly"]) + to_int(fac["func_girls_cwsn_friendly"])
        if cwsn_toilets == 0:
            gaps.append("no CWSN-friendly toilet")
        value = len(gaps) > 0
    if value is True:
        cwsn_text = "Child with disability, school not accessible (" + ", ".join(gaps) + ")"
    else:
        cwsn_text = "Child with disability, school accessibility"
    add_indicator(result, "cwsn_not_accessible", value, "[D]", cwsn_text, weights)

    # 12. mid-day meal not served (only if the optional file is given)
    optional = school["optional"]
    if optional is None or len(optional) == 0:
        value = "NA"
    elif optional.get("mdm_served") == "2":
        value = True
    elif optional.get("mdm_served") == "1":
        value = False
    else:
        value = "NA"
    add_indicator(result, "mdm_not_served", value, "[D]", "Mid-day meal not served in school", weights)

    # 13 and 14. free textbooks / uniform -> result of Module A checks 4 and 5
    for number, key, text in [(4, "no_free_textbooks", "Free textbooks not given by school"),
                              (5, "no_free_uniform", "Free uniform not given by school")]:
        status = get_check_status(module_a, number)
        if status == "Fail":
            value = True
        elif status == "Pass":
            value = False
        else:
            value = "NA"     # not checked, or school skipped in Module A
        add_indicator(result, key, value, "[D]", text, weights)

    # score and level
    if result["applicable"] > 0:
        result["score"] = round(result["found"] / result["applicable"] * 100, 1)
    else:
        result["score"] = 0.0
    result["level"] = risk_level(result["score"], attendance)
    return result


def risk_level(score, attendance):
    """LOW up to 15%, MEDIUM up to 30%, HIGH above 30%.
    attendance below 50% is always HIGH"""
    low_limit, medium_limit = LEVEL_LIMITS
    if attendance is not None and attendance < 50:
        return "HIGH"
    if score > medium_limit:
        return "HIGH"
    elif score > low_limit:
        return "MEDIUM"
    else:
        return "LOW"


LEVEL_ORDER = {"HIGH": 3, "MEDIUM": 2, "LOW": 1}


def sort_key(result):
    """key for sorted(): first by level (HIGH first), then by score"""
    # a child with attendance below 50% is HIGH even if the score is small
    return (LEVEL_ORDER[result["level"]], result["score"])


def run_module_b(students, school, module_a, weights):
    """Checks every student row. Rows with blank student_id or class not 1-8 are skipped.
    Returns (results sorted highest risk first, skipped rows)"""
    results = []
    skipped_rows = []
    row_number = 1
    for student in students:
        row_number = row_number + 1           # row 1 is the header in the csv
        student_id = student.get("student_id", "")
        class_text = student.get("class", "")
        if student_id == "":
            skipped_rows.append("row " + str(row_number) + ": student_id is blank")
            continue
        if to_int(class_text) < 1 or to_int(class_text) > 8:
            skipped_rows.append("row " + str(row_number) + " (" + student_id + "): class is not 1 to 8")
            continue
        results.append(check_student(student, school, module_a, weights))

    results = sorted(results, key=sort_key, reverse=True)
    return results, skipped_rows
