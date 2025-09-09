import os
import json
import google.generativeai as genai
from dotenv import load_dotenv


def generate_questions(parsed_resume_path: str = "parsed_resume.json"):
    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY not set in environment")
    genai.configure(api_key=api_key)

    model = genai.GenerativeModel(model_name="models/gemini-1.5-flash")

    with open(parsed_resume_path, "r", encoding="utf-8") as f:
        resume_data = json.load(f)

    # Generate initial set of questions to start the interview
    initial_prompt = f"""
You are an AI interviewer conducting a professional, conversational job interview. 

### Context:
- Candidate Resume Data: {resume_data}

### Instructions:
Generate exactly 5 initial interview questions that will start the conversation naturally.
1. Start with easy/background questions to build rapport
2. Progress to skills and experience questions
3. Include situational/behavioral questions
4. Keep each question concise (max 2 sentences)
5. Base questions on the candidate's resume background
6. Questions should flow logically from one to the next

Generate only the questions, numbered 1-5, without explanations.
"""

    response = model.generate_content(initial_prompt)
    questions_text = (response.text or "").strip()

    os.makedirs("static", exist_ok=True)

    with open("static/interview_questions.txt", "w", encoding="utf-8") as f:
        f.write(questions_text)

    questions = [q.strip(" .") for q in questions_text.split("\n") if q.strip()]
    with open("static/interview_questions.json", "w", encoding="utf-8") as f:
        json.dump(questions, f, indent=2)

    return questions


def generate_next_question(question_id: int, resume_data: dict, conversation_history: str = "") -> str:
    """
    Generate the next contextual question based on conversation history and resume.
    This creates a dynamic, conversational interview flow.
    """
    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY not set in environment")
    
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel(model_name="models/gemini-1.5-flash")

    interview_prompt = f"""
You are an AI interviewer conducting a professional, conversational job interview. 

### Context:
- Candidate Resume Data: {resume_data}
- Previous Conversation so far:
{conversation_history}

### Instructions:
1. Ask only **one question at a time**.
2. Base your next question on both:
   - The candidate's **previous answer(s)**.
   - The candidate's **resume background**.
3. Keep the tone professional, clear, and human-like.
4. Questions should progress logically: start with easy/background → skills → experience → projects → situational/behavioral → wrap-up.
5. Do not repeat earlier questions.
6. Keep each question **concise** (max 2 sentences).
7. If enough has been asked (e.g., ~5–7 questions), you may ask a closing question like: 
   "Do you have any questions for me?" or "Why should we hire you?"

Now generate the next interview question.
"""

    try:
        response = model.generate_content(interview_prompt)
        next_question = (response.text or "").strip()
        
        # Clean up the response to get just the question
        if next_question.startswith("Question:"):
            next_question = next_question[9:].strip()
        elif next_question.startswith("Next question:"):
            next_question = next_question[14:].strip()
        
        return next_question
    except Exception as e:
        # Fallback to a generic question if AI generation fails
        return f"Can you tell me more about your experience with {resume_data.get('skills', ['technology'])[0] if resume_data.get('skills') else 'technology'}?"


if __name__ == "__main__":
    qs = generate_questions()
    print("✅ Interview questions saved to static/interview_questions.txt & .json")
    for i, q in enumerate(qs, 1):
        print(f"{i}. {q}")


