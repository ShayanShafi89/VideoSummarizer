from pydub import AudioSegment
from flask import Flask, request, jsonify
from flask_cors import CORS
import pyodbc
import base64
import nltk
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import NoTranscriptFound, VideoUnavailable
from transformers import pipeline,T5ForConditionalGeneration, T5Tokenizer
import tensorflow as tf
import logging
import speech_recognition as sr
import os
import ffmpeg

nltk.download('punkt')
logging.basicConfig(level=logging.INFO)

app = Flask(__name__)
CORS(app)

summarizer = pipeline("summarization", model="t5-base")
tf.compat.v1.logging.set_verbosity(tf.compat.v1.logging.ERROR)

from pydub.utils import which
AudioSegment.converter = which("ffmpeg")

UPLOAD_FOLDER = "uploads"
ALLOWED_EXTENSIONS = {'mp4', 'mp3'}
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
MAX_FILE_SIZE = 100 * 5120 * 1024  

progress = 0  # Global variable to track progress
def connect_to_db():
    try:
        conn = pyodbc.connect('DRIVER={SQL Server};SERVER=SHAYAN;DATABASE=VideoSummarizer;Trusted_Connection=yes')
        print("Connection successful")
        return conn
    except Exception as e:
        print(f"Connection error: {e}")
        return None

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def audio_to_text(audio_path):
    r = sr.Recognizer()
    with sr.AudioFile(audio_path) as source:
        audio = r.record(source)
        try:
            text = r.recognize_google(audio)
            return text
        except sr.UnknownValueError:
            raise Exception("Could not understand audio")
        except sr.RequestError as e:
            raise Exception(f"Speech recognition error; {e}")

def extract_audio_from_video(video_path):
    audio_path = os.path.splitext(video_path)[0] + ".wav"
    ffmpeg.input(video_path).output(audio_path).run(overwrite_output=True)
    return audio_path

@app.route('/upload', methods=['POST'])
def upload_file():
    global progress
    try:
        progress = 0
        if 'file' not in request.files:
            return jsonify({"error": "No file part"}), 400

        file = request.files['file']
        if file.filename == '':
            return jsonify({"error": "No selected file"}), 400

        # Save the file
        filepath = os.path.join(UPLOAD_FOLDER, file.filename)
        file.save(filepath)
        progress = 20

        # Extract audio if video file
        if filepath.endswith('.mp4'):
            progress = 30
            audio_path = extract_audio_from_video(filepath)
            progress = 40
            text = audio_to_text(audio_path)
            os.remove(audio_path)  # Cleanup audio file
        else:
            progress = 50
            text = audio_to_text(filepath)

        progress = 70

        if not text.strip():
            return jsonify({"error": "No speech detected in the file"}), 400

        # Use the same summary generation function as YouTube transcript
        summary = generate_summary(text)
        progress = 100

        os.remove(filepath)  # Cleanup original file
        return jsonify({"message": "File uploaded successfully", "summary": summary})

    except Exception as e:
        progress = 0
        print("Error:", str(e))
        return jsonify({"error": str(e)}), 500

@app.route("/progress", methods=["GET"])
def get_progress():
    return jsonify({"progress": progress})

def extract_video_id(url):
    """Extract YouTube video ID from the URL"""
    if "youtube.com" in url:
        return url.split("v=")[-1].split("&")[0]
    elif "youtu.be" in url:
        return url.split("/")[-1]
    return None

def get_video_transcript(video_id):
    """Fetch the transcript of a YouTube video"""
    try:
        global progress
        progress = 10  # Update progress
        transcript = YouTubeTranscriptApi.get_transcript(video_id)
        full_text = " ".join([entry["text"] for entry in transcript])
        progress = 30  # Update progress
        return full_text
    except VideoUnavailable:
        raise Exception("The video is unavailable.")
    except NoTranscriptFound:
        raise Exception("No transcript was found for this video.")
    except Exception as e:
        raise Exception(f"Error fetching transcript: {str(e)}")

@app.route('/summarize', methods=['POST'])
def summarize_video():
    global progress
    try:
        progress = 0  # Reset progress
        video_url = request.json.get('video_url')
        if not video_url:
            return jsonify({"error": "YouTube URL is required."}), 400

        video_id = extract_video_id(video_url)
        if not video_id:
            return jsonify({"error": "Invalid YouTube URL."}), 400

        transcript = get_video_transcript(video_id)
        if not transcript:
            return jsonify({"error": "No transcript available for this video."}), 404

        progress = 50  # Update progress
        summary = generate_summary(transcript)
        progress = 100  # Update progress
        return jsonify({"summary": summary}), 200
    except Exception as e:
        progress = 0  # Reset progress on error
        return jsonify({"error": f"Internal Server Error: {str(e)}"}), 500

def generate_summary(text, chunk_size=1024):
    """Summarize the text by splitting it into chunks and summarizing each chunk separately."""
    try:
        global progress
        chunks = [text[i:i + chunk_size] for i in range(0, len(text), chunk_size)]

        chunk_summaries = []
        total_chunks = len(chunks)
        for idx, chunk in enumerate(chunks):
            summary = summarizer(chunk, do_sample=False, min_length=30, max_length=150)
            chunk_summaries.append(summary[0]['summary_text'])
            progress = 50 + int(50 * (idx + 1) / total_chunks)

        full_summary = " ".join(chunk_summaries)

        bullet_points = full_summary.split('. ')
        return [point.strip() + '.' for point in bullet_points if point.strip()]

    except Exception as e:
        raise Exception(f"Error generating summary: {str(e)}")

@app.route('/api/web-benefits/<int:id>', methods=['GET'])
def get_web_benefit_by_id(id):
    try:
        conn = connect_to_db()
        if conn:
            cursor = conn.cursor()
            cursor.execute("SELECT heading, description, image FROM webBenefits WHERE id = ?", (id,))
            row = cursor.fetchone()
            if row:
                heading, description, image = row
                image_data = base64.b64encode(image).decode('utf-8') if image else None
                benefit = {'heading': heading, 'description': description, 'image': image_data}
                return jsonify(benefit)
            else:
                return jsonify({"error": "Benefit not found"}), 404
        return jsonify({"error": "Database connection error."}), 500
    except Exception as e:
        print(f"Error occurred: {str(e)}")
        return jsonify({"error": "Internal Server Error"}), 500

@app.route('/api/usecases', methods=['GET'])
def get_usecase_cards():
    try:
        conn = connect_to_db()
        if conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, image, heading, text FROM usecase")
            rows = cursor.fetchall()
            usecases = []
            for row in rows:
                id, image, heading, text = row
                image_data = base64.b64encode(image).decode('utf-8') if image else None
                usecases.append({'id': id, 'image': image_data, 'heading': heading, 'text': text})
            return jsonify(usecases)
        return jsonify({"error": "Database connection error."}), 500
    except Exception as e:
        print(f"Error occurred: {str(e)}")
        return jsonify({"error": "Internal Server Error"}), 500

@app.route('/api/faqs', methods=['GET'])
def get_faqs():
    try:
        conn = connect_to_db()
        if conn:
            cursor = conn.cursor()
            cursor.execute("SELECT faq_id, question, answer, created_at FROM FAQ")
            rows = cursor.fetchall()
            if not rows:
                return jsonify({"message": "No FAQs available."}), 404
            faqs = []
            for row in rows:
                faq_id, question, answer, created_at = row
                faqs.append({
                    'id': faq_id,
                    'question': question,
                    'answer': answer,
                    'created_at': created_at.strftime('%Y-%m-%d %H:%M:%S') if created_at else None
                })
            return jsonify(faqs), 200
        return jsonify({"error": "Database connection error."}), 500
    except Exception as e:
        print(f"Error occurred while fetching FAQs: {str(e)}")
        return jsonify({"error": "Internal Server Error"}), 500

@app.route('/api/reviews', methods=['GET'])
def get_reviews():
    try:
        conn = connect_to_db()
        if conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, user_name, rating, review_text FROM reviews") 
            rows = cursor.fetchall()
            if not rows:
                return jsonify({"message": "No reviews available."}), 404
            reviews = []
            for row in rows:
                id, user_name, rating, review_text = row 
                reviews.append({
                    'id': id,
                    'user_name': user_name,
                    'rating': rating,
                    'review_text': review_text,
                })
            return jsonify(reviews), 200
        return jsonify({"error": "Database connection error."}), 500
    except Exception as e:
        print(f"Error occurred while fetching reviews: {str(e)}")
        return jsonify({"error": "Internal Server Error"}), 500


@app.route('/api/reviews', methods=['POST'])
def add_review():
    try:
        # Get review data from the request body
        review_data = request.get_json()

        user_name = review_data.get('user_name')
        rating = review_data.get('rating')
        review_text = review_data.get('review_text')

        # Validate the data
        if not user_name or not rating or not review_text:
            return jsonify({"error": "Missing required fields"}), 400

        # Connect to the database
        conn = connect_to_db()
        if conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO reviews (user_name, rating, review_text)
                VALUES (?, ?, ?)
            """, (user_name, rating, review_text))
            conn.commit()
            return jsonify({"message": "Review submitted successfully"}), 201
        return jsonify({"error": "Database connection error."}), 500
    except Exception as e:
        print(f"Error occurred: {str(e)}")
        return jsonify({"error": "Internal Server Error"}), 500

@app.route("/signup", methods=["POST"])
def sign_up():
    try:
        user_data = request.get_json()
        name = user_data.get("name")
        email = user_data.get("email")
        password = user_data.get("password")

        if not name or not email or not password:
            return jsonify({"error": "Name, email, and password are required."}), 400

        # Save user to the database without hashing the password
        conn = connect_to_db()
        if conn:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO Users1 (name, email, password) VALUES (?, ?, ?)", (name, email, password))
            conn.commit()
            return jsonify({"message": "User registered successfully"}), 201
        return jsonify({"error": "Database connection error."}), 500

    except Exception as e:
        print(f"Error occurred: {str(e)}")
        return jsonify({"error": "Internal Server Error"}), 500


@app.route("/signin", methods=["POST"])
def sign_in():
    try:
        # Get the user data from the request
        user_data = request.get_json()
        email = user_data.get("email")
        password = user_data.get("password")

        # Check if both email and password are provided
        if not email or not password:
            return jsonify({"error": "Email and password are required."}), 400

        # Connect to the database
        conn = connect_to_db()
        if not conn:
            return jsonify({"error": "Database connection error."}), 500

        cursor = conn.cursor()
        # Use parameterized queries to prevent SQL injection
        cursor.execute("SELECT password FROM Users1 WHERE email = ?", (email,))
        row = cursor.fetchone()

        # If no user is found, return an error
        if not row:
            conn.close()
            return jsonify({"error": "User not found"}), 404
        
        stored_password = row[0]  # The plain password stored in the database
        
        # Compare the provided password with the stored password
        if password == stored_password:
            conn.close()
            return jsonify({"message": "Sign-in successful"}), 200
        else:
            conn.close()
            return jsonify({"error": "Invalid email or password"}), 400

    except pyodbc.Error as db_err:
        # Handle database-specific errors
        logging.error(f"Database error occurred: {str(db_err)}")
        return jsonify({"error": "Database error occurred."}), 500
    except Exception as e:
        # General exception handling
        logging.error(f"Error occurred: {str(e)}")
        return jsonify({"error": f"Internal Server Error: {str(e)}"}), 500


if __name__ == '__main__':
    app.run(debug=True)























