import asyncio, math, random, sys, os
from datetime import datetime, timedelta, timezone
_B = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "apps", "backend")
sys.path.insert(0, _B)
from sqlalchemy import select
from app.db.engine import AsyncSessionLocal, engine
from app.models.raw_observation import Base
from app.models.user import User
from app.models.station import Station
from app.models.raw_observation import RawObservation
from app.models.qc_event import QCEvent
from app.models.trusted_observation import TrustedObservation
from app.models.sensor_health import SensorHealth
from app.auth.jwt import hash_password

STATIONS = [
    ("AWS-DEL-001", "Delhi Safdarjung", 28.58, 77.20, 216.0, 33.0, 0),
    ("AWS-MUM-002", "Mumbai Santacruz", 19.12, 72.85, 14.0, 28.0, -5),
    ("AWS-CCU-003", "Kolkata Dumdum", 22.65, 88.45, 6.0, 30.0, 2),
    ("AWS-CHN-004", "Chennai Nungambakkam", 13.08, 80.27, 6.0, 31.0, 1),
    ("AWS-BLR-005", "Bengaluru HAL", 12.97, 77.59, 920.0, 25.0, -15),
    ("AWS-SHR-006", "Shillong", 25.57, 91.88, 1496.0, 20.0, -30),
    ("AWS-JAI-007", "Jaipur", 26.82, 75.81, 431.0, 34.0, 5),
    ("AWS-GUA-008", "Guwahati", 26.10, 91.73, 56.0, 27.0, 3),
    ("AWS-LCK-009", "Lucknow Amausi", 26.76, 80.88, 123.0, 32.0, 1),
    ("AWS-HYD-010", "Hyderabad Begumpet", 17.45, 78.47, 545.0, 29.0, -10),
]

FAULTS = {
    "AWS-DEL-001": (20, 25, "SPIKE", 15.0),
    "AWS-MUM-002": (30, 35, "FREEZE", 0),
    "AWS-CCU-003": (10, 15, "DRIFT", 0.5),
    "AWS-CHN-004": (38, 43, "NOISE", 7.0),
    "AWS-BLR-005": (15, 17, "STEP", 5.0),
}

def gen_obs(bt, po, base_time, idx):
    hour = (base_time + timedelta(minutes=idx*30)).hour
    t = bt + 4.0*math.sin((hour-5)*math.pi/12) + random.gauss(0, 0.3)
    p = 1013.25 + po + random.gauss(0, 1.0)
    rh = max(10, min(100, 70 - (t-bt)*1.5 + random.gauss(0, 2)))
    return round(t,2), round(p,2), round(rh,2)

def apply_fault(t, ftype, mag, start, i):
    if ftype == "SPIKE": return t+mag, "RECONSTRUCTED", "spike", 0.95, "CRITICAL", 0.15, 0.85, 0.92
    if ftype == "FREEZE": return t, "RECONSTRUCTED", "freeze", 0.85, "SUSPICIOUS", 0.2, 0.8, 0.88
    if ftype == "DRIFT": return t+mag*(i-start+1), "SUSPECT", "drift", 0.75, "SUSPICIOUS", 0.3, 0.7, 0.78
    if ftype == "NOISE": return t+random.gauss(0,mag), "RECONSTRUCTED", "noise", 0.7, "SUSPICIOUS", 0.25, 0.75, 0.82
    if ftype == "STEP": return t+mag, "RECONSTRUCTED", "step_shift", 0.9, "CRITICAL", 0.15, 0.85, 0.9
    return t, "VALID", None, 0.1, "NORMAL", 0.7, 0.2, 0.95

async def seed():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    accounts = [("admin", "admin@atmosense.ai", "admin123", "admin"), ("demo", "demo@atmosense.ai", "demo123", "viewer")]
    async with AsyncSessionLocal() as db:
        for un, em, pw, rl in accounts:
            stmt = select(User).where(User.username==un)
            r = (await db.execute(stmt)).scalars().first()
            if r: r.hashed_password = hash_password(pw); r.role = rl
            else: db.add(User(username=un, email=em, hashed_password=hash_password(pw), role=rl))
        await db.commit()
        print("Users seeded")
    now = datetime.now(timezone.utc)
    async with AsyncSessionLocal() as db:
        for sid, name, lat, lon, elev, bt, po in STATIONS:
            r = (await db.execute(select(Station).where(Station.station_id==sid))).scalars().first()
            if not r: db.add(Station(station_id=sid, name=name, latitude=lat, longitude=lon, elevation_m=elev, status="ACTIVE"))
        await db.commit()
        print("Stations seeded")
    base_time = now - timedelta(hours=24)
    async with AsyncSessionLocal() as db:
        for sid, name, lat, lon, elev, bt, po in STATIONS:
            fi = FAULTS.get(sid)
            frozen = None
            for i in range(48):
                ts = base_time + timedelta(minutes=i*30)
                t, p, rh = gen_obs(bt, po, base_time, i)
                obs_state, root_cause, anom, sev, ws, fs, conf = "VALID", None, 0.1, "NORMAL", 0.7, 0.2, 0.95
                is_fault = False
                if fi and fi[0] <= i < fi[1]:
                    is_fault = True
                    t2, obs_state, root_cause, anom, sev, ws, fs, conf = apply_fault(t, fi[2], fi[3], fi[0], i)
                    if fi[2]=="FREEZE" and frozen is None: frozen = t
                    if fi[2]=="FREEZE": t = frozen
                    else: t = t2
                raw = RawObservation(station_id=sid, timestamp=ts, temperature_c=t, pressure_hpa=p, humidity_rh=rh, t_availability="COMPLETE", p_availability="COMPLETE", rh_availability="COMPLETE", edge_state="NORMAL" if not is_fault else "CRITICAL")
                db.add(raw); await db.flush()
                db.add(QCEvent(raw_obs_id=raw.id, station_id=sid, timestamp=ts, anomaly_score=anom, severity=sev, observation_state=obs_state, root_cause=root_cause, weather_score=ws, fault_score=fs, confidence=conf))
                await db.flush()
                t_trusted = t if obs_state=="VALID" else t-(fi[3] if is_fault and fi else 0)
                db.add(TrustedObservation(raw_obs_id=raw.id, station_id=sid, timestamp=ts, t_trusted=t_trusted, p_trusted=p, rh_trusted=rh, t_source="RAW" if obs_state=="VALID" else "KRIGING", p_source="RAW", rh_source="RAW", physics_validated=True, reconstruction_reason=None if obs_state=="VALID" else f"{root_cause} detected", confidence=conf))
            hs = 95.0 if sid not in FAULTS else 78.0
            db.add(SensorHealth(station_id=sid, timestamp=now, health_score=hs, cusum_sp=0.0, cusum_sm=0.0, anomaly_burden=0.05 if sid not in FAULTS else 0.25, reconstruction_freq=0.0 if sid not in FAULTS else 0.15, maintenance_status="HEALTHY" if hs>80 else "MONITOR"))
        await db.commit()
        print("Observations, QC events, trusted obs, sensor health seeded")

if __name__=="__main__": asyncio.run(seed()); print("Done")
