import sqlite3
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "plant_monitoring.db"


def get_connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS sensor_readings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                soil_moisture REAL NOT NULL,
                temperature REAL NOT NULL,
                humidity REAL NOT NULL,
                light_intensity REAL NOT NULL,
                recorded_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                alert_type TEXT NOT NULL,
                message TEXT NOT NULL,
                severity TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS predictions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                predicted_yield REAL NOT NULL,
                growth_status TEXT NOT NULL,
                irrigation_advice TEXT NOT NULL,
                fertilizer_advice TEXT NOT NULL,
                created_at TEXT NOT NULL,
                prediction_source TEXT DEFAULT 'sensor',
                plant_analysis_id INTEGER,
                input_features TEXT
            );

            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                farm_name TEXT,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS plant_analyses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                filename TEXT NOT NULL,
                overlay_filename TEXT,
                growth_status TEXT NOT NULL,
                health_score REAL NOT NULL,
                green_ratio REAL NOT NULL,
                stress_ratio REAL NOT NULL,
                leaf_coverage REAL NOT NULL,
                vitality_index REAL NOT NULL,
                brightness REAL,
                predicted_yield REAL,
                summary TEXT NOT NULL,
                recommendations TEXT NOT NULL,
                issues_detected TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id)
            );
            """
        )
        conn.commit()
        _migrate_db(conn)
        _seed_demo_user(conn)


def _migrate_db(conn):
    """Add tables for existing databases created before new features."""
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS plant_analyses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            filename TEXT NOT NULL,
            overlay_filename TEXT,
            growth_status TEXT NOT NULL,
            health_score REAL NOT NULL,
            green_ratio REAL NOT NULL,
            stress_ratio REAL NOT NULL,
            leaf_coverage REAL NOT NULL,
            vitality_index REAL NOT NULL,
            brightness REAL,
            predicted_yield REAL,
            summary TEXT NOT NULL,
            recommendations TEXT NOT NULL,
            issues_detected TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        );
        """
    )
    for col, typ in [("brightness", "REAL"), ("predicted_yield", "REAL")]:
        try:
            conn.execute(f"ALTER TABLE plant_analyses ADD COLUMN {col} {typ}")
        except sqlite3.OperationalError:
            pass
    try:
        conn.execute("ALTER TABLE predictions ADD COLUMN prediction_source TEXT")
    except sqlite3.OperationalError:
        pass
    try:
        conn.execute("ALTER TABLE predictions ADD COLUMN plant_analysis_id INTEGER")
    except sqlite3.OperationalError:
        pass
    try:
        conn.execute("ALTER TABLE predictions ADD COLUMN input_features TEXT")
    except sqlite3.OperationalError:
        pass
    conn.commit()


def _seed_demo_user(conn):
    from werkzeug.security import generate_password_hash

    exists = conn.execute(
        "SELECT id FROM users WHERE email = ?", ("demo@agrifarm.com",)
    ).fetchone()
    if not exists:
        conn.execute(
            """
            INSERT INTO users (full_name, email, password_hash, farm_name, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                "Demo Farmer",
                "demo@agrifarm.com",
                generate_password_hash("demo123"),
                "Green Valley Farm",
                datetime.now().isoformat(),
            ),
        )
        conn.commit()


def create_user(full_name, email, password_hash, farm_name=None):
    created_at = datetime.now().isoformat()
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO users (full_name, email, password_hash, farm_name, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (full_name, email, password_hash, farm_name or "", created_at),
        )
        conn.commit()
        user_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    return get_user_by_id(user_id)


def get_user_by_email(email):
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (email.lower(),)).fetchone()
    return dict(row) if row else None


def get_user_by_id(user_id):
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if not row:
        return None
    user = dict(row)
    user.pop("password_hash", None)
    return user


def email_exists(email):
    return get_user_by_email(email) is not None


def get_stats_summary():
    with get_connection() as conn:
        readings = conn.execute("SELECT COUNT(*) as c FROM sensor_readings").fetchone()["c"]
        alerts = conn.execute("SELECT COUNT(*) as c FROM alerts").fetchone()["c"]
        predictions = conn.execute("SELECT COUNT(*) as c FROM predictions").fetchone()["c"]
        analyses = conn.execute("SELECT COUNT(*) as c FROM plant_analyses").fetchone()["c"]
    latest = get_latest_reading()
    prediction = get_latest_prediction()
    plant_analysis = get_latest_plant_analysis()
    return {
        "total_readings": readings,
        "total_alerts": alerts,
        "total_predictions": predictions,
        "total_plant_analyses": analyses,
        "latest_reading": latest,
        "latest_prediction": prediction,
        "latest_plant_analysis": plant_analysis,
    }


def insert_plant_analysis(
    user_id, result, filename, overlay_filename=None, predicted_yield=None
):
    import json

    created_at = datetime.now().isoformat()
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO plant_analyses (
                user_id, filename, overlay_filename, growth_status, health_score,
                green_ratio, stress_ratio, leaf_coverage, vitality_index, brightness,
                predicted_yield, summary, recommendations, issues_detected, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                filename,
                overlay_filename,
                result["growth_status"],
                result["health_score"],
                result["green_ratio"],
                result["stress_ratio"],
                result["leaf_coverage"],
                result["vitality_index"],
                result.get("brightness"),
                predicted_yield,
                result["summary"],
                json.dumps(result["recommendations"]),
                json.dumps(result["issues_detected"]),
                created_at,
            ),
        )
        conn.commit()
        row_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    return get_plant_analysis_by_id(row_id)


def _parse_analysis_row(row):
    import json

    if not row:
        return None
    d = dict(row)
    d["recommendations"] = json.loads(d.get("recommendations") or "[]")
    d["issues_detected"] = json.loads(d.get("issues_detected") or "[]")
    return d


def get_plant_analysis_by_id(analysis_id):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM plant_analyses WHERE id = ?", (analysis_id,)
        ).fetchone()
    return _parse_analysis_row(row)


def get_latest_plant_analysis(user_id=None):
    with get_connection() as conn:
        if user_id:
            row = conn.execute(
                "SELECT * FROM plant_analyses WHERE user_id = ? ORDER BY id DESC LIMIT 1",
                (user_id,),
            ).fetchone()
        else:
            row = conn.execute(
                "SELECT * FROM plant_analyses ORDER BY id DESC LIMIT 1"
            ).fetchone()
    return _parse_analysis_row(row)


def get_recent_plant_analyses(user_id=None, limit=10):
    with get_connection() as conn:
        if user_id:
            rows = conn.execute(
                "SELECT * FROM plant_analyses WHERE user_id = ? ORDER BY id DESC LIMIT ?",
                (user_id, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM plant_analyses ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
    return [_parse_analysis_row(r) for r in rows]


def insert_reading(soil_moisture, temperature, humidity, light_intensity):
    recorded_at = datetime.now().isoformat()
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO sensor_readings
            (soil_moisture, temperature, humidity, light_intensity, recorded_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (soil_moisture, temperature, humidity, light_intensity, recorded_at),
        )
        conn.commit()
    return recorded_at


def get_recent_readings(limit=50):
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT * FROM sensor_readings
            ORDER BY id DESC LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [dict(row) for row in reversed(rows)]


def get_latest_reading():
    readings = get_recent_readings(1)
    return readings[0] if readings else None


def insert_alert(alert_type, message, severity):
    created_at = datetime.now().isoformat()
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO alerts (alert_type, message, severity, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (alert_type, message, severity, created_at),
        )
        conn.commit()


def get_recent_alerts(limit=20):
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT * FROM alerts ORDER BY id DESC LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [dict(row) for row in rows]


def insert_prediction(
    predicted_yield,
    growth_status,
    irrigation_advice,
    fertilizer_advice,
    prediction_source="sensor",
    plant_analysis_id=None,
    input_features=None,
):
    import json

    created_at = datetime.now().isoformat()
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO predictions (
                predicted_yield, growth_status, irrigation_advice, fertilizer_advice,
                created_at, prediction_source, plant_analysis_id, input_features
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                predicted_yield,
                growth_status,
                irrigation_advice,
                fertilizer_advice,
                created_at,
                prediction_source,
                plant_analysis_id,
                json.dumps(input_features) if input_features else None,
            ),
        )
        conn.commit()
        row_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    return row_id


def get_latest_prediction(source=None):
    with get_connection() as conn:
        if source:
            row = conn.execute(
                """
                SELECT * FROM predictions WHERE prediction_source = ?
                ORDER BY id DESC LIMIT 1
                """,
                (source,),
            ).fetchone()
        else:
            row = conn.execute(
                "SELECT * FROM predictions ORDER BY id DESC LIMIT 1"
            ).fetchone()
    if not row:
        return None
    d = dict(row)
    if d.get("input_features"):
        import json
        d["input_features"] = json.loads(d["input_features"])
    return d
