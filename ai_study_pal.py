# ai_study_pal.py

from flask import Flask, render_template_string, request, send_file
import pandas as pd
import random
import google.generativeai as genai

# Configure Gemini model
genai.configure(api_key="Gemini API Key")
model = genai.GenerativeModel("gemini-2.0-flash")

app = Flask(__name__)

# ---------------- HTML Template ----------------
html_template = """ 
<!DOCTYPE html>
<html>
<head>
    <title>AI Study Pal (Gemini)</title>
    <style>
        body { font-family: Arial; margin: 40px; background: #f4f6f9; }
        .container { background: white; padding: 20px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
        h1 { color: #333; text-align: center; }
        form { margin-bottom: 20px; }
        textarea, input, select { width: 100%; padding: 10px; margin: 10px 0; border-radius: 8px; border: 1px solid #ccc; }
        button { padding: 10px 20px; border: none; border-radius: 8px; background: #4CAF50; color: white; cursor: pointer; }
        button:hover { background: #45a049; }
        .section { margin-top: 20px; padding: 15px; background: #f9f9f9; border-radius: 8px; }
    </style>
</head>
<body>
    <div class="container">
        <h1>📘 AI Study Pal (Gemini 2.0 Flash)</h1>

        <form method="post">
            <h3>Generate Study Plan</h3>
            <label>Subject:</label>
            <input type="text" name="subject" required>
            <label>Study Hours:</label>
            <input type="number" name="hours" required>
            <label>Quiz Difficulty:</label>
            <select name="difficulty" required>
                <option value="all">All</option>
                <option value="easy">Easy</option>
                <option value="medium">Medium</option>
                <option value="hard">Hard</option>
            </select>
            <button type="submit" name="action" value="plan">Generate Study Plan</button>
        </form>

        <form method="post">
            <h3>Summarize Text</h3>
            <textarea name="user_input" placeholder="Paste about 200 words here..."></textarea>
            <button type="submit" name="action" value="summarize">Summarize</button>
        </form>

        {% if output %}
            <div class="section">
                <h2>✅ Generated Results</h2>
                {% if output['study_plan'] %}
                    <h3>Study Plan:</h3>
                    <pre>{{ output['study_plan'] }}</pre>
                    <a href="/download">📥 Download Study Plan (CSV)</a><br><br>

                    <h3>Quiz (with difficulty levels):</h3>
                    <ul>
                    {% for q in output['quiz'] %}
                        <li>{{ q['question'] }} <b>({{ q['difficulty'] }})</b></li>
                    {% endfor %}
                    </ul>

                    <h3>Summary:</h3>
                    <p>{{ output['summary'] }}</p>

                    <h3>Study Tips:</h3>
                    <ul>
                    {% for tip in output['tips'] %}
                        <li>{{ tip }}</li>
                    {% endfor %}
                    </ul>

                    <h3>📚 Recommended Resources:</h3>
                    <ul>
                    {% for res in output['resources'] %}
                        <li><a href="{{ res }}" target="_blank">{{ res }}</a></li>
                    {% endfor %}
                    </ul>

                    <h3>Motivational Feedback:</h3>
                    <p><b>{{ output['feedback'] }}</b></p>
                {% endif %}

                {% if output['text_summary'] %}
                    <h3>Summarized Text (~50 words):</h3>
                    <p>{{ output['text_summary'] }}</p>
                {% endif %}
            </div>
        {% endif %}
    </div>
</body>
</html>
"""

# ---------------- Gemini-powered functions ----------------
def gemini_generate(prompt):
    """Generate response using Gemini 2.0 Flash model."""
    try:
        response = model.generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        return f"Error: {str(e)}"

# ---------------- Generate Study Plan ----------------
def generate_study_plan(subject, hours):
    schedule = [f"Hour {i+1}: Focus on {subject}" for i in range(hours)]
    df = pd.DataFrame({"Time": [f"Hour {i+1}" for i in range(hours)], 
                       "Task": [f"Study {subject}" for _ in range(hours)]})
    df.to_csv("study_plan.csv", index=False)
    return "\n".join(schedule)

# ---------------- Generate Quiz with Difficulty ----------------
def generate_quiz(subject, difficulty):
    prompt = f"Create 5 quiz questions for {subject} labeled as easy, medium, or hard."
    quiz_text = gemini_generate(prompt)
    quiz = [{"question": line, "difficulty":difficulty} for line in quiz_text.split("\n") if line.strip()]
    if difficulty != "all":
        quiz = [q for q in quiz if q["difficulty"] == difficulty]
    return quiz

# ---------------- Generate Subject Summary ----------------
def generate_summary(subject):
    prompt = f"Write a short 3-line summary of the subject '{subject}'."
    return gemini_generate(prompt)

# ---------------- Generate Study Tips ----------------
def generate_study_tips(subject):
    prompt = f"List 5 personalized study tips for a student learning {subject}."
    tips_text = gemini_generate(prompt)
    return [tip.strip("-• ") for tip in tips_text.split("\n") if tip.strip()]

# ---------------- Study Resources ----------------
def get_resources(subject):
    prompt = f"Suggest 3 key subtopics or learning areas within {subject}."
    subtopics_text = gemini_generate(prompt)
    subtopics = [line.strip("-• ") for line in subtopics_text.split("\n") if line.strip()]

    verified_links = {
        "math": [
            "https://www.khanacademy.org/math",
            "https://www.cuemath.com/",
            "https://www.purplemath.com/"
        ],
        "science": [
            "https://www.khanacademy.org/science",
            "https://www.britannica.com/science",
            "https://www.nature.com/"
        ],
        "history": [
            "https://www.history.com/",
            "https://www.britannica.com/topic/history",
            "https://www.nationalgeographic.com/history/"
        ],
        "default": [
            "https://www.wikipedia.org/",
            "https://www.coursera.org/",
            "https://www.edx.org/"
        ]
    }

    subject_key = subject.lower()
    base_resources = verified_links.get(subject_key, verified_links["default"])

    return [
        f"{base_resources[i % len(base_resources)]} — Learn about {subtopics[i]}"
        for i in range(min(len(subtopics), len(base_resources)))
    ] or base_resources

# ---------------- Generate Motivational Feedback ----------------
def generate_feedback():
    prompt = "Give one motivational feedback line for a student who is studying hard."
    return gemini_generate(prompt)

# ---------------- Summarization Function ----------------
def summarize_text(text, max_words=50):
    prompt = f"Summarize the following text in about {max_words} words:\n\n{text}"
    return gemini_generate(prompt)

# ---------------- Flask Routes ----------------
@app.route("/", methods=["GET", "POST"])
def index():
    output = {}
    if request.method == "POST":
        action = request.form.get("action")

        if action == "plan":
            subject = request.form["subject"]
            hours = int(request.form["hours"])
            difficulty = request.form["difficulty"]

            output = {
                "study_plan": generate_study_plan(subject, hours),
                "quiz": generate_quiz(subject, difficulty),
                "summary": generate_summary(subject),
                "tips": generate_study_tips(subject),
                "resources": get_resources(subject),
                "feedback": generate_feedback(),
                "text_summary": None
            }

        elif action == "summarize":
            user_input = request.form.get("user_input")
            if user_input:
                output = {"study_plan": None, "quiz": None, "summary": None, "tips": None,
                          "resources": None, "feedback": None,
                          "text_summary": summarize_text(user_input)}

    return render_template_string(html_template, output=output)

@app.route("/download")
def download_file():
    return send_file("study_plan.csv", as_attachment=True)

# ---------------- Run Flask App ----------------
if __name__ == "__main__":
    app.run(debug=True, use_reloader=False)

