import streamlit as st

st.set_page_config(
    page_title="Time Tracking & Attendance",
    page_icon="⏰",
    layout="wide"
)

st.title("⏰ Time Tracking & Attendance System")

# Sidebar
st.sidebar.header("Navigation")
page = st.sidebar.selectbox(
    "Select Page",
    ["Dashboard", "Employees", "Attendance", "Alerts"]
)

# Dashboard
if page == "Dashboard":
    st.header("Dashboard")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Employees", 25)

    with col2:
        st.metric("Present Today", 20)

    with col3:
        st.metric("Absent Today", 5)

# Employees
elif page == "Employees":
    st.header("Employees")

    st.dataframe({
        "ID": [1, 2, 3],
        "Name": ["John", "Sarah", "Mike"],
        "Department": ["IT", "HR", "Finance"]
    })

# Attendance
elif page == "Attendance":
    st.header("Attendance")

    employee = st.selectbox(
        "Employee",
        ["John", "Sarah", "Mike"]
    )

    if st.button("Clock In"):
        st.success(f"{employee} clocked in successfully!")

    if st.button("Clock Out"):
        st.success(f"{employee} clocked out successfully!")

# Alerts
elif page == "Alerts":
    st.header("Alerts")

    st.warning("3 employees are late today.")
    st.info("Shift starts at 08:00.")

from datetime import datetime
import requests

BASE_URL = "https://your-api-url.com"


class AlertsPanel:
    def __init__(self):
        self.alerts = []
        self.employees = []

    def fetch_alerts(self):
        response = requests.get(
            f"{BASE_URL}/alerts?limit=50&sort=-created_date"
        )
        self.alerts = response.json() if response.ok else []
        return self.alerts

    def fetch_employees(self):
        response = requests.get(f"{BASE_URL}/employees")
        self.employees = response.json() if response.ok else []
        return self.employees

    def update_alert(self, alert_id, data):
        response = requests.put(
            f"{BASE_URL}/alerts/{alert_id}",
            json=data
        )
        return response.ok

    def dismiss_alert(self, alert):
        return self.update_alert(
            alert["id"],
            {"status": "dismissed"}
        )

    def mark_read(self, alert):
        return self.update_alert(
            alert["id"],
            {"status": "read"}
        )

    def send_email(self, alert):
        employee = next(
            (
                e for e in self.employees
                if e["employee_id"] == alert["employee_id"]
            ),
            None
        )

        if not employee or not employee.get("email"):
            return False

        # Replace with your email service
        print(
            f"Sending email to {employee['email']} "
            f"for alert: {alert['message']}"
        )

        return True

    def get_pending_alerts(self):
        return [
            alert
            for alert in self.alerts
            if alert["status"] in ["pending", "sent"]
        ]

    def pending_count(self):
        return len(
            [
                alert
                for alert in self.alerts
                if alert["status"] == "pending"
            ]
        )

    def display_alerts(self):
        alerts = self.get_pending_alerts()

        if not alerts:
            print("No alerts")
            return

        for alert in alerts:
            print("-" * 50)
            print(
                f"Employee: "
                f"{alert.get('employee_name', 'System Alert')}"
            )
            print(f"Type: {alert['type']}")
            print(f"Message: {alert['message']}")
            print(f"Status: {alert['status']}")
            print(f"Created: {alert['created_date']}")
            print("-" * 50)


if __name__ == "__main__":
    panel = AlertsPanel()

    panel.fetch_alerts()
    panel.fetch_employees()

    print(f"Pending Alerts: {panel.pending_count()}")
    panel.display_alerts()

import requests
from datetime import datetime, timedelta

BASE_URL = "https://your-api-url.com"


def get_today_name():
    return datetime.now().strftime("%A").lower()


def difference_in_minutes(future_time, current_time):
    return int((future_time - current_time).total_seconds() / 60)


def check_shift_alerts():
    now = datetime.now()
    new_alerts = []

    try:
        # Fetch data
        shifts = requests.get(f"{BASE_URL}/shifts").json()
        employees = requests.get(f"{BASE_URL}/employees").json()
        time_entries = requests.get(
            f"{BASE_URL}/time-entries?date={now.strftime('%Y-%m-%d')}"
        ).json()
        existing_alerts = requests.get(
            f"{BASE_URL}/alerts?status=pending"
        ).json()

        today = get_today_name()

        # Today's active shifts
        todays_shifts = [
            shift
            for shift in shifts
            if shift.get("is_active")
            and today in shift.get("days_of_week", [])
        ]

        for shift in todays_shifts:
            hour, minute = map(int, shift["start_time"].split(":"))

            shift_start = now.replace(
                hour=hour,
                minute=minute,
                second=0,
                microsecond=0
            )

            assigned_employees = shift.get(
                "assigned_employees",
                []
            )

            for assigned in assigned_employees:

                employee = next(
                    (
                        e for e in employees
                        if e["employee_id"]
                        == assigned["employee_id"]
                    ),
                    None,
                )

                if not employee or not employee.get("is_active"):
                    continue

                has_clocked_in = any(
                    t["employee_id"]
                    == assigned["employee_id"]
                    for t in time_entries
                )

                minutes_to_shift = difference_in_minutes(
                    shift_start,
                    now
                )

                # Shift Reminder (30 min before)
                if (
                    0 < minutes_to_shift <= 30
                    and not has_clocked_in
                ):

                    exists = any(
                        a["type"] == "shift_reminder"
                        and a["employee_id"]
                        == assigned["employee_id"]
                        and a["shift_id"] == shift["id"]
                        for a in existing_alerts
                    )

                    if not exists:
                        new_alerts.append({
                            "type": "shift_reminder",
                            "employee_id": assigned["employee_id"],
                            "employee_name": assigned["employee_name"],
                            "shift_id": shift["id"],
                            "shift_name": shift["name"],
                            "message": (
                                f"Reminder: Your "
                                f"{shift['name']} shift "
                                f"starts at "
                                f"{shift['start_time']}."
                            ),
                            "priority": "medium",
                            "target_audience": "employee",
                            "scheduled_time":
                                shift_start.isoformat(),
                        })

                # Late Arrival (15 min after)
                if (
                    minutes_to_shift < -15
                    and not has_clocked_in
                ):

                    exists = any(
                        a["type"] == "late_arrival"
                        and a["employee_id"]
                        == assigned["employee_id"]
                        and a["shift_id"] == shift["id"]
                        for a in existing_alerts
                    )

                    if not exists:

                        # Employee Alert
                        new_alerts.append({
                            "type": "late_arrival",
                            "employee_id":
                                assigned["employee_id"],
                            "employee_name":
                                assigned["employee_name"],
                            "shift_id": shift["id"],
                            "shift_name": shift["name"],
                            "message":
                                f"You are late for "
                                f"{shift['name']}. "
                                f"Please clock in immediately.",
                            "priority": "high",
                            "target_audience":
                                "employee",
                            "scheduled_time":
                                now.isoformat(),
                        })

                        # Manager Alert
                        new_alerts.append({
                            "type": "late_arrival",
                            "employee_id":
                                assigned["employee_id"],
                            "employee_name":
                                assigned["employee_name"],
                            "shift_id": shift["id"],
                            "shift_name": shift["name"],
                            "message":
                                f"{assigned['employee_name']} "
                                f"is late for "
                                f"{shift['name']}.",
                            "priority": "high",
                            "target_audience":
                                "manager",
                            "scheduled_time":
                                now.isoformat(),
                        })

                # Missed Shift (1 hour after)
                if (
                    minutes_to_shift < -60
                    and not has_clocked_in
                ):

                    exists = any(
                        a["type"] == "missed_shift"
                        and a["employee_id"]
                        == assigned["employee_id"]
                        and a["shift_id"] == shift["id"]
                        for a in existing_alerts
                    )

                    if not exists:
                        new_alerts.append({
                            "type": "missed_shift",
                            "employee_id":
                                assigned["employee_id"],
                            "employee_name":
                                assigned["employee_name"],
                            "shift_id": shift["id"],
                            "shift_name": shift["name"],
                            "message":
                                f"{assigned['employee_name']} "
                                f"missed "
                                f"{shift['name']} shift.",
                            "priority": "high",
                            "target_audience":
                                "manager",
                            "scheduled_time":
                                now.isoformat(),
                        })

        # Save alerts
        for alert in new_alerts:
            requests.post(
                f"{BASE_URL}/alerts",
                json=alert
            )

        return new_alerts

    except Exception as error:
        print(f"Error checking alerts: {error}")
        return []


def get_alert_subject(alert):
    subjects = {
        "shift_reminder":
            f"Shift Reminder: {alert['shift_name']}",
        "late_arrival":
            f"Late Arrival: {alert['employee_name']}",
        "missed_shift":
            f"Missed Shift: {alert['employee_name']}",
        "overtime_warning":
            "Overtime Warning",
        "forgot_clock_out":
            "Clock Out Reminder",
    }

    return subjects.get(
        alert["type"],
        "Alert Notification"
    )


def format_email_body(alert):
    return f"""
    <div style="font-family: Arial; padding: 20px;">
        <h2>{get_alert_subject(alert)}</h2>
        <p>{alert['message']}</p>
        <hr />
        <small>This is an automated message.</small>
    </div>
    """


def send_alert_email(alert, email):
    try:

        payload = {
            "to": email,
            "subject": get_alert_subject(alert),
            "body": format_email_body(alert),
        }

        requests.post(
            f"{BASE_URL}/send-email",
            json=payload
        )

        updated_data = {
            "status": "sent",
            "sent_at": datetime.now().isoformat(),
            "sent_via":
                alert.get("sent_via", [])
                + ["email"],
        }

        requests.put(
            f"{BASE_URL}/alerts/{alert['id']}",
            json=updated_data
        )

        return True

    except Exception as error:
        print(f"Email failed: {error}")
        return False

import streamlit as st
import requests
from datetime import datetime
from dateutil.parser import parse

BASE_URL = "http://localhost:8000"


# API FUNCTIONS
def get_alerts():
    response = requests.get(
        f"{BASE_URL}/alerts?limit=200&sort=-created_date"
    )
    return response.json() if response.ok else []


def get_employees():
    response = requests.get(f"{BASE_URL}/employees")
    return response.json() if response.ok else []


def update_alert(alert_id, data):
    requests.put(
        f"{BASE_URL}/alerts/{alert_id}",
        json=data
    )


def send_alert_email(alert, email):
    payload = {
        "to": email,
        "subject": f"Alert: {alert['type']}",
        "body": alert["message"],
    }

    response = requests.post(
        f"{BASE_URL}/send-email",
        json=payload
    )

    return response.ok


# PAGE
st.set_page_config(
    page_title="Alerts & Notifications",
    layout="wide"
)

st.title("🔔 Alerts & Notifications")
st.caption(
    "Manage alerts and attendance issues"
)

alerts = get_alerts()
employees = get_employees()

# STATS
pending = [
    a for a in alerts
    if a["status"] == "pending"
]

late_arrivals = [
    a for a in alerts
    if a["type"] == "late_arrival"
    and a["status"] != "dismissed"
]

missed_shifts = [
    a for a in alerts
    if a["type"] == "missed_shift"
    and a["status"] != "dismissed"
]

col1, col2, col3 = st.columns(3)

with col1:
    st.metric(
        "Pending Alerts",
        len(pending)
    )

with col2:
    st.metric(
        "Late Arrivals",
        len(late_arrivals)
    )

with col3:
    st.metric(
        "Missed Shifts",
        len(missed_shifts)
    )

# ACTION BUTTONS
col1, col2 = st.columns(2)

with col1:
    if st.button("🔄 Check Alerts"):
        st.success("Alert check started")

with col2:
    if st.button("📧 Send All Emails"):

        sent = 0

        for alert in pending:

            employee = next(
                (
                    e
                    for e in employees
                    if e["employee_id"]
                    == alert["employee_id"]
                ),
                None,
            )

            if employee and employee.get("email"):

                success = send_alert_email(
                    alert,
                    employee["email"]
                )

                if success:
                    sent += 1

        st.success(
            f"{sent} emails sent"
        )

# FILTERS
tab1, tab2, tab3 = st.tabs(
    ["Pending", "Sent", "All"]
)

filtered_data = {
    "Pending": [
        a for a in alerts
        if a["status"] == "pending"
    ],
    "Sent": [
        a for a in alerts
        if a["status"] == "sent"
    ],
    "All": alerts,
}

for tab, key in zip(
    [tab1, tab2, tab3],
    ["Pending", "Sent", "All"]
):

    with tab:

        for alert in filtered_data[key]:

            st.markdown("---")

            col1, col2, col3 = st.columns(
                [2, 5, 3]
            )

            with col1:
                st.write(
                    alert["type"]
                    .replace("_", " ")
                    .title()
                )

            with col2:
                st.write(
                    alert.get(
                        "employee_name",
                        "-"
                    )
                )
                st.caption(
                    alert["message"]
                )

            with col3:

                created = parse(
                    alert["created_date"]
                )

                st.caption(
                    created.strftime(
                        "%d %b %Y %H:%M"
                    )
                )

                if (
                    alert["status"]
                    == "pending"
                ):

                    if st.button(
                        "✓ Read",
                        key=f"read_{alert['id']}"
                    ):
                        update_alert(
                            alert["id"],
                            {
                                "status":
                                "read"
                            }
                        )
                        st.rerun()

                if st.button(
                    "✕ Dismiss",
                    key=f"dismiss_{alert['id']}"
                ):
                    update_alert(
                        alert["id"],
                        {
                            "status":
                            "dismissed"
                        }
                    )
                    st.rerun()

# WHATSAPP SECTION
st.sidebar.header("WhatsApp")
st.sidebar.info(
    "WhatsApp integration goes here"
)

import json
import time
import requests
from pathlib import Path

BASE_URL = "http://localhost:8000"
STORAGE_FILE = "offline_time_entries.json"


class OfflineSync:

    def __init__(self):
        self.pending_count = 0
        self.syncing = False

    # -----------------------------
    # Storage Helpers
    # -----------------------------

    def get_offline_entries(self):
        try:
            if Path(STORAGE_FILE).exists():
                with open(STORAGE_FILE, "r") as f:
                    return json.load(f)
            return []
        except Exception:
            return []

    def save_entries(self, entries):
        with open(STORAGE_FILE, "w") as f:
            json.dump(entries, f, indent=4)

    def save_offline_entry(self, entry):
        entries = self.get_offline_entries()

        entry["offline_id"] = int(time.time() * 1000)
        entry["pending_sync"] = True

        entries.append(entry)
        self.save_entries(entries)

    def update_offline_entry(self, offline_id, updates):

        entries = self.get_offline_entries()

        for entry in entries:
            if entry["offline_id"] == offline_id:
                entry.update(updates)

        self.save_entries(entries)

    def remove_offline_entry(self, offline_id):

        entries = [
            entry
            for entry in self.get_offline_entries()
            if entry["offline_id"] != offline_id
        ]

        self.save_entries(entries)

    def clear_synced_entries(self):

        unsynced = [
            entry
            for entry in self.get_offline_entries()
            if entry.get("pending_sync")
        ]

        self.save_entries(unsynced)

    # -----------------------------
    # Internet Check
    # -----------------------------

    def is_online(self):
        try:
            requests.get(
                "https://www.google.com",
                timeout=5
            )
            return True
        except Exception:
            return False

    # -----------------------------
    # Sync Logic
    # -----------------------------

    def sync_offline_entries(self):

        entries = [
            e
            for e in self.get_offline_entries()
            if e.get("pending_sync")
        ]

        if not entries:
            print("No pending entries")
            return

        self.syncing = True
        synced = 0

        for entry in entries:

            try:

                # CLOCK IN
                if entry["type"] == "clock_in":

                    response = requests.post(
                        f"{BASE_URL}/time-entries",
                        json={
                            "employee_id":
                                entry["employee_id"],
                            "employee_name":
                                entry["employee_name"],
                            "clock_in_time":
                                entry["clock_in_time"],
                            "clock_in_location":
                                entry["clock_in_location"],
                            "clock_in_method":
                                entry["clock_in_method"],
                            "status":
                                entry["status"],
                            "date":
                                entry["date"],
                            "is_late":
                                entry["is_late"],
                        }
                    )

                    created_entry = response.json()

                    if entry.get("employee_db_id"):

                        requests.put(
                            f"{BASE_URL}/employees/"
                            f"{entry['employee_db_id']}",
                            json={
                                "is_clocked_in": True,
                                "current_session_id":
                                    created_entry["id"],
                            }
                        )

                    self.remove_offline_entry(
                        entry["offline_id"]
                    )

                    synced += 1

                # CLOCK OUT
                elif entry["type"] == "clock_out":

                    sessions = requests.get(
                        f"{BASE_URL}/time-entries"
                        f"?employee_id="
                        f"{entry['employee_id']}"
                        f"&status=active"
                    ).json()

                    active_session = (
                        sessions[0]
                        if sessions
                        else None
                    )

                    if active_session:

                        requests.put(
                            f"{BASE_URL}/time-entries/"
                            f"{active_session['id']}",
                            json={
                                "clock_out_time":
                                    entry["clock_out_time"],
                                "clock_out_location":
                                    entry["clock_out_location"],
                                "status":
                                    "completed",
                                "total_hours":
                                    entry["total_hours"],
                                "overtime_hours":
                                    entry["overtime_hours"],
                            }
                        )

                        if entry.get("employee_db_id"):

                            requests.put(
                                f"{BASE_URL}/employees/"
                                f"{entry['employee_db_id']}",
                                json={
                                    "is_clocked_in":
                                        False,
                                    "current_session_id":
                                        None,
                                }
                            )

                    self.remove_offline_entry(
                        entry["offline_id"]
                    )

                    synced += 1

            except Exception as error:
                print(
                    f"Sync failed: {error}"
                )

        self.syncing = False

        remaining = len([
            e
            for e in self.get_offline_entries()
            if e.get("pending_sync")
        ])

        self.pending_count = remaining

        print(
            f"Synced {synced} entries."
        )
        print(
            f"{remaining} entries remaining."
        )


# -----------------------------
# Example Usage
# -----------------------------

if __name__ == "__main__":

    sync = OfflineSync()

    if sync.is_online():
        print("Online")
        sync.sync_offline_entries()
    else:
        print("Offline Mode")

from datetime import datetime
import requests
import time

BASE_URL = "http://localhost:8000"


class ClockWidget:

    def __init__(self, employee):
        self.employee = employee

        self.active_session = None
        self.offline_session = None

        self.location = None
        self.location_error = None

        self.loading = False
        self.duration = None

    # --------------------------
    # INTERNET CHECK
    # --------------------------

    def is_online(self):
        try:
            requests.get(
                "https://www.google.com",
                timeout=3
            )
            return True
        except:
            return False

    # --------------------------
    # LOCATION
    # --------------------------

    def set_location(
        self,
        latitude,
        longitude
    ):
        self.location = {
            "latitude": latitude,
            "longitude": longitude
        }

    # --------------------------
    # ACTIVE SESSION
    # --------------------------

    def load_active_session(self):

        try:

            response = requests.get(
                f"{BASE_URL}/time-entries"
                f"?employee_id="
                f"{self.employee['employee_id']}"
                f"&status=active"
            )

            sessions = response.json()

            if sessions:
                self.active_session = sessions[0]

        except Exception as error:
            print(
                f"Failed to load session: "
                f"{error}"
            )

    # --------------------------
    # DURATION
    # --------------------------

    def get_duration(self):

        start_time = None

        if self.active_session:
            start_time = (
                self.active_session[
                    "clock_in_time"
                ]
            )

        elif self.offline_session:
            start_time = (
                self.offline_session[
                    "clock_in_time"
                ]
            )

        if not start_time:
            return None

        start = datetime.fromisoformat(
            start_time
        )

        now = datetime.now()

        seconds = int(
            (now - start).total_seconds()
        )

        hours = seconds // 3600
        minutes = (
            seconds % 3600
        ) // 60
        secs = seconds % 60

        return (
            f"{hours:02d}:"
            f"{minutes:02d}:"
            f"{secs:02d}"
        )

    # --------------------------
    # CLOCK IN
    # --------------------------

    def clock_in(self):

        self.loading = True

        now = datetime.now()

        data = {
            "employee_id":
                self.employee[
                    "employee_id"
                ],
            "employee_name":
                self.employee[
                    "full_name"
                ],
            "employee_db_id":
                self.employee["id"],
            "clock_in_time":
                now.isoformat(),
            "clock_in_location":
                self.location,
            "clock_in_method":
                "python",
            "status":
                "active",
            "date":
                now.strftime(
                    "%Y-%m-%d"
                ),
            "is_late":
                False,
        }

        # OFFLINE

        if not self.is_online():

            self.offline_session = data

            print(
                "Clocked in offline"
            )

            self.loading = False
            return

        try:

            response = requests.post(
                f"{BASE_URL}/time-entries",
                json=data
            )

            session = response.json()

            requests.put(
                f"{BASE_URL}/employees/"
                f"{self.employee['id']}",
                json={
                    "is_clocked_in":
                        True,
                    "current_session_id":
                        session["id"]
                }
            )

            self.active_session = session

            print(
                "Clocked in successfully"
            )

        except Exception:

            self.offline_session = data

            print(
                "Saved offline"
            )

        self.loading = False

    # --------------------------
    # CLOCK OUT
    # --------------------------

    def clock_out(self):

        self.loading = True

        start_time = None

        if self.active_session:
            start_time = (
                self.active_session[
                    "clock_in_time"
                ]
            )

        elif self.offline_session:
            start_time = (
                self.offline_session[
                    "clock_in_time"
                ]
            )

        if not start_time:
            print(
                "No active session"
            )
            return

        start = datetime.fromisoformat(
            start_time
        )

        now = datetime.now()

        total_hours = (
            now - start
        ).total_seconds() / 3600

        expected = self.employee.get(
            "expected_daily_hours",
            8
        )

        overtime = max(
            total_hours - expected,
            0
        )

        data = {
            "clock_out_time":
                now.isoformat(),
            "clock_out_location":
                self.location,
            "total_hours":
                round(
                    total_hours,
                    2
                ),
            "overtime_hours":
                round(
                    overtime,
                    2
                )
        }

        # OFFLINE SESSION

        if (
            self.offline_session
            and not self.active_session
        ):

            print(
                f"Clocked out "
                f"offline "
                f"({total_hours:.2f}h)"
            )

            self.offline_session = None

            self.loading = False
            return

        # NO INTERNET

        if not self.is_online():

            print(
                f"Saved offline "
                f"({total_hours:.2f}h)"
            )

            self.active_session = None

            self.loading = False
            return

        try:

            requests.put(
                f"{BASE_URL}/time-entries/"
                f"{self.active_session['id']}",
                json={
                    **data,
                    "status":
                        "completed"
                }
            )

            requests.put(
                f"{BASE_URL}/employees/"
                f"{self.employee['id']}",
                json={
                    "is_clocked_in":
                        False,
                    "current_session_id":
                        None
                }
            )

            self.active_session = None

            print(
                f"Clocked out "
                f"({total_hours:.2f}h)"
            )

        except Exception:

            print(
                f"Saved offline "
                f"({total_hours:.2f}h)"
            )

        self.loading = False

    # --------------------------
    # STATUS
    # --------------------------

    def status(self):

        clocked_in = (
            self.employee.get(
                "is_clocked_in"
            )
            or self.offline_session
            is not None
        )

        print(
            f"Time: "
            f"{datetime.now().strftime('%H:%M:%S')}"
        )

        print(
            "Status:",
            "Working"
            if clocked_in
            else "Off Duty"
        )

        print(
            "Internet:",
            "Online"
            if self.is_online()
            else "Offline"
        )

        duration = self.get_duration()

        if duration:
            print(
                "Duration:",
                duration
            )


# Example Usage

employee = {
    "id": 1,
    "employee_id": "EMP001",
    "full_name": "Ntuthuko Mngomezulu",
    "expected_daily_hours": 8,
    "is_clocked_in": False
}

widget = ClockWidget(employee)

widget.set_location(
    -26.2041,
    28.0473
)

widget.clock_in()

time.sleep(5)

widget.status()

widget.clock_out()

import streamlit as st
import requests
from datetime import datetime, timedelta

BASE_URL = "http://localhost:8000"


# --------------------------
# API FUNCTIONS
# --------------------------

def get_employees():
    response = requests.get(
        f"{BASE_URL}/employees"
    )
    return response.json() if response.ok else []


def get_time_entries():
    response = requests.get(
        f"{BASE_URL}/time-entries?limit=100&sort=-created_date"
    )
    return response.json() if response.ok else []


def get_current_user():
    response = requests.get(
        f"{BASE_URL}/auth/me"
    )
    return response.json() if response.ok else None


# --------------------------
# LOAD DATA
# --------------------------

employees = get_employees()
time_entries = get_time_entries()
current_user = get_current_user()

# --------------------------
# CURRENT EMPLOYEE
# --------------------------

current_employee = None

if current_user:

    current_employee = next(
        (
            emp
            for emp in employees
            if emp.get("email")
            == current_user.get("email")
        ),
        None,
    )

# --------------------------
# CALCULATIONS
# --------------------------

today = datetime.now()
today_str = today.strftime("%Y-%m-%d")

active_employees = [
    e
    for e in employees
    if e.get("is_clocked_in")
]

total_employees = [
    e
    for e in employees
    if e.get("is_active")
]

today_entries = [
    entry
    for entry in time_entries
    if entry.get("date") == today_str
]

total_hours_today = sum(
    entry.get("total_hours", 0)
    for entry in today_entries
)

total_overtime_today = sum(
    entry.get("overtime_hours", 0)
    for entry in today_entries
)

# --------------------------
# WEEKLY HOURS
# --------------------------

week_start = (
    today -
    timedelta(days=today.weekday())
).date()

week_end = week_start + timedelta(days=6)

weekly_entries = []

for entry in time_entries:

    try:
        entry_date = datetime.strptime(
            entry["date"],
            "%Y-%m-%d"
        ).date()

        if week_start <= entry_date <= week_end:
            weekly_entries.append(entry)

    except:
        pass

weekly_hours = sum(
    e.get("total_hours", 0)
    for e in weekly_entries
)

# --------------------------
# LATE / ABSENT
# --------------------------

late_today = len([
    e
    for e in today_entries
    if e.get("is_late")
])

absent_today = (
    len(total_employees)
    - len(today_entries)
)

# --------------------------
# UI
# --------------------------

st.set_page_config(
    page_title="Dashboard",
    layout="wide"
)

st.title("Dashboard")

st.caption(
    today.strftime(
        "%A, %B %d, %Y"
    )
)

# --------------------------
# STATS
# --------------------------

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(
        "Active Now",
        len(active_employees),
        f"of {len(total_employees)}"
    )

with col2:
    st.metric(
        "Hours Today",
        round(total_hours_today, 1)
    )

with col3:
    st.metric(
        "Weekly Hours",
        round(weekly_hours, 1)
    )

with col4:
    st.metric(
        "Overtime Today",
        round(total_overtime_today, 1)
    )

st.divider()

left, right = st.columns([2, 1])

# --------------------------
# LEFT SIDE
# --------------------------

with left:

    st.subheader(
        "Active Employees"
    )

    active_table = []

    for emp in active_employees:

        active_table.append({
            "Employee":
                emp.get(
                    "full_name"
                ),
            "Department":
                emp.get(
                    "department",
                    "-"
                )
        })

    st.dataframe(
        active_table,
        use_container_width=True
    )

    st.subheader(
        "Recent Activity"
    )

    recent_activity = []

    for entry in time_entries[:10]:

        recent_activity.append({
            "Employee":
                entry.get(
                    "employee_name"
                ),
            "Date":
                entry.get("date"),
            "Hours":
                entry.get(
                    "total_hours",
                    0
                )
        })

    st.dataframe(
        recent_activity,
        use_container_width=True
    )

    st.subheader("Alerts")

    alerts_response = requests.get(
        f"{BASE_URL}/alerts"
    )

    alerts = (
        alerts_response.json()
        if alerts_response.ok
        else []
    )

    for alert in alerts[:10]:

        st.warning(
            f"{alert.get('employee_name', '')}: "
            f"{alert.get('message', '')}"
        )

# --------------------------
# RIGHT SIDE
# --------------------------

with right:

    st.subheader("Clock")

    if current_employee:

        st.success(
            f"Employee: "
            f"{current_employee['full_name']}"
        )

        if current_employee.get(
            "is_clocked_in"
        ):
            st.info(
                "Currently Working"
            )
        else:
            st.info("Off Duty")

    else:

        st.warning(
            "No employee profile found"
        )

    st.subheader(
        "Today's Summary"
    )

    st.write(
        f"Check-ins: "
        f"{len(today_entries)}"
    )

    st.write(
        f"Late: "
        f"{late_today}"
    )

    st.write(
        f"Absent: "
        f"{absent_today}"
    )

from datetime import datetime


class ActiveEmployees:

    def __init__(self, employees=None, time_entries=None):
        self.employees = employees or []
        self.time_entries = time_entries or []

    # -----------------------------
    # FILTER ACTIVE EMPLOYEES
    # -----------------------------

    def get_active_employees(self):
        return [
            employee
            for employee in self.employees
            if employee.get("is_clocked_in")
        ]

    # -----------------------------
    # FIND ACTIVE SESSION
    # -----------------------------

    def find_session(self, employee_id):
        for entry in self.time_entries:
            if (
                entry.get("employee_id") == employee_id
                and entry.get("status") == "active"
            ):
                return entry

        return None

    # -----------------------------
    # WORK DURATION
    # -----------------------------

    def get_duration(self, clock_in_time):

        start = datetime.fromisoformat(clock_in_time)
        now = datetime.now()

        minutes = int(
            (now - start).total_seconds() / 60
        )

        hours = minutes // 60
        mins = minutes % 60

        return f"{hours}h {mins}m"

    # -----------------------------
    # INITIALS
    # -----------------------------

    def get_initials(self, name=""):

        return "".join(
            word[0]
            for word in name.split()
            if word
        )[:2].upper()

    # -----------------------------
    # DISPLAY
    # -----------------------------

    def display(self):

        active_employees = self.get_active_employees()

        print("\nCURRENTLY WORKING")
        print("=" * 50)

        print(
            f"Active Employees: "
            f"{len(active_employees)}"
        )

        if not active_employees:
            print("\nNo employees clocked in")
            return

        for employee in active_employees:

            session = self.find_session(
                employee["employee_id"]
            )

            print("\n--------------------")
            print(
                f"Name: "
                f"{employee['full_name']}"
            )

            print(
                f"Initials: "
                f"{self.get_initials(employee['full_name'])}"
            )

            print(
                f"Position: "
                f"{employee.get('position') or employee.get('department') or 'Employee'}"
            )

            if session:

                duration = self.get_duration(
                    session["clock_in_time"]
                )

                started = datetime.fromisoformat(
                    session["clock_in_time"]
                ).strftime("%H:%M")

                print(
                    f"Working Time: "
                    f"{duration}"
                )

                print(
                    f"Started: "
                    f"{started}"
                )


# ----------------------------------
# EXAMPLE USAGE
# ----------------------------------

employees = [
    {
        "id": 1,
        "employee_id": "EMP001",
        "full_name": "John Doe",
        "position": "Developer",
        "is_clocked_in": True,
    },
    {
        "id": 2,
        "employee_id": "EMP002",
        "full_name": "Jane Smith",
        "department": "HR",
        "is_clocked_in": True,
    },
]

time_entries = [
    {
        "employee_id": "EMP001",
        "status": "active",
        "clock_in_time": "2026-06-09T08:00:00",
    },
    {
        "employee_id": "EMP002",
        "status": "active",
        "clock_in_time": "2026-06-09T09:15:00",
    },
]

active = ActiveEmployees(
    employees,
    time_entries
)

active.display()

from datetime import datetime


class RecentActivity:

    def __init__(self, time_entries=None):
        self.time_entries = time_entries or []

    # -----------------------------------
    # GET RECENT ENTRIES
    # -----------------------------------

    def get_recent_entries(self):

        def get_date(entry):
            return datetime.fromisoformat(
                entry.get("updated_date")
                or entry.get("created_date")
                or entry.get("clock_in_time")
            )

        sorted_entries = sorted(
            self.time_entries,
            key=get_date,
            reverse=True
        )

        return sorted_entries[:10]

    # -----------------------------------
    # ICON
    # -----------------------------------

    def get_icon(self, status):

        icons = {
            "active": "🟢",
            "completed": "🔵",
            "auto_closed": "🟠"
        }

        return icons.get(status, "⏰")

    # -----------------------------------
    # ACTIVITY TEXT
    # -----------------------------------

    def get_text(self, entry):

        status = entry.get("status")

        if status == "active":
            return "clocked in"

        if status == "completed":
            hours = entry.get(
                "total_hours",
                0
            )

            return (
                f"clocked out "
                f"({hours:.1f}h)"
            )

        if status == "auto_closed":
            return "auto-closed"

        return "updated activity"

    # -----------------------------------
    # TIME AGO
    # -----------------------------------

    def time_ago(self, dt):

        seconds = int(
            (datetime.now() - dt)
            .total_seconds()
        )

        if seconds < 60:
            return f"{seconds}s ago"

        minutes = seconds // 60

        if minutes < 60:
            return f"{minutes}m ago"

        hours = minutes // 60

        if hours < 24:
            return f"{hours}h ago"

        days = hours // 24

        return f"{days}d ago"

    # -----------------------------------
    # DISPLAY
    # -----------------------------------

    def display(self):

        recent_entries = (
            self.get_recent_entries()
        )

        print("\nRECENT ACTIVITY")
        print("=" * 60)

        if not recent_entries:
            print(
                "No recent activity"
            )
            return

        for entry in recent_entries:

            activity_time = (
                entry.get(
                    "updated_date"
                )
                or entry.get(
                    "clock_in_time"
                )
            )

            activity_time = (
                datetime.fromisoformat(
                    activity_time
                )
            )

            icon = self.get_icon(
                entry.get("status")
            )

            text = self.get_text(
                entry
            )

            employee = entry.get(
                "employee_name",
                "Unknown"
            )

            print(
                f"{icon} "
                f"{employee} "
                f"{text}"
            )

            print(
                f"   {self.time_ago(activity_time)}"
            )

            overtime = entry.get(
                "overtime_hours",
                0
            )

            if overtime > 0:
                print(
                    f"   +{overtime:.1f}h OT"
                )

            print("-" * 60)


# -----------------------------------
# EXAMPLE USAGE
# -----------------------------------

time_entries = [
    {
        "id": 1,
        "employee_name": "John Doe",
        "status": "active",
        "clock_in_time": "2026-06-09T08:00:00",
        "overtime_hours": 0
    },
    {
        "id": 2,
        "employee_name": "Jane Smith",
        "status": "completed",
        "updated_date": "2026-06-09T16:30:00",
        "total_hours": 8.5,
        "overtime_hours": 0.5
    },
    {
        "id": 3,
        "employee_name": "Mike Brown",
        "status": "auto_closed",
        "updated_date": "2026-06-09T17:00:00",
        "overtime_hours": 0
    }
]

activity = RecentActivity(time_entries)
activity.display()

class StatsCard:
    def __init__(
        self,
        title,
        value,
        subtitle=None,
        icon=None,
        trend=None,
        trend_up=True,
        icon_bg="blue",
        icon_color="blue",
    ):
        self.title = title
        self.value = value
        self.subtitle = subtitle
        self.icon = icon
        self.trend = trend
        self.trend_up = trend_up
        self.icon_bg = icon_bg
        self.icon_color = icon_color

    def display(self):
        print("=" * 40)

        if self.icon:
            print(f"Icon: {self.icon}")

        print(f"Title: {self.title}")
        print(f"Value: {self.value}")

        if self.subtitle:
            print(f"Subtitle: {self.subtitle}")

        if self.trend:
            trend_symbol = "▲" if self.trend_up else "▼"
            print(f"Trend: {trend_symbol} {self.trend}")

        print("=" * 40)


# Example Usage
active_card = StatsCard(
    title="Active Now",
    value=15,
    subtitle="of 25 employees",
    icon="👥"
)

hours_card = StatsCard(
    title="Hours Today",
    value="124.5",
    subtitle="worked",
    icon="⏰"
)

weekly_card = StatsCard(
    title="Weekly Hours",
    value="642.3",
    subtitle="this week",
    icon="📅",
    trend="+12%",
    trend_up=True
)

active_card.display()
hours_card.display()
weekly_card.display()

from html import escape


def get_initials(name):
    if not name:
        return "??"
    return "".join(part[0] for part in name.split()[:2]).upper()


def get_role_badge(role):
    styles = {
        "admin": "purple",
        "manager": "blue",
        "employee": "gray"
    }
    return styles.get(role, "gray")


def employee_card(employee):
    initials = get_initials(employee.get("full_name"))
    role_color = get_role_badge(employee.get("role"))

    active_badge = ""
    if not employee.get("is_active", True):
        active_badge = '<span class="badge badge-danger">Inactive</span>'

    working_badge = ""
    if employee.get("is_clocked_in"):
        working_badge = '<span class="badge badge-success">Currently Working</span>'

    phone_section = ""
    if employee.get("phone"):
        phone_section = f"""
        <div class="info-row">
            📞 {escape(employee["phone"])}
        </div>
        """

    return f"""
    <div class="employee-card">
        <div class="card-header">
            <div class="avatar">
                {escape(initials)}
            </div>

            <div class="employee-details">
                <h3>{escape(employee.get("full_name", ""))}</h3>
                <p>
                    {escape(employee.get("position")
                    or employee.get("department")
                    or "Employee")}
                </p>

                <span class="badge badge-{role_color}">
                    {escape(employee.get("role", "employee"))}
                </span>

                {active_badge}
            </div>
        </div>

        <div class="card-body">
            <div class="info-row">
                ✉️ {escape(employee.get("email", ""))}
            </div>

            {phone_section}

            <div class="info-row">
                ⏰ {employee.get("expected_daily_hours", 8)}h expected daily
            </div>
        </div>

        <div class="card-footer">
            <span>ID: {escape(str(employee.get("employee_id", "")))}</span>
            {working_badge}
        </div>
    </div>
    """

import streamlit as st

def employee_form(employee=None):
    st.subheader("Edit Employee" if employee else "Add New Employee")

    # Default values
    if employee is None:
        employee = {
            "employee_id": "",
            "full_name": "",
            "email": "",
            "phone": "",
            "role": "employee",
            "department": "",
            "position": "",
            "expected_daily_hours": 8,
            "is_active": True
        }

    with st.form("employee_form"):
        col1, col2 = st.columns(2)

        with col1:
            employee_id = st.text_input(
                "Employee ID *",
                value=employee["employee_id"],
                placeholder="EMP001"
            )

        with col2:
            full_name = st.text_input(
                "Full Name *",
                value=employee["full_name"],
                placeholder="Ntuthuko Mngomezulu"
            )

        col1, col2 = st.columns(2)

        with col1:
            email = st.text_input(
                "Email *",
                value=employee["email"],
                placeholder="ntuthuko@company.com"
            )

        with col2:
            phone = st.text_input(
                "Phone",
                value=employee["phone"],
                placeholder="+27 12 345 6789"
            )

        col1, col2 = st.columns(2)

        with col1:
            department = st.text_input(
                "Department",
                value=employee["department"],
                placeholder="Operations"
            )

        with col2:
            position = st.text_input(
                "Position",
                value=employee["position"],
                placeholder="Security Guard"
            )

        col1, col2 = st.columns(2)

        with col1:
            role = st.selectbox(
                "Role",
                ["employee", "manager", "admin"],
                index=["employee", "manager", "admin"].index(employee["role"])
            )

        with col2:
            expected_daily_hours = st.number_input(
                "Expected Hours/Day",
                min_value=1,
                max_value=24,
                value=int(employee["expected_daily_hours"])
            )

        is_active = st.checkbox(
            "Active Employee",
            value=employee["is_active"]
        )

        submitted = st.form_submit_button(
            "Update Employee" if employee.get("employee_id") else "Add Employee"
        )

        if submitted:
            form_data = {
                "employee_id": employee_id,
                "full_name": full_name,
                "email": email,
                "phone": phone,
                "role": role,
                "department": department,
                "position": position,
                "expected_daily_hours": expected_daily_hours,
                "is_active": is_active
            }

            # Replace this with your database save logic
            st.success("Employee saved successfully!")
            st.write(form_data)

            return form_data

    return None


# Example usage
employee_form()

import streamlit as st
import requests
import pandas as pd

API_URL = "http://localhost:5000/employees"

# -----------------------------
# API FUNCTIONS
# -----------------------------

def get_employees():
    try:
        response = requests.get(API_URL)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        st.error(f"Failed to load employees: {e}")
        return []


def create_employee(data):
    response = requests.post(API_URL, json=data)
    response.raise_for_status()


def update_employee(employee_id, data):
    response = requests.put(
        f"{API_URL}/{employee_id}",
        json=data
    )
    response.raise_for_status()


def delete_employee(employee_id):
    response = requests.delete(
        f"{API_URL}/{employee_id}"
    )
    response.raise_for_status()


# -----------------------------
# SESSION STATE
# -----------------------------

if "show_form" not in st.session_state:
    st.session_state.show_form = False

if "editing_employee" not in st.session_state:
    st.session_state.editing_employee = None

# -----------------------------
# LOAD EMPLOYEES
# -----------------------------

employees = get_employees()

# -----------------------------
# HEADER
# -----------------------------

col1, col2 = st.columns([4, 1])

with col1:
    st.title("Employees")
    st.caption(f"{len(employees)} total employees")

with col2:
    if st.button("➕ Add Employee"):
        st.session_state.editing_employee = None
        st.session_state.show_form = True

# -----------------------------
# FILTERS
# -----------------------------

st.subheader("Filters")

col1, col2, col3 = st.columns(3)

with col1:
    search = st.text_input(
        "Search Employees",
        placeholder="Search by name, email, employee ID"
    )

with col2:
    role = st.selectbox(
        "Role",
        ["all", "employee", "manager", "admin"]
    )

with col3:
    status = st.selectbox(
        "Status",
        ["all", "active", "inactive"]
    )

# -----------------------------
# FILTER LOGIC
# -----------------------------

filtered_employees = []

for emp in employees:

    matches_search = (
        search.lower() in str(emp.get("full_name", "")).lower()
        or search.lower() in str(emp.get("email", "")).lower()
        or search.lower() in str(emp.get("employee_id", "")).lower()
    )

    matches_role = (
        role == "all"
        or emp.get("role") == role
    )

    matches_status = (
        status == "all"
        or (status == "active" and emp.get("is_active"))
        or (status == "inactive" and not emp.get("is_active"))
    )

    if matches_search and matches_role and matches_status:
        filtered_employees.append(emp)

# -----------------------------
# EMPLOYEE LIST
# -----------------------------

if len(filtered_employees) == 0:
    st.info("No employees found.")

for emp in filtered_employees:

    with st.container(border=True):

        st.markdown(
            f"""
            ### {emp.get('full_name')}
            **Employee ID:** {emp.get('employee_id')}

            **Email:** {emp.get('email')}

            **Department:** {emp.get('department')}

            **Position:** {emp.get('position')}

            **Role:** {emp.get('role')}
            """
        )

        col1, col2 = st.columns(2)

        with col1:
            if st.button(
                "✏️ Edit",
                key=f"edit_{emp['id']}"
            ):
                st.session_state.editing_employee = emp
                st.session_state.show_form = True

        with col2:
            if st.button(
                "🗑 Delete",
                key=f"delete_{emp['id']}"
            ):
                delete_employee(emp["id"])
                st.success("Employee deleted")
                st.rerun()

# -----------------------------
# EMPLOYEE FORM
# -----------------------------

if st.session_state.show_form:

    st.divider()

    employee = (
        st.session_state.editing_employee
        or {}
    )

    title = (
        "Edit Employee"
        if employee
        else "Add Employee"
    )

    st.subheader(title)

    with st.form("employee_form"):

        employee_id = st.text_input(
            "Employee ID",
            value=employee.get("employee_id", "")
        )

        full_name = st.text_input(
            "Full Name",
            value=employee.get("full_name", "")
        )

        email = st.text_input(
            "Email",
            value=employee.get("email", "")
        )

        phone = st.text_input(
            "Phone",
            value=employee.get("phone", "")
        )

        department = st.text_input(
            "Department",
            value=employee.get("department", "")
        )

        position = st.text_input(
            "Position",
            value=employee.get("position", "")
        )

        role = st.selectbox(
            "Role",
            ["employee", "manager", "admin"],
            index=0
        )

        expected_hours = st.number_input(
            "Expected Daily Hours",
            min_value=1,
            max_value=24,
            value=int(
                employee.get(
                    "expected_daily_hours",
                    8
                )
            )
        )

        is_active = st.checkbox(
            "Active",
            value=employee.get(
                "is_active",
                True
            )
        )

        submitted = st.form_submit_button(
            "Save Employee"
        )

        if submitted:

            data = {
                "employee_id": employee_id,
                "full_name": full_name,
                "email": email,
                "phone": phone,
                "department": department,
                "position": position,
                "role": role,
                "expected_daily_hours": expected_hours,
                "is_active": is_active
            }

            try:

                if employee:
                    update_employee(
                        employee["id"],
                        data
                    )
                    st.success(
                        "Employee updated"
                    )
                else:
                    create_employee(data)
                    st.success(
                        "Employee created"
                    )

                st.session_state.show_form = False
                st.session_state.editing_employee = None
                st.rerun()

            except Exception as e:
                st.error(str(e))

from dataclasses import dataclass, field
from typing import List, Optional
from datetime import datetime
from enum import Enum


class AlertType(str, Enum):
    SHIFT_REMINDER = "shift_reminder"
    LATE_ARRIVAL = "late_arrival"
    MISSED_SHIFT = "missed_shift"
    OVERTIME_WARNING = "overtime_warning"
    FORGOT_CLOCK_OUT = "forgot_clock_out"
    LOCATION_WARNING = "location_warning"


class AlertStatus(str, Enum):
    PENDING = "pending"
    SENT = "sent"
    READ = "read"
    DISMISSED = "dismissed"


class AlertPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class AlertChannel(str, Enum):
    APP = "app"
    EMAIL = "email"
    WHATSAPP = "whatsapp"


class TargetAudience(str, Enum):
    EMPLOYEE = "employee"
    MANAGER = "manager"
    ADMIN = "admin"
    ALL = "all"


@dataclass
class Alert:
    # Required fields
    type: AlertType
    message: str

    # Optional fields
    employee_id: Optional[str] = None
    employee_name: Optional[str] = None

    shift_id: Optional[str] = None
    shift_name: Optional[str] = None

    status: AlertStatus = AlertStatus.PENDING
    priority: AlertPriority = AlertPriority.MEDIUM

    sent_via: List[AlertChannel] = field(default_factory=list)

    scheduled_time: Optional[datetime] = None
    sent_at: Optional[datetime] = None

    target_audience: TargetAudience = TargetAudience.EMPLOYEE

from dataclasses import dataclass
from datetime import date, datetime
from enum import Enum
from typing import Optional


class LeaveType(str, Enum):
    ANNUAL = "annual"
    SICK = "sick"
    UNPAID = "unpaid"
    FAMILY_RESPONSIBILITY = "family_responsibility"
    MATERNITY = "maternity"
    PATERNITY = "paternity"
    STUDY = "study"
    OTHER = "other"


class LeaveStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    CANCELLED = "cancelled"


@dataclass
class LeaveRequest:
    # Required fields
    employee_id: str
    start_date: date
    end_date: date

    # Optional fields with defaults
    leave_type: LeaveType = LeaveType.ANNUAL
    employee_name: Optional[str] = None
    total_days: float = 0
    reason: Optional[str] = None

    status: LeaveStatus = LeaveStatus.PENDING

    reviewed_by: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    review_notes: Optional[str] = None

    supporting_document: Optional[str] = None

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional


class EmployeeRole(str, Enum):
    EMPLOYEE = "employee"
    MANAGER = "manager"
    ADMIN = "admin"


@dataclass
class AllowedLocation:
    name: str
    latitude: float
    longitude: float
    radius_meters: float


@dataclass
class Employee:
    # Required fields
    employee_id: str
    full_name: str
    email: str

    # Optional fields
    phone: Optional[str] = None

    role: EmployeeRole = EmployeeRole.EMPLOYEE

    department: Optional[str] = None
    position: Optional[str] = None

    expected_daily_hours: float = 8

    is_active: bool = True
    is_clocked_in: bool = False

    current_session_id: Optional[str] = None

    allowed_locations: List[AllowedLocation] = field(default_factory=list)

    annual_leave_balance: float = 21
    sick_leave_balance: float = 30

    profile_image: Optional[str] = None

from dataclasses import dataclass
from datetime import date, datetime
from enum import Enum
from typing import Optional


class LeaveType(str, Enum):
    ANNUAL = "annual"
    SICK = "sick"
    UNPAID = "unpaid"
    FAMILY_RESPONSIBILITY = "family_responsibility"
    MATERNITY = "maternity"
    PATERNITY = "paternity"
    STUDY = "study"
    OTHER = "other"


class LeaveStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    CANCELLED = "cancelled"


@dataclass
class LeaveRequest:
    # Required fields
    employee_id: str
    start_date: date
    end_date: date

    # Optional fields
    employee_name: Optional[str] = None
    leave_type: LeaveType = LeaveType.ANNUAL

    total_days: float = 0.0
    reason: Optional[str] = None

    status: LeaveStatus = LeaveStatus.PENDING

    reviewed_by: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    review_notes: Optional[str] = None

    # URL/path to uploaded document
    supporting_document: Optional[str] = None

{
  "name": "Shift",
  "type": "object",
  "properties": {
    "name": {
      "type": "string",
      "description": "Shift name (e.g., Morning, Night)"
    },
    "start_time": {
      "type": "string",
      "description": "Shift start time (HH:MM format)"
    },
    "end_time": {
      "type": "string",
      "description": "Shift end time (HH:MM format)"
    },
    "expected_hours": {
      "type": "number",
      "default": 8
    },
    "days_of_week": {
      "type": "array",
      "items": {
        "type": "string",
        "enum": [
          "monday",
          "tuesday",
          "wednesday",
          "thursday",
          "friday",
          "saturday",
          "sunday"
        ]
      }
    },
    "assigned_employees": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "employee_id": {
            "type": "string"
          },
          "employee_name": {
            "type": "string"
          }
        }
      }
    },
    "location": {
      "type": "string"
    },
    "department": {
      "type": "string"
    },
    "is_active": {
      "type": "boolean",
      "default": true
    },
    "color": {
      "type": "string",
      "description": "Color code for calendar display"
    }
  },
  "required": [
    "name",
    "start_time",
    "end_time"
  ]
}

from dataclasses import dataclass
from datetime import datetime, date
from enum import Enum
from typing import Optional


class ClockInMethod(str, Enum):
    WEB = "web"
    MOBILE = "mobile"
    MANUAL = "manual"


class TimeEntryStatus(str, Enum):
    ACTIVE = "active"
    COMPLETED = "completed"
    AUTO_CLOSED = "auto_closed"
    CORRECTED = "corrected"


@dataclass
class Location:
    latitude: float
    longitude: float
    address: Optional[str] = None


@dataclass
class TimeEntry:
    # Required fields
    employee_id: str
    clock_in_time: datetime
    date: date

    # Optional fields
    employee_name: Optional[str] = None

    clock_out_time: Optional[datetime] = None

    clock_in_location: Optional[Location] = None
    clock_out_location: Optional[Location] = None

    clock_in_method: ClockInMethod = ClockInMethod.WEB

    status: TimeEntryStatus = TimeEntryStatus.ACTIVE

    total_hours: float = 0.0
    overtime_hours: float = 0.0

    notes: Optional[str] = None

    is_late: bool = False

    shift_id: Optional[str] = None

import streamlit as st

# ----------------------------
# CONFIG
# ----------------------------

st.set_page_config(
    page_title="TimeTrack",
    page_icon="🕒",
    layout="wide"
)

# ----------------------------
# USER DATA
# ----------------------------

user = {
    "full_name": "John Doe",
    "email": "john@example.com",
    "role": "admin"
}

# ----------------------------
# NAVIGATION
# ----------------------------

NAVIGATION = {
    "Dashboard": "🏠",
    "My Profile": "👤",
    "Employees": "👥",
    "Timesheet": "⏰",
    "Shifts": "📅",
    "Leave": "📝",
    "Alerts": "🔔",
    "Reports": "📊",
    "Settings": "⚙️"
}

# ----------------------------
# SIDEBAR
# ----------------------------

def render_sidebar():

    st.sidebar.markdown("## 🕒 TimeTrack")
    st.sidebar.caption("Attendance System")

    st.sidebar.divider()

    page = st.sidebar.radio(
        "Navigation",
        list(NAVIGATION.keys()),
        format_func=lambda x: f"{NAVIGATION[x]} {x}"
    )

    st.sidebar.divider()

    st.sidebar.markdown(
        f"""
        **{user['full_name']}**

        {user['role']}
        """
    )

    if st.sidebar.button("🚪 Sign Out"):
        st.sidebar.success("Logged out")

    return page


# ----------------------------
# PAGE CONTENT
# ----------------------------

selected_page = render_sidebar()

st.title(selected_page)

if selected_page == "Dashboard":
    st.write("Dashboard content goes here")

elif selected_page == "My Profile":
    st.write("Profile page")

elif selected_page == "Employees":
    st.write("Employees page")

elif selected_page == "Timesheet":
    st.write("Timesheet page")

elif selected_page == "Shifts":
    st.write("Shift management page")

elif selected_page == "Leave":
    st.write("Leave requests page")

elif selected_page == "Alerts":
    st.write("Alerts page")

elif selected_page == "Reports":
    st.write("Reports page")

elif selected_page == "Settings":
    st.write("Settings page")

import streamlit as st
import pandas as pd
from datetime import date

# ----------------------------------
# SESSION STATE
# ----------------------------------

if "leave_requests" not in st.session_state:
    st.session_state.leave_requests = []

if "show_form" not in st.session_state:
    st.session_state.show_form = False

# ----------------------------------
# SAMPLE DATA
# ----------------------------------

current_user = {
    "email": "thabiso@example.com",
    "full_name": "Thabiso Mngomezulu",
    "role": "admin"
}

employees = [
    {
        "employee_id": 1,
        "email": "thabiso@example.com",
        "full_name": "Thabiso Mngomezulu",
        "role": "admin",
        "annual_leave_balance": 21,
        "sick_leave_balance": 30
    }
]

current_employee = next(
    (e for e in employees if e["email"] == current_user["email"]),
    None
)

is_manager = (
    current_user["role"] in ["admin", "manager"]
)

# ----------------------------------
# HELPERS
# ----------------------------------

def create_leave_request(data):
    data["id"] = len(st.session_state.leave_requests) + 1
    data["status"] = "pending"
    st.session_state.leave_requests.append(data)

def approve_request(request_id):
    for req in st.session_state.leave_requests:
        if req["id"] == request_id:
            req["status"] = "approved"

def reject_request(request_id):
    for req in st.session_state.leave_requests:
        if req["id"] == request_id:
            req["status"] = "rejected"

# ----------------------------------
# FILTERS
# ----------------------------------

leave_requests = st.session_state.leave_requests

my_requests = [
    r for r in leave_requests
    if r["employee_id"] == current_employee["employee_id"]
]

pending_requests = [
    r for r in leave_requests
    if r["status"] == "pending"
]

approved_requests = [
    r for r in leave_requests
    if r["status"] == "approved"
]

rejected_requests = [
    r for r in leave_requests
    if r["status"] == "rejected"
]

# ----------------------------------
# HEADER
# ----------------------------------

col1, col2 = st.columns([4, 1])

with col1:
    st.title("🏖 Leave Management")
    st.caption("Request and manage your leave")

with col2:
    if st.button("➕ Request Leave"):
        st.session_state.show_form = True

# ----------------------------------
# STATS
# ----------------------------------

c1, c2, c3, c4 = st.columns(4)

with c1:
    st.metric(
        "Annual Leave",
        current_employee.get(
            "annual_leave_balance",
            21
        )
    )

with c2:
    st.metric(
        "Sick Leave",
        current_employee.get(
            "sick_leave_balance",
            30
        )
    )

with c3:
    st.metric(
        "Pending",
        len(pending_requests)
    )

with c4:
    st.metric(
        "Approved",
        len(approved_requests)
    )

# ----------------------------------
# TABS
# ----------------------------------

tab1, tab2, tab3, tab4 = st.tabs([
    "Pending",
    "My Requests",
    "Calendar",
    "Team"
])

# ----------------------------------
# PENDING
# ----------------------------------

with tab1:

    if not pending_requests:
        st.info("No pending requests")

    for req in pending_requests:

        with st.container(border=True):

            st.write(
                f"**Employee:** {req['employee_name']}"
            )

            st.write(
                f"**Leave Type:** {req['leave_type']}"
            )

            st.write(
                f"**Dates:** {req['start_date']} → {req['end_date']}"
            )

            st.write(
                f"**Reason:** {req['reason']}"
            )

            if is_manager:

                c1, c2 = st.columns(2)

                with c1:
                    if st.button(
                        "✅ Approve",
                        key=f"approve_{req['id']}"
                    ):
                        approve_request(req["id"])
                        st.rerun()

                with c2:
                    if st.button(
                        "❌ Reject",
                        key=f"reject_{req['id']}"
                    ):
                        reject_request(req["id"])
                        st.rerun()

# ----------------------------------
# MY REQUESTS
# ----------------------------------

with tab2:

    if not my_requests:
        st.info("No requests submitted")

    for req in my_requests:

        with st.container(border=True):

            st.write(
                f"**Leave Type:** {req['leave_type']}"
            )

            st.write(
                f"**Status:** {req['status']}"
            )

            st.write(
                f"**Dates:** {req['start_date']} → {req['end_date']}"
            )

# ----------------------------------
# CALENDAR
# ----------------------------------

with tab3:

    st.subheader("Leave Calendar")

    if leave_requests:

        df = pd.DataFrame(leave_requests)

        st.dataframe(
            df[
                [
                    "employee_name",
                    "leave_type",
                    "start_date",
                    "end_date",
                    "status"
                ]
            ],
            use_container_width=True
        )

    else:
        st.info("No leave data available")

# ----------------------------------
# TEAM
# ----------------------------------

with tab4:

    if is_manager:

        st.subheader("Team Availability")

        employee_df = pd.DataFrame(employees)

        st.dataframe(
            employee_df[
                [
                    "employee_id",
                    "full_name",
                    "role"
                ]
            ],
            use_container_width=True
        )

    else:
        st.warning(
            "Manager access required"
        )

# ----------------------------------
# REQUEST FORM
# ----------------------------------

if st.session_state.show_form:

    st.divider()

    st.subheader("New Leave Request")

    with st.form("leave_request_form"):

        leave_type = st.selectbox(
            "Leave Type",
            [
                "annual",
                "sick",
                "unpaid",
                "family_responsibility",
                "maternity",
                "paternity",
                "study",
                "other"
            ]
        )

        start_date = st.date_input(
            "Start Date"
        )

        end_date = st.date_input(
            "End Date"
        )

        reason = st.text_area(
            "Reason"
        )

        submit = st.form_submit_button(
            "Submit Request"
        )

        if submit:

            create_leave_request({
                "employee_id":
                    current_employee["employee_id"],
                "employee_name":
                    current_user["full_name"],
                "leave_type":
                    leave_type,
                "start_date":
                    str(start_date),
                "end_date":
                    str(end_date),
                "reason":
                    reason
            })

            st.success(
                "Leave request submitted"
            )

            st.session_state.show_form = False

            st.rerun()

import streamlit as st
from datetime import datetime


def leave_balance_card(employee, leave_requests):
    """
    Display employee leave balances.
    """

    current_year = datetime.now().year

    approved_this_year = [
        r for r in leave_requests
        if r.get("status") == "approved"
        and r.get("employee_id") == employee.get("employee_id")
        and datetime.strptime(
            r["start_date"],
            "%Y-%m-%d"
        ).year == current_year
    ]

    def get_used_days(leave_type):
        return sum(
            r.get("total_days", 0)
            for r in approved_this_year
            if r.get("leave_type") == leave_type
        )

    balances = [
        {
            "icon": "🏖️",
            "label": "Annual Leave",
            "type": "annual",
            "total": employee.get(
                "annual_leave_balance",
                21
            ),
            "used": get_used_days("annual")
        },
        {
            "icon": "🤒",
            "label": "Sick Leave",
            "type": "sick",
            "total": employee.get(
                "sick_leave_balance",
                30
            ),
            "used": get_used_days("sick")
        },
        {
            "icon": "🏠",
            "label": "Family Responsibility",
            "type": "family_responsibility",
            "total": 3,
            "used": get_used_days(
                "family_responsibility"
            )
        },
        {
            "icon": "🎓",
            "label": "Study Leave",
            "type": "study",
            "total": 5,
            "used": get_used_days("study")
        }
    ]

    st.subheader("📋 Leave Balances")

    for balance in balances:

        remaining = max(
            balance["total"] - balance["used"],
            0
        )

        percentage = (
            balance["used"] / balance["total"]
        ) * 100 if balance["total"] else 0

        st.markdown(
            f"### {balance['icon']} {balance['label']}"
        )

        col1, col2 = st.columns([3, 1])

        with col1:
            st.progress(
                min(int(percentage), 100)
            )

        with col2:
            st.metric(
                "Remaining",
                f"{remaining}/{balance['total']}"
            )

        st.caption(
            f"Used: {balance['used']} days | "
            f"Available: {remaining} days"
        )

        st.divider()

import streamlit as st
import pandas as pd
import calendar
from datetime import datetime, timedelta


LEAVE_COLORS = {
    "annual": "🟦",
    "sick": "🟥",
    "unpaid": "⬜",
    "family_responsibility": "🟪",
    "maternity": "🩷",
    "paternity": "🟪",
    "study": "🟨",
    "other": "⬛"
}


def leave_calendar(leave_requests):
    # Initialize month in session state
    if "calendar_month" not in st.session_state:
        st.session_state.calendar_month = datetime.today().replace(day=1)

    current_month = st.session_state.calendar_month

    # Header
    col1, col2, col3 = st.columns([1, 3, 1])

    with col1:
        if st.button("⬅ Previous"):
            year = current_month.year
            month = current_month.month - 1

            if month == 0:
                month = 12
                year -= 1

            st.session_state.calendar_month = datetime(
                year,
                month,
                1
            )
            st.rerun()

    with col2:
        st.markdown(
            f"## 📅 {current_month.strftime('%B %Y')}"
        )

    with col3:
        if st.button("Next ➡"):
            year = current_month.year
            month = current_month.month + 1

            if month == 13:
                month = 1
                year += 1

            st.session_state.calendar_month = datetime(
                year,
                month,
                1
            )
            st.rerun()

    # Approved requests only
    approved_requests = [
        r for r in leave_requests
        if r.get("status") == "approved"
    ]

    # Calendar generation
    cal = calendar.Calendar(firstweekday=0)

    month_days = cal.monthdatescalendar(
        current_month.year,
        current_month.month
    )

    weekday_names = [
        "Mon",
        "Tue",
        "Wed",
        "Thu",
        "Fri",
        "Sat",
        "Sun"
    ]

    # Weekday header
    cols = st.columns(7)

    for i, day in enumerate(weekday_names):
        cols[i].markdown(
            f"**{day}**"
        )

    # Calendar grid
    for week in month_days:

        cols = st.columns(7)

        for i, day in enumerate(week):

            leave_entries = []

            for leave in approved_requests:

                start = datetime.strptime(
                    leave["start_date"],
                    "%Y-%m-%d"
                ).date()

                end = datetime.strptime(
                    leave["end_date"],
                    "%Y-%m-%d"
                ).date()

                if start <= day <= end:

                    icon = LEAVE_COLORS.get(
                        leave["leave_type"],
                        "⬜"
                    )

                    leave_entries.append(
                        f"{icon} {leave['employee_name'].split()[0]}"
                    )

            day_text = f"**{day.day}**\n\n"

            if leave_entries:
                day_text += "\n".join(
                    leave_entries[:3]
                )

                if len(leave_entries) > 3:
                    day_text += (
                        f"\n+{len(leave_entries)-3} more"
                    )

            cols[i].markdown(day_text)

    # Legend
    st.divider()

    st.markdown("### Leave Types")

    legend_cols = st.columns(4)

    legend_items = [
        ("annual", "Annual Leave"),
        ("sick", "Sick Leave"),
        ("family_responsibility", "Family Leave"),
        ("study", "Study Leave")
    ]

    for idx, (leave_type, label) in enumerate(
        legend_items
    ):
        with legend_cols[idx]:
            st.write(
                f"{LEAVE_COLORS[leave_type]} {label}"
            )

import streamlit as st
from datetime import datetime


LEAVE_TYPE_LABELS = {
    "annual": "Annual Leave",
    "sick": "Sick Leave",
    "unpaid": "Unpaid Leave",
    "family_responsibility": "Family Responsibility",
    "maternity": "Maternity Leave",
    "paternity": "Paternity Leave",
    "study": "Study Leave",
    "other": "Other"
}


def leave_request_card(
    request,
    show_actions=False,
    on_approve=None,
    on_reject=None
):
    """
    Display a leave request card.
    """

    status_icons = {
        "pending": "⏳",
        "approved": "✅",
        "rejected": "❌",
        "cancelled": "⚫"
    }

    employee_name = request.get(
        "employee_name",
        "Unknown Employee"
    )

    initials = "".join(
        [name[0] for name in employee_name.split()]
    )[:2].upper()

    leave_type = LEAVE_TYPE_LABELS.get(
        request.get("leave_type"),
        request.get("leave_type")
    )

    start_date = datetime.strptime(
        request["start_date"],
        "%Y-%m-%d"
    )

    end_date = datetime.strptime(
        request["end_date"],
        "%Y-%m-%d"
    )

    status = request.get(
        "status",
        "pending"
    )

    with st.container(border=True):

        # Header
        col1, col2 = st.columns([4, 1])

        with col1:
            st.markdown(
                f"""
                **👤 {employee_name}**

                {leave_type}
                """
            )

        with col2:
            st.write(
                f"{status_icons.get(status,'⏳')} "
                f"**{status.title()}**"
            )

        # Dates
        st.write(
            f"📅 {start_date.strftime('%b %d')} "
            f"→ "
            f"{end_date.strftime('%b %d, %Y')}"
        )

        total_days = request.get(
            "total_days",
            0
        )

        st.caption(
            f"🗓️ {total_days} day"
            f"{'s' if total_days != 1 else ''}"
        )

        # Reason
        if request.get("reason"):
            st.info(request["reason"])

        # Manager Actions
        if (
            show_actions
            and status == "pending"
        ):

            col1, col2 = st.columns(2)

            with col1:
                if st.button(
                    "✅ Approve",
                    key=f"approve_{request['id']}"
                ):
                    if on_approve:
                        on_approve(request)

            with col2:
                if st.button(
                    "❌ Reject",
                    key=f"reject_{request['id']}"
                ):
                    if on_reject:
                        on_reject(request)

        # Review Info
        if request.get("reviewed_by"):

            review_date = ""

            if request.get("reviewed_at"):
                review_date = datetime.strptime(
                    request["reviewed_at"],
                    "%Y-%m-%d"
                ).strftime("%b %d, %Y")

            action = (
                "Approved"
                if status == "approved"
                else "Rejected"
            )

            st.caption(
                f"{action} by "
                f"{request['reviewed_by']} "
                f"{review_date}"
            )

import streamlit as st
from datetime import date


LEAVE_TYPES = {
    "annual": "Annual Leave",
    "sick": "Sick Leave",
    "unpaid": "Unpaid Leave",
    "family_responsibility": "Family Responsibility",
    "maternity": "Maternity Leave",
    "paternity": "Paternity Leave",
    "study": "Study Leave",
    "other": "Other"
}


def leave_request_form(employee):
    """
    Leave Request Form

    Returns:
        dict | None
    """

    with st.form("leave_request_form"):

        st.subheader("📅 Request Leave")

        leave_type = st.selectbox(
            "Leave Type",
            options=list(LEAVE_TYPES.keys()),
            format_func=lambda x: LEAVE_TYPES[x]
        )

        col1, col2 = st.columns(2)

        with col1:
            start_date = st.date_input(
                "Start Date",
                value=date.today()
            )

        with col2:
            end_date = st.date_input(
                "End Date",
                value=date.today(),
                min_value=start_date
            )

        total_days = (
            (end_date - start_date).days + 1
        )

        if total_days > 0:
            st.info(
                f"Total: {total_days} "
                f"day{'s' if total_days != 1 else ''} requested"
            )

        reason = st.text_area(
            "Reason (Optional)",
            placeholder="Please provide a reason for your leave request...",
            height=100
        )

        submitted = st.form_submit_button(
            "Submit Request"
        )

        if submitted:

            leave_request = {
                "employee_id": employee["employee_id"],
                "employee_name": employee["full_name"],
                "leave_type": leave_type,
                "start_date": start_date.strftime("%Y-%m-%d"),
                "end_date": end_date.strftime("%Y-%m-%d"),
                "total_days": total_days,
                "reason": reason,
                "status": "pending"
            }

            return leave_request

    return None

import streamlit as st
import pandas as pd
from datetime import datetime, timedelta


def my_profile_page(
    current_user,
    employees,
    time_entries,
    leave_requests
):
    """
    My Profile Page
    """

    # Find employee profile
    current_employee = next(
        (
            emp
            for emp in employees
            if emp["email"] == current_user["email"]
        ),
        None
    )

    if not current_employee:
        st.error(
            "Profile not found. Contact administrator."
        )
        return

    # Employee records
    my_entries = [
        e for e in time_entries
        if e["employee_id"]
        == current_employee["employee_id"]
    ]

    my_leave = [
        r for r in leave_requests
        if r["employee_id"]
        == current_employee["employee_id"]
    ]

    # Date calculations
    today = datetime.today().date()

    week_start = today - timedelta(
        days=today.weekday()
    )

    week_end = week_start + timedelta(days=6)

    month_start = today.replace(day=1)

    # Weekly entries
    weekly_entries = []

    for entry in my_entries:

        entry_date = datetime.strptime(
            entry["date"],
            "%Y-%m-%d"
        ).date()

        if week_start <= entry_date <= week_end:
            weekly_entries.append(entry)

    # Monthly entries
    monthly_entries = []

    for entry in my_entries:

        entry_date = datetime.strptime(
            entry["date"],
            "%Y-%m-%d"
        ).date()

        if (
            entry_date.month == today.month
            and entry_date.year == today.year
        ):
            monthly_entries.append(entry)

    # Stats
    weekly_hours = sum(
        e.get("total_hours", 0)
        for e in weekly_entries
    )

    monthly_hours = sum(
        e.get("total_hours", 0)
        for e in monthly_entries
    )

    monthly_overtime = sum(
        e.get("overtime_hours", 0)
        for e in monthly_entries
    )

    expected_weekly_hours = (
        current_employee.get(
            "expected_daily_hours",
            8
        ) * 5
    )

    # Leave calculations
    approved_leave = [
        r for r in my_leave
        if r.get("status") == "approved"
    ]

    used_annual = sum(
        r.get("total_days", 0)
        for r in approved_leave
        if r.get("leave_type") == "annual"
    )

    used_sick = sum(
        r.get("total_days", 0)
        for r in approved_leave
        if r.get("leave_type") == "sick"
    )

    pending_leave = len([
        r for r in my_leave
        if r.get("status") == "pending"
    ])

    # --------------------------------------------------
    # PROFILE HEADER
    # --------------------------------------------------

    st.title("👤 My Profile")

    col1, col2 = st.columns([1, 5])

    with col1:

        initials = "".join(
            [
                n[0]
                for n in current_employee[
                    "full_name"
                ].split()
            ]
        )[:2]

        st.markdown(
            f"""
            <div style="
                width:80px;
                height:80px;
                border-radius:50%;
                background:#2563eb;
                color:white;
                display:flex;
                align-items:center;
                justify-content:center;
                font-size:28px;
                font-weight:bold;">
                {initials}
            </div>
            """,
            unsafe_allow_html=True
        )

    with col2:

        st.subheader(
            current_employee["full_name"]
        )

        st.write(
            current_employee.get(
                "department",
                "N/A"
            )
        )

        if current_employee.get(
            "is_clocked_in",
            False
        ):
            st.success("Currently Working")

    st.divider()

    # Employee Info
    c1, c2, c3, c4 = st.columns(4)

    with c1:
        st.caption("Email")
        st.write(
            current_employee.get(
                "email",
                "-"
            )
        )

    with c2:
        st.caption("Phone")
        st.write(
            current_employee.get(
                "phone",
                "-"
            )
        )

    with c3:
        st.caption("Department")
        st.write(
            current_employee.get(
                "department",
                "-"
            )
        )

    with c4:
        st.caption("Employee ID")
        st.write(
            current_employee.get(
                "employee_id",
                "-"
            )
        )

    st.divider()

    # --------------------------------------------------
    # DASHBOARD
    # --------------------------------------------------

    left, right = st.columns([1, 2])

    # LEFT COLUMN
    with left:

        st.subheader("⏰ Clock Status")

        if current_employee.get(
            "is_clocked_in"
        ):
            st.success("Clocked In")
        else:
            st.warning("Clocked Out")

        st.subheader("📈 Weekly Progress")

        progress = min(
            weekly_hours /
            expected_weekly_hours,
            1
        )

        st.progress(progress)

        st.write(
            f"{weekly_hours:.1f} / "
            f"{expected_weekly_hours} hrs"
        )

        st.subheader("🏖 Leave Balance")

        annual_remaining = (
            current_employee.get(
                "annual_leave_balance",
                21
            ) - used_annual
        )

        sick_remaining = (
            current_employee.get(
                "sick_leave_balance",
                30
            ) - used_sick
        )

        st.metric(
            "Annual Leave",
            f"{annual_remaining} days"
        )

        st.metric(
            "Sick Leave",
            f"{sick_remaining} days"
        )

        st.metric(
            "Pending Requests",
            pending_leave
        )

    # RIGHT COLUMN
    with right:

        st.subheader("📊 Statistics")

        a, b, c, d = st.columns(4)

        a.metric(
            "Week",
            f"{weekly_hours:.1f}h"
        )

        b.metric(
            "Month",
            f"{monthly_hours:.1f}h"
        )

        c.metric(
            "Overtime",
            f"{monthly_overtime:.1f}h"
        )

        d.metric(
            "Days Worked",
            len(monthly_entries)
        )

        st.divider()

        tab1, tab2 = st.tabs(
            ["Week", "Month"]
        )

        with tab1:

            st.subheader(
                "Weekly Timesheet"
            )

            if weekly_entries:
                st.dataframe(
                    pd.DataFrame(
                        weekly_entries
                    ),
                    use_container_width=True
                )
            else:
                st.info(
                    "No entries this week."
                )

        with tab2:

            st.subheader(
                "Monthly Timesheet"
            )

            if monthly_entries:
                st.dataframe(
                    pd.DataFrame(
                        monthly_entries
                    ),
                    use_container_width=True
                )
            else:
                st.info(
                    "No entries this month."
                )

import streamlit as st
import pandas as pd
from datetime import datetime, date
from dateutil.relativedelta import relativedelta
import calendar


def reports_page(employees, time_entries):
    st.title("📊 Reports")
    st.caption("Attendance and performance overview")

    # -----------------------------
    # Month Selector
    # -----------------------------
    months = []

    for i in range(12):
        d = datetime.today() - relativedelta(months=i)

        months.append({
            "value": d.strftime("%Y-%m"),
            "label": d.strftime("%B %Y")
        })

    col1, col2 = st.columns([3, 1])

    with col1:
        selected_month = st.selectbox(
            "Select Month",
            options=[m["value"] for m in months],
            format_func=lambda x: next(
                m["label"]
                for m in months
                if m["value"] == x
            )
        )

    with col2:
        export = st.button("📥 Export")

    # -----------------------------
    # Date Range
    # -----------------------------
    year, month = map(
        int,
        selected_month.split("-")
    )

    start_date = date(year, month, 1)

    last_day = calendar.monthrange(
        year,
        month
    )[1]

    end_date = date(
        year,
        month,
        last_day
    )

    # -----------------------------
    # Filter Entries
    # -----------------------------
    filtered_entries = []

    for entry in time_entries:

        entry_date = datetime.strptime(
            entry["date"],
            "%Y-%m-%d"
        ).date()

        if start_date <= entry_date <= end_date:
            filtered_entries.append(entry)

    # -----------------------------
    # Attendance Summary
    # -----------------------------
    workdays = pd.bdate_range(
        start=start_date,
        end=end_date
    )

    total_workdays = len(workdays)

    attendance_summary = []

    for emp in employees:

        emp_entries = [
            e for e in filtered_entries
            if e["employee_id"]
            == emp["employee_id"]
        ]

        days_worked = len(
            set(
                e["date"]
                for e in emp_entries
            )
        )

        total_hours = sum(
            e.get("total_hours", 0)
            for e in emp_entries
        )

        overtime = sum(
            e.get("overtime_hours", 0)
            for e in emp_entries
        )

        attendance_rate = (
            round(
                (
                    days_worked /
                    total_workdays
                ) * 100,
                1
            )
            if total_workdays > 0
            else 0
        )

        attendance_summary.append({
            "employee_id":
                emp["employee_id"],
            "Employee":
                emp["full_name"],
            "Department":
                emp.get(
                    "department",
                    "-"
                ),
            "Days Worked":
                days_worked,
            "Hours":
                total_hours,
            "Overtime":
                overtime,
            "Attendance %":
                attendance_rate
        })

    # -----------------------------
    # Summary Metrics
    # -----------------------------
    total_employees = len(employees)

    total_hours_worked = sum(
        e["Hours"]
        for e in attendance_summary
    )

    total_overtime = sum(
        e["Overtime"]
        for e in attendance_summary
    )

    avg_attendance = round(
        (
            sum(
                e["Attendance %"]
                for e in attendance_summary
            )
            / len(attendance_summary)
        ),
        1
    ) if attendance_summary else 0

    m1, m2, m3, m4 = st.columns(4)

    with m1:
        st.metric(
            "Employees",
            total_employees
        )

    with m2:
        st.metric(
            "Total Hours",
            f"{total_hours_worked:.0f}"
        )

    with m3:
        st.metric(
            "Overtime",
            f"{total_overtime:.1f}h"
        )

    with m4:
        st.metric(
            "Avg Attendance",
            f"{avg_attendance}%"
        )

    st.divider()

    # -----------------------------
    # Tabs
    # -----------------------------
    attendance_tab, overtime_tab = st.tabs(
        [
            "Attendance",
            "Overtime"
        ]
    )

    # -----------------------------
    # Attendance Tab
    # -----------------------------
    with attendance_tab:

        st.subheader(
            "Attendance Report"
        )

        if attendance_summary:

            attendance_df = pd.DataFrame(
                [
                    {
                        "Employee":
                            e["Employee"],
                        "Department":
                            e["Department"],
                        "Days Worked":
                            e["Days Worked"],
                        "Hours":
                            round(
                                e["Hours"],
                                1
                            ),
                        "Attendance %":
                            e["Attendance %"]
                    }
                    for e
                    in attendance_summary
                ]
            )

            st.dataframe(
                attendance_df,
                use_container_width=True
            )

        else:
            st.info(
                "No attendance data available."
            )

    # -----------------------------
    # Overtime Tab
    # -----------------------------
    with overtime_tab:

        st.subheader(
            "Overtime Report"
        )

        if attendance_summary:

            overtime_df = pd.DataFrame(
                [
                    {
                        "Employee":
                            e["Employee"],
                        "Overtime Hours":
                            round(
                                e["Overtime"],
                                1
                            )
                    }
                    for e
                    in attendance_summary
                ]
            )

            st.dataframe(
                overtime_df,
                use_container_width=True
            )

        else:
            st.info(
                "No overtime data available."
            )

    # -----------------------------
    # Export CSV
    # -----------------------------
    if export and attendance_summary:

        csv = pd.DataFrame(
            attendance_summary
        ).to_csv(
            index=False
        )

        st.download_button(
            label="⬇ Download CSV",
            data=csv,
            file_name=f"attendance_report_{selected_month}.csv",
            mime="text/csv"
        )

import streamlit as st

# Default settings
if "settings" not in st.session_state:
    st.session_state.settings = {
        "company_name": "",
        "default_daily_hours": 8,
        "default_weekly_hours": 40,
        "week_start_day": "monday",
        "overtime_multiplier": 1.5,
        "enable_geofencing": False,
        "geofence_radius_meters": 100,
        "office_locations": [],
        "auto_clock_out_hours": 12,
        "grace_period_minutes": 15,
        "currency": "ZAR",
        "timezone": "Africa/Johannesburg",
    }

settings = st.session_state.settings

st.set_page_config(page_title="Settings", layout="wide")

st.title("⚙️ Settings")
st.caption("Configure your system")

# -----------------------------
# Company Info
# -----------------------------
st.subheader("Company Info")

settings["company_name"] = st.text_input(
    "Company Name",
    value=settings["company_name"]
)

settings["currency"] = st.selectbox(
    "Currency",
    ["ZAR", "USD"],
    index=["ZAR", "USD"].index(settings["currency"])
)

st.divider()

# -----------------------------
# Working Hours
# -----------------------------
st.subheader("Working Hours")

col1, col2 = st.columns(2)

with col1:
    settings["default_daily_hours"] = st.number_input(
        "Daily Hours",
        min_value=0,
        value=settings["default_daily_hours"]
    )

with col2:
    settings["default_weekly_hours"] = st.number_input(
        "Weekly Hours",
        min_value=0,
        value=settings["default_weekly_hours"]
    )

st.divider()

# -----------------------------
# Location Settings
# -----------------------------
st.subheader("Location Settings")

settings["enable_geofencing"] = st.checkbox(
    "Enable Geofencing",
    value=settings["enable_geofencing"]
)

if settings["enable_geofencing"]:

    settings["geofence_radius_meters"] = st.number_input(
        "Radius (meters)",
        min_value=0,
        value=settings["geofence_radius_meters"]
    )

    st.markdown("### Locations")

    if st.button("➕ Add Location"):
        settings["office_locations"].append({
            "name": "",
            "address": "",
            "latitude": 0.0,
            "longitude": 0.0
        })

    remove_index = None

    for i, loc in enumerate(settings["office_locations"]):

        st.markdown(f"#### Location {i + 1}")

        loc["name"] = st.text_input(
            f"Name {i}",
            value=loc["name"],
            key=f"name_{i}"
        )

        loc["address"] = st.text_input(
            f"Address {i}",
            value=loc["address"],
            key=f"address_{i}"
        )

        col1, col2 = st.columns(2)

        with col1:
            loc["latitude"] = st.number_input(
                f"Latitude {i}",
                value=float(loc["latitude"]),
                key=f"lat_{i}"
            )

        with col2:
            loc["longitude"] = st.number_input(
                f"Longitude {i}",
                value=float(loc["longitude"]),
                key=f"lng_{i}"
            )

        if st.button("🗑 Remove", key=f"remove_{i}"):
            remove_index = i

    if remove_index is not None:
        settings["office_locations"].pop(remove_index)
        st.rerun()

st.divider()

# -----------------------------
# Save
# -----------------------------
if st.button("💾 Save Settings"):
    st.success("Settings saved!")

    # Replace with database/API call
    print(settings)

    st.json(settings)

import streamlit as st

DAYS_OF_WEEK = [
    ("monday", "Mon"),
    ("tuesday", "Tue"),
    ("wednesday", "Wed"),
    ("thursday", "Thu"),
    ("friday", "Fri"),
    ("saturday", "Sat"),
    ("sunday", "Sun"),
]

COLORS = [
    "#3b82f6",
    "#8b5cf6",
    "#ec4899",
    "#f97316",
    "#10b981",
    "#06b6d4",
    "#6366f1",
    "#84cc16",
]


def shift_form(shift=None):
    """Create/Edit Shift Form"""

    default_shift = {
        "name": "",
        "start_time": "09:00",
        "end_time": "17:00",
        "expected_hours": 8,
        "days_of_week": [
            "monday",
            "tuesday",
            "wednesday",
            "thursday",
            "friday",
        ],
        "location": "",
        "department": "",
        "color": "#3b82f6",
        "is_active": True,
    }

    if shift:
        default_shift.update(shift)

    title = "Edit Shift" if shift else "Create New Shift"

    st.subheader(title)

    with st.form("shift_form"):

        name = st.text_input(
            "Shift Name *",
            value=default_shift["name"],
            placeholder="Morning Shift, Night Shift"
        )

        col1, col2 = st.columns(2)

        with col1:
            start_time = st.time_input(
                "Start Time"
            )

        with col2:
            end_time = st.time_input(
                "End Time"
            )

        st.write("### Days of Week")

        selected_days = []

        cols = st.columns(7)

        for idx, (day_id, label) in enumerate(DAYS_OF_WEEK):
            with cols[idx]:
                if st.checkbox(
                    label,
                    value=day_id in default_shift["days_of_week"],
                    key=day_id
                ):
                    selected_days.append(day_id)

        col1, col2 = st.columns(2)

        with col1:
            location = st.text_input(
                "Location",
                value=default_shift["location"],
                placeholder="Main Office"
            )

        with col2:
            department = st.text_input(
                "Department",
                value=default_shift["department"],
                placeholder="Security"
            )

        color = st.selectbox(
            "Color",
            COLORS,
            index=COLORS.index(default_shift["color"])
        )

        expected_hours = st.number_input(
            "Expected Hours",
            min_value=0.0,
            value=float(default_shift["expected_hours"]),
            step=0.5
        )

        is_active = st.checkbox(
            "Active",
            value=default_shift["is_active"]
        )

        submitted = st.form_submit_button(
            "Update Shift" if shift else "Create Shift"
        )

        if submitted:

            form_data = {
                "name": name,
                "start_time": str(start_time),
                "end_time": str(end_time),
                "expected_hours": expected_hours,
                "days_of_week": selected_days,
                "location": location,
                "department": department,
                "color": color,
                "is_active": is_active,
            }

            st.success("Shift saved successfully!")
            st.json(form_data)

            return form_data

    return None


# Example usage
st.title("Shift Management")

shift_form()

import streamlit as st
import time

DAY_LABELS = {
    "monday": "Mon",
    "tuesday": "Tue",
    "wednesday": "Wed",
    "thursday": "Thu",
    "friday": "Fri",
    "saturday": "Sat",
    "sunday": "Sun",
}


# -------------------------------------
# Session State
# -------------------------------------
if "shifts" not in st.session_state:
    st.session_state.shifts = []

if "employees" not in st.session_state:
    st.session_state.employees = []

if "show_form" not in st.session_state:
    st.session_state.show_form = False

if "editing_shift" not in st.session_state:
    st.session_state.editing_shift = None


# -------------------------------------
# Create / Update Shift
# -------------------------------------
def save_shift(data):

    editing_shift = st.session_state.editing_shift

    if editing_shift:
        for i, shift in enumerate(st.session_state.shifts):
            if shift["id"] == editing_shift["id"]:
                st.session_state.shifts[i].update(data)
                break
    else:
        data["id"] = int(time.time() * 1000)
        data["assigned_employees"] = []
        st.session_state.shifts.append(data)

    st.session_state.show_form = False
    st.session_state.editing_shift = None


# -------------------------------------
# Delete Shift
# -------------------------------------
def delete_shift(shift_id):
    st.session_state.shifts = [
        s for s in st.session_state.shifts
        if s["id"] != shift_id
    ]


# -------------------------------------
# Assign / Remove Employee
# -------------------------------------
def toggle_employee(shift_id, employee):

    for shift in st.session_state.shifts:

        if shift["id"] != shift_id:
            continue

        assigned = shift.get("assigned_employees", [])

        exists = any(
            e["employee_id"] == employee["employee_id"]
            for e in assigned
        )

        if exists:
            shift["assigned_employees"] = [
                e for e in assigned
                if e["employee_id"] != employee["employee_id"]
            ]
        else:
            assigned.append({
                "employee_id": employee["employee_id"],
                "employee_name": employee["full_name"]
            })

            shift["assigned_employees"] = assigned


# -------------------------------------
# Header
# -------------------------------------
st.title("📅 Shift Scheduling")
st.caption("Manage work shifts")

if st.button("➕ Create Shift"):
    st.session_state.editing_shift = None
    st.session_state.show_form = True


# -------------------------------------
# Shift Form
# -------------------------------------
if st.session_state.show_form:

    with st.form("shift_form"):

        shift = st.session_state.editing_shift or {}

        name = st.text_input(
            "Shift Name",
            value=shift.get("name", "")
        )

        col1, col2 = st.columns(2)

        with col1:
            start_time = st.text_input(
                "Start Time",
                value=shift.get("start_time", "09:00")
            )

        with col2:
            end_time = st.text_input(
                "End Time",
                value=shift.get("end_time", "17:00")
            )

        location = st.text_input(
            "Location",
            value=shift.get("location", "")
        )

        department = st.text_input(
            "Department",
            value=shift.get("department", "")
        )

        selected_days = st.multiselect(
            "Days of Week",
            list(DAY_LABELS.keys()),
            default=shift.get(
                "days_of_week",
                ["monday", "tuesday", "wednesday",
                 "thursday", "friday"]
            )
        )

        submitted = st.form_submit_button(
            "Update Shift"
            if st.session_state.editing_shift
            else "Create Shift"
        )

        if submitted:

            save_shift({
                "name": name,
                "start_time": start_time,
                "end_time": end_time,
                "days_of_week": selected_days,
                "location": location,
                "department": department,
            })

            st.rerun()


# -------------------------------------
# Empty State
# -------------------------------------
if len(st.session_state.shifts) == 0:

    st.info("⏰ No shifts yet")

# -------------------------------------
# Shift Cards
# -------------------------------------
else:

    cols = st.columns(3)

    for index, shift in enumerate(st.session_state.shifts):

        with cols[index % 3]:

            with st.container(border=True):

                st.subheader(shift["name"])

                st.caption(
                    f"{shift['start_time']} - {shift['end_time']}"
                )

                days = [
                    DAY_LABELS.get(day, day)
                    for day in shift.get("days_of_week", [])
                ]

                st.write("**Days:**", ", ".join(days))

                if shift.get("location"):
                    st.write(
                        f"📍 {shift['location']}"
                    )

                assigned_count = len(
                    shift.get(
                        "assigned_employees",
                        []
                    )
                )

                st.write(
                    f"👥 {assigned_count} assigned"
                )

                c1, c2 = st.columns(2)

                with c1:
                    if st.button(
                        "Edit",
                        key=f"edit_{shift['id']}"
                    ):
                        st.session_state.editing_shift = shift
                        st.session_state.show_form = True
                        st.rerun()

                with c2:
                    if st.button(
                        "Delete",
                        key=f"delete_{shift['id']}"
                    ):
                        delete_shift(shift["id"])
                        st.rerun()

import streamlit as st
from datetime import datetime


def get_employee_status(employee, leave_requests):
    """
    Determine employee status:
    - on_leave
    - working
    - not_clocked_in
    """

    today = datetime.now().date()

    # Check approved leave
    for leave in leave_requests:
        if (
            leave["status"] == "approved"
            and leave["employee_id"] == employee["employee_id"]
        ):
            start = datetime.fromisoformat(
                leave["start_date"]
            ).date()

            end = datetime.fromisoformat(
                leave["end_date"]
            ).date()

            if start <= today <= end:
                return {
                    "status": "on_leave",
                    "leave_type": leave["leave_type"],
                }

    # Check attendance
    if employee.get("is_clocked_in"):
        return {"status": "working"}

    return {"status": "not_clocked_in"}


def render_team_availability(
    employees,
    leave_requests,
    time_entries=None,
):
    """
    Team Availability Widget
    """

    active_employees = [
        e for e in employees
        if e.get("is_active", True)
    ]

    working_count = sum(
        1
        for e in active_employees
        if get_employee_status(
            e,
            leave_requests
        )["status"]
        == "working"
    )

    on_leave_count = sum(
        1
        for e in active_employees
        if get_employee_status(
            e,
            leave_requests
        )["status"]
        == "on_leave"
    )

    st.subheader("👥 Team Availability")

    col1, col2 = st.columns(2)

    with col1:
        st.success(f"{working_count} Working")

    with col2:
        st.warning(f"{on_leave_count} On Leave")

    st.divider()

    if not active_employees:
        st.info("No active employees found.")
        return

    for employee in active_employees:

        status_info = get_employee_status(
            employee,
            leave_requests
        )

        status = status_info["status"]

        if status == "working":
            badge = "🟢 Working"

        elif status == "on_leave":

            leave_type = (
                status_info.get(
                    "leave_type",
                    "Leave"
                )
                .replace("_", " ")
                .title()
            )

            badge = f"🟡 {leave_type}"

        else:
            badge = "⚪ Not Clocked In"

        initials = "".join(
            [
                name[0]
                for name in employee.get(
                    "full_name",
                    ""
                ).split()
            ]
        )[:2].upper()

        position = (
            employee.get("position")
            or employee.get("department")
            or "Employee"
        )

        with st.container(border=True):

            col1, col2 = st.columns(
                [3, 1]
            )

            with col1:
                st.markdown(
                    f"""
                    **{employee['full_name']}**  
                    {position}  
                    *({initials})*
                    """
                )

            with col2:
                st.write(badge)


# --------------------------------------------------
# Example Usage
# --------------------------------------------------

employees = [
    {
        "id": 1,
        "employee_id": 1001,
        "full_name": "John Smith",
        "position": "Security Officer",
        "is_active": True,
        "is_clocked_in": True,
    },
    {
        "id": 2,
        "employee_id": 1002,
        "full_name": "Sarah Jones",
        "department": "Operations",
        "is_active": True,
        "is_clocked_in": False,
    },
]

leave_requests = [
    {
        "employee_id": 1002,
        "status": "approved",
        "start_date": "2026-06-01",
        "end_date": "2026-06-15",
        "leave_type": "annual_leave",
    }
]

render_team_availability(
    employees,
    leave_requests
)

import streamlit as st
import pandas as pd
from datetime import datetime, timedelta


# ----------------------------------
# Session State
# ----------------------------------
if "employees" not in st.session_state:
    st.session_state.employees = []

if "time_entries" not in st.session_state:
    st.session_state.time_entries = []


# ----------------------------------
# Date Helpers
# ----------------------------------
today = datetime.today()

def get_week_range(date):
    start = date - timedelta(days=date.weekday())
    end = start + timedelta(days=6)
    return start.date(), end.date()

def get_month_range(date):
    start = date.replace(day=1)

    if start.month == 12:
        next_month = start.replace(
            year=start.year + 1,
            month=1
        )
    else:
        next_month = start.replace(
            month=start.month + 1
        )

    end = next_month - timedelta(days=1)

    return start.date(), end.date()


# ----------------------------------
# Filters
# ----------------------------------
st.title("📅 Timesheet")

col1, col2, col3 = st.columns([1, 1, 1])

with col1:
    view_mode = st.selectbox(
        "View",
        ["week", "month"]
    )

if view_mode == "week":
    date_from, date_to = get_week_range(today)
else:
    date_from, date_to = get_month_range(today)

with col2:

    employee_options = {
        "All Employees": "all"
    }

    for emp in st.session_state.employees:
        employee_options[
            emp["full_name"]
        ] = emp["employee_id"]

    selected_label = st.selectbox(
        "Employee",
        list(employee_options.keys())
    )

selected_employee = employee_options[
    selected_label
]

with col3:
    st.write("")
    st.write("")
    st.button("⬇ Export")


st.caption(
    f"{date_from.strftime('%b %d')} - "
    f"{date_to.strftime('%b %d, %Y')}"
)

# ----------------------------------
# Filter Entries
# ----------------------------------
filtered_entries = []

for entry in st.session_state.time_entries:

    entry_date = datetime.strptime(
        entry["date"],
        "%Y-%m-%d"
    ).date()

    in_range = (
        date_from <= entry_date <= date_to
    )

    employee_match = (
        selected_employee == "all"
        or entry["employee_id"]
        == selected_employee
    )

    if in_range and employee_match:
        filtered_entries.append(entry)

# ----------------------------------
# Summary
# ----------------------------------
total_hours = sum(
    e.get("total_hours", 0)
    for e in filtered_entries
)

total_overtime = sum(
    e.get("overtime_hours", 0)
    for e in filtered_entries
)

days_worked = len(
    set(e["date"] for e in filtered_entries)
)

avg_hours = (
    total_hours / days_worked
    if days_worked > 0
    else 0
)

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(
        "Total Hours",
        f"{total_hours:.1f}h"
    )

with col2:
    st.metric(
        "Overtime",
        f"{total_overtime:.1f}h"
    )

with col3:
    st.metric(
        "Days Worked",
        days_worked
    )

with col4:
    st.metric(
        "Avg / Day",
        f"{avg_hours:.1f}h"
    )

# ----------------------------------
# Daily Chart Data
# ----------------------------------
daily_rows = []

current_day = date_from

while current_day <= date_to:

    day_string = current_day.strftime(
        "%Y-%m-%d"
    )

    entries = [
        e for e in filtered_entries
        if e["date"] == day_string
    ]

    hours = sum(
        e.get("total_hours", 0)
        for e in entries
    )

    overtime = sum(
        e.get("overtime_hours", 0)
        for e in entries
    )

    daily_rows.append({
        "Day": current_day.strftime("%a"),
        "Hours": hours,
        "Overtime": overtime
    })

    current_day += timedelta(days=1)

# ----------------------------------
# Chart
# ----------------------------------
st.subheader("Daily Hours")

if daily_rows:

    chart_df = pd.DataFrame(
        daily_rows
    ).set_index("Day")

    st.bar_chart(
        chart_df[["Hours"]]
    )

# ----------------------------------
# Timesheet Table
# ----------------------------------
st.subheader("Timesheet Entries")

if filtered_entries:

    df = pd.DataFrame(
        filtered_entries
    )

    if selected_employee != "all":
        columns = [
            c for c in df.columns
            if c != "employee_name"
        ]
        df = df[columns]

    st.dataframe(
        df,
        use_container_width=True
    )

else:
    st.info(
        "No timesheet entries found."
    )

import streamlit as st
import pandas as pd
from datetime import datetime


def format_duration(hours):
    """Convert decimal hours into Xh Ym format"""
    if not hours:
        return "-"

    h = int(hours)
    m = round((hours - h) * 60)

    return f"{h}h {m}m"


def get_status_icon(status):
    icons = {
        "active": "🟢",
        "completed": "🔵",
        "auto_closed": "🟡",
        "corrected": "🟣",
    }

    return icons.get(status, "⚪")


def render_timesheet_table(
    entries,
    show_employee=False
):
    """
    Timesheet Table Component
    """

    st.subheader("⏱ Time Entries")

    # Sort newest first
    sorted_entries = sorted(
        entries,
        key=lambda x: x.get(
            "clock_in_time",
            ""
        ),
        reverse=True
    )

    # Empty state
    if not sorted_entries:
        st.info("No time entries found")
        return

    rows = []

    for entry in sorted_entries:

        row = {}

        if show_employee:
            row["Employee"] = entry.get(
                "employee_name",
                "-"
            )

        # Date
        try:
            date_obj = datetime.fromisoformat(
                entry["date"]
            )

            date_display = date_obj.strftime(
                "%a, %b %d"
            )
        except:
            date_display = entry.get(
                "date",
                "-"
            )

        if entry.get("is_late"):
            date_display += " ⚠️"

        row["Date"] = date_display

        # Clock In
        try:
            clock_in = datetime.fromisoformat(
                entry["clock_in_time"]
            )

            clock_in_display = clock_in.strftime(
                "%H:%M"
            )
        except:
            clock_in_display = "-"

        location = (
            entry.get(
                "clock_in_location",
                {}
            )
            .get("address")
        )

        if location:
            clock_in_display += (
                f"\n📍 {location}"
            )

        row["Clock In"] = clock_in_display

        # Clock Out
        if entry.get("clock_out_time"):

            try:
                clock_out = (
                    datetime.fromisoformat(
                        entry[
                            "clock_out_time"
                        ]
                    )
                )

                row[
                    "Clock Out"
                ] = clock_out.strftime(
                    "%H:%M"
                )

            except:
                row["Clock Out"] = "-"

        else:
            row["Clock Out"] = "-"

        # Duration
        row["Duration"] = format_duration(
            entry.get(
                "total_hours",
                0
            )
        )

        # Overtime
        overtime = entry.get(
            "overtime_hours",
            0
        )

        row["Overtime"] = (
            f"+{format_duration(overtime)}"
            if overtime > 0
            else "-"
        )

        # Status
        status = entry.get(
            "status",
            "unknown"
        )

        row["Status"] = (
            f"{get_status_icon(status)} "
            f"{status}"
        )

        rows.append(row)

    df = pd.DataFrame(rows)

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True
    )


# -----------------------------------------
# Example Usage
# -----------------------------------------

sample_entries = [
    {
        "id": 1,
        "employee_name": "John Smith",
        "date": "2026-06-08",
        "clock_in_time":
            "2026-06-08T08:00:00",
        "clock_out_time":
            "2026-06-08T17:30:00",
        "total_hours": 9.5,
        "overtime_hours": 1.5,
        "status": "completed",
        "is_late": False,
        "clock_in_location": {
            "address":
            "Main Office"
        },
    },
    {
        "id": 2,
        "employee_name": "Sarah Jones",
        "date": "2026-06-08",
        "clock_in_time":
            "2026-06-08T09:15:00",
        "clock_out_time": None,
        "total_hours": 4.0,
        "overtime_hours": 0,
        "status": "active",
        "is_late": True,
        "clock_in_location": {
            "address":
            "Warehouse"
        },
    },
]

render_timesheet_table(
    sample_entries,
    show_employee=True
)

import streamlit as st

# Mock function (replace with your real API/client)
def get_whatsapp_connect_url(agent_name: str):
    return f"https://wa.me/setup?agent={agent_name}"


def whatsapp_connect():
    whatsapp_url = get_whatsapp_connect_url("shift_reminder")

    st.title("📱 WhatsApp Notifications")

    st.write("Get shift reminders and alerts on WhatsApp")

    st.markdown("### What you'll receive:")
    st.write("🔔 Shift reminders 30 min before start")
    st.write("⏰ Clock in/out reminders")
    st.write("⚠️ Schedule changes and updates")

    st.link_button(
        "Connect WhatsApp 📲",
        whatsapp_url
    )

    st.caption("You'll be redirected to WhatsApp to complete the setup")


if __name__ == "__main__":
    whatsapp_connect()


  
