import os
import re
import google.generativeai as genai
from dotenv import load_dotenv


def evaluate_transcript(transcript_path: str = "transcript.txt") -> str:
    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY not set in environment")
    genai.configure(api_key=api_key)

    model = genai.GenerativeModel("models/gemini-1.5-flash")

    if not os.path.exists(transcript_path):
        return "No transcript found."

    with open(transcript_path, "r", encoding="utf-8") as f:
        transcript = f.read()

    qa_pairs = re.findall(r"Q(\d+): (.*?)\nA\1: (.*?)(?=\nQ\d+:|$)", transcript, re.DOTALL)

    report_lines = []
    for idx, (num, question, answer) in enumerate(qa_pairs, 1):
        prompt = f"""
You are an AI interview evaluator.

Evaluate the candidate's answer to the following technical interview question. Score out of 10 and provide concise, constructive feedback.

Question: {question.strip()}
Answer: {answer.strip()}

Respond only in this format:

Score: <x>/10
Feedback: <detailed feedback>
"""
        try:
            response = model.generate_content(prompt)
            result = (response.text or "").strip()
        except Exception as e:
            result = f"Score: 0/10\nFeedback: Evaluation failed due to error: {e}"

        report_lines.append(f"Q{idx} Evaluation:\n{result}\n")

    with open("report.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(report_lines))

    return "\n".join(report_lines)


def generate_report(transcript_path: str = "transcript.txt") -> str:
    return evaluate_transcript(transcript_path)


if __name__ == "__main__":
    print(generate_report())


