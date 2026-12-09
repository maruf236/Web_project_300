"""Create demo accounts for the final presentation. Owner: Tamim (frontend Week 4, T14). Safe to run twice.
  python scripts/seed_demo.py
Needs: DATABASE_URL in .env, schema + migrations 004-009 loaded, `pip install -r requirements.txt`.
It writes straight into the database (so email and phone are already confirmed). NEVER run it on a real or production database.
To show the verification flow in the demo, register a NEW student in the browser instead of using these accounts:
uploading a document for a seeded account would recalculate its status from documents it does not have."""
import os, sys
import bcrypt
import psycopg2
try:
    from dotenv import load_dotenv; load_dotenv()
except Exception:
    pass

if os.getenv("APP_ENV", "development").lower() == "production":
    sys.exit("Refusing to create demo accounts when APP_ENV=production.")
DSN = os.getenv("DATABASE_URL") or sys.exit("DATABASE_URL is not set (put it in .env).")
PASSWORD = os.getenv("DEMO_PASSWORD", "DemoPass#2026")

# email, category, staff_role, full name, phone, student id / employer, is_rider
ACCOUNTS = [
    ("student@demo.metrouni.edu.bd", "student", "none", "Demo Student", "+8801700000001", "232-115-001", False),
    ("rider@demo.metrouni.edu.bd", "student", "none", "Demo Student Rider", "+8801700000002", "232-115-002", True),
    ("provider@demo-company.com", "professional", "none", "Demo Professional Rider", "+8801700000003", "Demo Company Ltd", True),
    ("officer@demo-company.com", "professional", "verification_officer", "Demo Verification Officer", "+8801700000004", "RIDEVAI", False),
    ("cases@demo-company.com", "professional", "complaint_officer", "Demo Complaint Officer", "+8801700000005", "RIDEVAI", False),
    ("finance@demo-company.com", "professional", "payment_reviewer", "Demo Payment Reviewer", "+8801700000006", "RIDEVAI", False),
    ("admin@demo-company.com", "professional", "admin", "Demo Administrator", "+8801700000007", "RIDEVAI", False),
]

def main():
    pw_hash = bcrypt.hashpw(PASSWORD.encode(), bcrypt.gensalt(12)).decode()
    conn = psycopg2.connect(DSN)
    try:
        cur = conn.cursor()
        for email, category, staff, name, phone, org, rider in ACCOUNTS:
            cur.execute("""INSERT INTO users(category, staff_role, full_name, email, phone, password_hash, email_verified_at, phone_verified_at, identity_status)
                           VALUES(%s,%s,%s,%s,%s,%s, now(), now(), 'verified')
                           ON CONFLICT (lower(email)) DO UPDATE SET staff_role = EXCLUDED.staff_role, password_hash = EXCLUDED.password_hash,
                               identity_status = 'verified', suspended_until = NULL, suspension_reason = NULL
                           RETURNING id""", (category, staff, name, email, phone, pw_hash))
            uid = cur.fetchone()[0]
            if category == "student":
                cur.execute("""INSERT INTO student_profiles(user_id, institution, student_id_no, institution_email, institution_email_verified_at)
                               VALUES(%s,'Metropolitan University',%s,%s, now()) ON CONFLICT (user_id) DO NOTHING""", (uid, org, email))
            else:
                cur.execute("""INSERT INTO professional_profiles(user_id, employer, official_email, official_email_verified_at)
                               VALUES(%s,%s,%s, now()) ON CONFLICT (user_id) DO NOTHING""", (uid, org, email))
            if rider:       # an approved rider: licence and registration valid for a year, Service starts OFF
                cur.execute("""INSERT INTO rider_profiles(user_id, rider_status, licence_expiry, service_on)
                               VALUES(%s,'verified', current_date + 365, false)
                               ON CONFLICT (user_id) DO UPDATE SET rider_status='verified', licence_expiry = EXCLUDED.licence_expiry""", (uid,))
                cur.execute("""INSERT INTO vehicles(owner_id, reg_no, model, registration_expiry)
                               VALUES(%s,%s,'Honda CB125', current_date + 365) ON CONFLICT (reg_no) DO NOTHING""", (uid, f"DEMO-{phone[-3:]}"))
        conn.commit()
    finally:
        conn.close()
    print(f"\nDemo accounts are ready. Password for all: {PASSWORD}\n")
    for email, category, staff, name, *_ in ACCOUNTS:
        print(f"  {email:34} {category:13} {staff if staff != 'none' else ''}")

if __name__ == "__main__":
    main()
