from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import os
import json
from dotenv import load_dotenv
import google.generativeai as genai
import parser  # ensure parser.py is in same folder
import interviewer
import evaluate

app = Flask(__name__)
CORS(app)

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Configure Gemini for STT fallback (if API key exists)
load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)
    try:
        STT_MODEL = genai.GenerativeModel("models/gemini-1.5-flash")
    except Exception:
        STT_MODEL = None
else:
    STT_MODEL = None

@app.route("/")
def home():
    return """
    <h2>🚀 AI Interview Platform Backend</h2>
    <p>Available endpoints:</p>
    <ul>
        <li><b>POST</b> /upload_resume – Upload a resume (PDF)</li>
        <li><b>GET</b> /generate_questions – Generate interview questions</li>
        <li><b>POST</b> /start_interview – Upload & process recorded answer</li>
        <li><b>GET</b> /evaluate – Evaluate answers</li>
        <li><b>GET</b> /report – Download final report</li>
    </ul>
    """

# 1. Upload Resume
@app.route("/upload_resume", methods=["POST"])
def upload_resume():
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "Empty filename"}), 400

    pdf_path = os.path.join(UPLOAD_FOLDER, file.filename)
    file.save(pdf_path)

    parsed_data = parser.parse_resume(pdf_path)
    # Persist parsed resume for interviewer.py
    try:
        with open("parsed_resume.json", "w", encoding="utf-8") as f:
            json.dump(parsed_data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass
    return jsonify(parsed_data)

# 2. Generate Questions
@app.route("/generate_questions", methods=["GET"])
def generate_questions():
    if not os.path.exists("parsed_resume.json"):
        return jsonify({"error": "Parsed resume not found. Upload and parse resume first."}), 400
    try:
        questions = interviewer.generate_questions("parsed_resume.json")
        # Reset transcript for fresh session
        try:
            if os.path.exists("transcript.txt"):
                os.remove("transcript.txt")
        except Exception:
            pass
        return jsonify({"message": "Questions generated", "questions": questions})
    except Exception as e:
        return jsonify({"error": f"Failed to generate questions: {e}"}), 500


# Read existing questions without regenerating
@app.route("/questions", methods=["GET"])
def get_questions():
    if os.path.exists("static/interview_questions.json"):
        with open("static/interview_questions.json", "r", encoding="utf-8") as f:
            questions = json.load(f)
        return jsonify({"questions": questions})
    return jsonify({"error": "Questions not found"}), 404


# 3. Start Interview - accept audio answers
@app.route("/start_interview", methods=["POST"])
def start_interview():
    if "audio" not in request.files:
        return jsonify({"error": "No audio uploaded"}), 400

    audio = request.files["audio"]
    qid = request.form.get("questionId", "unknown")

    audio_path = os.path.join(UPLOAD_FOLDER, f"answer_{qid}.webm")
    audio.save(audio_path)
    if os.path.exists(audio_path) and os.path.getsize(audio_path) == 0:
        return jsonify({"error": "Empty audio received. Please check microphone permissions and try again."}), 400

    # If browser provided transcript, use it; otherwise try STT fallback
    transcript = request.form.get("transcript", "").strip()
    if not transcript and STT_MODEL is not None:
        try:
            with open(audio_path, "rb") as f:
                audio_bytes = f.read()
            prompt = "Transcribe the speech in this audio. Return only the transcript text."
            response = STT_MODEL.generate_content([
                prompt,
                {"mime_type": "audio/webm", "data": audio_bytes}
            ])
            candidate_text = (response.text or "").strip()
            if candidate_text:
                transcript = candidate_text
        except Exception:
            transcript = ""
    if not transcript:
        transcript = "Transcription unavailable."

    # Try to associate the answer with its question for evaluation
    question_text = f"Question {qid}"
    try:
        if os.path.exists("static/interview_questions.json"):
            with open("static/interview_questions.json", "r", encoding="utf-8") as f:
                questions_list = json.load(f)
            q_index = int(qid) - 1
            if 0 <= q_index < len(questions_list):
                question_text = str(questions_list[q_index])
    except Exception:
        pass

    # Append to transcript.txt in the format expected by evaluate.py
    # Q<id>: <question> (line)
    # A<id>: <answer>   (line)
    with open("transcript.txt", "a", encoding="utf-8") as f:
        f.write(f"Q{qid}: {question_text}\n")
        f.write(f"A{qid}: {transcript}\n")

    return jsonify({"message": "Answer saved", "transcript": transcript})

# 4. Evaluate
@app.route("/evaluate", methods=["GET"])
def do_evaluate():
    if not os.path.exists("transcript.txt"):
        with open("transcript.txt", "w", encoding="utf-8") as f:
            f.write("")
    try:
        report_text = evaluate.generate_report("transcript.txt")
    except Exception as e:
        return jsonify({"error": f"Evaluation failed: {e}"}), 500
    return jsonify({"message": "Evaluation complete", "report_file": "report.txt", "report": report_text})

# 5. Get Report
@app.route("/report", methods=["GET"])
def report():
    if not os.path.exists("report.txt"):
        return jsonify({"error": "Report not found"}), 404
    return send_file("report.txt", as_attachment=True)

if __name__ == "__main__":
    app.run(debug=True)
