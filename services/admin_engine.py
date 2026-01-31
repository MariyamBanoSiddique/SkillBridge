from models.user_model import User
from models.project_model import Project
from models.proposal_model import Proposal
from models.dispute_model import Dispute

from services.risk_engine import calculate_risk, trust_from_risk


def evaluate_user(db, user_id):

    user_model = User(db)
    project_model = Project(db)
    proposal_model = Proposal(db)
    dispute_model = Dispute(db)


    user = user_model.find_by_id(user_id)

    if not user:
        return


    # ================= HISTORY =================

    projects = project_model.by_user(user_id)
    proposals = proposal_model.get_by_user(user_id)
    disputes = dispute_model.get_by_user(user_id)


    # ================= AI =================

    risk = calculate_risk(user, proposals, projects, disputes)

    trust_status = trust_from_risk(risk, user)

    trust_score = max(0, 100 - risk)


    # ================= UPDATE =================

    update = {
        "risk_score": risk,
        "trust_status": trust_status,
        "trust_score": trust_score,
        "ai_flag": True
    }


    # ================= AUTO REVIEW =================

    if trust_status in ["review", "new"]:
        update["under_review"] = True
    else:
        update["under_review"] = False


    # ================= AUTO BLOCK =================

    if trust_status == "low":
        update["status"] = "blocked"


    # ================= AUTO VERIFY =================

    rating_count = user.get("rating_count", 0)
    rating_sum = user.get("rating_sum", 0)

    if rating_count >= 3:

        avg = rating_sum / rating_count

        if avg >= 4 and trust_status == "normal":
            update["verified"] = True


    # ================= SAVE =================

    user_model.update(user_id, update)
