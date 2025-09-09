from flask import Flask, request, jsonify, send_file, send_from_directory
from flask_cors import CORS
import os
import sys
from pathlib import Path
import json
from dotenv import load_dotenv
import google.generativeai as genai

# Import existing project modules from backend/modules
try:
    from .modules import parser, interviewer, evaluate
except ImportError:
    try:
        from modules import parser, interviewer, evaluate
    except ImportError:
        # Fallback: try to import from backend root
        sys.path.append(str(Path(__file__).parent))
        from modules import parser, interviewer, evaluate


def create_app() -> Flask:
    load_dotenv()
    # Ensure project root (containing parser.py, interviewer.py, evaluate.py) is importable
    project_root = Path(__file__).resolve().parents[1]
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))

    # Detect built frontend (vite build) and serve as static if present
    dist_dir = (Path(__file__).resolve().parents[1] / "frontend" / "dist").resolve()
    if dist_dir.exists():
        app = Flask(__name__, static_folder=str(dist_dir), static_url_path="/")
    else:
        app = Flask(__name__)
    CORS(app)

    upload_folder = "uploads"
    os.makedirs(upload_folder, exist_ok=True)

    # Configure Gemini for STT fallback (optional)
    gemini_api_key = os.getenv("GEMINI_API_KEY")
    stt_model = None
    if gemini_api_key:
        try:
            genai.configure(api_key=gemini_api_key)
            stt_model = genai.GenerativeModel("models/gemini-1.5-flash")
        except Exception:
            stt_model = None

    @app.route("/")
    def home():
        # Serve SPA if built, otherwise show API landing
        if app.static_folder and dist_dir.exists():
            return app.send_static_file("index.html")
        return """
        <h2>🚀 AI Interview Platform Backend</h2>
        <p>Available endpoints:</p>
        <ul>
            <li><b>POST</b> /api/upload_resume – Upload a resume (PDF)</li>
            <li><b>GET</b> /api/generate_questions – Generate interview questions</li>
            <li><b>GET</b> /api/questions – Read existing questions</li>
            <li><b>POST</b> /api/start_interview – Upload & process recorded answer</li>
            <li><b>GET</b> /api/evaluate – Evaluate answers</li>
            <li><b>GET</b> /api/report – Download final report</li>
        </ul>
        """

    @app.route("/api/upload_resume", methods=["POST"])
    def upload_resume():
        if "file" not in request.files:
            return jsonify({"error": "No file uploaded"}), 400

        file = request.files["file"]
        if file.filename == "":
            return jsonify({"error": "Empty filename"}), 400

        pdf_path = os.path.join(upload_folder, file.filename)
        file.save(pdf_path)

        parsed_data = parser.parse_resume(pdf_path)
        # Persist parsed resume for interviewer.py
        try:
            with open("parsed_resume.json", "w", encoding="utf-8") as f:
                json.dump(parsed_data, f, ensure_ascii=False, indent=2)
        except Exception:
            pass
        return jsonify(parsed_data)

    @app.route("/api/generate_questions", methods=["GET"])
    def generate_questions():
        if not os.path.exists("parsed_resume.json"):
            return jsonify({"error": "Parsed resume not found. Upload and parse resume first."}), 400
        try:
            # Use interviewer if key is present; else fallback to simple generic questions
            if gemini_api_key:
                questions = interviewer.generate_questions("parsed_resume.json")
            else:
                with open("parsed_resume.json", "r", encoding="utf-8") as f:
                    parsed = json.load(f)
                skills = parsed.get("skills", []) or ["programming", "algorithms", "systems"]
                questions = [
                    f"Explain a project from your resume and the main technical challenges.",
                    f"How would you optimize a {skills[0]} solution for performance?",
                    f"Describe a time you debugged a tough issue in {skills[1] if len(skills)>1 else 'your code' }.",
                    f"Design a simple system using {skills[2] if len(skills)>2 else 'microservices'} and discuss trade-offs.",
                    "Walk me through a recent code review you received and what you improved.",
                ]
            # Reset transcript for fresh session
            try:
                if os.path.exists("transcript.txt"):
                    os.remove("transcript.txt")
            except Exception:
                pass
            # Persist JSON for client mapping
            os.makedirs("static", exist_ok=True)
            with open("static/interview_questions.json", "w", encoding="utf-8") as f:
                json.dump(questions, f, indent=2)
            return jsonify({"message": "Questions generated", "questions": questions})
        except Exception as e:
            return jsonify({"error": f"Failed to generate questions: {e}"}), 500

    @app.route("/api/generate_next_question", methods=["POST"])
    def generate_next_question():
        """Generate the next contextual question based on conversation history"""
        if not os.path.exists("parsed_resume.json"):
            return jsonify({"error": "Parsed resume not found. Upload and parse resume first."}), 400
        
        try:
            data = request.get_json()
            question_id = data.get("questionId", 1)
            conversation_history = data.get("conversationHistory", "")
            
            with open("parsed_resume.json", "r", encoding="utf-8") as f:
                resume_data = json.load(f)
            
            if gemini_api_key:
                next_question = interviewer.generate_next_question(question_id, resume_data, conversation_history)
            else:
                # Fallback to generic questions
                fallback_questions = [
                    "Can you elaborate on that?",
                    "What challenges did you face in that situation?",
                    "How did you overcome those obstacles?",
                    "What would you do differently next time?",
                    "Do you have any questions for me?"
                ]
                next_question = fallback_questions[min(question_id - 1, len(fallback_questions) - 1)]
            
            return jsonify({"nextQuestion": next_question})
        except Exception as e:
            return jsonify({"error": f"Failed to generate next question: {e}"}), 500

    @app.route("/api/questions", methods=["GET"])
    def get_questions():
        if os.path.exists("static/interview_questions.json"):
            with open("static/interview_questions.json", "r", encoding="utf-8") as f:
                questions = json.load(f)
            return jsonify({"questions": questions})
        return jsonify({"error": "Questions not found"}), 404

    @app.route("/api/start_interview", methods=["POST"])
    def start_interview():
        if "audio" not in request.files:
            return jsonify({"error": "No file uploaded"}), 400

        audio = request.files["audio"]
        qid = request.form.get("questionId", "unknown")

        audio_path = os.path.join(upload_folder, f"answer_{qid}.webm")
        audio.save(audio_path)
        if os.path.exists(audio_path) and os.path.getsize(audio_path) == 0:
            return jsonify({"error": "Empty audio received. Please check microphone permissions and try again."}), 400

        # If browser provided transcript, use it; otherwise try STT fallback
        transcript = request.form.get("transcript", "").strip()
        if not transcript and stt_model is not None:
            try:
                with open(audio_path, "rb") as f:
                    audio_bytes = f.read()
                prompt = "Transcribe the speech in this audio. Return only the transcript text."
                response = stt_model.generate_content([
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

        # Map to question text if file exists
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

        # Append to transcript.txt in Qn/An format
        with open("transcript.txt", "a", encoding="utf-8") as f:
            f.write(f"Q{qid}: {question_text}\n")
            f.write(f"A{qid}: {transcript}\n")

        return jsonify({"message": "Answer saved", "transcript": transcript})

    @app.route("/api/evaluate", methods=["GET"])
    def do_evaluate():
        if not os.path.exists("transcript.txt"):
            with open("transcript.txt", "w", encoding="utf-8") as f:
                f.write("")
        try:
            if gemini_api_key:
                report_text = evaluate.generate_report("transcript.txt")
            else:
                # Fallback: simple scoring heuristic without LLM
                report_lines = []
                if os.path.exists("transcript.txt"):
                    with open("transcript.txt", "r", encoding="utf-8") as f:
                        content = f.read()
                    import re
                    qa_pairs = re.findall(r"Q(\d+): (.*?)\nA\1: (.*?)(?=\nQ\d+:|$)", content, re.DOTALL)
                    for idx, (_, q, a) in enumerate(qa_pairs, 1):
                        length_score = min(10, max(3, len(a.strip().split()) // 10))
                        report_lines.append(f"Q{idx} Evaluation:\nScore: {length_score}/10\nFeedback: Auto-scored by length heuristic.\n")
                report_text = "\n".join(report_lines) if report_lines else "No answers found."
                with open("report.txt", "w", encoding="utf-8") as f:
                    f.write(report_text)
        except Exception as e:
            return jsonify({"error": f"Evaluation failed: {e}"}), 500
        return jsonify({"message": "Evaluation complete", "report_file": "report.txt", "report": report_text})

    @app.route("/api/report", methods=["GET"])
    def report():
        if not os.path.exists("report.txt"):
            return jsonify({"error": "Report not found"}), 404
        return send_file("report.txt", as_attachment=True)

    # Catch-all to serve SPA routes (after API routes)
    @app.route('/<path:path>')
    def serve_spa(path):
        if app.static_folder and dist_dir.exists():
            candidate = (dist_dir / path)
            if candidate.is_file():
                return send_from_directory(str(dist_dir), path)
            return app.send_static_file('index.html')
        return jsonify({"error": "Not found"}), 404

    return app


# Create the app instance for direct import
app = create_app()

if __name__ == "__main__":
    app.run(debug=True)


