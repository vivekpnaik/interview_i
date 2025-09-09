import os
import time
import sounddevice as sd
import numpy as np
from scipy.io.wavfile import write
import speech_recognition as sr
import cv2
import threading

DEVICE_INDEX = 1
SAMPLE_RATE = 16000
CHANNELS = 1
DURATION = 60  # max wait before auto-stop (seconds)
VIDEO_FILE = "interview_video.avi"

# ------------------- VIDEO FUNCTIONS ------------------- #
def start_camera():
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("🎥 Camera not accessible.")
        return None, None

    fourcc = cv2.VideoWriter_fourcc(*'XVID')
    out = cv2.VideoWriter(VIDEO_FILE, fourcc, 20.0, (640, 480))
    return cap, out

def stop_camera(cap, out):
    if cap: cap.release()
    if out: out.release()
    cv2.destroyAllWindows()

def camera_loop(cap, out, stop_flag: threading.Event):
    """ Continuously record video frames until stop_flag is set. """
    while not stop_flag.is_set():
        ret, frame = cap.read()
        if not ret:
            break
        out.write(frame)
        cv2.imshow("Interview Camera", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):  # press 'q' to close the preview
            break

# ------------------- AUDIO FUNCTIONS ------------------- #
def input_with_timeout(timeout):
    user_input = []

    def wait_input():
        try:
            input()
            user_input.append(True)
        except EOFError:
            # In case stdin isn't attached
            pass

    thread = threading.Thread(target=wait_input, daemon=True)
    thread.start()
    thread.join(timeout)
    return bool(user_input)

def record_audio(filename="response.wav"):
    print("▶️  Press Enter to start recording your answer...")
    try:
        input()
    except EOFError:
        # If running in a non-interactive console, start immediately
        print("ℹ️ No stdin; auto-starting recording.")

    print(f"🎤 Recording... Press Enter again to stop (or wait {DURATION} sec).")

    sd.default.device = (DEVICE_INDEX, None)
    sd.default.samplerate = SAMPLE_RATE
    sd.default.channels = CHANNELS

    try:
        recording = []

        def callback(indata, frames, time_info, status):
            if status:
                print(f"Audio status: {status}")
            recording.append(indata.copy())

        stream = sd.InputStream(callback=callback)
        with stream:
            if not input_with_timeout(DURATION):
                print("⏱️ Timeout reached. Auto-stopping...")
            stream.stop()

        audio_data = np.concatenate(recording, axis=0)
        write(filename, SAMPLE_RATE, (audio_data * 32767).astype(np.int16))
        print("💾 Recording saved.")
        return filename
    except Exception as e:
        print(f"❌ Recording error: {e}")
        return None

def transcribe_audio(filename):
    print("🧠 Transcribing your response...")
    recognizer = sr.Recognizer()
    try:
        with sr.AudioFile(filename) as source:
            audio = recognizer.record(source)
        return recognizer.recognize_google(audio)
    except sr.UnknownValueError:
        return "[ Could not understand audio ]"
    except sr.RequestError as e:
        return f"[ Google API error: {e} ]"

# ------------------- INTERVIEW SESSION ------------------- #
def run_session():
    """
    Interactive session:
      - Loads questions from interview_questions.txt
      - Shows camera window
      - For each question: waits for Enter, records mic, transcribes, saves to transcript.txt
    Runs on a background thread when started from FastAPI.
    """
    print("\n🎬 Welcome to the AI Interview Session!\n")

    if not os.path.exists("interview_questions.txt"):
        print("❗ 'interview_questions.txt' not found.")
        return

    with open("interview_questions.txt", "r", encoding="utf-8") as f:
        # Accept lines starting with "1. Question..." or similar
        questions = [line.strip() for line in f if line.strip()]

    if not questions:
        print("❗ No valid questions found.")
        return

    # Prepare transcript file (overwrite for a new session)
    with open("transcript.txt", "w", encoding="utf-8") as out:
        out.write("AI Interview Transcript\n")
        out.write("=" * 40 + "\n\n")

        # Start camera recording in background
        cap, video_out = start_camera()
        stop_flag = threading.Event()
        if cap and video_out:
            threading.Thread(target=camera_loop, args=(cap, video_out, stop_flag), daemon=True).start()

        for idx, question in enumerate(questions, 1):
            print(f"\n❓ Question {idx}:\n{question}")
            out.write(f"Q{idx}: {question}\n")

            audio_file = record_audio()
            if audio_file:
                answer = transcribe_audio(audio_file)
                print(f"\n📝 Your Answer:\n{answer}")
                out.write(f"A{idx}: {answer}\n\n")
            else:
                print("⚠️ Skipped due to recording issue.")
                out.write(f"A{idx}: [Recording failed]\n\n")
            time.sleep(1)

        # Stop camera recording after interview
        stop_flag.set()
        stop_camera(cap, video_out)

    print("\n✅ Interview completed.")
    print("📄 Transcript saved to 'transcript.txt'.")
    print(f"🎞️ Video saved to '{VIDEO_FILE}'.")


if __name__ == "__main__":
    run_session()


