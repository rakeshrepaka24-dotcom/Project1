import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import uuid
from datetime import datetime

from flask import Flask, flash, jsonify, redirect, render_template, request, send_from_directory, session, url_for
from flask_cors import CORS
from werkzeug.utils import secure_filename

from database import db
from models.image_yield_predictor import build_image_prediction
from models.yield_predictor import (
    assess_growth,
    evaluate_and_alert,
    fertilizer_recommendation,
    irrigation_recommendation,
    predict_yield,
)
from services.auth import (
    api_login_required,
    get_current_user,
    hash_password,
    login_required,
    login_user,
    logout_user,
    verify_password,
)
from services.plant_image_analyzer import allowed_file, analyze_plant_image
from services.sensor_simulator import simulate_reading

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_FOLDER = BASE_DIR / "data" / "uploads"
UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "agri-grow-secret-key-change-in-production")
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024
CORS(app, supports_credentials=True)
db.init_db()


# ─── Public pages ───────────────────────────────────────────────

@app.route("/")
def home():
    if session.get("user_id"):
        return redirect(url_for("dashboard_overview"))
    return render_template("home.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("dashboard_overview"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = db.get_user_by_email(email)

        if user and verify_password(user["password_hash"], password):
            login_user(user)
            next_url = request.args.get("next") or url_for("dashboard_overview")
            return redirect(next_url)
        flash("Invalid email or password. Please try again.", "error")

    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if session.get("user_id"):
        return redirect(url_for("dashboard_overview"))

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")
        farm_name = request.form.get("farm_name", "").strip()

        if not full_name or not email or not password:
            flash("All required fields must be filled.", "error")
        elif len(password) < 6:
            flash("Password must be at least 6 characters.", "error")
        elif password != confirm:
            flash("Passwords do not match.", "error")
        elif db.email_exists(email):
            flash("An account with this email already exists.", "error")
        else:
            user = db.create_user(full_name, email, hash_password(password), farm_name)
            login_user({**user, "password_hash": ""})
            flash("Account created successfully. Welcome!", "success")
            return redirect(url_for("dashboard_overview"))

    return render_template("register.html")


@app.route("/logout")
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("home"))


# ─── Dashboard pages ────────────────────────────────────────────

@app.route("/dashboard")
@login_required
def dashboard_overview():
    return render_template(
        "dashboard/overview.html",
        user=get_current_user(),
        active_page="overview",
    )


@app.route("/dashboard/monitoring")
@login_required
def dashboard_monitoring():
    return render_template(
        "dashboard/monitoring.html",
        user=get_current_user(),
        active_page="monitoring",
    )


@app.route("/dashboard/prediction")
@login_required
def dashboard_prediction():
    return render_template(
        "dashboard/prediction.html",
        user=get_current_user(),
        active_page="prediction",
    )


@app.route("/dashboard/plant-analysis")
@login_required
def dashboard_plant_analysis():
    return render_template(
        "dashboard/plant_analysis.html",
        user=get_current_user(),
        active_page="plant_analysis",
    )


@app.route("/dashboard/alerts")
@login_required
def dashboard_alerts():
    return render_template(
        "dashboard/alerts.html",
        user=get_current_user(),
        active_page="alerts",
    )


@app.route("/dashboard/sensors")
@login_required
def dashboard_sensors():
    return render_template(
        "dashboard/sensors.html",
        user=get_current_user(),
        active_page="sensors",
    )


@app.route("/dashboard/analytics")
@login_required
def dashboard_analytics():
    return render_template(
        "dashboard/analytics.html",
        user=get_current_user(),
        active_page="analytics",
    )


@app.route("/dashboard/settings")
@login_required
def dashboard_settings():
    return render_template(
        "dashboard/settings.html",
        user=get_current_user(),
        active_page="settings",
    )


# ─── API (authenticated) ────────────────────────────────────────

@app.route("/api/stats")
@api_login_required
def get_stats():
    return jsonify(db.get_stats_summary())


@app.route("/api/readings", methods=["GET"])
@api_login_required
def get_readings():
    limit = request.args.get("limit", 50, type=int)
    return jsonify(db.get_recent_readings(limit))


@app.route("/api/readings/latest", methods=["GET"])
@api_login_required
def get_latest():
    reading = db.get_latest_reading()
    return jsonify(reading or {})


@app.route("/api/sensor/simulate", methods=["POST"])
@api_login_required
def simulate_sensor():
    base = db.get_latest_reading()
    data = simulate_reading(base)
    db.insert_reading(
        data["soil_moisture"],
        data["temperature"],
        data["humidity"],
        data["light_intensity"],
    )
    _process_alerts_and_prediction(data)
    return jsonify({"success": True, "reading": data})


@app.route("/api/sensor/submit", methods=["POST"])
@api_login_required
def submit_sensor():
    payload = request.get_json() or {}
    required = ["soil_moisture", "temperature", "humidity", "light_intensity"]
    if not all(k in payload for k in required):
        return jsonify({"error": "Missing sensor fields"}), 400

    data = {k: float(payload[k]) for k in required}
    data["recorded_at"] = db.insert_reading(**data)
    _process_alerts_and_prediction(data)
    return jsonify({"success": True, "reading": data})


@app.route("/api/predict", methods=["POST"])
@api_login_required
def predict():
    payload = request.get_json() or db.get_latest_reading()
    if not payload:
        return jsonify({"error": "No sensor data available"}), 400
    return jsonify(_run_sensor_prediction(payload))


@app.route("/api/predict/from-image", methods=["POST"])
@api_login_required
def predict_from_image():
    """Analyze uploaded plant image and compute yield from image metrics."""
    if "image" not in request.files:
        return jsonify({"error": "No image file provided"}), 400

    file = request.files["image"]
    if not file or not file.filename:
        return jsonify({"error": "No image selected"}), 400
    if not allowed_file(file.filename):
        return jsonify({"error": "Invalid file type. Use PNG, JPG, or WEBP."}), 400

    ext = file.filename.rsplit(".", 1)[1].lower()
    safe_name = secure_filename(file.filename.rsplit(".", 1)[0])[:40]
    filename = f"{session['user_id']}_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}_{safe_name}.{ext}"
    filepath = UPLOAD_FOLDER / filename
    file.save(filepath)

    try:
        analysis_result = analyze_plant_image(filepath)
    except Exception as e:
        filepath.unlink(missing_ok=True)
        return jsonify({"error": f"Image analysis failed: {str(e)}"}), 400

    overlay = analysis_result.pop("overlay_filename", None)
    prediction = build_image_prediction(analysis_result)

    record = db.insert_plant_analysis(
        session["user_id"],
        analysis_result,
        filename,
        overlay,
        predicted_yield=prediction["predicted_yield"],
    )
    prediction["plant_analysis_id"] = record["id"]

    db.insert_prediction(
        prediction["predicted_yield"],
        prediction["growth_status"],
        prediction["irrigation_advice"],
        prediction["fertilizer_advice"],
        prediction_source="plant_image",
        plant_analysis_id=record["id"],
        input_features=prediction["input"],
    )

    _image_growth_alerts(analysis_result, prediction)

    return jsonify({
        "success": True,
        "prediction": prediction,
        "analysis": {
            **record,
            "image_url": url_for("serve_upload", filename=filename),
            "overlay_url": url_for("serve_upload", filename=overlay) if overlay else None,
            "predicted_yield": prediction["predicted_yield"],
        },
    })


@app.route("/api/predict/latest", methods=["GET"])
@api_login_required
def predict_latest():
    """Prefer latest image-based yield; fallback to sensor data."""
    analysis = db.get_latest_plant_analysis(session["user_id"])
    if analysis:
        pred = build_image_prediction(analysis, analysis["id"])
        pred["image_url"] = url_for("serve_upload", filename=analysis["filename"])
        if analysis.get("overlay_filename"):
            pred["overlay_url"] = url_for("serve_upload", filename=analysis["overlay_filename"])
        return jsonify(pred)

    img_pred = db.get_latest_prediction(source="plant_image")
    if img_pred:
        return jsonify(_prediction_from_db_record(img_pred, session["user_id"]))

    reading = db.get_latest_reading()
    if reading:
        return jsonify(_run_sensor_prediction(reading))

    return jsonify({
        "error": "Upload a plant image on Yield Prediction page to calculate dynamic yield."
    }), 400


@app.route("/api/alerts", methods=["GET"])
@api_login_required
def get_alerts():
    limit = request.args.get("limit", 50, type=int)
    return jsonify(db.get_recent_alerts(limit))


@app.route("/api/me")
@api_login_required
def get_me():
    return jsonify(get_current_user())


@app.route("/api/plant/analyze", methods=["POST"])
@api_login_required
def analyze_plant():
    if "image" not in request.files:
        return jsonify({"error": "No image file provided"}), 400

    file = request.files["image"]
    if not file or not file.filename:
        return jsonify({"error": "No image selected"}), 400
    if not allowed_file(file.filename):
        return jsonify({"error": "Invalid file type. Use PNG, JPG, or WEBP."}), 400

    ext = file.filename.rsplit(".", 1)[1].lower()
    safe_name = secure_filename(file.filename.rsplit(".", 1)[0])[:40]
    filename = f"{session['user_id']}_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}_{safe_name}.{ext}"
    filepath = UPLOAD_FOLDER / filename
    file.save(filepath)

    try:
        result = analyze_plant_image(filepath)
    except Exception as e:
        filepath.unlink(missing_ok=True)
        return jsonify({"error": f"Image analysis failed: {str(e)}"}), 400

    overlay = result.pop("overlay_filename", None)
    prediction = build_image_prediction(result)

    record = db.insert_plant_analysis(
        session["user_id"],
        result,
        filename,
        overlay,
        predicted_yield=prediction["predicted_yield"],
    )
    prediction["plant_analysis_id"] = record["id"]

    db.insert_prediction(
        prediction["predicted_yield"],
        prediction["growth_status"],
        prediction["irrigation_advice"],
        prediction["fertilizer_advice"],
        prediction_source="plant_image",
        plant_analysis_id=record["id"],
        input_features=prediction["input"],
    )

    _image_growth_alerts(result, prediction)

    return jsonify({
        "success": True,
        "prediction": prediction,
        "analysis": {
            **record,
            "predicted_yield": prediction["predicted_yield"],
            "image_url": url_for("serve_upload", filename=filename),
            "overlay_url": url_for("serve_upload", filename=overlay) if overlay else None,
        },
    })


@app.route("/api/plant/analyses")
@api_login_required
def list_plant_analyses():
    limit = request.args.get("limit", 10, type=int)
    analyses = db.get_recent_plant_analyses(session["user_id"], limit)
    for a in analyses:
        a["image_url"] = url_for("serve_upload", filename=a["filename"])
        if a.get("overlay_filename"):
            a["overlay_url"] = url_for("serve_upload", filename=a["overlay_filename"])
    return jsonify(analyses)


@app.route("/api/plant/analysis/latest")
@api_login_required
def latest_plant_analysis():
    analysis = db.get_latest_plant_analysis(session["user_id"])
    if not analysis:
        return jsonify({})
    analysis["image_url"] = url_for("serve_upload", filename=analysis["filename"])
    if analysis.get("overlay_filename"):
        analysis["overlay_url"] = url_for("serve_upload", filename=analysis["overlay_filename"])
    return jsonify(analysis)


@app.route("/uploads/<path:filename>")
@login_required
def serve_upload(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)


def _process_alerts_and_prediction(data):
    for alert_type, message, severity in evaluate_and_alert(
        data["soil_moisture"],
        data["temperature"],
        data["humidity"],
        data["light_intensity"],
    ):
        db.insert_alert(alert_type, message, severity)

    result = _run_sensor_prediction(data)
    db.insert_prediction(
        result["predicted_yield"],
        result["growth_status"],
        result["irrigation_advice"],
        result["fertilizer_advice"],
        prediction_source="sensor",
        input_features=result["input"],
    )
    return result


def _image_growth_alerts(analysis, prediction):
    if analysis["growth_status"] == "Poor":
        db.insert_alert(
            "Plant Image",
            f"Poor growth in image (health {analysis['health_score']}%). "
            f"Predicted yield: {prediction['predicted_yield']} q/ha.",
            "critical",
        )
    elif analysis["growth_status"] == "Moderate":
        db.insert_alert(
            "Plant Image",
            f"Moderate growth — predicted yield {prediction['predicted_yield']} q/ha.",
            "warning",
        )


def _prediction_from_db_record(record, user_id):
    import json

    inp = record.get("input_features")
    if isinstance(inp, str):
        inp = json.loads(inp)
    analysis = None
    if record.get("plant_analysis_id"):
        analysis = db.get_plant_analysis_by_id(record["plant_analysis_id"])
    payload = {
        "predicted_yield": record["predicted_yield"],
        "yield_unit": "quintals/hectare",
        "growth_status": record["growth_status"],
        "growth_score": inp.get("health_score") if inp else None,
        "irrigation_advice": record["irrigation_advice"],
        "fertilizer_advice": record["fertilizer_advice"],
        "prediction_source": record.get("prediction_source", "plant_image"),
        "plant_analysis_id": record.get("plant_analysis_id"),
        "input": inp or {},
        "yield_formula_note": (
            "Yield computed from uploaded plant image analysis metrics."
        ),
    }
    if analysis:
        payload["growth_score"] = analysis["health_score"]
        payload["image_url"] = url_for("serve_upload", filename=analysis["filename"])
        if analysis.get("overlay_filename"):
            payload["overlay_url"] = url_for(
                "serve_upload", filename=analysis["overlay_filename"]
            )
    return payload


def _run_sensor_prediction(data):
    soil = data["soil_moisture"]
    temp = data["temperature"]
    humidity = data["humidity"]
    light = data["light_intensity"]

    predicted = predict_yield(soil, temp, humidity, light)
    growth_status, growth_score = assess_growth(soil, temp, humidity, light)
    irrigation = irrigation_recommendation(soil, temp, humidity)
    fertilizer = fertilizer_recommendation(growth_status, soil, light)

    return {
        "predicted_yield": round(predicted, 2),
        "yield_unit": "quintals/hectare",
        "growth_status": growth_status,
        "growth_score": round(growth_score * 100, 1),
        "irrigation_advice": irrigation,
        "fertilizer_advice": fertilizer,
        "prediction_source": "sensor",
        "input": {
            "soil_moisture": soil,
            "temperature": temp,
            "humidity": humidity,
            "light_intensity": light,
        },
        "yield_formula_note": "Yield from IoT sensor readings (secondary to image-based prediction).",
    }


if __name__ == "__main__":
    from models.train_image_yield_model import train as train_image
    from models.train_model import train

    train()
    train_image()
    print("AgriGrow — Plant Monitoring System")
    print("Open http://127.0.0.1:5000")
    print("Demo login: demo@agrifarm.com / demo123")
    app.run(debug=True, host="127.0.0.1", port=5000)
