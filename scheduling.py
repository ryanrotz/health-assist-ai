def find_doctors(db_connection, search_term):
    query = """
        SELECT id, name, specialty
        FROM doctors
        WHERE name = ? COLLATE NOCASE OR specialty = ? COLLATE NOCASE
        ORDER BY name
    """
    search_term = search_term.strip()
    return db_connection.execute(query, (search_term, search_term)).fetchall()


def find_open_slots(db_connection, doctor_id):
    query = """
        SELECT appointment_slots.id, appointment_slots.starts_at
        FROM appointment_slots
        LEFT JOIN bookings
          ON appointment_slots.id = bookings.slot_id
        WHERE appointment_slots.doctor_id = ?
          AND bookings.slot_id IS NULL
          AND appointment_slots.starts_at >= CURRENT_TIMESTAMP
        ORDER BY appointment_slots.starts_at ASC, appointment_slots.id ASC
        LIMIT 5
    """
    return db_connection.execute(query, (doctor_id,)).fetchall()


def find_doctors_with_openings(db_connection, search_term):
    results = []
    for doctor_id, name, specialty in find_doctors(db_connection, search_term):
        results.append(
            {
                "doctor_id": doctor_id,
                "name": name,
                "specialty": specialty,
                "open_slots": find_open_slots(db_connection, doctor_id),
            }
        )
    return results


def book_slot(db_connection, patient_id, slot_id):
    query = """
        INSERT INTO bookings (patient_id, slot_id)
        VALUES (?, ?)
    """
    with db_connection:
        db_connection.execute(query, (patient_id, slot_id))
