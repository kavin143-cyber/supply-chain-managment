
const API = "/api";

async function apiRequest(path, options = {}) {
    const response = await fetch(API + path, {
        headers: { "Content-Type": "application/json" },
        ...options
    });

    const data = await response.json();

    if (!response.ok) {
        throw new Error(data.error || "Request failed");
    }

    return data;
}

// Login
function login() {
    const username = document.getElementById("username").value;
    const password = document.getElementById("password").value;
    const message = document.getElementById("loginMessage");

    if (username === "admin" && password === "admin123") {
        window.location.href = "dashboard.html";
    } else {
        message.textContent = "Invalid username or password.";
    }
}

// Date
function displayDate() {
    const element = document.getElementById("currentDate");
    if (element) {
        element.textContent = new Date().toLocaleDateString(
            "en-US",
            { weekday: "long", year: "numeric", month: "long", day: "numeric" }
        );
    }
}

// Dashboard
async function loadDashboard() {
    if (!document.getElementById("supplyMap")) return;

    displayDate();

    try {
        const data = await apiRequest("/dashboard");

        document.getElementById("locationCount").textContent = data.location_count;
        document.getElementById("itemCount").textContent = data.item_count;
        document.getElementById("lowStockCount").textContent = data.low_stock_count;
        document.getElementById("alertCount").textContent = data.alert_count;

        renderChart(data.inventory);
        renderMap(data.locations);

        document.getElementById("weatherSummary").innerHTML =
            `<h2>${escapeHTML(data.weather.condition)}</h2>
             <p>${escapeHTML(data.weather.temperature)}°C</p>
             <p>${escapeHTML(data.weather.description)}</p>`;

        document.getElementById("roadSummary").innerHTML =
            data.roads.map(road => `
                <div class="alert-item ${road.status === "Damaged" ? "critical" : ""}">
                    <strong>${escapeHTML(road.name)}</strong><br>
                    <span class="badge ${road.status === "Damaged" ? "danger" : "ok"}">
                        ${escapeHTML(road.status === "Damaged" ? "RED ALERT" : "OK - USABLE")}
                    </span>
                </div>
            `).join("");

        document.getElementById("recommendations").innerHTML =
            data.recommendations.map(item =>
                `<div class="recommendation-item">${escapeHTML(item)}</div>`
            ).join("");

        document.getElementById("recentAlerts").innerHTML =
            data.alerts.slice(0, 4).map(item => `
                <div class="alert-item ${item.level === "Critical" ? "critical" : ""}">
                    <strong>${escapeHTML(item.level)}</strong><br>
                    ${escapeHTML(item.message)}
                </div>
            `).join("") || "<p>No active alerts.</p>";

    } catch (error) {
        showError("Dashboard could not load: " + error.message);
    }
}

// Chart
let inventoryChart;

function renderChart(inventory) {
    const canvas = document.getElementById("inventoryChart");
    if (!canvas) return;

    if (inventoryChart) inventoryChart.destroy();

    inventoryChart = new Chart(canvas, {
        type: "doughnut",
        data: {
            labels: inventory.map(item => item.name),
            datasets: [{
                data: inventory.map(item => item.stock),
                backgroundColor: ["#287653", "#102a43", "#75a98b", "#e2b65e"]
            }]
        },
        options: {
            responsive: true,
            plugins: {
                legend: { position: "bottom" }
            }
        }
    });
}

// Demo map
function renderMap(locations) {
    const element = document.getElementById("supplyMap");
    if (!element || typeof L === "undefined") return;

    const map = L.map(element).setView([11.0168, 76.9558], 6);

    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: "&copy; OpenStreetMap contributors"
    }).addTo(map);

    locations.forEach(location => {
        L.marker([location.lat, location.lng])
            .addTo(map)
            .bindPopup(`
                <strong>${escapeHTML(location.name)}</strong><br>
                ${escapeHTML(location.description)}
            `);
    });
}

// Inventory
async function loadInventory() {
    const table = document.getElementById("inventoryTable");
    if (!table) return;

    try {
        const items = await apiRequest("/inventory");

        table.innerHTML = items.map(item => {
            const days = item.consumption > 0
                ? Math.floor(item.stock / item.consumption)
                : "N/A";

            const status = item.stock <= item.minimum
                ? "Low Stock"
                : "Available";

            return `
                <tr>
                    <td>${escapeHTML(item.name)}</td>
                    <td>${item.stock} ${escapeHTML(item.unit)}</td>
                    <td>${item.consumption}</td>
                    <td>${item.minimum}</td>
                    <td><span class="badge ${status === "Low Stock" ? "danger" : "ok"}">${status}</span></td>
                    <td>${days}</td>
                </tr>
            `;
        }).join("");

    } catch (error) {
        table.innerHTML = `<tr><td colspan="6">${escapeHTML(error.message)}</td></tr>`;
    }
}

// Stock update
const stockForm = document.getElementById("stockForm");

if (stockForm) {
    stockForm.addEventListener("submit", async event => {
        event.preventDefault();

        const message = document.getElementById("stockMessage");

        const payload = {
            stock: Number(document.getElementById("stock").value),
            consumption: Number(document.getElementById("consumption").value),
            minimum: Number(document.getElementById("minimum").value)
        };

        try {
            await apiRequest(
                "/inventory/" + encodeURIComponent(document.getElementById("resource").value),
                {
                    method: "PUT",
                    body: JSON.stringify(payload)
                }
            );

            message.style.color = "green";
            message.textContent = "Inventory updated successfully.";
            loadInventory();

        } catch (error) {
            message.textContent = error.message;
        }
    });
}

// Prediction
async function generatePrediction() {
    const resource = document.getElementById("predictionResource").value;
    const days = Number(document.getElementById("forecastDays").value);

    const result = document.getElementById("predictionResult");
    const recommendations = document.getElementById("predictionRecommendations");

    result.textContent = "Analyzing inventory data...";

    try {
        const data = await apiRequest("/predict", {
            method: "POST",
            body: JSON.stringify({ resource, days })
        });

        result.innerHTML = `
            <h2>${escapeHTML(data.resource)}</h2>
            <p>Current Stock: <strong>${data.current_stock} ${escapeHTML(data.unit)}</strong></p>
            <p>Estimated Demand: <strong>${data.forecast_demand} ${escapeHTML(data.unit)}</strong></p>
            <p>Additional Requirement: <strong>${data.additional_required} ${escapeHTML(data.unit)}</strong></p>
            <p>Estimated Days Remaining: <strong>${data.days_remaining}</strong></p>
            <p>Refill Recommendation: <span class="badge ${data.additional_required > 0 ? "warning" : "ok"}">${data.additional_required > 0 ? "Restock Required" : "Stock Sufficient"}</span></p>
            <small>${escapeHTML(data.method)}</small>
        `;

        recommendations.innerHTML = data.recommendations.map(item =>
            `<div class="recommendation-item">${escapeHTML(item)}</div>`
        ).join("");

    } catch (error) {
        result.textContent = error.message;
    }
}

// Weather
async function loadWeather() {
    const box = document.getElementById("weatherDetails");
    if (!box) return;

    box.textContent = "Loading weather...";

    try {
        const data = await apiRequest("/weather");

        box.innerHTML = `
            <h2>${escapeHTML(data.condition)}</h2>
            <p>Temperature: ${data.temperature}°C</p>
            <p>Rain Probability: ${data.rain_probability}%</p>
            <p>${escapeHTML(data.description)}</p>
            <small>${escapeHTML(data.source)}</small>
        `;

        document.getElementById("weatherImpact").textContent = data.impact;

    } catch (error) {
        box.textContent = error.message;
    }
}

// Alerts
async function loadAlerts() {
    const box = document.getElementById("alertsList");
    if (!box) return;

    try {
        const data = await apiRequest("/alerts");

        document.getElementById("totalAlerts").textContent = data.length;
        document.getElementById("criticalAlerts").textContent =
            data.filter(a => a.level === "Critical").length;

        box.innerHTML = data.map(alert => `
            <div class="alert-item ${alert.level === "Critical" ? "critical" : ""}">
                <strong>${escapeHTML(alert.level)}</strong>
                <p>${escapeHTML(alert.message)}</p>
                <small>${escapeHTML(alert.date)}</small>
            </div>
        `).join("") || "<p>No active alerts.</p>";

        document.getElementById("roadAlerts").innerHTML =
            `<p>Road condition information is illustrative demo data.</p>`;

    } catch (error) {
        box.textContent = error.message;
    }
}

// HTML escaping
function escapeHTML(value) {
    return String(value).replace(/[&<>"']/g, char => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    })[char]);
}

function showError(message) {
    console.error(message);
}

document.addEventListener("DOMContentLoaded", () => {
    loadDashboard();
    loadInventory();
    loadAlerts();
    loadWeather();
});
