def optimal_team_knapsack(candidates, budget_units):
    items = [c for c in candidates if (c.cost_units or 0) > 0]
    n = len(items)
    budget = max(int(budget_units or 0), 0)

    if n == 0 or budget == 0:
        return {
            "team": [],
            "total_score": 0,
            "total_cost": 0,
        }

    dp = [[0.0] * (budget + 1) for _ in range(n + 1)]

    for i in range(1, n + 1):
        cost = int(items[i - 1].cost_units)
        value = float(items[i - 1].final_score or 0)

        for b in range(budget + 1):
            dp[i][b] = dp[i - 1][b]

            if cost <= b:
                take = dp[i - 1][b - cost] + value
                if take > dp[i][b]:
                    dp[i][b] = take

    team = []
    b = budget

    for i in range(n, 0, -1):
        if dp[i][b] != dp[i - 1][b]:
            team.append(items[i - 1])
            b -= int(items[i - 1].cost_units)

    team.reverse()

    return {
        "team": team,
        "total_score": round(dp[n][budget], 2),
        "total_cost": sum(int(c.cost_units) for c in team),
    }


def skill_match_lcs(candidate_skills, required_skills):
    a = [s.strip().lower() for s in candidate_skills]
    b = [s.strip().lower() for s in required_skills]

    n = len(a)
    m = len(b)

    if n == 0 or m == 0:
        return 0

    dp = [[0] * (m + 1) for _ in range(n + 1)]

    for i in range(1, n + 1):
        for j in range(1, m + 1):
            if a[i - 1] == b[j - 1]:
                dp[i][j] = dp[i - 1][j - 1] + 1
            else:
                dp[i][j] = max(dp[i - 1][j], dp[i][j - 1])

    return dp[n][m]