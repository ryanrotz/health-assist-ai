from datetime import datetime, timezone
from pathlib import Path
import sqlite3
from zoneinfo import ZoneInfo

import streamlit as st

from scheduling import book_slot, find_doctors_with_openings


PACIFIC_TIME = ZoneInfo("America/Los_Angeles")


def format_appointment_time(starts_at):
    utc_time = datetime.fromisoformat(starts_at).replace(tzinfo=timezone.utc)
    local_time = utc_time.astimezone(PACIFIC_TIME)
    date = local_time.strftime("%m/%d/%Y")
    clock_time = local_time.strftime("%I:%M%p").lstrip("0").lower()
    return f"{date} at {clock_time} {local_time.tzname()}"


def create_demo_database():
    connection = sqlite3.connect(":memory:", check_same_thread=False)
    project_dir = Path(__file__).resolve().parent
    for filename in ("schema.sql", "seed.sql"):
        connection.executescript((project_dir / filename).read_text(encoding="utf-8"))
    return connection


def show_confirmation(connection, patient_id, patient_name, slot_id, doctor_name, starts_at):
    st.subheader("Confirm appointment")
    st.write(f"{patient_name} with {doctor_name} on {format_appointment_time(starts_at)}")
    confirm, cancel = st.columns(2)
    if confirm.button("Confirm booking", type="primary"):
        try:
            book_slot(connection, patient_id, slot_id)
        except sqlite3.IntegrityError as error:
            if error.sqlite_errorname != "SQLITE_CONSTRAINT_UNIQUE":
                raise
            st.session_state.booking_notice = ("warning", "That time was just booked. Select another opening.")
        else:
            st.session_state.booking_notice = (
                "success", f"Booked with {doctor_name} on {format_appointment_time(starts_at)}."
            )
        del st.session_state.pending_booking
        st.rerun()
    if cancel.button("Cancel"):
        del st.session_state.pending_booking
        st.rerun()


def main():
    st.title("Book an appointment")
    st.caption("Demo with fictional patients and doctors. Times are shown in Pacific time.")
    if "connection" not in st.session_state:
        st.session_state.connection = create_demo_database()
    connection = st.session_state.connection

    notice = st.session_state.pop("booking_notice", None)
    if notice:
        status, message = notice
        if status == "success":
            st.success(message)
        else:
            st.warning(message)

    patients = dict(connection.execute("SELECT id, name FROM patients ORDER BY name"))
    pending = st.session_state.get("pending_booking")
    patient_id = st.selectbox(
        "Patient", options=list(patients), format_func=patients.__getitem__, key="patient", disabled=bool(pending)
    )
    search_term = st.text_input(
        "Doctor name or specialty", placeholder="Nephrology or Dr. Chen", key="doctor_search", disabled=bool(pending)
    )
    if pending:
        show_confirmation(connection, *pending)
        return
    if not search_term.strip():
        return

    doctors = find_doctors_with_openings(connection, search_term)
    if not doctors:
        st.info("No matching doctors. Try a full name or specialty.")
    for doctor in doctors:
        st.subheader(doctor["name"])
        st.caption(doctor["specialty"])
        if not doctor["open_slots"]:
            st.write("No upcoming openings with this doctor.")
        for slot_id, starts_at in doctor["open_slots"]:
            if st.button(f"Choose {format_appointment_time(starts_at)}", key=f"slot_{slot_id}"):
                st.session_state.pending_booking = (patient_id, patients[patient_id], slot_id, doctor["name"], starts_at)
                st.rerun()


if __name__ == "__main__":
    main()
