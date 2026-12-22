"""Agent tools: definitions (JSON schema the LLM sees) + the Python functions that run them.

No eval(): GPA input is parsed as JSON and validated number by number.
"""
from __future__ import annotations

import json
import math

from rag.retrieval import VectorStore

# --------------------------------------------------------------------------- schemas
TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "search_university_docs",
            "description": (
                "Search the uploaded Northstar University knowledge base (e.g. the Computer Science "
                "Student Guide) and return the most relevant text chunks with their source document "
                "and section. Use it for any university-specific fact: attendance, grading, courses, "
                "credits, prerequisites, registration rules, study plans."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "A short, self-contained search query, e.g. 'Machine Learning prerequisites'.",
                    },
                    "top_k": {
                        "type": "integer",
                        "description": "How many chunks to return (1-8). Default 4.",
                        "minimum": 1,
                        "maximum": 8,
                    },
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculate_gpa",
            "description": (
                "Calculate a student's GPA from a list of courses, each with grade points and credit "
                "hours. GPA = sum(grade_points x credits) / sum(credits). Use only when the student "
                "asks for a GPA calculation."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "courses": {
                        "type": "array",
                        "description": "List of courses to include in the GPA.",
                        "items": {
                            "type": "object",
                            "properties": {
                                "grade_points": {
                                    "type": "number",
                                    "description": "Grade points for the course on the 4.0 scale, e.g. 3.7.",
                                },
                                "credits": {
                                    "type": "number",
                                    "description": "Credit hours of the course, e.g. 3.",
                                },
                                "name": {"type": "string", "description": "Optional course name."},
                            },
                            "required": ["grade_points", "credits"],
                        },
                        "minItems": 1,
                    }
                },
                "required": ["courses"],
            },
        },
    },
]

MAX_GRADE_POINTS = 4.3  # tolerate A+ = 4.3 systems; reject anything higher


# --------------------------------------------------------------------------- GPA
def calculate_gpa(courses) -> dict:
    """Weighted GPA. Returns {'gpa', 'total_credits', 'quality_points', 'courses'} or {'error'}."""
    if not isinstance(courses, list) or not courses:
        return {"error": "Provide at least one course with grade_points and credits."}
    total_credits = 0.0
    quality_points = 0.0
    used = []
    for i, c in enumerate(courses, start=1):
        if not isinstance(c, dict):
            return {"error": f"Course #{i} must be an object with grade_points and credits."}
        try:
            gp = float(c["grade_points"])
            cr = float(c["credits"])
        except (KeyError, TypeError, ValueError):
            return {"error": f"Course #{i} needs numeric grade_points and credits."}
        if not (math.isfinite(gp) and math.isfinite(cr)):
            return {"error": f"Course #{i} has an invalid number."}
        if not 0 <= gp <= MAX_GRADE_POINTS:
            return {"error": f"Course #{i}: grade_points must be between 0 and {MAX_GRADE_POINTS}."}
        if cr <= 0:
            return {"error": f"Course #{i}: credits must be greater than 0."}
        total_credits += cr
        quality_points += gp * cr
        used.append({"name": c.get("name") or f"Course {i}", "grade_points": gp, "credits": cr})
    return {
        "gpa": round(quality_points / total_credits, 2),
        "total_credits": total_credits,
        "quality_points": round(quality_points, 2),
        "courses": used,
        "formula": "sum(grade_points x credits) / sum(credits)",
    }


# --------------------------------------------------------------------------- Toolbox
class Toolbox:
    """Holds tool state (the vector store) and dispatches tool calls by name."""

    def __init__(self, store: VectorStore | None = None):
        self.store = store

    def search_university_docs(self, query: str, top_k: int = 4) -> dict:
        if not isinstance(query, str) or not query.strip():
            return {"error": "query must be a non-empty string."}
        if self.store is None or len(self.store) == 0:
            return {"results": [], "note": "No university document has been uploaded/indexed yet."}
        try:
            top_k = max(1, min(int(top_k), 8))
        except (TypeError, ValueError):
            top_k = 4
        hits = self.store.search(query, top_k=top_k)
        return {
            "results": [
                {
                    "source": h["source"],
                    "section": h["section"],
                    "page": h.get("page"),
                    "score": h["score"],
                    "text": h["text"],
                }
                for h in hits
            ]
        }

    def run(self, name: str, arguments: str | dict) -> str:
        """Execute a tool call. `arguments` is the JSON string produced by the model."""
        try:
            args = json.loads(arguments) if isinstance(arguments, str) else dict(arguments or {})
            if not isinstance(args, dict):
                raise ValueError("arguments must be a JSON object")
        except (ValueError, TypeError) as e:
            return json.dumps({"error": f"Could not parse tool arguments: {e}"})

        try:
            if name == "search_university_docs":
                result = self.search_university_docs(args.get("query", ""), args.get("top_k", 4))
            elif name == "calculate_gpa":
                result = calculate_gpa(args.get("courses"))
            else:
                result = {"error": f"Unknown tool: {name}"}
        except Exception as e:  # tool failures go back to the model, they don't crash the app
            result = {"error": f"Tool '{name}' failed: {e}"}
        return json.dumps(result, ensure_ascii=False)
