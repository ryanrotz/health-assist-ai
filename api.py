from contextlib import asynccontextmanager, closing
from datetime import datetime, timezone
from pathlib import Path
import os
import sqlite3

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field

from database import PROJECT_DIR, connect_api_database, initialize_database
from scheduling import book_slot, find_doctors_with_openings


@asynccontextmanager
async def lifespan(app: FastAPI):
    path = Path(os.environ.get("HEALTH_ASSIST_DB_PATH", PROJECT_DIR / "health-assist.sqlite3"))
    with closing(connect_api_database(path)) as connection:
        if connection.execute("PRAGMA user_version").fetchone()[0] == 0:
            try:
                initialize_database(connection)
            except sqlite3.OperationalError:
                # Another process may have initialized the file while this one waited.
                if connection.execute("PRAGMA user_version").fetchone()[0] != 1:
                    raise
    app.state.database_path = path
    yield


app = FastAPI(title="Health Assist API", lifespan=lifespan)


class BookingRequest(BaseModel):
    patient_id: int = Field(strict=True, ge=1, le=2**63 - 1)
    slot_id: int = Field(strict=True, ge=1, le=2**63 - 1)


@app.get("/patients")
def list_patients(request: Request):
    with closing(connect_api_database(request.app.state.database_path)) as connection:
        patients = connection.execute("SELECT id, name FROM patients ORDER BY name, id").fetchall()
    return [{"id": patient_id, "name": name} for patient_id, name in patients]


# Names the fields and marks the time as UTC for the open slots returned by the API.
@app.get("/doctors")
def search_doctors(search: str, request: Request):
    if not search.strip():
        raise HTTPException(status_code=422, detail="Enter a doctor name or specialty.")

    with closing(connect_api_database(request.app.state.database_path)) as connection:
        doctors = find_doctors_with_openings(connection, search)

    for doctor in doctors:
        doctor["open_slots"] = [
            {
                "slot_id": slot_id,
                "starts_at": datetime.fromisoformat(starts_at).replace(tzinfo=timezone.utc),
            }
            for slot_id, starts_at in doctor["open_slots"]
        ]
    return doctors


@app.post("/bookings", status_code=201)
def create_booking(booking: BookingRequest, request: Request):
    with closing(connect_api_database(request.app.state.database_path)) as connection:
        connection.execute("BEGIN IMMEDIATE")
        patient = connection.execute("SELECT id FROM patients WHERE id = ?", (booking.patient_id,)).fetchone()
        if patient is None:
            raise HTTPException(status_code=404, detail="Patient not found.")

        slot = connection.execute(
            "SELECT starts_at >= CURRENT_TIMESTAMP FROM appointment_slots WHERE id = ?", (booking.slot_id,)
        ).fetchone()
        if slot is None:
            raise HTTPException(status_code=404, detail="Appointment slot not found.")
        if not slot[0]:
            raise HTTPException(status_code=409, detail="That appointment time has passed.")

        try:
            book_slot(connection, booking.patient_id, booking.slot_id)
        except sqlite3.IntegrityError as error:
            if error.sqlite_errorname != "SQLITE_CONSTRAINT_UNIQUE":
                raise
            raise HTTPException(status_code=409, detail="That time was just booked. Select another opening.") from error

    return booking
