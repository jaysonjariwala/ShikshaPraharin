# def_PyTrio_final_submission_code.py
# ShikshaPraharin ("guard of education")
# RTE School Checker (Module A, Article 21A) and Dropout Early Warning System (Module B, Article 21A with 51A(k))
#
# Team: def PyTrio()  -  Jayson J. Jariwala, Devika Byju, M Amal Raj
# Course: M26CS0.301 Computer Problem Solving
# Final submission (Dec 2026)
#
# this is the main file. it has main(), the menus and the report functions.
# helper files (our own functions):
#   data_loader.py  -> reading csv files, selecting schools, to_int() and to_float()
#   rte_checks.py   -> Module A (16 core checks, + 2 optional = 18 when the optional file is given)
#   risk_score.py   -> Module B (weighted risk score %)
#   user_access.py  -> login, user roles and activity log
#
# new in Report 3 (suggested in the meeting on 4 Nov 2026):
#   - login with users.csv (pre-approved users, password = user id for now)
#   - four roles: ADMIN, OFFICIAL, CLUSTER, SCHOOL (each role has its own menu)
#     users.csv has admin, central, state, district officers, cluster coordinators
#     and one account for every school (made by tools/make_users.py)
#   - every login and search is saved in logs/activity_log.csv
# new in Report 3 (team decision):
#   - try-except in all file reading and saving, so the program does not crash
# final submission (team decision, 2 Dec 2026):
#   - old check 2 (single-teacher school) removed, it is already part of check 1
#   - optional checks shown as 17_K and 18_M
#
# how to run: open the ShikshaPraharin folder in VS Code and run this file (Python 3)
# only built-in modules are used (csv, os, math, datetime)

import os
import data_loader
import rte_checks
import user_access

MODULE_B_READY = True       # True only when risk_score.py (Module B) is in the same folder
if MODULE_B_READY:
    import risk_score


BASE_FOLDER = os.path.dirname(os.path.abspath(__file__))
YEAR = "2025-26"
DATA_FOLDER = os.path.join(BASE_FOLDER, "data", YEAR)
STUDENT_FOLDER = os.path.join(BASE_FOLDER, "students", YEAR)
REPORT_FOLDER = os.path.join(BASE_FOLDER, "reports")
WEIGHTS_FILE = os.path.join(BASE_FOLDER, "weights.csv")
USERS_FILE = os.path.join(BASE_FOLDER, "users.csv")
LOG_FILE = os.path.join(BASE_FOLDER, "logs", "activity_log.csv")

LINE = "=" * 78
THIN_LINE = "-" * 78
NEXT_STEPS = ("What to do next: raise the gaps in the SMC meeting, then with the Block Education Officer,\n"
              "then as a written complaint to the local authority (RTE Sec 32) or SCPCR.")


# ======================================================================
#   report functions (Module A, Module B, district summary, saving)
# ======================================================================

def module_a_report(school, module_a):
    """Makes the text of the Module A report for one school."""
    prof1 = school["prof1"]
    lines = []
    lines.append(LINE)
    lines.append("ShikshaPraharin - Module A: RTE School Checker (Article 21A)")
    lines.append("UDISE+ " + YEAR + " data | report made by our program")
    lines.append(LINE)
    lines.append("School (pseudocode): " + school["pseudocode"])
    lines.append("District: " + prof1["district"] + " | Block: " + prof1["block"] +
                 " | Classes " + prof1["lowclass"] + " to " + prof1["highclass"] +
                 " | Management code " + prof1["managment"])
    children = data_loader.children_1_to_8(school["enrol"])
    teachers = data_loader.teachers_1_to_8(school["tch"])
    lines.append("Children in classes 1-8: " + str(children) + " | Teachers for classes 1-8: " + str(teachers))
    lines.append(THIN_LINE)
    lines.append(f"{'No.':<6}{'Check':<38}{'Result':<13}Reason")
    lines.append(THIN_LINE)
    for number, name, status, reason, mandatory in module_a["results"]:
        if mandatory:
            name = name + " (M)"
        lines.append(f"{number:<6}{name:<38}{status:<13}{reason}")
    lines.append("(M) = mandatory check. If a mandatory check fails, the school is RED (Critical).")

    if len(module_a["optional_results"]) > 0:
        lines.append("")
        lines.append("Optional checks - desirable (optional school file, counted in the score, not mandatory):")
        for code, name, status, reason in module_a["optional_results"]:
            lines.append(f"{code:<6}{name:<38}{status:<13}{reason}")

    lines.append(THIN_LINE)
    total_text = str(module_a["total_checks"])
    if module_a["total_checks"] == rte_checks.TOTAL_WITH_OPTIONAL:
        total_text = total_text + " (optional file used)"
    lines.append("Checked " + str(module_a["applied"]) + " of " + total_text +
                 " | Passed " + str(module_a["passed"]) +
                 " | Score " + str(module_a["score"]) + "% | Colour: " + module_a["colour"])

    if module_a["zero_teacher"]:
        lines.append("CRITICAL: children are enrolled in classes 1-8 but there is no teacher.")
    if len(module_a["mandatory_failed"]) > 0:
        lines.append("Mandatory checks failed: " + ", ".join(module_a["mandatory_failed"]))
    if len(module_a["mandatory_not_checked"]) > 0:
        lines.append("Mandatory check not applied (data missing): " + ", ".join(module_a["mandatory_not_checked"]))
    if module_a["colour"] == "NOT EVALUATED":
        lines.append("Not evaluated - insufficient data (fewer than " + str(rte_checks.MIN_CHECKS_APPLIED) +
                     " of the " + str(rte_checks.TOTAL_CORE_CHECKS) + " core checks applied).")

    lines.append("")
    if len(module_a["gaps"]) == 0:
        lines.append("Gaps: none. The school meets all the checks that could be applied.")
    else:
        lines.append("Gaps (" + str(len(module_a["gaps"])) + "):")
        for gap in module_a["gaps"]:
            lines.append("  - " + gap)
        lines.append(NEXT_STEPS)
    return "\n".join(lines)


def show_number(value):
    """12.0 -> '12' and 12.5 -> '12.5' (weights are read as float from weights.csv)"""
    if value == int(value):
        return str(int(value))
    return str(round(value, 1))


def student_block(result):
    """Text for one student in the Module B report."""
    lines = []
    attendance = result["attendance"]
    if attendance is None:
        attendance_text = "not entered"
    else:
        attendance_text = str(attendance) + "%"
    age_text = str(result["age"]) if result["age"] is not None else "-"
    head = (result["id"] + " | Class " + str(result["class"]) + " | " + result["gender"] +
            " | Age " + age_text + " | Attendance " + attendance_text)
    lines.append(f"{head:<56}RISK: {result['level']} ({result['score']}%)")
    for tag, text, weight in result["reasons"]:
        lines.append(f"   {tag} {text:<62}+{show_number(weight)}")
    found = result["found"]
    applicable = result["applicable"]
    lines.append("   Weights found: " + show_number(found) + " of " + show_number(applicable) +
                 " that apply to this child")
    if len(result["not_entered"]) > 0:
        lines.append("   Not entered: " + ", ".join(result["not_entered"]))
    lines.append("   Suggested action: " + risk_score.SUGGESTED_ACTION[result["level"]])
    return lines


def module_b_report(school, module_a, results, skipped_rows, one_student):
    """Makes the text of the Module B report (school context + student risk list)."""
    lines = []
    lines.append(LINE)
    lines.append("ShikshaPraharin - Module B: Dropout Early Warning System (Article 21A with 51A(k))")
    lines.append(LINE)
    lines.append("SCHOOL CONTEXT (UDISE+ " + YEAR + ", pseudocode " + school["pseudocode"] + ") - not scored")
    for item in risk_score.school_context(school, module_a):
        lines.append("  [U] " + item)
    lines.append("Source key: [U] UDISE+ school data  [D] derived (UDISE+ + school register)")
    lines.append("            [S] entered at school by teacher or SMC (not verified by UDISE+)")
    lines.append("Risk score % = weights found / weights that apply to the child x 100")
    lines.append("LOW up to 15% | MEDIUM above 15% up to 30% | HIGH above 30% | attendance below 50% = HIGH")
    lines.append(THIN_LINE)

    high = 0
    medium = 0
    low = 0
    for result in results:
        if result["level"] == "HIGH":
            high = high + 1
        elif result["level"] == "MEDIUM":
            medium = medium + 1
        else:
            low = low + 1
    lines.append("Students checked: " + str(len(results)) + " | HIGH: " + str(high) +
                 " | MEDIUM: " + str(medium) + " | LOW: " + str(low))
    if len(skipped_rows) > 0:
        lines.append("Rows skipped: " + str(len(skipped_rows)))
        for row in skipped_rows:
            lines.append("  - " + row)
    lines.append(THIN_LINE)

    if one_student:
        # only one student was asked, so show full details
        for result in results:
            lines.extend(student_block(result))
        return "\n".join(lines)

    low_ids = []
    for result in results:
        if result["level"] == "LOW":
            low_ids.append(result["id"] + " (" + str(result["score"]) + "%)")
        else:
            lines.extend(student_block(result))
            lines.append("")
    if len(low_ids) > 0:
        lines.append("LOW risk students (normal follow-up): " + str(len(low_ids)))
        # print 6 ids in one line so the report is not too long
        for start in range(0, len(low_ids), 6):
            lines.append("  " + ", ".join(low_ids[start:start + 6]))
    return "\n".join(lines)


def district_summary(district, data, selected, skipped, optional):
    """Runs Module A for every selected school and counts the colours and gaps."""
    counts = {"GREEN": 0, "YELLOW": 0, "RED": 0, "RED (Critical)": 0, "NOT EVALUATED": 0}
    gap_counts = {}
    critical_reasons = {}
    urinal_counts = {}            # toilet check failed, but the school reports urinals
    optional_missing = {"Kitchen shed": 0, "Mid-day meal served": 0}
    total_score = 0

    for code in selected:
        school = data_loader.get_school(data, code, optional)
        module_a = rte_checks.run_module_a(school)
        counts[module_a["colour"]] = counts[module_a["colour"]] + 1
        total_score = total_score + module_a["score"]

        for number, name, status, reason, mandatory in module_a["results"]:
            if status == "Fail":
                gap_counts[name] = gap_counts.get(name, 0) + 1
                if "urinals are not counted" in reason:
                    urinal_counts[name] = urinal_counts.get(name, 0) + 1
        for name in module_a["mandatory_failed"]:
            critical_reasons[name] = critical_reasons.get(name, 0) + 1
        if module_a["zero_teacher"]:
            critical_reasons["Zero teachers with children"] = critical_reasons.get("Zero teachers with children", 0) + 1
        for code_letter, name, status, reason in module_a["optional_results"]:
            if status == "Fail":
                optional_missing[name] = optional_missing[name] + 1

    lines = []
    lines.append(LINE)
    lines.append("ShikshaPraharin - District summary (Module A) - " + district + " - UDISE+ " + YEAR)
    lines.append(LINE)
    checked = len(selected)          # = all govt + aided schools - skipped schools
    lines.append("Government and aided schools with classes 1-8: " + str(checked + len(skipped)))
    lines.append("Checked: " + str(checked) + " | Skipped: " + str(len(skipped)))
    if checked > 0:
        # average = sum of the scores of all checked schools / number of checked schools
        lines.append("Average compliance score: " + str(round(total_score / checked, 1)) + "%")
    if optional is not None:
        lines.append("Score out of " + str(rte_checks.TOTAL_WITH_OPTIONAL) +
                     " checks (optional file used: kitchen shed and mid-day meal counted)")
    else:
        lines.append("Score out of " + str(rte_checks.TOTAL_CORE_CHECKS) + " core checks (no optional file)")
    lines.append(THIN_LINE)
    lines.append(f"  {'Colour':<18}{'Schools':>8}{'% of checked':>15}")
    for colour in counts:
        if checked > 0:
            percent = round(counts[colour] / checked * 100, 1)
        else:
            percent = 0.0
        lines.append(f"  {colour:<18}{counts[colour]:>8}{percent:>14}%")
    lines.append(THIN_LINE)

    lines.append("RED (Critical) because of (a school can have more than one reason):")
    if len(critical_reasons) == 0:
        lines.append("  none")
    reason_list = []
    for name in critical_reasons:
        reason_list.append((critical_reasons[name], name))
    reason_list = sorted(reason_list, reverse=True)
    for count, name in reason_list:
        lines.append(f"  {name:<40}{count:>6}")
        if name in urinal_counts:
            lines.append("      of which " + str(urinal_counts[name]) + " schools report urinals (not counted as toilets)")

    lines.append("Most common gaps (top 5):")
    gap_list = []
    for name in gap_counts:
        gap_list.append((gap_counts[name], name))
    gap_list = sorted(gap_list, reverse=True)
    for count, name in gap_list[:5]:
        lines.append(f"  {name:<40}{count:>6}")

    if optional is not None:
        lines.append("Optional file given - schools without:")
        for name in optional_missing:
            lines.append(f"  {name:<40}{optional_missing[name]:>6}")

    lines.append(THIN_LINE)
    lines.append("Skipped schools with reason (" + str(len(skipped)) + "):")
    for code, reason in skipped:
        lines.append("  " + code + ": " + reason)
    return "\n".join(lines)


def save_report(text, file_name):
    """Saves the report text in the reports folder."""
    path = os.path.join(REPORT_FOLDER, file_name)
    try:
        if not os.path.isdir(REPORT_FOLDER):
            os.makedirs(REPORT_FOLDER)
        with open(path, "w", encoding="utf-8") as file:
            file.write(text + "\n")
        print("Report saved:", os.path.join("reports", file_name))
    except OSError:
        # report is already on screen, so only tell the user
        print("  Could not save the report (is the file open?). The report is shown above.")



# ======================================================================
#   input helpers
# ======================================================================

def find_districts():
    """Returns the district folder names in data/2025-26."""
    districts = []
    if os.path.isdir(DATA_FOLDER):
        for name in sorted(os.listdir(DATA_FOLDER)):
            if os.path.isdir(os.path.join(DATA_FOLDER, name)):
                districts.append(name)
    return districts


def allowed_districts(user):
    """District folders this user can open (district column of users.csv: one name, names with ; or ALL)."""
    folders = find_districts()
    if len(folders) == 0:
        # no district folder -> the data folder is missing or in a different place
        print("No district folder found in:", DATA_FOLDER)
        print("Please keep the UDISE+ csv files like this (next to this .py file):")
        print("   data/" + YEAR + "/KOLLAM/ProfileData-1_KOLLAM_2025-26_3213_prof1.csv  (and the other files)")
        return []
    if "ALL" in user["districts"]:
        return folders
    allowed = []
    for name in user["districts"]:
        if name in folders:
            allowed.append(name)
        else:
            print("District folder " + name + " not found. Please contact the admin.")
    return allowed


def ask_district(districts):
    """Asks the user to type one district from the list. Asks again if wrong."""
    print("Districts you can open: " + ", ".join(districts))
    while True:
        district = input("Enter district folder name: ").strip().upper()
        if district in districts:
            return district
        print("  Please type one of:", ", ".join(districts))


def ask_yes_no(question):
    """Asks again until the user types y or n."""
    while True:
        answer = input(question).strip().lower()
        if answer == "y" or answer == "n":
            return answer
        print("  Please type y or n")


def load_data(district):
    """Loads the UDISE+ files of one district and asks for the optional file.
    Returns (data, optional, selected, skipped) or None if the files are missing."""
    data = data_loader.load_district(os.path.join(DATA_FOLDER, district))
    if data is None:
        print("Some UDISE+ files are missing for " + district + ". Please check the folder.")
        return None

    print("Optional school file has kitchen shed and mid-day meal (columns kitchen_shed, mdm_served).")
    print("  for example: optional_data/" + YEAR + "/" + district + "_optional_SYNTHETIC.csv")
    optional_path = input("Enter optional file path, or press Enter to skip: ").strip()
    if optional_path != "" and not os.path.isabs(optional_path):
        optional_path = os.path.join(BASE_FOLDER, optional_path)
    optional = data_loader.load_optional_file(optional_path)

    selected, skipped = data_loader.select_schools(data)
    print("Schools selected (government + aided, classes 1-8):", len(selected), "| skipped:", len(skipped))
    if optional is not None:
        print("Optional file loaded for", len(optional), "schools (kitchen shed and mid-day meal checks are ON)")
    return data, optional, selected, skipped


# ======================================================================
#   school and student parts (used by the menus below)
# ======================================================================

def school_part(district, data, selected, skipped, optional, code):
    """Module A for one school. Prints the report.
    Returns (school, module_a, text) or None if this school cannot be checked."""
    if code not in data["prof1"]:
        print("  This pseudocode is not in the", district, "files.")
        return None

    skipped_reason = None
    for skipped_code, reason in skipped:
        if skipped_code == code:
            skipped_reason = reason

    if code not in selected and skipped_reason is None:
        print("  This school is not checked: we check only government and aided schools with classes 1-8.")
        return None

    school = data_loader.get_school(data, code, optional)
    module_a = None
    if skipped_reason is not None:
        text = "School " + code + " is skipped in Module A: " + skipped_reason
    else:
        module_a = rte_checks.run_module_a(school)
        text = module_a_report(school, module_a)
    print(text)
    return school, module_a, text


def student_part(district, code, school, module_a, weights):
    """Module B for the students of one school. Prints the report.
    Returns (text, query) where query is used in the activity log."""
    student_file = os.path.join(STUDENT_FOLDER, district, "students_" + code + ".csv")
    students = data_loader.load_students(student_file)
    if students is None:
        text = "No student file found for this school (students_" + code + ".csv)"
        print(text)
        return text, "school " + code + ", no student file"

    student_id = input("Enter student ID, or press Enter for all students: ").strip()
    one_student = student_id != ""
    query = "school " + code + ", all students"
    if one_student:
        chosen = []
        for student in students:
            if student.get("student_id", "") == student_id:
                chosen.append(student)
        if len(chosen) == 0:
            print("  Student ID not found, showing all students.")
            one_student = False
        else:
            students = chosen
            query = "school " + code + ", student " + student_id

    results, skipped_rows = risk_score.run_module_b(students, school, module_a, weights)
    text = module_b_report(school, module_a, results, skipped_rows, one_student)
    print(text)
    return text, query


def change_district(user):
    """Admin and officials with more than one district can open another district.
    Returns (district, loaded) or None."""
    allowed = allowed_districts(user)
    if len(allowed) < 2:
        print("  You can open only your own district.")
        return None
    new_district = ask_district(allowed)
    new_loaded = load_data(new_district)
    if new_loaded is None:
        return None
    return new_district, new_loaded


def school_in_district(user, district, data, code):
    """Officials and cluster coordinators can see only the schools of the district open now.
    Prints a message and writes the log if the school is not there."""
    if code in data["prof1"]:
        return True
    if len(allowed_districts(user)) > 1:
        # central and state users can open the other district first
        print("  School " + code + " is not in " + district + ". Use 'Change district' to open another district.")
        status = "Not found"
    else:
        print("  Access denied: school " + code + " is not in " + district + ".")
        print("  You can see only the schools of your own district.")
        status = "Denied"
    user_access.write_log(LOG_FILE, user["user_id"], user["role"], "Module A", "School Details",
                          "school " + code + " (not in " + district + ")", status)
    return False


def student_check(user, district, data, selected, optional, code, weights):
    """Module B for one school, used by school users and cluster coordinators."""
    if not MODULE_B_READY:
        print("Module B (Dropout Early Warning System) is not in this folder.")
        return
    if code not in data["prof1"]:
        print("  School " + code + " is not in the " + district + " files. Please contact the admin.")
        return
    # Module A result is needed for the school context and school level indicators
    school = data_loader.get_school(data, code, optional)
    module_a = None
    if code in selected:
        module_a = rte_checks.run_module_a(school)
    text, query = student_part(district, code, school, module_a, weights)
    status = "Success"
    if text.startswith("No student file"):
        status = "No data"
    else:
        save_report(text, "report_" + code + "_students.txt")
    user_access.write_log(LOG_FILE, user["user_id"], user["role"], "Module B", "Student-Level Details",
                          query, status)


def show_district_summary(district, data, selected, skipped, optional):
    """Makes the district summary, prints the top part and saves the full file."""
    text = district_summary(district, data, selected, skipped, optional)
    # print only the top part on screen, the full list of skipped schools is in the file
    screen_lines = text.split("\n")
    for line in screen_lines[:40]:
        print(line)
    if len(screen_lines) > 40:
        print("  ... (full list in the saved file)")
    save_report(text, "district_summary_" + district + ".txt")


def data_validation(district, data, selected, skipped, optional, weights):
    """Admin only: shows where data is missing or wrong, so it can be corrected."""
    lines = []
    lines.append(LINE)
    lines.append("ShikshaPraharin - Data validation - " + district + " - UDISE+ " + YEAR)
    lines.append(LINE)

    # skipped schools, counted by reason
    reason_counts = {}
    for code, reason in skipped:
        reason_counts[reason] = reason_counts.get(reason, 0) + 1
    lines.append("Schools skipped fully: " + str(len(skipped)))
    for reason in reason_counts:
        lines.append(f"  {reason:<60}{reason_counts[reason]:>6}")

    # checks that could not be applied because data is missing
    not_checked = {}
    not_evaluated = 0
    for code in selected:
        module_a = rte_checks.run_module_a(data_loader.get_school(data, code, optional))
        if module_a["colour"] == "NOT EVALUATED":
            not_evaluated = not_evaluated + 1
        for number, name, status, reason, mandatory in module_a["results"]:
            if status == "Not checked":
                not_checked[name] = not_checked.get(name, 0) + 1
    lines.append(THIN_LINE)
    lines.append("Checks not applied (data missing or code not in DCF), number of schools:")
    if len(not_checked) == 0:
        lines.append("  none")
    for name in not_checked:
        lines.append(f"  {name:<60}{not_checked[name]:>6}")
    lines.append("Schools NOT EVALUATED (fewer than " + str(rte_checks.MIN_CHECKS_APPLIED) + " core" +
                 " checks applied): " + str(not_evaluated))

    # optional file
    lines.append(THIN_LINE)
    if optional is None:
        lines.append("Optional file: not given")
    else:
        missing = 0
        for code in selected:
            if code not in optional:
                missing = missing + 1
        lines.append("Optional file: " + str(len(optional)) + " schools | checked schools not in the file: " + str(missing))

    # student files of this district
    lines.append(THIN_LINE)
    lines.append("Student files (synthetic) in students/" + YEAR + "/" + district + ":")
    student_folder = os.path.join(STUDENT_FOLDER, district)
    file_names = []
    try:
        for name in sorted(os.listdir(student_folder)):
            if name.startswith("students_") and name.endswith(".csv"):
                file_names.append(name)
    except FileNotFoundError:
        lines.append("  no student folder for this district")
    for name in file_names:
        code = name[len("students_"):-len(".csv")]
        if code not in data["prof1"]:
            lines.append("  " + name + ": school " + code + " is not in the UDISE+ files")
            continue
        students = data_loader.load_students(os.path.join(student_folder, name))
        if students is None:
            continue
        school = data_loader.get_school(data, code, optional)
        module_a = None
        if code in selected:
            module_a = rte_checks.run_module_a(school)
        if MODULE_B_READY:
            results, skipped_rows = risk_score.run_module_b(students, school, module_a, weights)
            lines.append("  " + name + ": rows " + str(len(students)) + " | checked " + str(len(results)) +
                         " | skipped " + str(len(skipped_rows)))
            for row in skipped_rows:
                lines.append("      - " + row)
        else:
            lines.append("  " + name + ": rows " + str(len(students)))

    text = "\n".join(lines)
    print(text)
    save_report(text, "data_validation_" + district + ".txt")


# ======================================================================
#   menus for the three roles
# ======================================================================

def admin_menu(user, users, district, loaded, weights):
    """ADMIN (Data Manager): full access."""
    data, optional, selected, skipped = loaded
    user_id = user["user_id"]
    role = user["role"]
    while True:
        print()
        print("ADMIN MENU (" + district + ")")
        print("  1. Check one school (Module A + students)   2. District summary")
        print("  3. Data validation                          4. View users")
        print("  5. View activity log                        6. Change district")
        print("  7. Logout")
        choice = input("Enter choice (1-7): ").strip()

        if choice == "1":
            code = input("Enter school pseudocode: ").strip()
            part = school_part(district, data, selected, skipped, optional, code)
            if part is None:
                user_access.write_log(LOG_FILE, user_id, role, "Module A", "School Details",
                                      district + " school " + code, "Not found")
                continue
            school, module_a, text = part
            report_parts = [text]
            user_access.write_log(LOG_FILE, user_id, role, "Module A", "School Details",
                                  district + " school " + code, "Success")
            answer = ask_yes_no("Do you want to check the students of this school? (y/n): ")
            if answer == "y" and not MODULE_B_READY:
                print("Module B (Dropout Early Warning System) is not in this folder.")
            elif answer == "y":
                text, query = student_part(district, code, school, module_a, weights)
                report_parts.append(text)
                status = "Success"
                if text.startswith("No student file"):
                    status = "No data"
                user_access.write_log(LOG_FILE, user_id, role, "Module B", "Student-Level Details",
                                      query, status)
            save_report("\n\n".join(report_parts), "report_" + code + ".txt")

        elif choice == "2":
            show_district_summary(district, data, selected, skipped, optional)
            user_access.write_log(LOG_FILE, user_id, role, "Module A", "District-Level Details",
                                  district + " district summary", "Success")

        elif choice == "3":
            data_validation(district, data, selected, skipped, optional, weights)
            user_access.write_log(LOG_FILE, user_id, role, "Data Management", "Data Validation",
                                  district + " data validation", "Success")

        elif choice == "4":
            user_access.show_users(users)
            user_access.write_log(LOG_FILE, user_id, role, "Data Management", "User List",
                                  "view users", "Success")

        elif choice == "5":
            user_access.show_log(LOG_FILE, 15)
            user_access.write_log(LOG_FILE, user_id, role, "Data Management", "Activity Log",
                                  "view last 15 log entries", "Success")

        elif choice == "6":
            changed = change_district(user)
            if changed is None:
                continue
            district, loaded = changed
            data, optional, selected, skipped = loaded
            user_access.write_log(LOG_FILE, user_id, role, "Data Management", "Change District",
                                  "changed to " + district, "Success")

        elif choice == "7":
            user_access.write_log(LOG_FILE, user_id, role, "Logout", "Logout", "logout", "Success")
            print("Logged out:", user_id)
            return
        else:
            print("  Please enter a number from 1 to 7")


def official_menu(user, district, loaded):
    """OFFICIAL (central, state, Collector, DEO, BEO): own district(s) only, no student data."""
    data, optional, selected, skipped = loaded
    user_id = user["user_id"]
    role = user["role"]
    while True:
        print()
        print("OFFICIAL MENU (" + district + ")")
        print("  1. District summary   2. School summary   3. Change district   4. Logout")
        choice = input("Enter choice (1-4): ").strip()

        if choice == "1":
            show_district_summary(district, data, selected, skipped, optional)
            user_access.write_log(LOG_FILE, user_id, role, "Module A", "District-Level Details",
                                  district + " district summary", "Success")

        elif choice == "2":
            code = input("Enter school pseudocode: ").strip()
            if not school_in_district(user, district, data, code):
                continue
            part = school_part(district, data, selected, skipped, optional, code)
            if part is None:
                user_access.write_log(LOG_FILE, user_id, role, "Module A", "School Details",
                                      district + " school " + code, "Not found")
                continue
            school, module_a, text = part
            print("Note: student level data is not shown for officials.")
            save_report(text, "report_" + code + ".txt")
            user_access.write_log(LOG_FILE, user_id, role, "Module A", "School Details",
                                  district + " school " + code, "Success")

        elif choice == "3":
            changed = change_district(user)
            if changed is not None:
                district, loaded = changed
                data, optional, selected, skipped = loaded
                user_access.write_log(LOG_FILE, user_id, role, "Module A", "Change District",
                                      "changed to " + district, "Success")

        elif choice == "4":
            user_access.write_log(LOG_FILE, user_id, role, "Logout", "Logout", "logout", "Success")
            print("Logged out:", user_id)
            return
        else:
            print("  Please enter a number from 1 to 4")


def cluster_menu(user, district, loaded, weights):
    """CLUSTER (cluster coordinator): school visits, teacher support and student monitoring.
    District summary, school report and student dropout check of their own district."""
    data, optional, selected, skipped = loaded
    user_id = user["user_id"]
    role = user["role"]
    while True:
        print()
        print("CLUSTER COORDINATOR MENU (" + district + ")")
        print("  1. District summary   2. School report (Module A)")
        print("  3. Student dropout check (Module B)   4. Logout")
        choice = input("Enter choice (1-4): ").strip()

        if choice == "1":
            show_district_summary(district, data, selected, skipped, optional)
            user_access.write_log(LOG_FILE, user_id, role, "Module A", "District-Level Details",
                                  district + " district summary", "Success")

        elif choice == "2":
            code = input("Enter school pseudocode: ").strip()
            if not school_in_district(user, district, data, code):
                continue
            part = school_part(district, data, selected, skipped, optional, code)
            status = "Not found"
            if part is not None:
                school, module_a, text = part
                save_report(text, "report_" + code + ".txt")
                status = "Success"
            user_access.write_log(LOG_FILE, user_id, role, "Module A", "School Details",
                                  district + " school " + code, status)

        elif choice == "3":
            code = input("Enter school pseudocode: ").strip()
            if not school_in_district(user, district, data, code):
                continue
            student_check(user, district, data, selected, optional, code, weights)

        elif choice == "4":
            user_access.write_log(LOG_FILE, user_id, role, "Logout", "Logout", "logout", "Success")
            print("Logged out:", user_id)
            return
        else:
            print("  Please enter a number from 1 to 4")


def school_menu(user, district, loaded, weights):
    """SCHOOL (one account for each school): own school only."""
    data, optional, selected, skipped = loaded
    user_id = user["user_id"]
    role = user["role"]
    code = user["school"]
    while True:
        print()
        print("SCHOOL MENU (school " + code + ", " + district + ")")
        print("  1. School report (Module A)   2. Student dropout check (Module B)   3. Logout")
        choice = input("Enter choice (1/2/3): ").strip()

        if choice == "1":
            part = school_part(district, data, selected, skipped, optional, code)
            status = "Not checked"
            if part is not None:
                school, module_a, text = part
                save_report(text, "report_" + code + ".txt")
                status = "Success"
            user_access.write_log(LOG_FILE, user_id, role, "Module A", "School Details",
                                  district + " school " + code, status)

        elif choice == "2":
            student_check(user, district, data, selected, optional, code, weights)

        elif choice == "3":
            user_access.write_log(LOG_FILE, user_id, role, "Logout", "Logout", "logout", "Success")
            print("Logged out:", user_id)
            return
        else:
            print("  Please enter 1, 2 or 3")


# ======================================================================
#   main program
# ======================================================================

def start_session(user, users, weights):
    """After login: open the right district and the menu of the user's role."""
    print()
    print("Welcome " + user["user_id"] + " (" + user["designation"] + ", role " + user["role"] + ")")
    allowed = allowed_districts(user)
    if len(allowed) == 0:
        return
    if len(allowed) == 1:
        district = allowed[0]
        print("District:", district)
    else:
        district = ask_district(allowed)

    loaded = load_data(district)
    if loaded is None:
        return
    if user["role"] == "ADMIN":
        admin_menu(user, users, district, loaded, weights)
    elif user["role"] == "OFFICIAL":
        official_menu(user, district, loaded)
    elif user["role"] == "CLUSTER":
        cluster_menu(user, district, loaded, weights)
    else:
        school_menu(user, district, loaded, weights)


def main():
    """Shows the login, then the menu of the user's role. Asks to login again after logout."""
    print(LINE)
    print("ShikshaPraharin - RTE School Checker and Dropout Early Warning System")
    print("Team def PyTrio() | UDISE+ " + YEAR)
    print(LINE)

    # read user data
    users = user_access.load_users(USERS_FILE)
    if users is None or len(users) == 0:
        print("Cannot start: the list of approved users (users.csv) is missing or empty.")
        return

    weights = None
    if MODULE_B_READY:
        weights = data_loader.load_weights(WEIGHTS_FILE, risk_score.DEFAULT_WEIGHTS)

    while True:
        print()
        print("LOGIN (only pre-approved users)")
        user = user_access.login(users, LOG_FILE)
        if user is not None:
            start_session(user, users, weights)
        again = ask_yes_no("Do you want to login again? (y/n): ")
        if again == "n":
            print("Thank you for using ShikshaPraharin.")
            break


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nProgram stopped by user.")
    except EOFError:
        print("\nNo more input. Program stopped.")
