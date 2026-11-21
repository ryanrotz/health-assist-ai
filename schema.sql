PRAGMA foreign_keys = ON;

CREATE TABLE patients (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL
);

CREATE TABLE doctors (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    specialty TEXT NOT NULL
);

CREATE TABLE appointment_slots (
    id INTEGER PRIMARY KEY,
    doctor_id INTEGER NOT NULL REFERENCES doctors(id),
    -- Store UTC timestamps in SQLite's YYYY-MM-DD HH:MM:SS format.
    starts_at TEXT NOT NULL,
    UNIQUE (doctor_id, starts_at)
);

CREATE TABLE bookings (
    id INTEGER PRIMARY KEY,
    patient_id INTEGER NOT NULL REFERENCES patients(id),
    slot_id INTEGER NOT NULL UNIQUE REFERENCES appointment_slots(id)
);
