from datetime import datetime

def platform_stats(users, projects):

    active = len([u for u in users if u["status"]=="active"])
    freelancers = len([u for u in users if u["role"]=="freelancer"])
    clients = len([u for u in users if u["role"]=="client"])

    completed = len([p for p in projects if p["status"]=="completed"])

    avg_time = 0
    times = []

    for p in projects:
        if p.get("completed_at"):
            delta = p["completed_at"] - p["created_at"]
            times.append(delta.days)

    if times:
        avg_time = sum(times)/len(times)

    return {
        "active_users": active,
        "freelancers": freelancers,
        "clients": clients,
        "completed_projects": completed,
        "avg_completion": avg_time
    }
