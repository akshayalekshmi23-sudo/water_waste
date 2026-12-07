"""Database configuration and session management for AquaGuard AI."""
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from app.config import settings

# SQLite connection args to allow multi-threading in background simulation
connect_args = {"check_same_thread": False} if settings.DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    echo=False
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    """FastAPI dependency to yield database sessions with safe teardown."""
    db: Session = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Initializes database tables and pre-populates initial campus zones and sensors."""
    from app.models import Zone, Sensor
    
    Base.metadata.create_all(bind=engine)
    
    db: Session = SessionLocal()
    try:
        # Check if zones already exist
        if db.query(Zone).count() == 0:
            initial_zones = [
                {
                    "name": "Hostel A - Ground Floor",
                    "building": "Hostel A",
                    "floor": "Ground Floor",
                    "description": "Student residency wing, common washrooms and utility pipelines.",
                    "sensor_code": "S001"
                },
                {
                    "name": "Hostel A - First Floor",
                    "building": "Hostel A",
                    "floor": "First Floor",
                    "description": "Student rooms and central corridor riser pipeline.",
                    "sensor_code": "S002"
                },
                {
                    "name": "Hostel A - Second Floor",
                    "building": "Hostel A",
                    "floor": "Second Floor",
                    "description": "Top floor student residential corridor and overhead tank outlet.",
                    "sensor_code": "S003"
                },
                {
                    "name": "Hostel B",
                    "building": "Hostel B",
                    "floor": "Main Supply Riser",
                    "description": "Senior student hostel main distribution line.",
                    "sensor_code": "S004"
                },
                {
                    "name": "Laboratory Complex",
                    "building": "Science & Engg Block",
                    "floor": "Ground Floor",
                    "description": "Chemistry and Materials science testing sinks and wash stations.",
                    "sensor_code": "S005"
                },
                {
                    "name": "Academic Block",
                    "building": "Lecture Halls",
                    "floor": "Central Facilities",
                    "description": "Classroom restrooms and faculty water coolers.",
                    "sensor_code": "S006"
                },
                {
                    "name": "Campus Canteen",
                    "building": "Dining Facility",
                    "floor": "Kitchen & Service",
                    "description": "Main institutional food preparation, dishwashing, and dining taps.",
                    "sensor_code": "S007"
                }
            ]

            for item in initial_zones:
                zone = Zone(
                    name=item["name"],
                    building=item["building"],
                    floor=item["floor"],
                    description=item["description"]
                )
                db.add(zone)
                db.flush()  # to obtain zone.id

                sensor = Sensor(
                    sensor_code=item["sensor_code"],
                    zone_id=zone.id,
                    sensor_type="water_flow_yfs201",
                    status="ACTIVE"
                )
                db.add(sensor)

            db.commit()
            print("[INFO] Initialized campus zones and sensors successfully.")
    except Exception as e:
        db.rollback()
        print(f"[ERROR] Database initialization failed: {e}")
        raise e
    finally:
        db.close()
