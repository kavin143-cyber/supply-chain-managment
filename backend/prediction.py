
def predict_demand(item, days):
    current_stock = item["stock"]
    consumption = item["consumption"]
    minimum = item["minimum"]

    # Estimate future demand using daily consumption
    forecast_demand = round(consumption * days, 2)

    # Calculate additional requirement
    required_stock = forecast_demand + minimum

    additional_required = max(
        0,
        round(required_stock - current_stock, 2)
    )

    if consumption > 0:
        days_remaining = round(current_stock / consumption, 1)
    else:
        days_remaining = None

    recommendations = []

    if additional_required > 0:
        recommendations.append(
            f"{item['name']}: Estimated additional requirement is "
            f"{additional_required} {item['unit']}."
        )

        recommendations.append(
            "Review replenishment needs and verify available resources."
        )
    else:
        recommendations.append(
            f"{item['name']}: Current stock is estimated to be "
            "sufficient for the selected forecast period."
        )

    if days_remaining is not None and days_remaining <= 3:
        recommendations.append(
            "Urgent review required: estimated stock coverage is "
            "three days or less."
        )
    elif days_remaining is not None and days_remaining <= 7:
        recommendations.append(
            "Schedule a stock review within the next few days."
        )

    return {
        "resource": item["name"],
        "current_stock": current_stock,
        "forecast_demand": forecast_demand,
        "additional_required": additional_required,
        "days_remaining": days_remaining if days_remaining is not None else "N/A",
        "unit": item["unit"],
        "method": "Rule-based demand estimation using current daily consumption.",
        "recommendations": recommendations
    }
