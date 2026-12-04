# ShikshaPraharin web portal

A Streamlit dashboard for our M26CS0.301 project (team def PyTrio()). It uses the same Python files as the
terminal program (`data_loader.py`, `rte_checks.py`, `risk_score.py`, `user_access.py` and
`def_PyTrio_final_submission_code.py`), so the results are the same.

## What it shows

* Login with `users.csv` (3 attempts). The menu changes with the role:

| Role | Menu |
|---|---|
| ADMIN | Home, School report, District summary, Student dropout check, Data upload, Data validation, Users, Activity log |
| OFFICIAL (central, state, Collector, DEO, BEO) | Home, District summary, School report |
| CLUSTER (cluster coordinator) | Home, District summary, School report, Student dropout check |
| SCHOOL (user ID = pseudocode) | Home (own school), School report, Student dropout check |

* Home page: India map with the four project districts (Ranga Reddy, Surat, Kannur, Kollam). Bubble size =
  schools checked, colour = average compliance score. Click a district to see its colours.
* Every login, search and upload is written to `logs/activity_log.csv`, like the terminal program.

## Run on your computer

```
pip install -r requirements.txt
streamlit run streamlit_app.py
```

The browser opens at http://localhost:8501. Log in as `admin` / `admin`.

## users.csv (not in this repository)

The login needs `users.csv` (user ID, password, role, district). It is kept only on our computers and is in
`.gitignore`, so it is not uploaded to GitHub. Put `users.csv` in this folder before running the portal or the
terminal program. If it is missing, the login page says "Cannot start ... contact the admin".

## Data

The UDISE+ files are not in this repository. The admin uploads them on the **Data upload** page:

1. `data_for_web/udise_2025-26_four_districts.zip` (one folder per district with the UDISE+ csv files)
2. `data_for_web/optional_2025-26_four_districts_SYNTHETIC.csv` (kitchen shed, mid-day meal; synthetic)
3. `data_for_web/students_2025-26_SYNTHETIC.zip` (students_<pseudocode>.csv files; synthetic)

Uploaded files are saved in `web_data/` (ignored by git). If the `data/2025-26` folder of the terminal program is
next to the app, the portal also uses it without any upload.

## Map data

India outline (India point of view) and state boundaries: Natural Earth 1:10m (public domain), simplified.
District markers are at the district headquarters.

## Note

This is a first version for our course demo: the password is the same as the user ID. Do not put it on a public
server with real data.
