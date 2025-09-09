Backend (Flask) – AI Interview Platform

Run locally
- Python 3.10+
- Create .env with GEMINI_API_KEY=<your key>
- Install deps: pip install -r requirements.txt
- Start server: python run.py

Endpoints
- POST /upload_resume: form-data file=resume.pdf → parsed_resume.json
- GET /generate_questions → static/interview_questions.{txt,json}
- GET /questions → returns questions JSON
- POST /start_interview: form-data audio=webm, questionId, transcript? → appends to transcript.txt
- GET /evaluate → runs evaluation and returns report text
- GET /report → downloads report.txt


