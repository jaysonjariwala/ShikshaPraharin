"""ShikshaPraharin web portal (Streamlit)
Same rules as our Python program: it uses data_loader.py, rte_checks.py, risk_score.py and user_access.py,
so the web results are the same as the terminal program.
Run:  streamlit run streamlit_app.py
"""
import contextlib
import csv
import io
import json
import os
import re
import shutil
import tempfile
import zipfile

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import data_loader
import rte_checks
import risk_score
import user_access
import def_PyTrio_final_submission_code as core      # report text functions (main() does not run on import)

# ---------- folders ----------
BASE = os.path.dirname(os.path.abspath(__file__))
YEAR = "2025-26"
WEB_DATA = os.path.join(BASE, "web_data")               # files uploaded in the portal (not on GitHub)
UDISE_WEB = os.path.join(WEB_DATA, "udise", YEAR)
STUDENT_WEB = os.path.join(WEB_DATA, "students", YEAR)
OPTIONAL_WEB = os.path.join(WEB_DATA, "optional", "optional_" + YEAR + ".csv")
UDISE_LOCAL = os.path.join(BASE, "data", YEAR)          # same folders as the terminal program
STUDENT_LOCAL = os.path.join(BASE, "students", YEAR)
USERS_FILE = os.path.join(BASE, "users.csv")
WEIGHTS_FILE = os.path.join(BASE, "weights.csv")
LOG_FILE = os.path.join(BASE, "logs", "activity_log.csv")
ASSETS = os.path.join(BASE, "assets")
LOGO = os.path.join(ASSETS, "logo.png")
LOGO_ICON = os.path.join(ASSETS, "logo_icon.png")
NEEDED = ["_prof1.csv", "_prof2.csv", "_fac.csv", "_tch.csv", "_enr1.csv", "_enr2.csv"]

# district name, state, latitude, longitude (district headquarters)
DISTRICTS = {
    "RANGAREDDY": ("Ranga Reddy", "Telangana", 17.25, 78.15),
    "SURAT": ("Surat", "Gujarat", 21.17, 72.83),
    "KANNUR": ("Kannur", "Kerala", 11.87, 75.37),
    "KOLLAM": ("Kollam", "Kerala", 8.89, 76.61),
}
COLOURS = {"GREEN": "#2E7D32", "YELLOW": "#F9A825", "RED": "#E53935",
           "RED (Critical)": "#8E0000", "NOT EVALUATED": "#9E9E9E"}
LEVEL_COLOURS = {"HIGH": "#C62828", "MEDIUM": "#F9A825", "LOW": "#2E7D32"}
STATUS_COLOURS = {"Pass": "#E8F5E9", "Fail": "#FFEBEE", "Not checked": "#F5F5F5"}
NAVY = "#1F3864"

PAGES = {
    "ADMIN": ["Home", "School report (Module A)", "District summary", "Student dropout check (Module B)",
              "Data upload", "Data validation", "Users", "Activity log"],
    "OFFICIAL": ["Home", "District summary", "School report (Module A)"],
    "CLUSTER": ["Home", "District summary", "School report (Module A)", "Student dropout check (Module B)"],
    "SCHOOL": ["Home", "School report (Module A)", "Student dropout check (Module B)"],
}
ICONS = {"Home": "🏠", "School report (Module A)": "🏫", "District summary": "📊",
         "Student dropout check (Module B)": "🧒", "Data upload": "⬆️", "Data validation": "🔎",
         "Users": "👥", "Activity log": "📝"}

st.set_page_config(page_title="ShikshaPraharin", layout="wide",
                   page_icon=LOGO_ICON if os.path.isfile(LOGO_ICON) else "🛡️")

st.markdown("""
<style>
.block-container {padding-top: 1.6rem;}
.sp-banner {background: linear-gradient(90deg, #1F3864 0%, #2E5597 100%); color: white; padding: 18px 24px;
            border-radius: 12px; margin-bottom: 14px;}
.sp-banner h1 {color: white; margin: 0; font-size: 1.9rem;}
.sp-banner p {color: #DDE6F5; margin: 4px 0 0 0;}
.sp-card {background: #F4F7FB; border: 1px solid #DCE3EE; border-radius: 12px; padding: 14px 16px; height: 100%;}
.sp-kpi {font-size: 1.8rem !important; font-weight: 700; color: #1F3864; margin: 0; line-height: 1.2;}
.sp-kpi-label {font-size: 0.85rem; color: #5A6B85; margin: 0;}
.sp-badge {display: inline-block; padding: 3px 12px; border-radius: 14px; color: white; font-weight: 600;}
.sp-small {font-size: 0.85rem; color: #5A6B85;}
</style>
""", unsafe_allow_html=True)


def show_logo(width):
    if os.path.isfile(LOGO):
        st.image(LOGO, width=width)


# =====================================================================
# data helpers
# =====================================================================
def quiet(function, *args):
    """runs one of our program functions without its print() messages"""
    with contextlib.redirect_stdout(io.StringIO()):
        return function(*args)


def udise_root():
    """uploaded data first, then the data folder of the terminal program"""
    for root in (UDISE_WEB, UDISE_LOCAL):
        if os.path.isdir(root) and district_folders(root):
            return root
    return None


def district_folders(root):
    names = []
    for name in sorted(os.listdir(root)):
        folder = os.path.join(root, name)
        if os.path.isdir(folder) and data_loader.find_file(folder, "_prof1.csv"):
            names.append(name.upper())
    return names


def stamp(path):
    """changes when a file in the folder changes, so the cache is made again after an upload"""
    total = 0
    if path and os.path.exists(path):
        for folder, _, files in os.walk(path):
            for f in files:
                total += int(os.path.getmtime(os.path.join(folder, f)))
        if os.path.isfile(path):
            total = int(os.path.getmtime(path))
    return total


def optional_path():
    return OPTIONAL_WEB if os.path.isfile(OPTIONAL_WEB) else None


@st.cache_data(show_spinner=False)
def load_district(folder, _stamp):
    data = quiet(data_loader.load_district, folder)
    if data is None:
        return None
    selected, skipped = data_loader.select_schools(data)
    return {"data": data, "selected": selected, "skipped": skipped}


@st.cache_data(show_spinner=False)
def load_optional(path, _stamp):
    if path is None:
        return None
    return quiet(data_loader.load_optional_file, path)


@st.cache_data(show_spinner=False)
def district_results(folder, _stamp, opt_path, _opt_stamp):
    """Module A for every selected school of one district (same as the district summary)."""
    loaded = load_district(folder, _stamp)
    if loaded is None:
        return None
    data = loaded["data"]
    optional = load_optional(opt_path, _opt_stamp)
    rows, fails, applied, not_checked, critical = [], {}, {}, {}, {}
    for code in loaded["selected"]:
        school = data_loader.get_school(data, code, optional)
        res = rte_checks.run_module_a(school)
        p1 = school["prof1"]
        rows.append({"pseudocode": code, "block": p1.get("block", ""),
                     "classes": p1.get("lowclass", "") + "-" + p1.get("highclass", ""),
                     "management": p1.get("managment", ""),
                     "children 1-8": data_loader.children_1_to_8(school["enrol"]),
                     "teachers 1-8": data_loader.teachers_1_to_8(school["tch"]),
                     "score %": res["score"], "colour": res["colour"],
                     "checked": res["applied"], "passed": res["passed"],
                     "mandatory failed": ", ".join(res["mandatory_failed"]),
                     "gaps": len(res["gaps"])})
        for number, name, status, reason, mandatory in res["results"]:
            if status == "Fail":
                fails[name] = fails.get(name, 0) + 1
            if status == "Not checked":
                not_checked[name] = not_checked.get(name, 0) + 1
            else:
                applied[name] = applied.get(name, 0) + 1
        for name in res["mandatory_failed"]:
            critical[name] = critical.get(name, 0) + 1
        if res["zero_teacher"]:
            critical["Zero teachers with children"] = critical.get("Zero teachers with children", 0) + 1
    return {"schools": pd.DataFrame(rows), "fails": fails, "applied": applied, "not_checked": not_checked,
            "critical": critical, "skipped": loaded["skipped"],
            "total_checks": rte_checks.TOTAL_WITH_OPTIONAL if optional is not None else rte_checks.TOTAL_CORE_CHECKS}


def folder_of(district):
    root = udise_root()
    if root is None:
        return None
    for name in os.listdir(root):
        if name.upper() == district:
            return os.path.join(root, name)
    return None


def get_results(district):
    folder = folder_of(district)
    if folder is None:
        return None
    opt = optional_path() if st.session_state.get("use_optional") else None
    return district_results(folder, stamp(folder), opt, stamp(opt))


def get_loaded(district):
    folder = folder_of(district)
    return None if folder is None else load_district(folder, stamp(folder))


def current_optional():
    opt = optional_path() if st.session_state.get("use_optional") else None
    return load_optional(opt, stamp(opt))


def student_file(code):
    for root in (STUDENT_WEB, STUDENT_LOCAL):
        if os.path.isdir(root):
            for folder, _, files in os.walk(root):
                if "students_" + code + ".csv" in files:
                    return os.path.join(folder, "students_" + code + ".csv")
    return None


def student_schools():
    codes = set()
    for root in (STUDENT_WEB, STUDENT_LOCAL):
        if os.path.isdir(root):
            for folder, _, files in os.walk(root):
                for f in files:
                    m = re.fullmatch(r"students_(\w+)\.csv", f)
                    if m:
                        codes.add(m.group(1))
    return sorted(codes)


@st.cache_data(show_spinner=False)
def load_users(_stamp):
    return quiet(user_access.load_users, USERS_FILE)


def write_log(user_id, role, module, search_type, query, status):
    """same log file as the terminal program. If the last row has no line end
    (for example after the file was saved in Excel), add it first so two rows are not joined."""
    try:
        if os.path.isfile(LOG_FILE) and os.path.getsize(LOG_FILE) > 0:
            with open(LOG_FILE, "rb") as f:
                f.seek(-1, os.SEEK_END)
                last = f.read(1)
            if last not in (b"\n", b"\r"):
                with open(LOG_FILE, "a", newline="", encoding="utf-8") as f:
                    f.write("\r\n")
    except OSError:
        pass
    user_access.write_log(LOG_FILE, user_id, role, "Web: " + module, search_type, query, status)


def log(module, search_type, query, status):
    user = st.session_state.get("user") or {}
    write_log(user.get("user_id", "-"), user.get("role", "-"), module, search_type, query, status)


def allowed_districts(user):
    available = district_folders(udise_root()) if udise_root() else []
    if user["role"] == "ADMIN" or "ALL" in user["districts"]:
        return available
    return [d for d in available if d in user["districts"]]


def nice(district):
    return DISTRICTS.get(district, (district.title(),))[0]


def badge(colour):
    return f'<span class="sp-badge" style="background:{COLOURS.get(colour, "#607D8B")}">{colour}</span>'


def kpi(col, value, label):
    col.markdown(f'<div class="sp-card"><div class="sp-kpi">{value}</div><div class="sp-kpi-label">{label}</div></div>',
                 unsafe_allow_html=True)


def find_school(code, user):
    """returns (district, message). message is None when the user may open the school."""
    code = code.strip()
    where = None
    for district in (district_folders(udise_root()) if udise_root() else []):
        loaded = get_loaded(district)
        if loaded and code in loaded["data"]["prof1"]:
            where = district
            break
    if user["role"] == "SCHOOL" and code != user["school"]:
        return None, "Access denied: a school account can open only its own school (" + user["school"] + ")."
    if where is None:
        return None, "School " + code + " was not found in the uploaded UDISE+ files."
    if where not in allowed_districts(user):
        return None, "Access denied: school " + code + " is not in " + ", ".join(allowed_districts(user)) + "."
    loaded = get_loaded(where)
    skipped = dict(loaded["skipped"])
    if code in skipped:
        return where, "School " + code + " is skipped in Module A: " + skipped[code]
    if code not in loaded["selected"]:
        return where, "This school is not checked: we check only government and aided schools with classes 1-8."
    return where, None


# =====================================================================
# India map
# =====================================================================
@st.cache_data(show_spinner=False)
def geo():
    with open(os.path.join(ASSETS, "india_outline.geojson"), encoding="utf-8") as f:
        outline = json.load(f)
    with open(os.path.join(ASSETS, "india_states.geojson"), encoding="utf-8") as f:
        states = json.load(f)
    return outline, states


def rings(geometry):
    """outer rings of a Polygon or MultiPolygon as lists of (lon, lat)"""
    if geometry["type"] == "Polygon":
        return [geometry["coordinates"][0]]
    return [poly[0] for poly in geometry["coordinates"]]


def polygon_trace(geometry, fill, line, width, name, hover):
    xs, ys = [], []
    for ring in rings(geometry):
        xs += [p[0] for p in ring] + [None]
        ys += [p[1] for p in ring] + [None]
    return go.Scatter(x=xs, y=ys, mode="lines", fill="toself", fillcolor=fill, line=dict(color=line, width=width),
                      hoveron="fills", hoverinfo="text" if hover else "skip", text=name, name=name,
                      showlegend=False)


def india_map(stats, mine, height=560):
    """India map drawn from the geojson files (works offline, no map server needed).
    stats: district -> dict(checked, green, critical, avg) ; mine: districts the user can open"""
    outline, states = geo()
    project_states = {DISTRICTS[d][1] for d in DISTRICTS}
    fig = go.Figure()
    for f in outline["features"]:
        fig.add_trace(polygon_trace(f["geometry"], "#EEF2F7", "#7D8BA1", 1.4, "India", False))
    for f in states["features"]:
        name = f["id"]
        highlight = name in project_states
        fig.add_trace(polygon_trace(f["geometry"], "#C9DBF2" if highlight else "rgba(0,0,0,0)",
                                    "#8EA6C8" if highlight else "#C3CCD9", 0.8, name, highlight))
    # districts with results (colour = average score) and the other project districts (grey)
    groups = {"data": [d for d in DISTRICTS if stats.get(d)], "other": [d for d in DISTRICTS if not stats.get(d)]}
    for group, names in groups.items():
        if not names:
            continue
        text, size, colour = [], [], []
        for d in names:
            name, state, _, _ = DISTRICTS[d]
            s = stats.get(d)
            if s:
                size.append(20 + s["checked"] / 60)
                colour.append(s["avg"])
                text.append(f"<b>{name}</b> ({state})<br>Schools checked: {s['checked']:,}<br>"
                            f"Green: {s['green']:.1f}%<br>RED (Critical): {s['critical']:.1f}%<br>"
                            f"Average score: {s['avg']:.1f}%<br><i>click to open</i>")
            else:
                size.append(16)
                text.append(f"<b>{name}</b> ({state})<br>project district")
        if group == "data":
            marker = dict(size=size, color=colour, cmin=70, cmax=90, opacity=0.95,
                          colorscale=[[0, "#C62828"], [0.5, "#F9A825"], [1, "#2E7D32"]],
                          line=dict(width=[4 if d in mine else 1.5 for d in names], color=NAVY),
                          colorbar=dict(title="Avg score %", thickness=12, len=0.5, x=1.0))
        else:
            marker = dict(size=size, color="#E8792B" if not groups["data"] else "#B0BAC9", opacity=0.95,
                          line=dict(width=1.5, color=NAVY))
        fig.add_trace(go.Scatter(x=[DISTRICTS[d][3] for d in names], y=[DISTRICTS[d][2] for d in names],
                                 customdata=names, hovertext=text, hoverinfo="text",
                                 text=["<b>" + DISTRICTS[d][0] + "</b>" for d in names],
                                 mode="markers+text", textposition="middle right",
                                 textfont=dict(size=14, color=NAVY), marker=marker, showlegend=False))
    fig.update_xaxes(visible=False, range=[67.5, 98.5], fixedrange=True)
    fig.update_yaxes(visible=False, range=[6.0, 37.8], scaleanchor="x", scaleratio=1.08, fixedrange=True)
    fig.update_layout(height=height, margin=dict(l=0, r=0, t=0, b=0), paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", dragmode=False, clickmode="event+select", hovermode="closest")
    return fig


def district_stats(district):
    r = get_results(district)
    if r is None or r["schools"].empty:
        return None
    df = r["schools"]
    n = len(df)
    return {"checked": n, "green": 100 * (df["colour"] == "GREEN").sum() / n,
            "critical": 100 * (df["colour"] == "RED (Critical)").sum() / n, "avg": df["score %"].mean(), "df": df}


# =====================================================================
# login
# =====================================================================
def login_page():
    show_logo(560)
    st.markdown('<div class="sp-banner"><p style="color:white;font-size:1.05rem;margin:0">'
                'RTE School Checker (Article 21A) and Dropout Early Warning System (Article 51A(k)) | '
                'UDISE+ ' + YEAR + ' | Team def PyTrio(), M26CS0.301</p></div>', unsafe_allow_html=True)
    left, right = st.columns([3, 2], gap="large")
    with left:
        st.plotly_chart(india_map({}, set(DISTRICTS), height=470), width="stretch",
                        config={"displayModeBar": False}, key="login_map")
        st.caption("Our four project districts: Ranga Reddy (Telangana), Surat (Gujarat), Kannur and Kollam (Kerala).")
    with right:
        st.subheader("Login")
        users = load_users(stamp(USERS_FILE))
        if users is None:
            st.error("Cannot start: the list of approved users (users.csv) is missing or empty. "
                     "Please contact the admin (Data Manager).")
            return
        attempts = st.session_state.get("attempts", 0)
        if attempts >= user_access.MAX_ATTEMPTS:
            st.error("Too many wrong attempts. Please contact the admin (Data Manager).")
            if st.button("Try again"):
                st.session_state["attempts"] = 0
                st.rerun()
            return
        with st.form("login"):
            user_id = st.text_input("User ID")
            password = st.text_input("Password", type="password")
            ok = st.form_submit_button("Login", width="stretch", type="primary")
        if ok:
            user_id, password = user_id.strip(), password.strip()
            if user_id == "" or password == "":
                st.session_state["attempts"] = attempts + 1
                st.warning("User ID and password cannot be blank. Attempts left: " +
                           str(user_access.MAX_ATTEMPTS - attempts - 1))
            elif user_id in users and users[user_id]["password"] == password:
                st.session_state["user"] = users[user_id]
                st.session_state["attempts"] = 0
                st.session_state["use_optional"] = False
                log("Login", "Login", "login successful", "Success")
                st.rerun()
            else:
                st.session_state["attempts"] = attempts + 1
                write_log(user_id or "-", "-", "Login", "Login", "wrong user id or password", "Failed")
                st.error("Login failed: user ID or password is wrong. Attempts left: " +
                         str(user_access.MAX_ATTEMPTS - attempts - 1))
            if st.session_state["attempts"] >= user_access.MAX_ATTEMPTS:
                st.error("Too many wrong attempts. Please contact the admin (Data Manager).")
        st.markdown('<p class="sp-small">For your user ID and password, please contact the admin '
                    '(Data Manager).</p>', unsafe_allow_html=True)


# =====================================================================
# pages
# =====================================================================
def no_data_box(user):
    st.warning("No UDISE+ data is available yet.")
    if user["role"] == "ADMIN":
        st.info("Go to **Data upload** and upload the UDISE+ zip (data_for_web/udise_2025-26_four_districts.zip).")
    else:
        st.info("Please ask the admin (Data Manager) to upload the UDISE+ files.")


def page_home(user):
    mine = allowed_districts(user)
    st.markdown('<div class="sp-banner"><h1>Welcome, ' + user["user_id"] + '</h1><p>' + user["designation"] +
                ' | role ' + user["role"] + ' | districts: ' + (", ".join(nice(d) for d in mine) or "-") +
                '</p></div>', unsafe_allow_html=True)
    if udise_root() is None:
        no_data_box(user)
        st.plotly_chart(india_map({}, set(), 520), width="stretch", config={"displayModeBar": False})
        return
    with st.spinner("Checking the schools of your districts (first time takes a few seconds)..."):
        stats = {d: district_stats(d) for d in mine}
    stats = {d: s for d, s in stats.items() if s}

    if user["role"] == "SCHOOL":
        code = user["school"]
        district, msg = find_school(code, user)
        c1, c2 = st.columns([2, 3], gap="large")
        with c1:
            st.subheader("My school: " + code)
            if msg:
                st.info(msg)
            else:
                row = stats[district]["df"].set_index("pseudocode").loc[code]
                st.markdown(badge(row["colour"]), unsafe_allow_html=True)
                a, b = st.columns(2)
                kpi(a, f"{row['score %']}%", "Compliance score")
                kpi(b, f"{int(row['passed'])} / {int(row['checked'])}", "Checks passed")
                st.write("")
                a, b = st.columns(2)
                kpi(a, int(row["children 1-8"]), "Children, classes 1-8")
                kpi(b, int(row["teachers 1-8"]), "Teachers, classes 1-8")
                if row["mandatory failed"]:
                    st.error("Mandatory check failed: " + row["mandatory failed"])
                st.caption("Open **School report** for all checks and **Student dropout check** for your students.")
        with c2:
            st.plotly_chart(india_map(stats, {district} if district else set(), 520), width="stretch",
                            config={"displayModeBar": False})
        return

    df_all = pd.concat([s["df"] for s in stats.values()]) if stats else pd.DataFrame()
    if not df_all.empty:
        n = len(df_all)
        cols = st.columns(5)
        kpi(cols[0], f"{n:,}", "Schools checked")
        kpi(cols[1], f"{100 * (df_all['colour'] == 'GREEN').sum() / n:.1f}%", "Green")
        kpi(cols[2], f"{100 * (df_all['colour'] == 'YELLOW').sum() / n:.1f}%", "Yellow")
        kpi(cols[3], f"{100 * (df_all['colour'] == 'RED (Critical)').sum() / n:.1f}%", "RED (Critical)")
        kpi(cols[4], f"{df_all['score %'].mean():.1f}%", "Average compliance score")
        st.caption("Scores out of " + (str(rte_checks.TOTAL_WITH_OPTIONAL) + " (optional file used)"
                                       if st.session_state.get("use_optional") else
                                       str(rte_checks.TOTAL_CORE_CHECKS) + " core checks"))
    left, right = st.columns([3, 2], gap="large")
    with left:
        st.subheader("Project districts on the map")
        event = st.plotly_chart(india_map(stats, set(mine)), width="stretch", key="home_map",
                                on_select="rerun", selection_mode="points", config={"displayModeBar": False})
        st.caption("Bubble size = schools checked, colour = average score. Click a district to see it on the right.")
    clicked = None
    try:
        for p in event.selection.points:
            if p.get("customdata") in DISTRICTS:
                clicked = p["customdata"]
    except AttributeError:
        pass
    with right:
        options = [d for d in mine if d in stats]
        if not options:
            st.info("No district data for your account.")
            return
        default = options.index(clicked) if clicked in options else 0
        district = st.selectbox("District", options, index=default, format_func=nice)
        s = stats[district]
        df = s["df"]
        st.markdown(f"**{nice(district)}** ({DISTRICTS.get(district, ('', ''))[1]}): {len(df):,} schools checked, "
                    f"average score **{s['avg']:.1f}%**")
        counts = df["colour"].value_counts()
        order = [c for c in COLOURS if c in counts]
        total = int(counts.sum())
        fig = go.Figure(go.Pie(labels=order, values=[int(counts[c]) for c in order], hole=0.55, sort=False,
                               marker=dict(colors=[COLOURS[c] for c in order]), textinfo="text",
                               text=[f"{100 * counts[c] / total:.1f}%" if counts[c] / total >= 0.02 else ""
                                     for c in order]))
        fig.update_layout(height=300, margin=dict(l=0, r=0, t=10, b=0), legend=dict(orientation="h"))
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        r = get_results(district)
        if r["critical"]:
            st.markdown("**RED (Critical) because of:**")
            for name, c in sorted(r["critical"].items(), key=lambda x: -x[1]):
                st.markdown(f"- {name}: {c}")

    if len(stats) > 1:
        st.subheader("Compare districts")
        fig = go.Figure()
        for colour in COLOURS:
            fig.add_trace(go.Bar(name=colour, orientation="h", marker_color=COLOURS[colour],
                                 y=[nice(d) for d in stats],
                                 x=[100 * (stats[d]["df"]["colour"] == colour).sum() / stats[d]["checked"]
                                    for d in stats]))
        fig.update_layout(barmode="stack", height=60 + 55 * len(stats), xaxis_title="% of checked schools",
                          margin=dict(l=0, r=0, t=10, b=0), legend=dict(orientation="h", y=-0.35))
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


def page_school(user):
    st.header("🏫 School report (Module A: RTE School Checker)")
    if udise_root() is None:
        return no_data_box(user)
    if user["role"] == "SCHOOL":
        code = user["school"]
        st.write("School (pseudocode): **" + code + "**")
    else:
        code = st.text_input("School pseudocode", placeholder="for example 3532992").strip()
        if not code:
            st.caption("Demo schools: 1180555, 3532992 (Ranga Reddy); 1019234, 1158274 (Surat); "
                       "1038567, 3503985 (Kannur); 1116922, 7126882 (Kollam).")
            return
    district, msg = find_school(code, user)
    if msg:
        status = "Denied" if msg.startswith("Access denied") else "Not checked"
        log("Module A", "School report", code, status)
        (st.error if status == "Denied" else st.warning)(msg)
        return
    loaded = get_loaded(district)
    school = data_loader.get_school(loaded["data"], code, current_optional())
    res = rte_checks.run_module_a(school)
    log("Module A", "School report", code, "Success")
    p1 = school["prof1"]
    st.markdown(f"District **{p1['district']}** | Block **{p1['block']}** | Classes {p1['lowclass']} to "
                f"{p1['highclass']} | Management code {p1['managment']}")
    c1, c2, c3, c4 = st.columns(4)
    kpi(c1, f"{res['score']}%", "Compliance score")
    kpi(c2, f"{res['passed']} / {res['applied']}", "Checks passed / applied")
    kpi(c3, data_loader.children_1_to_8(school["enrol"]), "Children, classes 1-8")
    kpi(c4, data_loader.teachers_1_to_8(school["tch"]), "Teachers, classes 1-8")
    st.markdown("Colour: " + badge(res["colour"]) +
                (" &nbsp; (optional file used, out of 18)" if res["total_checks"] == rte_checks.TOTAL_WITH_OPTIONAL
                 else " &nbsp; (out of 16 core checks)"), unsafe_allow_html=True)
    if res["zero_teacher"]:
        st.error("CRITICAL: children are enrolled in classes 1-8 but there is no teacher.")
    if res["mandatory_failed"]:
        st.error("Mandatory checks failed: " + ", ".join(res["mandatory_failed"]))
    rows = [{"No.": str(n), "Check": name + (" (M)" if m else ""), "Result": s, "Reason": r}
            for n, name, s, r, m in res["results"]]
    rows += [{"No.": c, "Check": name + " (optional)", "Result": s, "Reason": r}
             for c, name, s, r in res["optional_results"]]
    table = pd.DataFrame(rows)
    st.dataframe(table.style.apply(lambda row: [f"background-color: {STATUS_COLOURS.get(row['Result'], '')}"]
                                   * len(row), axis=1), width="stretch", hide_index=True,
                 height=38 * (len(rows) + 1))
    st.caption("(M) = mandatory check. If a mandatory check fails, the school is RED (Critical).")
    if res["gaps"]:
        st.subheader("Gaps (" + str(len(res["gaps"])) + ")")
        for gap in res["gaps"]:
            st.markdown("- " + gap)
        st.info(core.NEXT_STEPS.replace("\n", " "))
    else:
        st.success("Gaps: none. The school meets all the checks that could be applied.")
    st.download_button("Download report (.txt)", core.module_a_report(school, res),
                       file_name="report_" + code + ".txt")


def page_district(user):
    st.header("📊 District summary (Module A)")
    if udise_root() is None:
        return no_data_box(user)
    mine = allowed_districts(user)
    if not mine:
        st.warning("No data for your district.")
        return
    district = st.selectbox("District", mine, format_func=nice)
    with st.spinner("Checking all schools of " + nice(district) + "..."):
        r = get_results(district)
    log("Module A", "District summary", district, "Success")
    df = r["schools"]
    n = len(df)
    c = st.columns(5)
    kpi(c[0], f"{n:,}", "Schools checked")
    kpi(c[1], f"{len(r['skipped'])}", "Skipped (with reason)")
    kpi(c[2], f"{100 * (df['colour'] == 'GREEN').sum() / n:.1f}%", "Green")
    kpi(c[3], f"{100 * (df['colour'] == 'RED (Critical)').sum() / n:.1f}%", "RED (Critical)")
    kpi(c[4], f"{df['score %'].mean():.1f}%", "Average compliance score")
    st.caption("Out of " + str(r["total_checks"]) + " checks. Average = sum of the scores of all checked "
               "schools / number of checked schools.")
    left, right = st.columns(2, gap="large")
    with left:
        counts = df["colour"].value_counts()
        order = [x for x in COLOURS if x in counts]
        fig = go.Figure(go.Bar(x=order, y=[int(counts[x]) for x in order],
                               marker_color=[COLOURS[x] for x in order], text=[int(counts[x]) for x in order]))
        fig.update_layout(title="Schools by colour", height=340, margin=dict(l=0, r=0, t=40, b=0))
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    with right:
        top = sorted(r["fails"].items(), key=lambda x: -x[1] / max(r["applied"].get(x[0], 1), 1))[:8]
        fig = go.Figure(go.Bar(orientation="h", y=[t[0] for t in top][::-1],
                               x=[round(100 * t[1] / r["applied"][t[0]], 1) for t in top][::-1],
                               marker_color=NAVY,
                               text=[f"{100 * t[1] / r['applied'][t[0]]:.1f}% ({t[1]:,})" for t in top][::-1]))
        fig.update_layout(title="Most common gaps (% of schools where the check applies)", height=340,
                          margin=dict(l=0, r=0, t=40, b=0))
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    if r["critical"]:
        st.markdown("**RED (Critical) because of** (a school can have more than one reason): " +
                    ", ".join(f"{k} {v}" for k, v in sorted(r["critical"].items(), key=lambda x: -x[1])))
    st.subheader("Schools")
    f1, f2, f3 = st.columns([2, 2, 1])
    pick = f1.multiselect("Colour", list(COLOURS), default=[])
    blocks = f2.multiselect("Block", sorted(df["block"].unique()), default=[])
    search = f3.text_input("Pseudocode contains")
    view = df
    if pick:
        view = view[view["colour"].isin(pick)]
    if blocks:
        view = view[view["block"].isin(blocks)]
    if search:
        view = view[view["pseudocode"].str.contains(search.strip())]
    st.dataframe(view.sort_values("score %"), width="stretch", hide_index=True, height=360)
    st.download_button("Download school list (.csv)", view.to_csv(index=False),
                       file_name="district_summary_" + district + ".csv")
    with st.expander("Skipped schools with reason (" + str(len(r["skipped"])) + ")"):
        st.dataframe(pd.DataFrame(r["skipped"], columns=["pseudocode", "reason"]), hide_index=True,
                     width="stretch")
    loaded = get_loaded(district)
    text = quiet(core.district_summary, district, loaded["data"], loaded["selected"], loaded["skipped"],
                 current_optional())
    st.download_button("Download district summary (.txt)", text, file_name="district_summary_" + district + ".txt")


def page_students(user):
    st.header("🧒 Student dropout check (Module B: Dropout Early Warning)")
    if udise_root() is None:
        return no_data_box(user)
    if user["role"] == "SCHOOL":
        code = user["school"]
        st.write("School (pseudocode): **" + code + "**")
    else:
        mine = allowed_districts(user)
        choices = []
        for c in student_schools():
            d, m = find_school(c, user)
            if m is None and d in mine:
                choices.append(c)
        code = st.selectbox("School with a student file", [""] + choices,
                            format_func=lambda c: "choose a school" if c == "" else c)
        other = st.text_input("or type a school pseudocode").strip()
        code = other or code
        if not code:
            return
    district, msg = find_school(code, user)
    if msg:
        status = "Denied" if msg.startswith("Access denied") else "Not checked"
        log("Module B", "Student check", code, status)
        (st.error if status == "Denied" else st.warning)(msg)
        return
    path = student_file(code)
    if path is None:
        log("Module B", "Student check", code, "No data")
        st.warning("No student file found for this school (students_" + code + ".csv)")
        return
    loaded = get_loaded(district)
    school = data_loader.get_school(loaded["data"], code, current_optional())
    module_a = rte_checks.run_module_a(school)
    weights = quiet(data_loader.load_weights, WEIGHTS_FILE, risk_score.DEFAULT_WEIGHTS)
    students = quiet(data_loader.load_students, path)
    results, skipped_rows = risk_score.run_module_b(students, school, module_a, weights)
    log("Module B", "Student check", code, "Success")
    with st.expander("School context (UDISE+, not scored)", expanded=False):
        for item in risk_score.school_context(school, module_a):
            st.markdown("- [U] " + item)
        st.caption("[U] UDISE+ school data, [D] derived (UDISE+ + school register), "
                   "[S] entered at school by teacher or SMC (not verified by UDISE+)")
    levels = pd.Series([r["level"] for r in results]).value_counts()
    c = st.columns(5)
    kpi(c[0], len(results), "Students checked")
    kpi(c[1], int(levels.get("HIGH", 0)), "HIGH risk")
    kpi(c[2], int(levels.get("MEDIUM", 0)), "MEDIUM risk")
    kpi(c[3], int(levels.get("LOW", 0)), "LOW risk")
    kpi(c[4], len(skipped_rows), "Rows skipped")
    st.caption("Risk score % = weights found / weights that apply to the child x 100. LOW up to 15%, MEDIUM up to "
               "30%, HIGH above 30%; attendance below 50% is always HIGH. Student data here is synthetic.")
    if skipped_rows:
        with st.expander("Rows skipped (" + str(len(skipped_rows)) + ")"):
            for s in skipped_rows:
                st.markdown("- " + s)
    table = pd.DataFrame([{"Student": r["id"], "Class": r["class"], "Gender": r["gender"], "Age": r["age"],
                           "Attendance %": r["attendance"], "Risk score %": r["score"], "Level": r["level"],
                           "Reasons": "; ".join(t for _, t, _ in r["reasons"])} for r in results])
    f1, f2 = st.columns([2, 1])
    pick = f1.multiselect("Level", ["HIGH", "MEDIUM", "LOW"], default=["HIGH", "MEDIUM", "LOW"])
    sid = f2.text_input("Student ID").strip()
    view = table[table["Level"].isin(pick)]
    if sid:
        view = view[view["Student"].str.upper() == sid.upper()]
        log("Module B", "One student", code + " " + sid, "Success" if len(view) else "Not found")
    styled = view.style.apply(lambda row: [f"color: {LEVEL_COLOURS[row['Level']]}; font-weight: 600"
                                           if col == "Level" else "" for col in row.index], axis=1)
    styled = styled.format({"Age": "{:.0f}", "Attendance %": "{:.1f}", "Risk score %": "{:.1f}"}, na_rep="-")
    st.dataframe(styled,
                 width="stretch", hide_index=True, height=380)
    ids = list(view["Student"])
    if ids:
        one = st.selectbox("See the reasons of one student", ids)
        r = next(x for x in results if x["id"] == one)
        st.markdown(f"**{r['id']}** | Class {r['class']} | {r['gender']} | Age {r['age']} | Attendance "
                    f"{r['attendance']}% &nbsp; <span class='sp-badge' style='background:{LEVEL_COLOURS[r['level']]}'>"
                    f"{r['level']} ({r['score']}%)</span>", unsafe_allow_html=True)
        if r["reasons"]:
            fig = go.Figure(go.Bar(orientation="h", y=[f"{tag} {t}" for tag, t, _ in r["reasons"]][::-1],
                                   x=[w for _, _, w in r["reasons"]][::-1], marker_color=NAVY,
                                   text=[f"+{core.show_number(w)}" for _, _, w in r["reasons"]][::-1]))
            fig.update_layout(height=60 + 34 * len(r["reasons"]), margin=dict(l=0, r=0, t=10, b=0),
                              xaxis_title="weight")
            st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        st.markdown(f"Weights found: **{core.show_number(r['found'])}** of **{core.show_number(r['applicable'])}** "
                    f"that apply to this child")
        if r["not_entered"]:
            st.caption("Not entered: " + ", ".join(r["not_entered"]))
        st.info("Suggested action: " + risk_score.SUGGESTED_ACTION[r["level"]])
    st.download_button("Download student report (.txt)",
                       core.module_b_report(school, module_a, results, skipped_rows, None),
                       file_name="report_" + code + "_students.txt")


# ---------------- admin pages ----------------
def safe_extract(upload, wanted):
    """extracts only csv files from the zip into a temp folder; keeps the parent folder name"""
    tmp = tempfile.mkdtemp()
    found = []
    with zipfile.ZipFile(upload) as z:
        for info in z.infolist():
            if info.is_dir() or not info.filename.lower().endswith(".csv"):
                continue
            parts = [p for p in info.filename.replace("\\", "/").split("/") if p not in ("", ".", "..")]
            if not parts or parts[0] == "__MACOSX" or not wanted(parts[-1]):
                continue
            parent = re.sub(r"[^A-Za-z0-9_]", "", parts[-2]) if len(parts) > 1 else "UPLOADED"
            out = os.path.join(tmp, parent.upper() or "UPLOADED", os.path.basename(parts[-1]))
            os.makedirs(os.path.dirname(out), exist_ok=True)
            with z.open(info) as src, open(out, "wb") as dst:
                shutil.copyfileobj(src, dst)
            found.append(out)
    return tmp, found


def save_udise_zip(upload):
    """keeps every district folder of the zip that has all the UDISE+ files. Returns (saved, not saved)"""
    tmp, _ = safe_extract(upload, lambda n: any(n.lower().endswith(e) for e in NEEDED + ["_safety.csv"]))
    done, bad = [], []
    for name in sorted(os.listdir(tmp)):
        folder = os.path.join(tmp, name)
        missing = [e for e in NEEDED if data_loader.find_file(folder, e) is None]
        if missing:
            bad.append(name + " (missing " + ", ".join(missing) + ")")
            continue
        target = os.path.join(UDISE_WEB, name)
        shutil.rmtree(target, ignore_errors=True)
        shutil.copytree(folder, target)
        done.append(name)
    shutil.rmtree(tmp, ignore_errors=True)
    return done, bad


def save_optional_csv(raw):
    """raw = bytes of the csv. Returns the number of schools, or None if a column is missing"""
    text = raw.decode("utf-8-sig", errors="replace")
    header = next(csv.reader(io.StringIO(text)), [])
    if not {"pseudocode", "kitchen_shed", "mdm_served"} <= set(h.strip() for h in header):
        return None
    os.makedirs(os.path.dirname(OPTIONAL_WEB), exist_ok=True)
    with open(OPTIONAL_WEB, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    return len(text.strip().splitlines()) - 1


def save_students_zip(upload):
    tmp, found = safe_extract(upload, lambda n: re.fullmatch(r"students_\w+\.csv", n) is not None)
    for path in found:
        target = os.path.join(STUDENT_WEB, os.path.basename(os.path.dirname(path)))
        os.makedirs(target, exist_ok=True)
        shutil.copy(path, target)
    shutil.rmtree(tmp, ignore_errors=True)
    return len(found)


def page_upload(user):
    st.header("⬆️ Data upload (admin)")
    st.caption("Files are saved on this computer or server in the web_data folder (not in the GitHub repository). "
               "Example files are in the data_for_web folder.")
    c1, c2, c3 = st.columns(3, gap="large")
    with c1:
        st.subheader("1. UDISE+ files (zip)")
        st.caption("One folder per district with the UDISE+ csv files (prof1, prof2, fac, tch, enr1, enr2).")
        up = st.file_uploader("UDISE+ zip, all districts", type="zip", key="udise_zip")
        if up and st.button("Upload UDISE+ zip", type="primary"):
            try:
                done, bad = save_udise_zip(up)
                st.cache_data.clear()
                if done:
                    st.success("Saved districts: " + ", ".join(done))
                    log("Data upload", "UDISE+ zip", ";".join(done), "Success")
                if bad:
                    st.error("Not saved: " + "; ".join(bad))
            except zipfile.BadZipFile:
                st.error("This is not a valid zip file.")
    with c2:
        st.subheader("2. Optional file (csv)")
        st.caption("Columns: pseudocode, kitchen_shed, mdm_served (1 = Yes, 2 = No). Synthetic for testing.")
        up = st.file_uploader("Optional school file", type="csv", key="opt_csv")
        if up and st.button("Upload optional file", type="primary"):
            count = save_optional_csv(up.getvalue())
            if count is None:
                st.error("The file must have the columns pseudocode, kitchen_shed and mdm_served.")
            else:
                st.cache_data.clear()
                st.success("Optional file saved (" + str(count) + " schools). Turn on "
                           "'Use optional file' in the sidebar to score out of 18.")
                log("Data upload", "Optional csv", up.name, "Success")
    with c3:
        st.subheader("3. Student files (zip)")
        st.caption("Files named students_<pseudocode>.csv, one per school (any folders inside the zip).")
        up = st.file_uploader("Student files zip", type="zip", key="stu_zip")
        if up and st.button("Upload student files", type="primary"):
            try:
                count = save_students_zip(up)
                st.success("Saved " + str(count) + " student files.")
                log("Data upload", "Student zip", str(count) + " files", "Success")
            except zipfile.BadZipFile:
                st.error("This is not a valid zip file.")
    st.divider()
    st.subheader("Data now in use")
    root = udise_root()
    st.write("UDISE+ folder: " + ("**uploaded files**" if root == UDISE_WEB else
                                  "**data folder of the program**" if root else "none"),
             "| districts:", ", ".join(district_folders(root)) if root else "-")
    st.write("Optional file: " + ("uploaded" if optional_path() else "none") +
             " | Student files: " + str(len(student_schools())))
    if os.path.isdir(WEB_DATA) and st.button("Remove all uploaded files"):
        shutil.rmtree(WEB_DATA, ignore_errors=True)
        st.cache_data.clear()
        log("Data upload", "Remove", "web_data", "Success")
        st.rerun()


def page_validation(user):
    st.header("🔎 Data validation (admin)")
    if udise_root() is None:
        return no_data_box(user)
    rows, missing = [], []
    for d in allowed_districts(user):
        r = get_results(d)
        reasons = {}
        for _, reason in r["skipped"]:
            reasons[reason] = reasons.get(reason, 0) + 1
        rows.append({"District": nice(d), "Checked": len(r["schools"]), "Skipped": len(r["skipped"]),
                     "Skip reasons": "; ".join(f"{k}: {v}" for k, v in reasons.items())})
        for name, c in r["not_checked"].items():
            missing.append({"District": nice(d), "Check": name, "Not checked (data missing / not applicable)": c})
    st.subheader("Schools checked and skipped")
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    st.subheader("Checks that could not be applied")
    st.dataframe(pd.DataFrame(missing), hide_index=True, width="stretch")
    st.subheader("Student files")
    out = []
    for code in student_schools():
        students = quiet(data_loader.load_students, student_file(code)) or []
        bad = sum(1 for s in students if s.get("student_id", "").strip() == "" or
                  data_loader.to_int(s.get("class", "")) not in range(1, 9))
        out.append({"File": "students_" + code + ".csv", "Rows": len(students), "Checked": len(students) - bad,
                    "Skipped": bad})
    st.dataframe(pd.DataFrame(out), hide_index=True, width="stretch")
    log("Admin", "Data validation", "all", "Success")


def page_users(user):
    st.header("👥 Users (users.csv)")
    users = load_users(stamp(USERS_FILE)) or {}
    roles = pd.Series([u["role"] for u in users.values()]).value_counts()
    c = st.columns(4)
    for i, role in enumerate(user_access.ROLES):
        kpi(c[i], int(roles.get(role, 0)), role)
    st.subheader("Officials, cluster coordinators and admin (password not shown)")
    rows = [{"user_id": u["user_id"], "role": u["role"], "designation": u["designation"], "state": u["state"],
             "districts": ";".join(u["districts"])} for u in users.values() if u["role"] != "SCHOOL"]
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    st.caption(f"{int(roles.get('SCHOOL', 0)):,} school accounts: user ID = pseudocode.")
    log("Admin", "View users", "-", "Success")


def page_log(user):
    st.header("📝 Activity log")
    if not os.path.isfile(LOG_FILE):
        st.info("The log is empty.")
        return
    rows, bad = [], 0
    with open(LOG_FILE, newline="", encoding="utf-8", errors="replace") as f:
        reader = csv.reader(f)
        header = next(reader, None)
        for row in reader:
            if len(row) == len(user_access.LOG_COLUMNS):
                rows.append(row)
            elif row:
                bad += 1
    df = pd.DataFrame(rows, columns=user_access.LOG_COLUMNS)
    if bad:
        st.caption(str(bad) + " line(s) of the log file could not be read (two rows joined in one line), "
                   "so they are not shown.")
    f1, f2 = st.columns(2)
    status = f1.multiselect("Status", sorted(df["status"].dropna().unique()))
    uid = f2.text_input("User ID")
    if status:
        df = df[df["status"].isin(status)]
    if uid:
        df = df[df["user_id"] == uid.strip()]
    st.dataframe(df.iloc[::-1], hide_index=True, width="stretch", height=480)
    st.download_button("Download log (.csv)", df.to_csv(index=False), file_name="activity_log.csv")


# =====================================================================
# main
# =====================================================================
def main():
    user = st.session_state.get("user")
    if user is None:
        login_page()
        return
    with st.sidebar:
        if os.path.isfile(LOGO_ICON):
            st.image(LOGO_ICON, width=56)
        st.markdown("### ShikshaPraharin")
        st.markdown(f"**{user['user_id']}**  \n{user['designation']}  \n"
                    f"<span class='sp-badge' style='background:{NAVY}'>{user['role']}</span>", unsafe_allow_html=True)
        page = st.radio("Menu", PAGES[user["role"]], format_func=lambda p: ICONS[p] + "  " + p)
        if optional_path():
            st.toggle("Use optional file (out of 18)", key="use_optional")
        st.divider()
        if st.button("Logout", width="stretch"):
            log("Logout", "Logout", "-", "Success")
            for k in ("user", "use_optional"):
                st.session_state.pop(k, None)
            st.rerun()
        st.caption("UDISE+ " + YEAR + " | Team def PyTrio()")
    show_logo(340)
    {"Home": page_home, "School report (Module A)": page_school, "District summary": page_district,
     "Student dropout check (Module B)": page_students, "Data upload": page_upload,
     "Data validation": page_validation, "Users": page_users, "Activity log": page_log}[page](user)


main()
