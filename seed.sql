BEGIN;

INSERT INTO patients (id, name) VALUES
    (2, 'Morgan Rivera'),
    (3, 'Taylor Brooks');

INSERT INTO doctors (id, name, specialty) VALUES
    (4, 'Dr. Chen', 'Nephrology'),
    (8, 'Dr. Patel', 'Cardiology'),
    (9, 'Dr. Okafor', 'Nephrology');

-- Relative dates keep the demo schedule upcoming whenever a fresh database is seeded.
INSERT INTO appointment_slots (id, doctor_id, starts_at) VALUES
    (17, 4, datetime('now', 'start of day', '+1 day', '+18 hours')),
    (23, 4, datetime('now', 'start of day', '+1 day', '+19 hours')),
    (31, 4, datetime('now', 'start of day', '+2 days', '+18 hours')),
    (32, 4, datetime('now', 'start of day', '+3 days', '+18 hours')),
    (33, 4, datetime('now', 'start of day', '+4 days', '+18 hours')),
    (34, 4, datetime('now', 'start of day', '+5 days', '+18 hours')),
    (35, 4, datetime('now', 'start of day', '+6 days', '+18 hours')),
    (40, 8, datetime('now', 'start of day', '+1 day', '+20 hours')),
    (50, 9, datetime('now', 'start of day', '+2 days', '+19 hours'));

INSERT INTO bookings (patient_id, slot_id) VALUES (2, 17);

COMMIT;
