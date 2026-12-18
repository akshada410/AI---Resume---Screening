SKILL_PREREQUISITES = {
    "html": [],
    "css": ["html"],
    "javascript": ["html", "css"],
    "react": ["javascript"],
    "vue": ["javascript"],
    "angular": ["javascript"],
    "node.js": ["javascript"],
    "python": [],
    "django": ["python"],
    "flask": ["python"],
    "fastapi": ["python"],
    "pandas": ["python"],
    "numpy": ["python"],
    "machine learning": ["python", "numpy", "pandas"],
    "deep learning": ["machine learning"],
    "tensorflow": ["machine learning"],
    "pytorch": ["machine learning"],
    "sql": [],
    "postgresql": ["sql"],
    "mysql": ["sql"],
    "mongodb": [],
    "java": [],
    "spring boot": ["java"],
    "c++": [],
    "data structures": [],
    "algorithms": ["data structures"],
    "git": [],
    "docker": ["git"],
    "kubernetes": ["docker"],
    "aws": [],
    "system design": ["data structures", "algorithms"],
    "rest api": ["git"],
}


def build_skill_graph(skills):
    nodes = {s.strip().lower() for s in skills}

    frontier = set(nodes)

    while frontier:
        nxt = set()

        for node in frontier:
            for prereq in SKILL_PREREQUISITES.get(node, []):
                if prereq not in nodes:
                    nodes.add(prereq)
                    nxt.add(prereq)

        frontier = nxt

    adjacency = {n: [] for n in nodes}
    in_degree = {n: 0 for n in nodes}

    for node in nodes:
        for prereq in SKILL_PREREQUISITES.get(node, []):
            if prereq in nodes:
                adjacency[prereq].append(node)
                in_degree[node] += 1

    return adjacency, in_degree


def topological_sort(adjacency, in_degree):
    in_deg = dict(in_degree)
    queue = sorted([n for n, d in in_deg.items() if d == 0])
    order = []

    while queue:
        queue.sort()
        node = queue.pop(0)
        order.append(node)

        for neighbor in adjacency.get(node, []):
            in_deg[neighbor] -= 1
            if in_deg[neighbor] == 0:
                queue.append(neighbor)

    remaining = [n for n in in_deg if n not in order]
    order.extend(sorted(remaining))

    return order


def generate_learning_roadmap(missing_skills):
    if not missing_skills:
        return []

    adjacency, in_degree = build_skill_graph(missing_skills)
    order = topological_sort(adjacency, in_degree)

    missing_lower = {s.strip().lower() for s in missing_skills}

    roadmap = [
        skill
        for skill in order
        if skill in missing_lower
        or any(skill in SKILL_PREREQUISITES.get(m, []) for m in missing_lower)
    ]

    return [skill.title() for skill in roadmap]