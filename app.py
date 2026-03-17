
from flask import Flask, render_template, request, jsonify
import subprocess
import os
import re
import shutil
from openai import OpenAI

app = Flask(__name__)

# ===========================
# 🔑 CONFIG
# ===========================
API_KEY = ""
MODEL = "moonshotai/kimi-k2-instruct-0905"

client = OpenAI(
    api_key=API_KEY,
    base_url="https://api.groq.com/openai/v1"
)

# ===========================
# 📁 FOLDERS
# ===========================
GEN_FOLDER = "generated"
STATIC_VIDEO_FOLDER = os.path.join("static", "videos")

os.makedirs(GEN_FOLDER, exist_ok=True)
os.makedirs(STATIC_VIDEO_FOLDER, exist_ok=True)

# ===========================
# 🧹 CLEAN GENERATED CODE
# ===========================
def clean_code(code):
    # Fix dangerous Manim patterns
    code = code.replace("FadeOut(VGroup(*self.mobjects))", "FadeOut(*self.mobjects)")
    code = code.replace("VGroup(*self.mobjects)", "*self.mobjects")

    # Remove markdown formatting if any
    code = code.replace("```python", "").replace("```", "").strip()

    return code


# ===========================
# 🤖 GENERATE MANIM CODE
# ===========================
def generate_manim_code(topic):
    prompt = f"""
Generate a HIGH-QUALITY Manim Community Edition (v0.19+) script to teach: {topic}

GOAL:
- Create a DETAILED, ENGAGING educational video (~60–90 seconds long)
- The output should feel like a PROFESSIONAL YouTube explainer

STRICT RULES:
- Use ONLY valid Manim CE methods (no fake functions)
- DO NOT use point_at_angle or any invalid APIs
- Use objects like: Text, MathTex, Line, Arrow, Dot, Circle, Square, VGroup

VIDEO LENGTH:
- MUST include enough steps and animations to last at least 60 seconds
- Use multiple self.wait(1 to 2 seconds) pauses
- Do NOT rush explanation

STRUCTURE:
1. Strong title (2–3 sec)
2. Concept introduction (simple explanation)
3. STEP-BY-STEP detailed animation
4. Final summary

FOR ALGORITHMS (VERY IMPORTANT):
- Show FULL step-by-step execution
- Example: Bubble Sort
    - Show array visually (using squares or numbers)
    - Compare elements one by one
    - Highlight comparisons
    - Animate swaps clearly
    - Repeat for multiple passes
- DO NOT skip steps
- Make every comparison visible

VISUAL STYLE:
- Keep layout clean (no overlap)
- Use spacing: next_to, shift, to_edge
- Highlight active elements (scale/color change)

FLOW CONTROL:
- Smooth transitions
- Remove old elements using FadeOut(*self.mobjects) OR update intelligently

ANIMATION RULES:
- Use: Write, Create, FadeIn, FadeOut, Transform
- Use Transform for swaps or changes
- Keep animations meaningful

ENGAGEMENT:
- Build concept gradually
- Focus viewer attention using movement and highlighting

REQUIRED:
- MUST include: class AutoTeach(Scene)
- MUST start with: from manim import *

IMPORTANT:
- Code MUST run without errors
- No overlapping objects
- No clutter
- No invalid methods

Output ONLY Python code.
"""

    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}]
    )

    code = response.choices[0].message.content.strip()

    return clean_code(code)


# ===========================
# 🎬 GENERATE VIDEO ROUTE
# ===========================
@app.route("/generate", methods=["POST"])
def generate():
    try:
        data = request.get_json()
        topic = data.get("topic")

        if not topic:
            return jsonify({"error": "No topic provided"}), 400

        # Clean filename
        filename = re.sub(r"[^A-Za-z0-9_]", "_", topic)

        py_file = os.path.join(GEN_FOLDER, f"{filename}.py")

        # Generate Manim script
        code = generate_manim_code(topic)

        with open(py_file, "w", encoding="utf-8") as f:
            f.write(code)

        # Run Manim
        result = subprocess.run(
            ["manim", "-ql", py_file, "AutoTeach"],
            capture_output=True,
            text=True
        )

        print("\n===== MANIM OUTPUT =====")
        print(result.stdout)
        print(result.stderr)

        # ❗ Handle rendering errors
        if result.returncode != 0:
            return jsonify({
                "error": "Manim rendering failed",
                "details": result.stderr
            }), 500

        # Output video path
        video_path = os.path.join(
            "media", "videos", filename, "480p15", "AutoTeach.mp4"
        )

        if not os.path.exists(video_path):
            return jsonify({"error": "Video not generated"}), 500

        # Copy to static folder
        static_video_path = os.path.join(STATIC_VIDEO_FOLDER, f"{filename}.mp4")
        shutil.copy(video_path, static_video_path)

        return jsonify({
            "video_url": f"/static/videos/{filename}.mp4"
        })

    except Exception as e:
        print("ERROR:", str(e))
        return jsonify({"error": str(e)}), 500


# ===========================
# 🌐 HOME ROUTE
# ===========================
@app.route("/")
def home():
    return render_template("index.html")


# ===========================
# 🚀 RUN APP
# ===========================
if __name__ == "__main__":
    app.run(debug=True, use_reloader=False)