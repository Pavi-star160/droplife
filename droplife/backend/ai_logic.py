def compute_priority(emergency_level: str, units: int) -> dict:
    level = "LOW"
    score = 30
    if emergency_level.lower() == "critical":
        if units > 3:
            level = "HIGH"
            score = 90
        else:
            level = "MEDIUM"
            score = 65
    else:
        if units > 4:
            level = "MEDIUM"
            score = 55
        else:
            level = "LOW"
            score = 30
    return {"priority_score": score, "level": level}
