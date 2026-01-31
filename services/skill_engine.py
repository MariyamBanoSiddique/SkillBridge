from collections import Counter

RELATED = {
    "react": ["javascript","nodejs","api","redux"],
    "python": ["django","flask","ml","ai"],
    "ui": ["figma","ux","prototype","wireframe"],
    "android": ["kotlin","firebase","api"]
}

def suggest_skills(user_skills, project_skills):

    suggestions = set()

    for skill in user_skills:
        if skill in RELATED:
            suggestions.update(RELATED[skill])

    for skill in project_skills:
        if skill in RELATED:
            suggestions.update(RELATED[skill])

    return list(suggestions - set(user_skills))
