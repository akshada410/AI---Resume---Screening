def greedy_shortlist(candidates, headcount=1):
    ranked = sorted(
        candidates,
        key=lambda c: c.final_score or 0,
        reverse=True,
    )
    return ranked[:max(headcount, 0)]


def greedy_skill_coverage(candidates, required_skills):
    required = {s.strip().lower() for s in required_skills if s.strip()}
    remaining = set(required)
    team = []

    candidate_skills = {
        c.id: {s.strip().lower() for s in c.get_skills()}
        for c in candidates
    }

    pool = list(candidates)

    while remaining and pool:
        best_candidate = max(
            pool,
            key=lambda c: len(candidate_skills[c.id] & remaining),
            default=None,
        )

        if not best_candidate:
            break

        gain = len(candidate_skills[best_candidate.id] & remaining)

        if gain == 0:
            break

        team.append(best_candidate)
        remaining -= candidate_skills[best_candidate.id]
        pool.remove(best_candidate)

    return {
        "team": team,
        "covered_skills": required - remaining,
        "uncovered_skills": remaining,
    }