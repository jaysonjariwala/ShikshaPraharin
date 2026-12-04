ShikshaPraharin - RTE School Checker and Dropout Early Warning System
Team def PyTrio() - Jayson J. Jariwala, Devika Byju, M Amal Raj
M26CS0.301 Computer Problem Solving - Final submission code (Dec 2026)

HOW TO RUN
1. Open the ShikshaPraharin folder in VS Code (Python 3.x, no extra install needed).
2. Run def_PyTrio_final_submission_code.py
3. Login with a user from users.csv (for now the password is the same as the user ID).
   Examples:  admin                 (Admin / Data Manager - full access)
              moe_central           (Ministry of Education - all districts)
              state_kerala          (State - Kannur and Kollam)
              deo_kollam            (District officer - Kollam only)
              crc1_kollam           (Cluster coordinator - Kollam, with student check)
              7126882               (School account - school 7126882 only)
4. If the user can open more than one district (admin, central, state), type the district
   folder name (RANGAREDDY, SURAT, KANNUR or KOLLAM). Others get their district from users.csv.
5. Optional file: type the path, for example
      optional_data/2025-26/KOLLAM_optional_SYNTHETIC.csv
   or just press Enter to skip (then only the 16 core checks run, score out of 16).
   With the optional file the score is out of 18 (17_K kitchen shed, 18_M mid-day meal).
6. Use the menu of your role. After logout the program asks if you want to login again.

USERS (users.csv, 9,407 users, made by tools/make_users.py)
Order: admin, central, state, collector, DEO, BEO, cluster coordinators, then every school.
Columns: user_id, password, role, designation, state, district, school
         district = one district, districts joined with ; (KANNUR;KOLLAM), or ALL

ROLE      USERS                          CAN DO
ADMIN     admin                          all districts, check one school (Module A + students),
                                         district summary, data validation, view users,
                                         view activity log, change district
OFFICIAL  moe_central (all districts)    district summary and school summary (Module A),
          state_kerala, state_telangana, change district (if more than one district).
          state_gujarat                  No student level data.
          collector_<district>           A school of another district gives "Access denied".
          deo_<district>
          beo_<district>  (1 per district for now)
CLUSTER   crc1_<district>, crc2_<district>   district summary, school report (Module A) and
          (2 per district for now)           student dropout check (Module B) of any school
                                             in their district (school visits, teacher support,
                                             student monitoring)
SCHOOL    <pseudocode> (9,382 schools)   own school only: school report (Module A) and
                                         student dropout check (Module B, all or one student).
                                         One account per school (head teacher / teacher / SMC).
3 wrong login attempts -> the program says to contact the admin.
Only 8 schools have a (synthetic) student file, other schools get "No student file found".

ACTIVITY LOG
logs/activity_log.csv has one row for every login (success and failed), logout and search:
user_id, timestamp, module_accessed, search_type, query, role, status
search_type = Login, School Details, District-Level Details, Student-Level Details,
              Data Validation, User List, Activity Log, Change District, Logout
status      = Success, Failed (login), Denied (other district), Not found, Not checked,
              No data (no student file)
The log in this folder is from our test run on 2 Dec 2026.

FILES
def_PyTrio_final_submission_code.py  main file: login, menus of the 4 roles, report text, district summary,
                             data validation, save (MODULE_B_READY = True)
data_loader.py               reads csv files, selects government + aided schools with classes 1-8,
                             to_int() and to_float() (blank or wrong value does not crash the program)
rte_checks.py                Module A: 16 core checks + 2 optional checks (17_K, 18_M), mandatory rule,
                             score and colour. Old check 2 (single-teacher school) removed in the final
                             version, because check 1 already needs at least 2 teachers (RTE Schedule item 1)
                             mandatory: 6 girls' toilet, 7 boys' toilet, 8 drinking water, 9 ramp
                             (ramp is mandatory for every school, a CWSN child can join any time)
risk_score.py                Module B: 15 risk indicators (BPL family added in Report 3),
                             weighted risk score %, LOW / MEDIUM / HIGH
user_access.py               login, users.csv, activity log
users.csv                    9,407 pre-approved users (see USERS above)
weights.csv                  weights of Module B (can be changed, program uses default if file is missing)
tools/make_synthetic_data.py used to make the synthetic files below (not part of the program)
tools/make_users.py          makes users.csv from the prof1 files (not part of the program)

FOLDERS
data/2025-26/<DISTRICT>/          original UDISE+ 2025-26 csv files (not changed)
optional_data/2025-26/            SYNTHETIC optional files = original fac file + kitchen_shed + mdm_served
students/2025-26/<DISTRICT>/      SYNTHETIC student files students_<pseudocode>.csv (2 schools per district)
reports/                          output: report_<pseudocode>.txt, report_<pseudocode>_students.txt,
                                  district_summary_<DISTRICT>.txt, data_validation_<DISTRICT>.txt
logs/                             activity_log.csv

SYNTHETIC DATA
Synthetic = made-up data for testing, not real children or real schools.
UDISE+ does not share child level data, and it does not share kitchen shed and mid-day meal,
so these files were made by us only to test and show the program.
Report 3: column bpl added to the student files (1 = BPL family, 2 = not BPL, blank = not entered).
All other columns are the same as in Report 2.
Each student file has 2 wrong rows at the end (blank student_id, class 9) to test the skip rule.

DEMO SCHOOLS WITH STUDENT FILES
RANGAREDDY  1180555 (GREEN)   3532992 (RED Critical - no ramp)
SURAT       1019234 (GREEN)   1158274 (RED Critical - no working girls' and boys' toilet)
KANNUR      1038567 (GREEN)   3503985 (RED Critical - no ramp)
KOLLAM      1116922 (GREEN)   7126882 (RED Critical - no safe drinking water)
