from app.tools.tavily_search import search

def run_search(state):
    evidence = []
    for q in state.get("queries", []):
        results = search(q)
        evidence.extend(results)
    return {"evidence": evidence}
