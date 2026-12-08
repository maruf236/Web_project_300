"""Shared helpers for the database tests (Week 7, Ali). Tests using this SKIP when PostgreSQL is not reachable."""
import json, os, uuid
try:
    from dotenv import load_dotenv; load_dotenv()
except Exception:
    pass
try:
    import psycopg2
    from psycopg2.extras import RealDictCursor
except Exception:
    psycopg2 = RealDictCursor = None

DSN = os.getenv("DATABASE_URL")
AVAILABLE = bool(psycopg2 and DSN)
A, E = (90.3700, 23.7400), (90.4100, 23.7400)          # provider route A-B-C-D-E: a straight 4 km line in Dhaka
def point(f): return [A[0] + f * (E[0] - A[0]), A[1]]    # point at fraction f of the way from A to E
LINE = {"type": "LineString", "coordinates": [list(A), point(.25), point(.5), point(.75), list(E)]}

def connect():
    c = psycopg2.connect(DSN); c.autocommit = False; return c

class Fx:
    """Creates temporary users/offers and removes them again."""
    def __init__(self):
        self.c = connect(); self.cur = self.c.cursor(cursor_factory=RealDictCursor); self.users, self.offers = [], []

    def user(self, tag="u", identity="verified"):
        u = uuid.uuid4(); n = u.int % 10**8
        self.cur.execute("""INSERT INTO users(id,category,full_name,email,phone,password_hash,identity_status)
                            VALUES(%s,'student','Test User',%s,%s,'x',%s)""", (str(u), f"{tag}-{u}@test.local", f"+88017{n:08d}", identity))
        self.c.commit(); self.users.append(str(u)); return str(u)

    def provider(self, service_on=True, rider="verified", identity="verified", hours=24, geo=LINE):
        pid = self.user("prov", identity)
        self.cur.execute("INSERT INTO rider_profiles(user_id, rider_status, service_on) VALUES(%s,%s,%s)", (pid, rider, service_on))
        self.cur.execute("""INSERT INTO ride_offers(provider_id,origin_name,destination_name,route_geom,route_length_km,departure_at,
                                seats_total,seats_available,base_fare_bdt,fare_bdt)
                            SELECT %s,'A','E',g, ST_Length(g::geography)/1000, now() + make_interval(hours => %s), 1,1,
                                   round((ST_Length(g::geography)/1000*10)::numeric,2), round((ST_Length(g::geography)/1000*10)::numeric,2)
                              FROM (SELECT ST_SetSRID(ST_GeomFromGeoJSON(%s),4326) AS g) t RETURNING id""", (pid, hours, json.dumps(geo)))
        oid = str(self.cur.fetchone()["id"]); self.offers.append(oid); self.c.commit(); return pid, oid

    def close(self):
        self.c.rollback(); u, o = self.users, self.offers
        for sql in ("DELETE FROM notifications WHERE user_id = ANY(%s::uuid[])", "DELETE FROM match_decisions WHERE student_id = ANY(%s::uuid[])"):
            self.cur.execute(sql, (u,))
        self.cur.execute("DELETE FROM bookings WHERE offer_id = ANY(%s::uuid[])", (o,))
        self.cur.execute("DELETE FROM ride_offers WHERE id = ANY(%s::uuid[])", (o,))
        self.cur.execute("DELETE FROM users WHERE id = ANY(%s::uuid[])", (u,))
        self.c.commit(); self.c.close()
