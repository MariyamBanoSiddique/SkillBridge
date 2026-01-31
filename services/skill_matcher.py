from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import ast


def normalize_text(value):

    if not value:
        return ""

    # If list
    if isinstance(value, list):
        return " ".join([str(v).lower() for v in value])

    # If string list
    if isinstance(value, str):

        try:
            parsed = ast.literal_eval(value)
            if isinstance(parsed, list):
                return " ".join([str(v).lower() for v in parsed])
        except:
            pass

        return value.lower()

    return str(value).lower()


# ===============================
# CORE AI MATCH
# ===============================
def calculate_match_score_ai(freelancer, project):

    if not isinstance(freelancer, dict) or not isinstance(project, dict):
        return 0.0

    freelancer_text = " ".join([
        " ".join([normalize_text(freelancer.get("skills"))] * 3),
        normalize_text(freelancer.get("bio"))
    ])

    project_text = " ".join([
        " ".join([normalize_text(project.get("skills"))] * 3),
        normalize_text(project.get("title")),
        normalize_text(project.get("description"))
    ])

    if not freelancer_text.strip() or not project_text.strip():
        return 0.0

    vectorizer = TfidfVectorizer(
        stop_words="english",
        ngram_range=(1, 2)
    )

    vectors = vectorizer.fit_transform([
        freelancer_text,
        project_text
    ])

    base_score = cosine_similarity(
        vectors[0:1],
        vectors[1:2]
    )[0][0]

    skill_overlap = set(
        normalize_text(freelancer.get("skills")).split()
    ) & set(
        normalize_text(project.get("skills")).split()
    )

    final_score = base_score + (len(skill_overlap) * 0.15)
    final_score = min(final_score * 100, 100)

    print("---- AI DEBUG ----")
    print("Freelancer:", freelancer.get("skills"))
    print("Project:", project.get("skills"))
    print("Overlap:", skill_overlap)
    print("Score:", round(final_score, 2))

    return round(final_score, 2)


# ===============================
# CLIENT → FREELANCER
# ===============================
def match_freelancers(project, freelancers, top_n=5):

    results = []

    for freelancer in freelancers:

        score = calculate_match_score_ai(freelancer, project)

        if score >= 1:   # lowered for testing
            results.append({
                "freelancer": freelancer,
                "score": score
            })

    results.sort(key=lambda x: x["score"], reverse=True)
    return results[:top_n]


# ===============================
# FREELANCER → PROJECT
# ===============================
def match_projects(freelancer, projects, min_score=1):

    results = []

    for project in projects:

        score = calculate_match_score_ai(freelancer, project)

        if score >= min_score:
            results.append({
                "project": project,
                "match_score": score
            })

    results.sort(key=lambda x: x["match_score"], reverse=True)
    return results


# ===============================
# HARD FILTER (SOFT USED)
# ===============================
def is_eligible_for_project(freelancer, project):

    freelancer_skills = set(
        normalize_text(freelancer.get("skills")).split()
    )

    project_skills = set(
        normalize_text(project.get("skills")).split()
    )

    if not project_skills:
        return False

    overlap = freelancer_skills & project_skills
    ratio = len(overlap) / len(project_skills)

    return ratio >= 0.2
