"""Pure-Python domain engines (rules, benefits, documents, institution eligibility).

Engine modules must not import FastAPI or SQLAlchemy models; API/service layers adapt
ORM rows into plain mappings before calling them.
"""
