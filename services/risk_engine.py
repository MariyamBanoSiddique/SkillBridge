from datetime import datetime, timedelta


def calculate_risk(user, proposals, projects, disputes):

    risk = 0

    # ================= INACTIVE =================
    last_login = user.get("last_login")

    if last_login:
        if datetime.utcnow() - last_login > timedelta(days=30):
            risk += 15
    else:
        risk += 25   # never logged in = risky


    # ================= NOT VERIFIED =================
    if not user.get("verified"):
        risk += 15


    # ================= DISPUTES =================
    if len(disputes) >= 3:
        risk += 40
    elif len(disputes) == 2:
        risk += 25
    elif len(disputes) == 1:
        risk += 10


    # ================= NO PROJECTS =================
    completed = [p for p in projects if p.get("status") == "completed"]

    if len(completed) == 0:
        risk += 15


    # ================= REJECTED =================
    rejected = sum(1 for p in proposals if p.get("status") == "rejected")

    if rejected >= 5:
        risk += 25
    elif rejected >= 3:
        risk += 15


    # ================= RATINGS =================
    rating_count = user.get("rating_count", 0)
    rating_sum = user.get("rating_sum", 0)

    if rating_count >= 3:

        avg = rating_sum / rating_count

        if avg < 2:
            risk += 35
        elif avg < 3:
            risk += 20
        elif avg < 3.5:
            risk += 10


    # ================= FAKE PROFILE =================
    # Fake profile check
    if user["role"] == "freelancer":
        if not user.get("bio") or not user.get("skills"):
            risk += 15

    if user["role"] == "client":
        if not user.get("bio"):
            risk += 15



    return min(risk, 100)



def trust_from_risk(risk, user):

    # New account
    if user.get("rating_count", 0) == 0 and not user.get("verified"):
        return "new"

    if risk >= 70:
        return "low"

    elif risk >= 40:
        return "review"

    else:
        return "normal"
