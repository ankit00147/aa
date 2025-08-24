import os
import logging
import wikipedia
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from googleapiclient.discovery import build
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

API_KEY = os.getenv("GOOGLE_API_KEY", "AIzaSyCr_ghW2XMnYRFGa3JIgr03ZZ-w6cIpBFY").strip()
CSE_ID = os.getenv("GOOGLE_CSE_ID", "f23b86228ece546c9").strip()

# Flask app
app = Flask(__name__, static_folder="static", static_url_path="")
CORS(app, resources={r"/*": {"origins": "*"}})

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("edu_chatbot")

# Keywords for education filtering
EDU_KEYWORDS = [
    "admission", "iit", "jee", "neet", "exam", "entrance", "engineering",
    "college", "study", "syllabus", "physics", "chemistry", "math", "biology",
    "education", "semester", "result", "admit card", "eligibility", "cutoff",
    "cse", "computer", "definition", "explain", "history", "theory", "which",
      "when", "where", "who", "define", "explain", "tell me" 
]

def is_education_query(text: str) -> bool:
    t = text.lower()
    for kw in EDU_KEYWORDS:
        if kw in t:
            return True
    if len(t) < 200 and ("how" in t or "what" in t or "explain" in t or "define" in t):
        return True
    return False

def google_search_snippets(query: str, num_results: int = 5) -> str:
    """Perform Google Custom Search and return combined snippets."""
    if not API_KEY or not CSE_ID:
        return "❌ Server not configured with Google API key / CSE ID."

    try:
        service = build("customsearch", "v1", developerKey=API_KEY)
        res = service.cse().list(q=query, cx=CSE_ID, num=num_results).execute()
        items = res.get("items", [])
        if not items:
            return "⚠️ No exact result found on Google. Try rephrasing your question."

        parts = []
        for it in items:
            title = it.get("title", "")
            snippet = it.get("snippet", "")
            link = it.get("link", "")
            parts.append(f"{title}: {snippet} (Source: {link})")

        return "\n\n".join(parts)

    except Exception as e:
        logger.exception("Google search error")
        return "⚠️ Error occurred while searching Google. Please try later."

def wikipedia_summary(query: str) -> str:
    """Fetch summary from Wikipedia."""
    try:
        wikipedia.set_lang("en")
        summary = wikipedia.summary(query, sentences=3, auto_suggest=True, redirect=True)
        return f"📘 Wikipedia: {summary}"
    except wikipedia.DisambiguationError as e:
        return f"⚠️ Your query is too broad. Did you mean: {', '.join(e.options[:5])}?"
    except wikipedia.PageError:
        return ""
    except Exception as e:
        logger.exception("Wikipedia error")
        return ""

@app.route("/")
def index():
    return send_from_directory("static", "index.html")

@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(force=True, silent=True) or {}
    user_message = (data.get("message") or "").strip()
    if not user_message:
        return jsonify({"reply": "✍️ Please type a question."})

    if not is_education_query(user_message):
        return jsonify({"reply": "⚠️ This chatbot only answers education-related questions."})

    # First try Wikipedia for definitions/concepts
    wiki_answer = wikipedia_summary(user_message)
    if wiki_answer:
        return jsonify({"reply": wiki_answer})

    # Fallback to Google search for exams/news/info
    google_answer = google_search_snippets(user_message, num_results=5)
    return jsonify({"reply": google_answer})

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
