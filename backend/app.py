
from flask import Flask, jsonify, request, send_from_directory
from database import (
    initialize_database,
    get_inventory,
    update_inventory,
    get_alerts,
    save_alert,
    save_stock_history
)
from prediction import predict_demand
from datetime import datetime
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(BASE_DIR, "..", "frontend")

app = Flask(
    __name__,
    static_folder=FRONTEND_DIR,
    static_url_path="/static"
)

initialize_database()

# Illustrative demo locations, not real facilities
LOCATIONS = [
    {
        "name": "Relief Center Alpha",
        "lat": 11.0168,
        "lng": 76.9558,
        "description": "Demo supply distribution center"
    },
    {
        "name": "Relief Center Beta",
        "lat": 10.7905,
        "lng": 78.7047,
        "description": "Demo resource management center"
    },
    {
        "name": "Relief Center Gamma",
        "lat": 9.9252,
        "lng": 78.1198,
        "description": "Demo essential supply center"
    }
]

# Illustrative road records
ROADS = [
    {"name": "Demo Road A", "status": "Usable"},
    {"name": "Demo Road B", "status": "Damaged"},
    {"name": "Demo Road C", "status": "Usable"}
]

# Illustrative weather data; not live IMD data
WEATHER = {
    "condition": "Partly Cloudy",
    "temperature": 29,
    "rain_probability": 20,
    "description": "Sample weather information for demonstration.",
    "source": "Illustrative sample data. Visit IMD for official reports.",
    "impact": "Check official weather updates before making supply decisions."
}

def refresh_inventory_alerts():
    for item in get_inventory():
        if item["stock"] <= item["minimum"]:
            level = "Critical"
            message = (
                f"{item['name']} stock is below the minimum threshold. "
                f"Current stock: {item['stock']} {item['unit']}."
            )

            # Avoid adding identical alerts repeatedly
            existing = [
                a for a in get_alerts()
                if a["message"] == message
                and a["date"] == datetime.now().strftime("%Y-%m-%d")
            ]

            if not existing:
                save_alert(
                    level,
                    message,
                    datetime.now().strftime("%Y-%m-%d")
                )

def generate_recommendations():
    recommendations = []

    for item in get_inventory():
        result = predict_demand(item, 7)
        recommendations.extend(result["recommendations"])

    return recommendations

@app.route("/")
def home():
    return send_from_directory(FRONTEND_DIR, "index.html")

@app.route("/<path:filename>")
def frontend_pages(filename):
    allowed = {
        "dashboard.html",
        "inventory.html",
        "prediction.html",
        "weather.html",
        "alerts.html",
        "style.css",
        "script.js"
    }

    if filename not in allowed:
        return jsonify({"error": "Page not found"}), 404

    return send_from_directory(FRONTEND_DIR, filename)

@app.route("/api/dashboard")
def dashboard():
    refresh_inventory_alerts()

    inventory = get_inventory()
    alerts = get_alerts()

    return jsonify({
        "location_count": len(LOCATIONS),
        "item_count": len(inventory),
        "low_stock_count": sum(
            1 for item in inventory
            if item["stock"] <= item["minimum"]
        ),
        "alert_count": len(alerts),
        "inventory": inventory,
        "locations": LOCATIONS,
        "roads": ROADS,
        "weather": WEATHER,
        "alerts": alerts,
        "recommendations": generate_recommendations()
    })

@app.route("/api/inventory")
def inventory():
    refresh_inventory_alerts()
    return jsonify(get_inventory())

@app.route("/api/inventory/<name>", methods=["PUT"])
def inventory_update(name):
    data = request.get_json(silent=True) or {}

    try:
        stock = float(data["stock"])
        consumption = float(data["consumption"])
        minimum = float(data["minimum"])

        if any(not x < float("inf") for x in [stock, consumption, minimum]):
            raise ValueError()

        if min(stock, consumption, minimum) < 0:
            raise ValueError()

    except (KeyError, TypeError, ValueError):
        return jsonify({"error": "Enter valid non-negative numbers."}), 400

    success = update_inventory(
        name, stock, consumption, minimum
    )

    if not success:
        return jsonify({"error": "Resource not found."}), 404

    save_stock_history(
        name,
        stock,
        datetime.now().isoformat()
    )

    refresh_inventory_alerts()

    return jsonify({"message": "Inventory updated successfully."})

@app.route("/api/predict", methods=["POST"])
def prediction():
    data = request.get_json(silent=True) or {}

    resource = data.get("resource")
    days = data.get("days")

    if resource not in ["Food", "Medicine", "Fuel", "Water"]:
        return jsonify({"error": "Invalid resource."}), 400

    try:
        days = int(days)
        if days not in [7, 15, 30]:
            raise ValueError()
    except (TypeError, ValueError):
        return jsonify({"error": "Choose a valid forecast period."}), 400

    item = next(
        (x for x in get_inventory() if x["name"] == resource),
        None
    )

    if item is None:
        return jsonify({"error": "Resource not found."}), 404

    return jsonify(predict_demand(item, days))

@app.route("/api/weather")
def weather():
    return jsonify(WEATHER)

@app.route("/api/alerts")
def alerts():
    refresh_inventory_alerts()
    return jsonify(get_alerts())

@app.route("/api/roads")
def roads():
    return jsonify(ROADS)

@app.route("/api/health")
def health():
    return jsonify({"status": "online"})

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=False
    )
