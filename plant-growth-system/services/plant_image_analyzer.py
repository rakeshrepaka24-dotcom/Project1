"""
Analyze plant images using computer vision (color, vegetation index, stress detection).
"""

from pathlib import Path

import numpy as np

try:
    import cv2
except ImportError:
    cv2 = None

from PIL import Image

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def analyze_plant_image(image_path):
    """Analyze plant photo and return growth assessment."""
    if cv2 is None:
        return _analyze_with_pil(image_path)
    return _analyze_with_opencv(image_path)


def _analyze_with_opencv(image_path):
    img = cv2.imread(str(image_path))
    if img is None:
        raise ValueError("Could not read image file")

    img = _resize(img, 640)
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    total_pixels = img.shape[0] * img.shape[1]

    # Healthy green vegetation (HSV ranges for foliage)
    green_mask = cv2.inRange(hsv, np.array([25, 35, 35]), np.array([95, 255, 255]))
    green_ratio = float(np.count_nonzero(green_mask)) / total_pixels

    # Yellowing / chlorosis — stress indicator
    yellow_mask = cv2.inRange(hsv, np.array([15, 50, 80]), np.array([35, 255, 255]))
    yellow_ratio = float(np.count_nonzero(yellow_mask)) / total_pixels

    # Brown / dry / diseased areas
    brown_mask = cv2.inRange(hsv, np.array([5, 50, 30]), np.array([20, 200, 180]))
    brown_ratio = float(np.count_nonzero(brown_mask)) / total_pixels

    stress_ratio = min(1.0, yellow_ratio + brown_ratio * 1.2)

    # Leaf coverage: green vs background
    leaf_coverage = min(100.0, green_ratio * 100 * 1.8)

    # Mean green channel vitality
    green_channel = rgb[:, :, 1].astype(float)
    vegetation_pixels = green_mask > 0
    if np.any(vegetation_pixels):
        vitality = float(np.mean(green_channel[vegetation_pixels])) / 255.0
    else:
        vitality = float(np.mean(green_channel)) / 255.0 * 0.5

    # Overall brightness (light conditions in photo)
    brightness = float(np.mean(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY))) / 255.0

    health_score = _compute_health_score(
        green_ratio, stress_ratio, leaf_coverage, vitality, brightness
    )
    growth_status = _status_from_score(health_score)
    summary, recommendations, issues = _generate_report(
        growth_status, health_score, green_ratio, stress_ratio, leaf_coverage, vitality
    )

    overlay_path = _save_overlay(img, green_mask, yellow_mask, image_path)

    return {
        "growth_status": growth_status,
        "health_score": round(health_score, 1),
        "green_ratio": round(green_ratio * 100, 1),
        "stress_ratio": round(stress_ratio * 100, 1),
        "leaf_coverage": round(leaf_coverage, 1),
        "vitality_index": round(vitality * 100, 1),
        "brightness": round(brightness * 100, 1),
        "summary": summary,
        "recommendations": recommendations,
        "issues_detected": issues,
        "overlay_filename": f"overlays/{overlay_path.name}" if overlay_path else None,
    }


def _analyze_with_pil(image_path):
    """Fallback analysis using PIL when OpenCV is unavailable."""
    img = Image.open(image_path).convert("RGB")
    img = img.resize((400, int(400 * img.height / img.width)))
    pixels = np.array(img)
    total = pixels.shape[0] * pixels.shape[1]

    r, g, b = pixels[:, :, 0], pixels[:, :, 1], pixels[:, :, 2]
    green_mask = (g > r + 15) & (g > b + 15) & (g > 80)
    yellow_mask = (r > 120) & (g > 100) & (b < 100) & ~green_mask
    brown_mask = (r > 80) & (g < 90) & (b < 70)

    green_ratio = float(np.count_nonzero(green_mask)) / total
    stress_ratio = float(np.count_nonzero(yellow_mask) + np.count_nonzero(brown_mask)) / total
    leaf_coverage = min(100.0, green_ratio * 100 * 1.8)
    vitality = float(np.mean(g[pixels[:, :, 1] > 100])) / 255.0 if np.any(g > 100) else 0.4
    brightness = float(np.mean(pixels)) / 255.0

    health_score = _compute_health_score(
        green_ratio, stress_ratio, leaf_coverage, vitality, brightness
    )
    growth_status = _status_from_score(health_score)
    summary, recommendations, issues = _generate_report(
        growth_status, health_score, green_ratio, stress_ratio, leaf_coverage, vitality
    )

    return {
        "growth_status": growth_status,
        "health_score": round(health_score, 1),
        "green_ratio": round(green_ratio * 100, 1),
        "stress_ratio": round(stress_ratio * 100, 1),
        "leaf_coverage": round(leaf_coverage, 1),
        "vitality_index": round(vitality * 100, 1),
        "brightness": round(brightness * 100, 1),
        "summary": summary,
        "recommendations": recommendations,
        "issues_detected": issues,
        "overlay_filename": None,
    }


def _resize(img, max_width):
    h, w = img.shape[:2]
    if w <= max_width:
        return img
    scale = max_width / w
    return cv2.resize(img, (max_width, int(h * scale)))


def _compute_health_score(green_ratio, stress_ratio, leaf_coverage, vitality, brightness):
    score = 0.0
    score += min(35, green_ratio * 120)
    score += min(25, leaf_coverage * 0.35)
    score += min(20, vitality * 22)
    score -= min(30, stress_ratio * 80)
    if brightness < 0.25:
        score -= 8
    elif brightness > 0.9:
        score -= 5
    if green_ratio < 0.08:
        score -= 15
    return max(5.0, min(100.0, score))


def _status_from_score(score):
    if score >= 80:
        return "Excellent"
    if score >= 65:
        return "Good"
    if score >= 45:
        return "Moderate"
    return "Poor"


def _generate_report(status, score, green_ratio, stress_ratio, leaf_coverage, vitality):
    issues = []
    recommendations = []

    if green_ratio < 0.15:
        issues.append("Low green vegetation detected — plant may be sparse or unhealthy")
        recommendations.append("Verify camera focuses on plant foliage; ensure adequate nitrogen and water")
    if stress_ratio > 0.12:
        issues.append("Yellowing or browning detected — possible nutrient stress or disease")
        recommendations.append("Inspect leaves for pests; consider soil test and balanced fertilizer")
    if leaf_coverage < 30:
        issues.append("Low leaf area coverage in image")
        recommendations.append("Improve planting density or address stunted growth with proper irrigation")
    if vitality < 0.45:
        issues.append("Weak chlorophyll signal — reduced photosynthetic vigor")
        recommendations.append("Increase sunlight exposure and apply micronutrients if needed")
    if stress_ratio <= 0.05 and green_ratio >= 0.25 and vitality >= 0.5:
        issues.append("No major stress indicators detected")

    if status == "Excellent":
        summary = (
            f"Plant shows excellent growth (health score {score:.0f}%). "
            "Foliage appears vigorous with strong green vegetation and minimal stress signs."
        )
        if not recommendations:
            recommendations.append("Maintain current irrigation and nutrient schedule")
    elif status == "Good":
        summary = (
            f"Plant growth is good (health score {score:.0f}%). "
            "Overall healthy appearance with minor areas to monitor."
        )
    elif status == "Moderate":
        summary = (
            f"Plant growth is moderate (health score {score:.0f}%). "
            "Some stress or uneven development visible in the image analysis."
        )
        recommendations.append("Increase monitoring frequency and adjust irrigation as needed")
    else:
        summary = (
            f"Plant growth appears poor (health score {score:.0f}%). "
            "Significant stress indicators detected — immediate attention recommended."
        )
        recommendations.append("Urgent: check water supply, soil nutrients, and pest/disease symptoms")

    if not recommendations:
        recommendations.append("Continue regular monitoring with weekly photo captures")

    return summary, recommendations, issues


def _save_overlay(img, green_mask, yellow_mask, original_path):
    if cv2 is None:
        return None
    try:
        overlay = img.copy()
        overlay[green_mask > 0] = (overlay[green_mask > 0] * 0.5 + np.array([0, 180, 0]) * 0.5).astype(np.uint8)
        overlay[yellow_mask > 0] = (overlay[yellow_mask > 0] * 0.5 + np.array([0, 200, 255]) * 0.5).astype(np.uint8)
        out_dir = original_path.parent / "overlays"
        out_dir.mkdir(exist_ok=True)
        out_path = out_dir / f"overlay_{original_path.stem}.jpg"
        cv2.imwrite(str(out_path), overlay)
        return out_path
    except Exception:
        return None
