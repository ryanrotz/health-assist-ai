from datetime import datetime
import os
from zoneinfo import ZoneInfo

import requests
import streamlit as st


PACIFIC_TIME = ZoneInfo("America/Los_Angeles")
API_URL = os.environ.get("HEALTH_ASSIST_API_URL", "http://127.0.0.1:8000").rstrip("/")
API_TIMEOUT = 10


def format_appointment_time(starts_at):
    utc_time = datetime.fromisoformat(starts_at)
    local_time = utc_time.astimezone(PACIFIC_TIME)
    date = local_time.strftime("%m/%d/%Y")
    clock_time = local_time.strftime("%I:%M%p").lstrip("0").lower()
    return f"{date} at {clock_time} {local_time.tzname()}"


def show_confirmation(patient_id, patient_name, slot_id, doctor_name, starts_at):
    st.subheader("Confirm appointment")
    st.write(f"{patient_name} with {doctor_name} on {format_appointment_time(starts_at)}")
    confirm, cancel = st.columns(2)
    if confirm.button("Confirm booking", type="primary"):
        try:
            response = requests.post(
                f"{API_URL}/bookings", json={"patient_id": patient_id, "slot_id": slot_id}, timeout=API_TIMEOUT
            )
        except requests.RequestException:
            st.error("Could not confirm the booking with the API. Check the schedule before trying again.")
            return

        if response.status_code == 201:
            st.session_state.booking_notice = (
                "success", f"Booked with {doctor_name} on {format_appointment_time(starts_at)}."
            )
        elif response.status_code == 409:
            st.session_state.booking_notice = ("warning", response.json()["detail"])
        else:
            st.error("The API could not complete the booking. Cancel and refresh your search.")
            return
        del st.session_state.pending_booking
        st.rerun()
    if cancel.button("Cancel"):
        del st.session_state.pending_booking
        st.rerun()


def main():
    st.title("Book an appointment")
    st.caption("Demo with fictional patients and doctors. Times are shown in Pacific time.")
    notice = st.session_state.pop("booking_notice", None)
    if notice:
        status, message = notice
        if status == "success":
            st.success(message)
        else:
            st.warning(message)

    pending = st.session_state.get("pending_booking")
    try:
        response = requests.get(f"{API_URL}/patients", timeout=API_TIMEOUT)
        response.raise_for_status()
        patients = {patient["id"]: patient["name"] for patient in response.json()}
    except requests.RequestException:
        st.error("Could not load demo patients. Check that the FastAPI server is running.")
        return
    if not patients:
        st.info("No demo patients are available.")
        return

    patient_id = st.selectbox(
        "Patient", options=list(patients), format_func=patients.__getitem__, key="patient", disabled=bool(pending)
    )
    search_term = st.text_input(
        "Doctor name or specialty", placeholder="Nephrology or Dr. Chen", key="doctor_search", disabled=bool(pending)
    )
    if pending:
        show_confirmation(*pending)
        return
    if not search_term.strip():
        return

    try:
        response = requests.get(f"{API_URL}/doctors", params={"search": search_term}, timeout=API_TIMEOUT)
        response.raise_for_status()
        doctors = response.json()
    except requests.RequestException:
        st.error("Could not load openings. Check that the FastAPI server is running.")
        return
    if not doctors:
        st.info("No matching doctors. Try a full name or specialty.")
    for doctor in doctors:
        st.subheader(doctor["name"])
        st.caption(doctor["specialty"])
        if not doctor["open_slots"]:
            st.write("No upcoming openings with this doctor.")
        for opening in doctor["open_slots"]:
            slot_id = opening["slot_id"]
            starts_at = opening["starts_at"]
            if st.button(f"Choose {format_appointment_time(starts_at)}", key=f"slot_{slot_id}"):
                st.session_state.pending_booking = (patient_id, patients[patient_id], slot_id, doctor["name"], starts_at)
                st.rerun()


if __name__ == "__main__":
    main()
