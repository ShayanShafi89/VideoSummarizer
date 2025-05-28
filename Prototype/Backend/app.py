from pydub import AudioSegment
from flask import Flask, request, jsonify, url_for, session, redirect, abort
from flask_cors import CORS
import pyodbc
import base64
import nltk
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import NoTranscriptFound, VideoUnavailable
from transformers import pipeline, T5ForConditionalGeneration, T5Tokenizer, MBartForConditionalGeneration, MBartTokenizer
import tensorflow as tf
import logging
import speech_recognition as sr
import pathlib
import os
import ffmpeg
from google.oauth2 import id_token
from google_auth_oauthlib.flow import Flow
import google.auth.transport.requests
import requests
from pip._vendor import cachecontrol
from datetime import datetime, timedelta
from langdetect import detect
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np
import re
import time
import socket
from urllib3.exceptions import NameResolutionError
from google.cloud import translate_v2 as translate
import html
from deep_translator import GoogleTranslator, MyMemoryTranslator, LibreTranslator
import requests.exceptions
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import bcrypt
import hashlib


nltk.download('punkt')
logging.basicConfig(level=logging.INFO)

app = Flask(__name__)
CORS(
    app,
    supports_credentials=True,
    origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
    expose_headers=["Content-Type"],
)

app.secret_key = 'video.com'  # Change to a strong random key

# Password hashing configuration
HASH_ITERATIONS = 100000  # Number of iterations for PBKDF2
SALT_LENGTH = 32  # Length of the salt in bytes

def hash_password(password):
    """Hash a password using PBKDF2 with a random salt"""
    salt = os.urandom(SALT_LENGTH)
    hash = hashlib.pbkdf2_hmac(
        'sha256',  # Hash algorithm
        password.encode('utf-8'),  # Convert password to bytes
        salt,  # Salt
        HASH_ITERATIONS  # Number of iterations
    )
    # Store salt and hash together
    return salt + hash

def verify_password(stored_password_hash, provided_password):
    """Verify a password against its hash"""
    salt = stored_password_hash[:SALT_LENGTH]
    stored_hash = stored_password_hash[SALT_LENGTH:]
    hash = hashlib.pbkdf2_hmac(
        'sha256',
        provided_password.encode('utf-8'),
        salt,
        HASH_ITERATIONS
    )
    return hash == stored_hash

def convert_password_to_binary(password_hash):
    """Convert password hash to binary for database storage"""
    return pyodbc.Binary(password_hash)

def convert_binary_to_bytes(binary_data):
    """Convert binary data from database to bytes"""
    return bytes(binary_data)

def check_password_hash(stored_hash, password):
    """Check if the provided password matches the stored hash"""
    if not stored_hash or not password:
        return False
    try:
        binary_hash = convert_binary_to_bytes(stored_hash)
        return verify_password(binary_hash, password)
    except Exception as e:
        logging.error(f"Error verifying password: {str(e)}")
        return False

# Initialize models for different languages
summarizer_english = pipeline("summarization", model="t5-base")
summarizer_indic = pipeline("summarization", model="facebook/mbart-large-cc25")

from pydub.utils import which
AudioSegment.converter = which("ffmpeg")

UPLOAD_FOLDER = "uploads"
ALLOWED_EXTENSIONS = {'mp4'}
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
MAX_FILE_SIZE = 100 * 5120 * 1024  

# Update these configurations at the top of your file

app.config.update(
    SESSION_COOKIE_NAME="session",
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SECURE=False,       # Set True only if using HTTPS
    SESSION_COOKIE_SAMESITE="Lax",     # Use "None" only if HTTPS, else "Lax" for localhost
    PERMANENT_SESSION_LIFETIME=timedelta(days=7),  # Session expires after 7 days
    SESSION_REFRESH_EACH_REQUEST=True
)

# Google OAuth Configuration
os.environ["OAUTHLIB_INSECURE_TRANSPORT"] = "1"  # Only for development
GOOGLE_CLIENT_ID = "434053959488-sqs3korseumicaqcn82elshgqba58k96.apps.googleusercontent.com"
client_secrets_file = os.path.join(pathlib.Path(__file__).parent, "client_secret.json")

user_summaries = {}

progress = 0  # Global variable to track progress

# Initialize Google Cloud Translation client with error handling
try:
    translate_client = translate.Client()
    TRANSLATION_ENABLED = True
except Exception as e:
    logging.warning(f"Google Cloud Translation not initialized: {str(e)}")
    TRANSLATION_ENABLED = False

def connect_to_db():
    try:
        conn = pyodbc.connect(
            'DRIVER={ODBC Driver 17 for SQL Server};SERVER=SHAYAN;DATABASE=VideoSummarizer;Trusted_Connection=yes',
            timeout=30
        )
        
        # Create necessary tables if they don't exist
        cursor = conn.cursor()
        
        # Create UserSummaries table if it doesn't exist
        cursor.execute("""
            IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'UserSummaries')
            BEGIN
                CREATE TABLE UserSummaries (
                    summary_id INT IDENTITY(1,1) PRIMARY KEY,
                    userid NVARCHAR(255) NOT NULL,
                    source_type NVARCHAR(50) NOT NULL,
                    source_title NVARCHAR(255) NOT NULL,
                    summary_text NVARCHAR(MAX) NOT NULL,
                    urdu_summary NVARCHAR(MAX),
                    created_at DATETIME DEFAULT GETDATE(),
                    language NVARCHAR(10) DEFAULT 'en',
                    user_type NVARCHAR(20) DEFAULT 'regular'
                )
            END
        """)
        
        # Create GoogleUsers table if it doesn't exist
        cursor.execute("""
            IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'GoogleUsers')
            BEGIN
                CREATE TABLE GoogleUsers (
                    user_id INT IDENTITY(1,1) PRIMARY KEY,
                    google_id NVARCHAR(255) UNIQUE NOT NULL,
                    name NVARCHAR(100) NOT NULL,
                    email NVARCHAR(100) NOT NULL,
                    picture NVARCHAR(MAX),
                    created_at DATETIME DEFAULT GETDATE()
                )
            END
        """)
        
        # Add index for faster lookups
        cursor.execute("""
            IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_UserSummaries_UserID' AND object_id = OBJECT_ID('UserSummaries'))
            BEGIN
                CREATE INDEX IX_UserSummaries_UserID ON UserSummaries(userid, user_type)
            END
        """)
        
        conn.commit()
        print("Database connection and schema verification successful")
        return conn
    except pyodbc.Error as e:
        print(f"Database connection error: {str(e)}")
        return None
    except Exception as e:
        print(f"Unexpected error: {str(e)}")
        return None


def login_is_required(function):
    def wrapper(*args, **kwargs):
        if "google_id" not in session:
            return abort(401)  # Authorization required
        return function(*args, **kwargs)
    return wrapper

# Google OAuth Routes
@app.route("/google-login")
def google_login():
    flow = Flow.from_client_secrets_file(
        "client_secret.json",  # Adjust path if needed
        scopes=[
            "https://www.googleapis.com/auth/userinfo.profile",
            "https://www.googleapis.com/auth/userinfo.email",
            "openid"
        ],
        redirect_uri="http://localhost:5000/callback"  # Must match credentials setup
    )

    authorization_url, state = flow.authorization_url()
    session["state"] = state  # Correct way to save state
    return redirect(authorization_url)

@app.route("/callback")
def callback():
    logging.info("Entered /callback route")
    try:
        # Verify state parameter for security
        if not session.get("state") == request.args.get("state"):
            logging.error("State mismatch in callback")
            abort(500)  # State does not match!

        
        # Fetch the OAuth token
        flow = Flow.from_client_secrets_file(
        "client_secret.json",
        scopes=[
            "https://www.googleapis.com/auth/userinfo.profile",
            "https://www.googleapis.com/auth/userinfo.email",
            "openid"
        ],
        redirect_uri="http://localhost:5000/callback"
        )
        flow.fetch_token(authorization_response=request.url)

        credentials = flow.credentials
        
        # Set up cached session for token verification
        request_session = requests.session()
        cached_session = cachecontrol.CacheControl(request_session)
        token_request = google.auth.transport.requests.Request(session=cached_session)
        
        # Verify the ID token
        id_info = id_token.verify_oauth2_token(
            id_token=credentials._id_token,
            request=token_request,
            audience=GOOGLE_CLIENT_ID
        )

        logging.info("Google ID Token verified successfully")
        logging.debug(f"User Info: {id_info}")

        # Validate required fields
        if not id_info.get("sub"):
            logging.error("Google ID is missing in token")
            return jsonify({'error': 'Google ID missing'}), 400

        # Prepare user data for session
        user_data = {
            "id": id_info.get("sub"),
            "name": id_info.get("name"),
            "email": id_info.get("email"),
            "picture": id_info.get("picture")
        }

        # Store user info in session
        session["user"] = user_data
        session.permanent = True
        logging.info("User session created")

        # Database operations with connection pooling
        with connect_to_db() as conn:
            if not conn:
                logging.error("Failed to establish database connection")
                return jsonify({'error': 'Database connection failed'}), 500

            try:
                cursor = conn.cursor()
                google_id = id_info.get("sub")
                name = id_info.get("name")
                email = id_info.get("email")
                picture = id_info.get("picture")

                cursor.execute("SELECT user_id FROM GoogleUsers WHERE google_id = ?", (google_id,))
                existing_user = cursor.fetchone()

                if existing_user:
                    logging.info("Updating existing user record")
                    cursor.execute("""
                        UPDATE GoogleUsers
                        SET name = ?, email = ?, picture = ?, updated_at = GETDATE()
                        WHERE google_id = ?
                    """, (name, email, picture, google_id))
                else:
                    logging.info("Creating new user record")
                    cursor.execute("""
                        INSERT INTO GoogleUsers (google_id, name, email, picture)
                        VALUES (?, ?, ?, ?)
                    """, (google_id, name, email, picture))

                conn.commit()
                logging.info("Database transaction completed successfully")

            except pyodbc.Error as db_err:
                logging.error(f"Database error: {str(db_err)}")
                conn.rollback()
                return jsonify({'error': 'Database operation failed'}), 500
            except Exception as db_ex:
                logging.error(f"Unexpected database error: {str(db_ex)}")
                conn.rollback()
                return jsonify({'error': 'Database operation failed'}), 500

        # Successful authentication - redirect to frontend
        logging.info("Authentication flow completed successfully")
        return redirect("http://localhost:5173/")

    except ValueError as e:
        # Specific error for token validation failures
        logging.error(f"Token validation error: {str(e)}")
        return jsonify({'error': 'Invalid token'}), 400
    except Exception as e:
        # Catch-all for other unexpected errors
        logging.error(f"Unexpected error in callback: {str(e)}", exc_info=True)
        return jsonify({'error': 'Authentication failed'}), 500

@app.route("/auth/logout",methods=["GET"])
def logout():
    session.clear()
    return jsonify({'message': 'Logged out successfully'})

@app.route('/get-session-user')
def get_session_user():
    print("Session content:", dict(session))  # Debugging session data
    user = session.get('user')
    if user:
        return jsonify(user)
    else:
        return jsonify({"error": "Unauthorized"}), 401

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def detect_language(text):
    try:
        lang = detect(text)
        if lang in ['hi', 'ur']:
            return 'indic'
        return 'en'
    except:
        return 'en'

def audio_to_text(audio_path):
    r = sr.Recognizer()
    with sr.AudioFile(audio_path) as source:
        audio = r.record(source)
        results = []
        
        # Try English first
        try:
            text_en = r.recognize_google(audio)
            if text_en:
                results.append((text_en, 'en'))
        except sr.UnknownValueError:
            pass
        except sr.RequestError as e:
            raise Exception(f"Speech recognition error; {e}")
            
        # Then try Hindi/Urdu
        try:
            # Try Hindi
            text_hi = r.recognize_google(audio, language='hi-IN')
            if text_hi:
                results.append((text_hi, 'indic'))
        except sr.UnknownValueError:
            try:
                # Try Urdu
                text_ur = r.recognize_google(audio, language='ur-PK')
                if text_ur:
                    results.append((text_ur, 'indic'))
            except sr.UnknownValueError:
                pass
        
        if not results:
            raise Exception("Could not understand audio in any supported language")
            
        return results

def extract_audio_from_video(video_path):
    audio_path = os.path.splitext(video_path)[0] + ".wav"
    ffmpeg.input(video_path).output(audio_path).run(overwrite_output=True)
    return audio_path


def login_is_required(function):
    def wrapper(*args, **kwargs):
        if "google_id" not in session:
            return abort(401)
        return function()
    wrapper.__name__ = function.__name__
    return wrapper

@app.route('/upload', methods=['POST'])
def upload_file():
    global progress, user_summaries
    try:
        progress = 0
        if 'file' not in request.files:
            return jsonify({"error": "No file part"}), 400

        # Get user ID from session
        user_id = None
        if 'user' in session:
            user_id = session['user'].get('id')  # Google ID
        elif 'user_id' in session:  # Regular login
            user_id = session['user_id']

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
            transcripts = audio_to_text(audio_path)
            os.remove(audio_path)  # Cleanup audio file
        else:
            progress = 50
            transcripts = audio_to_text(filepath)

        progress = 70

        if not transcripts:
            return jsonify({"error": "No speech detected in the file"}), 400

        # Generate summaries for each language
        summaries = []
        for text, lang in transcripts:
            if text.strip():
                summary = generate_summary(text, language=lang)
                if summary:
                    summaries.extend(summary)

        progress = 100

        # Store summary in memory
        if user_id:
            if user_id not in user_summaries:
                user_summaries[user_id] = []
            
            summary_entry = {
                'source_type': 'file',
                'source_title': file.filename,
                'summary_text': str(summaries),
                'timestamp': datetime.now(),
                'language': 'both' if len(transcripts) > 1 else transcripts[0][1]
            }
            user_summaries[user_id].append(summary_entry)

        os.remove(filepath)  # Cleanup original file
        return jsonify({
            "message": "File uploaded successfully", 
            "summary": summaries,
            "language": 'both' if len(transcripts) > 1 else transcripts[0][1]
        })

    except Exception as e:
        progress = 0
        print("Error:", str(e))
        return jsonify({"error": str(e)}), 500

@app.route("/progress", methods=["GET"])
def get_progress():
    return jsonify({"progress": progress})

def extract_video_id(url):
    """Extract YouTube video ID from the URL"""
    try:
        if not url:
            return None
            
        # Handle different YouTube URL formats
        if "youtube.com/watch?v=" in url:
            return url.split("watch?v=")[-1].split("&")[0]
        elif "youtu.be/" in url:
            return url.split("youtu.be/")[-1].split("?")[0]
        elif "youtube.com/embed/" in url:
            return url.split("embed/")[-1].split("?")[0]
        elif "youtube.com/v/" in url:
            return url.split("v/")[-1].split("?")[0]
        
        # Check if the URL itself is a video ID (11 characters)
        if len(url) == 11 and url.isalnum():
            return url
            
        return None
    except Exception as e:
        logging.error(f"Error extracting video ID: {str(e)}")
        return None

def get_video_transcript(video_id, max_retries=3):
    """Fetch the transcript of a YouTube video with automatic retries"""
    if not video_id:
        raise Exception("Invalid video ID")
        
    logging.info(f"Attempting to fetch transcript for video ID: {video_id}")
    
    # Validate video ID format
    if not isinstance(video_id, str) or len(video_id) != 11:
        raise Exception("Invalid YouTube video ID format")
        
    global progress
    progress = 15  # More granular update

    # List of language codes to try
    language_combinations = [
        ['ur'],  # Urdu first
        ['ur-PK'],  # Urdu (Pakistan)
        ['hi'],  # Hindi
        ['hi-IN'],  # Hindi (India)
        ['en'],  # English
        ['en-US'],  # English (US)
        ['en-GB'],  # English (UK)
        ['ur', 'hi'],  # Try both Urdu and Hindi
        ['en', 'ur'],  # Try both English and Urdu
        ['en', 'hi'],  # Try both English and Hindi
        None  # Try auto-generated captions
    ]

    last_error = None
    network_retry_count = 0
    network_retry_delay = 1  # Start with 1 second delay

    while network_retry_count < max_retries:
        try:
            # Check internet connectivity
            progress = 18
            socket.create_connection(("8.8.8.8", 53), timeout=3)
            
            # Try each language combination
            for lang_codes in language_combinations:
                try:
                    progress = 22
                    transcript = None
                    if lang_codes:
                        transcript = YouTubeTranscriptApi.get_transcript(video_id, languages=lang_codes)
                    else:
                        # Try auto-generated captions as last resort
                        transcript = YouTubeTranscriptApi.get_transcript(video_id)

                    if transcript:
                        # Process and validate transcript
                        valid_entries = []
                        language = 'en'  # Default language
                        progress = 25
                        for entry in transcript:
                            text = entry.get("text", "").strip()
                            # Skip invalid entries
                            if not text or text.isdigit() or all(not c.isalnum() for c in text):
                                continue
                            # Check for Urdu characters
                            has_urdu = any('\u0600' <= c <= '\u06FF' for c in text)
                            has_hindi = any('\u0900' <= c <= '\u097F' for c in text)
                            if has_urdu:
                                valid_entries.append(text)
                                language = 'ur'
                            elif has_hindi:
                                valid_entries.append(text)
                                language = 'indic'
                            else:
                                valid_entries.append(text)
                        if valid_entries:
                            # Join valid entries and clean up
                            full_text = " ".join(valid_entries)
                            full_text = re.sub(r'\s+', ' ', full_text).strip()
                            if len(full_text) > 50:  # Ensure we have substantial text
                                progress = 40
                                logging.info(f"Successfully fetched transcript with {lang_codes}")
                                return full_text, language
                except (NoTranscriptFound, VideoUnavailable) as e:
                    last_error = e
                    continue  # Try next language combination
            # If we get here, no valid transcript was found
            raise Exception("No suitable transcript found in any supported language")
        except (socket.error, requests.exceptions.ConnectionError) as net_err:
            network_retry_count += 1
            if network_retry_count < max_retries:
                progress = 19
                logging.warning(f"Network error, retrying ({network_retry_count}/{max_retries}) in {network_retry_delay} seconds...")
                time.sleep(network_retry_delay)
                network_retry_delay *= 2  # Exponential backoff
                continue
            raise Exception("Network Error: Please check your internet connection and try again.")
    # If we get here, all retries failed
    if last_error:
        if isinstance(last_error, VideoUnavailable):
            progress = 100
            raise Exception("This video is unavailable or private. Please check the URL and try again.")
        progress = 100
        raise Exception("No captions are available for this video. Please try a video with captions enabled.")
    progress = 100
    raise Exception("Failed to fetch transcript after multiple attempts")

@app.route('/save-summaries', methods=['POST'])
def save_summaries():
    global user_summaries
    try:
        logging.info(f"Current session data: {session}")
        
        # Check user authentication
        if 'user' not in session:
            logging.error("No user session found")
            return jsonify({"error": "Please sign in to save summaries"}), 401

        user_id = session['user'].get('id')
        if not user_id:
            logging.error("No user ID in session")
            return jsonify({"error": "Invalid session. Please sign in again."}), 401

        logging.info(f"Processing summaries for user {user_id}")

        # Check if user has summaries in memory
        if user_id not in user_summaries or not user_summaries[user_id]:
            return jsonify({"message": "No summaries to save"}), 200

        conn = None
        try:
            # Save to database
            conn = connect_to_db()
            if not conn:
                return jsonify({"error": "Database connection error"}), 500

            cursor = conn.cursor()
            saved_count = 0

            # First, check if this is a Google user
            cursor.execute("SELECT user_id FROM GoogleUsers WHERE google_id = ?", (str(user_id),))
            google_user = cursor.fetchone()
            
            # Determine user type and ID
            user_type = 'google' if google_user else 'regular'
            db_user_id = str(google_user[0]) if google_user else str(user_id)

            for summary in user_summaries[user_id]:
                try:
                    # Check if summary already exists
                    cursor.execute("""
                        SELECT summary_id FROM UserSummaries 
                        WHERE userid = ? AND source_type = ? AND source_title = ?
                    """, (db_user_id, summary['source_type'], summary['source_title']))
                    
                    existing = cursor.fetchone()
                    
                    if not existing:
                        cursor.execute("""
                            INSERT INTO UserSummaries (
                                userid, source_type, source_title, summary_text, 
                                urdu_summary, created_at, language, user_type
                            )
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """, (
                            db_user_id,
                            summary['source_type'],
                            summary['source_title'],
                            summary['summary_text'],
                            summary.get('urdu_summary'),
                            summary['timestamp'],
                            summary.get('language', 'en'),
                            user_type
                        ))
                        saved_count += 1
                        logging.info(f"Saved new summary for user {db_user_id}")
                    else:
                        logging.info(f"Summary already exists for user {db_user_id}")
                        saved_count += 1
                        
                except Exception as insert_error:
                    logging.error(f"Error saving summary: {str(insert_error)}")
                    continue
            
            conn.commit()
            logging.info(f"Saved {saved_count} summaries for user {user_id}")
            
            # Clear the in-memory summaries after saving
            user_summaries[user_id] = []
            
            return jsonify({
                "message": f"Successfully saved {saved_count} summaries",
                "saved_count": saved_count
            }), 200
            
        except Exception as e:
            if conn:
                conn.rollback()
            logging.error(f"Database error while saving summaries: {str(e)}")
            return jsonify({"error": f"Database error: {str(e)}"}), 500
        finally:
            if conn:
                conn.close()

    except Exception as e:
        logging.error(f"Error in save_summaries: {str(e)}")
        return jsonify({"error": "Internal Server Error"}), 500

def get_video_recommendations(current_summary, user_id, max_recommendations=2):
    """Get video recommendations based on content similarity using advanced text analysis."""
    try:
        recommendations = []
        conn = connect_to_db()
        if not conn:
            logging.error("Failed to connect to database for recommendations")
            return recommendations

        cursor = conn.cursor()
        
        # First check if this is a Google user
        cursor.execute("SELECT user_id FROM GoogleUsers WHERE google_id = ?", (str(user_id),))
        google_user = cursor.fetchone()
        
        # Determine user type and ID
        user_type = 'google' if google_user else 'regular'
        db_user_id = str(google_user[0]) if google_user else str(user_id)
        
        # Get historical summaries for comparison
        cursor.execute("""
            SELECT source_title, summary_text, created_at 
            FROM (
                SELECT DISTINCT source_title, summary_text, created_at
                FROM UserSummaries 
                WHERE userid = ? 
                AND source_type = 'youtube'
                AND summary_text IS NOT NULL
                AND LEN(summary_text) > 50
                AND user_type = ?
            ) AS sub
            ORDER BY created_at DESC
        """, (db_user_id, user_type))
        historical_summaries = cursor.fetchall()
        
        if not historical_summaries:
            logging.info("No historical summaries found for recommendations")
            return []

        # Convert current summary to text if it's a list
        if isinstance(current_summary, list):
            current_summary_text = " ".join(current_summary)
        else:
            current_summary_text = str(current_summary)

        # Extract topics from current summary
        current_topics = extract_topics(current_summary_text)
        
        # Prepare texts for comparison
        video_data = []
        for title, summary, created_at in historical_summaries:
            if 'YouTube Video ' in title:
                video_id = title.replace('YouTube Video ', '')
                if video_id and summary and summary.strip():
                    # Extract topics from historical summary
                    historical_topics = extract_topics(summary)
                    
                    # Calculate topic overlap
                    topic_overlap = len(set(current_topics) & set(historical_topics))
                    
                    video_data.append({
                        'video_id': video_id,
                        'summary': summary,
                        'topics': historical_topics,
                        'topic_overlap': topic_overlap,
                        'created_at': created_at
                    })

        if not video_data:
            logging.info("No valid historical videos found for recommendations")
            return []

        # Use TF-IDF and cosine similarity for content matching
        texts = [current_summary_text] + [data['summary'] for data in video_data]
        vectorizer = TfidfVectorizer(
            stop_words='english',
            ngram_range=(1, 2),  # Consider both single words and pairs
            max_features=5000
        )
        
        try:
            tfidf_matrix = vectorizer.fit_transform(texts)
            similarity_scores = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:]).flatten()
            
            # Combine similarity scores with topic overlap and recency
            for idx, data in enumerate(video_data):
                content_similarity = float(similarity_scores[idx])
                topic_score = data['topic_overlap'] / len(current_topics) if current_topics else 0
                
                # Calculate recency score (higher for more recent videos)
                days_old = (datetime.now() - data['created_at']).days
                recency_score = 1.0 / (1.0 + days_old)  # Decay factor
                
                # Combined score (weighted average)
                combined_score = (
                    0.5 * content_similarity +  # Content similarity weight
                    0.3 * topic_score +        # Topic overlap weight
                    0.2 * recency_score        # Recency weight
                )
                
                recommendations.append({
                    'video_id': data['video_id'],
                    'similarity_score': combined_score,
                    'content_similarity': content_similarity,
                    'topic_overlap': topic_score,
                    'recency_score': recency_score
                })
            
            # Sort by combined score and get top recommendations
            recommendations.sort(key=lambda x: x['similarity_score'], reverse=True)
            return recommendations[:max_recommendations]
            
        except Exception as e:
            logging.error(f"Error in similarity calculation: {str(e)}")
            # Fallback to simple topic matching if similarity calculation fails
            recommendations = []
            for data in video_data:
                topic_score = data['topic_overlap'] / len(current_topics) if current_topics else 0
                if topic_score > 0:
                    recommendations.append({
                        'video_id': data['video_id'],
                        'similarity_score': topic_score,
                        'content_similarity': 0,
                        'topic_overlap': topic_score,
                        'recency_score': 0
                    })
            recommendations.sort(key=lambda x: x['similarity_score'], reverse=True)
            return recommendations[:max_recommendations]

    except Exception as e:
        logging.error(f"Error in get_video_recommendations: {str(e)}")
        return []

def extract_topics(text):
    """Extract key topics from text using TF-IDF."""
    try:
        # Remove special characters and convert to lowercase
        text = re.sub(r'[^\w\s]', '', text.lower())
        
        # Split into words and remove common words
        words = text.split()
        stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'with', 'by', 'about', 'as', 'of', 'from', 'is', 'are', 'was', 'were', 'be', 'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'shall', 'should', 'can', 'could', 'may', 'might', 'must', 'this', 'that', 'these', 'those', 'i', 'you', 'he', 'she', 'it', 'we', 'they', 'me', 'him', 'her', 'us', 'them', 'my', 'your', 'his', 'its', 'our', 'their', 'mine', 'yours', 'hers', 'ours', 'theirs'}
        words = [word for word in words if word not in stop_words and len(word) > 2]
        
        # Count word frequencies
        word_freq = {}
        for word in words:
            word_freq[word] = word_freq.get(word, 0) + 1
        
        # Get top words as topics
        topics = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
        return [topic[0] for topic in topics[:10]]  # Return top 10 topics
        
    except Exception as e:
        logging.error(f"Error extracting topics: {str(e)}")
        return []

@app.route('/summarize', methods=['POST'])
def summarize_video():
    global progress, user_summaries
    try:
        progress = 0  # Start
        video_url = request.json.get('video_url')
        if not video_url:
            progress = 5
            return jsonify({"error": "YouTube URL is required."}), 400

        logging.info(f"Starting summarization for URL: {video_url}")
        progress = 10  # After logging start

        # Get user ID from session
        user_id = None
        if 'user' in session:
            user_id = session['user'].get('id')
            logging.info(f"User ID from session: {user_id}")
        elif 'user_id' in session:
            user_id = session['user_id']
            logging.info(f"User ID from user_id session: {user_id}")

        if not user_id:
            progress = 15
            return jsonify({"error": "User not authenticated"}), 401

        video_id = extract_video_id(video_url)
        progress = 20  # After extracting video id
        if not video_id:
            progress = 25
            return jsonify({"error": "Invalid YouTube URL. Please check the URL and try again."}), 400

        max_retries = 3
        retry_count = 0
        last_error = None
        transcript = None
        language = None

        while retry_count < max_retries:
            try:
                progress = 30  # Before fetching transcript
                transcript, language = get_video_transcript(video_id)
                if transcript:
                    progress = 50  # After fetching transcript
                    break
            except Exception as e:
                last_error = str(e)
                retry_count += 1
                if retry_count < max_retries:
                    progress = 35
                    logging.info(f"Retrying transcript fetch ({retry_count}/{max_retries})")
                    time.sleep(1)  # Wait before retrying
                    continue
                else:
                    progress = 100
                    return jsonify({"error": last_error}), 400

        if not transcript:
            progress = 100
            return jsonify({"error": "No transcript available for this video."}), 404

        progress = 60  # Before generating summary
        try:
            logging.info("Generating summary...")
            summary_result = generate_summary(transcript, language=language)
            progress = 80  # After generating summary
            
            if not summary_result:
                progress = 100
                return jsonify({"error": "Could not generate summary. Please try again."}), 500
            
            # Only use Urdu summary for Hindi/Urdu videos
            if language == 'indic':
                summary = summary_result
                urdu_summary = summary_result
            else:
                summary = summary_result
                urdu_summary = None
            
            logging.info(f"Generated summary with {len(summary)} points")
            progress = 85
        except Exception as e:
            progress = 100
            logging.error(f"Error generating summary: {str(e)}")
            return jsonify({"error": str(e)}), 500
        
        # Get video recommendations - explicitly set max_recommendations to 2
        try:
            progress = 90
            logging.info("Generating recommendations...")
            recommendations = get_video_recommendations(summary, user_id, max_recommendations=2)
            # Ensure we only return 2 recommendations
            recommendations = recommendations[:2]
            logging.info(f"Found {len(recommendations)} recommendations")
        except Exception as rec_error:
            logging.error(f"Error getting recommendations: {str(rec_error)}")
            recommendations = []
        
        progress = 95
        # Create summary entry
        summary_entry = {
            'source_type': 'youtube',
            'source_title': f"YouTube Video {video_id}",
            'summary_text': str(urdu_summary) if urdu_summary else str(summary),
            'urdu_summary': str(urdu_summary) if urdu_summary else None,
            'timestamp': datetime.now(),
            'language': 'ur' if urdu_summary else language
        }

        # Store in memory
        if user_id not in user_summaries:
            user_summaries[user_id] = []
        user_summaries[user_id].append(summary_entry)
        logging.info(f"Added summary to memory for user {user_id}")

        # Store in database
        saved_to_db = False
        try:
            conn = connect_to_db()
            if conn:
                cursor = conn.cursor()
                
                # Check if this is a Google user
                cursor.execute("SELECT user_id FROM GoogleUsers WHERE google_id = ?", (str(user_id),))
                google_user = cursor.fetchone()
                
                # Determine user type and ID
                user_type = 'google' if google_user else 'regular'
                db_user_id = str(google_user[0]) if google_user else str(user_id)
                
                logging.info(f"Saving summary to database for user {db_user_id} (type: {user_type})")
                
                cursor.execute("""
                    INSERT INTO UserSummaries (
                        userid, source_type, source_title, summary_text, 
                        urdu_summary, created_at, language, user_type
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    db_user_id,
                    summary_entry['source_type'],
                    summary_entry['source_title'],
                    summary_entry['summary_text'],
                    summary_entry['urdu_summary'],
                    summary_entry['timestamp'],
                    summary_entry['language'],
                    user_type
                ))
                conn.commit()
                saved_to_db = True
                logging.info("Summary saved to database successfully")
                
        except Exception as db_error:
            logging.error(f"Database error: {str(db_error)}")
        finally:
            if conn:
                conn.close()

        progress = 100
        logging.info("Summarization completed successfully")
        response_data = {
            "message": "Summary generated successfully",
            "summary": urdu_summary if urdu_summary else summary,
            "urdu_summary": urdu_summary,
            "language": 'ur' if urdu_summary else language,
            "saved_to_db": saved_to_db,
            "recommendations": recommendations[:2]  # Ensure only 2 recommendations are sent
        }

        return jsonify(response_data), 200

    except Exception as e:
        progress = 0
        logging.error(f"Unexpected error in summarize endpoint: {str(e)}")
        return jsonify({"error": str(e)}), 500
    
@app.route('/debug-db', methods=['GET'])
def debug_db():
    try:
        conn = connect_to_db()
        if not conn:
            return jsonify({"error": "No connection"}), 500
            
        cursor = conn.cursor()
        
        # Check UserSummaries table
        cursor.execute("""
            SELECT TOP 10 
                summary_id, 
                userid, 
                user_type,
                source_type, 
                source_title, 
                LEN(summary_text) as summary_length,
                created_at 
            FROM UserSummaries 
            ORDER BY created_at DESC
        """)
        summaries = cursor.fetchall()
        
        # Check GoogleUsers table
        cursor.execute("""
            SELECT TOP 5 
                user_id,
                google_id,
                name,
                email,
                created_at
            FROM GoogleUsers
            ORDER BY created_at DESC
        """)
        google_users = cursor.fetchall()
        
        return jsonify({
            "status": "success",
            "summaries": [dict(zip([column[0] for column in cursor.description], row)) for row in summaries],
            "google_users": [dict(zip([column[0] for column in cursor.description], row)) for row in google_users]
        })
    except Exception as e:
        logging.error(f"Debug DB error: {str(e)}")
        return jsonify({"error": str(e)}), 500
    finally:
        if conn:
            conn.close()

def process_english_text(text):
    """Helper function to process English text into proper bullet points"""
    # Split text into sentences and clean them
    sentences = nltk.sent_tokenize(text)
    bullet_points = []
    
    for sentence in sentences:
        # Clean the sentence
        sentence = sentence.strip()
        if not sentence:
            continue
            
        # Split long sentences at conjunctions
        if len(sentence.split()) > 20:
            parts = re.split(r'\s+(?:and|but|however|moreover|furthermore|additionally|also|plus|besides)\s+', sentence)
            for part in parts:
                part = part.strip()
                if len(part.split()) >= 5:  # Only keep meaningful parts
                    if not part.endswith(('.', '!', '?')):
                        part += '.'
                    bullet_points.append(f"• {part}")
        else:
            if not sentence.endswith(('.', '!', '?')):
                sentence += '.'
            bullet_points.append(f"• {sentence}")
    
    # Remove duplicates while preserving order
    seen = set()
    unique_points = []
    for point in bullet_points:
        point_lower = point.lower()
        if point_lower not in seen:
            seen.add(point_lower)
            unique_points.append(point)
    
    return unique_points

def process_indic_text(text):
    """Helper function to process Hindi/Urdu text into proper bullet points"""
    # Define Indic script ranges
    def is_indic_char(c):
        return ('\u0900' <= c <= '\u097F' or  # Devanagari
                '\u0600' <= c <= '\u06FF' or  # Arabic/Urdu
                '\u0980' <= c <= '\u09FF')    # Bengali
    
    # Split text into sentences using multiple delimiters
    sentences = re.split(r'[।॥\n\.!?]', text)
    bullet_points = []
    
    for sentence in sentences:
        # Clean and validate the sentence
        sentence = sentence.strip()
        if not sentence or not any(is_indic_char(c) for c in sentence):
            continue
            
        # Add appropriate punctuation
        if not any(sentence.endswith(x) for x in ['।', '॥', '.', '!']):
            sentence += '।'
            
        # Add bullet point
        bullet_points.append(f"• {sentence}")
    
    # Remove duplicates while preserving order
    seen = set()
    unique_points = []
    for point in bullet_points:
        if point not in seen:
            seen.add(point)
            unique_points.append(point)
    
    return unique_points

def translate_to_urdu(text):
    """Translate text from Hindi to Urdu using translation services with dynamic character mapping"""
    try:
        if not text or not text.strip():
            return text

        # First try translation services as they provide better context-aware translation
        max_retries = 3
        translation_services = [
            (GoogleTranslator, 'hi', 'ur'),
            (MyMemoryTranslator, 'hi', 'ur'),
            (LibreTranslator, 'hi', 'ur')
        ]

        for translator_class, source, target in translation_services:
            for attempt in range(max_retries):
                try:
                    translator = translator_class(source=source, target=target)
                    translated_text = translator.translate(text)
                    
                    # Verify if the translation contains Urdu characters
                    if translated_text and any('\u0600' <= c <= '\u06FF' for c in translated_text):
                        logging.info(f"Successfully translated using {translator_class.__name__}")
                        
                        # Post-process the translated text to fix common issues
                        translated_text = post_process_urdu_text(translated_text)
                        return translated_text
                        
                except Exception as e:
                    logging.warning(f"{translator_class.__name__} attempt {attempt + 1} failed: {str(e)}")
                    if attempt < max_retries - 1:
                        time.sleep(1)  # Wait before retrying
                    continue

        # If all translation services fail, try dynamic character mapping
        try:
            # Dynamic character mapping based on Unicode ranges
            urdu_text = ''
            i = 0
            while i < len(text):
                char = text[i]
                
                # Check if character is in Hindi Unicode range
                if '\u0900' <= char <= '\u097F':
                    # Map Hindi characters to Urdu based on their Unicode properties
                    if char in 'कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसह':
                        # Map consonants
                        urdu_text += map_hindi_consonant(char)
                    elif char in 'ािीुूृेैोौंःँ़्':
                        # Map matras (vowel signs)
                        urdu_text += map_hindi_matras(char)
                    elif char in '०१२३४५६७८९':
                        # Map numbers
                        urdu_text += map_hindi_numbers(char)
                    else:
                        # For unknown Hindi characters, try to find closest Urdu equivalent
                        urdu_text += find_closest_urdu_char(char)
                else:
                    # Keep non-Hindi characters as is
                    urdu_text += char
                i += 1
            
            # Post-process the converted text
            urdu_text = post_process_urdu_text(urdu_text)
            
            # Verify if the result contains Urdu characters
            if urdu_text and any('\u0600' <= c <= '\u06FF' for c in urdu_text):
                logging.info("Successfully converted using dynamic character mapping")
                return urdu_text
                
        except Exception as e:
            logging.warning(f"Dynamic character mapping failed: {str(e)}")

        # If all methods fail, return original text
        logging.error("All translation attempts failed")
        return text
        
    except Exception as e:
        logging.error(f"Translation error: {str(e)}")
        return text

def map_hindi_consonant(char):
    """Map Hindi consonants to Urdu based on phonetic similarity"""
    consonant_map = {
        'क': 'ک', 'ख': 'خ', 'ग': 'گ', 'घ': 'گھ', 'ङ': 'ں',
        'च': 'چ', 'छ': 'چھ', 'ज': 'ج', 'झ': 'جھ', 'ञ': 'ں',
        'ट': 'ٹ', 'ठ': 'ٹھ', 'ड': 'ڈ', 'ढ': 'ڈھ', 'ण': 'ں',
        'त': 'ت', 'थ': 'تھ', 'द': 'د', 'ध': 'دھ', 'न': 'ن',
        'प': 'پ', 'फ': 'ف', 'ब': 'ب', 'भ': 'بھ', 'म': 'م',
        'य': 'ی', 'र': 'ر', 'ल': 'ل', 'व': 'و', 'श': 'ش',
        'ष': 'ش', 'स': 'س', 'ह': 'ہ', 'ळ': 'ل', 'क्ष': 'کش',
        'त्र': 'تر', 'ज्ञ': 'گن', 'श्र': 'شر'
    }
    return consonant_map.get(char, 'ک')  # Default to ک for unknown consonants

def map_hindi_matras(char):
    """Map Hindi matras (vowel signs) to Urdu"""
    matra_map = {
        'ा': 'ا', 'ि': 'ِ', 'ी': 'ی', 'ु': 'ُ', 'ू': 'و',
        'ृ': 'ر', 'े': 'ے', 'ै': 'ے', 'ो': 'و', 'ौ': 'و',
        'ं': 'ں', 'ः': 'ہ', 'ँ': 'ں', '़': '', '्': ''
    }
    return matra_map.get(char, '')

def map_hindi_numbers(char):
    """Map Hindi numbers to Urdu numbers"""
    number_map = {
        '०': '۰', '१': '۱', '२': '۲', '३': '۳', '४': '۴',
        '५': '۵', '६': '۶', '७': '۷', '८': '۸', '९': '۹'
    }
    return number_map.get(char, char)

def find_closest_urdu_char(char):
    """Find the closest Urdu character based on phonetic similarity"""
    # This function can be expanded based on phonetic rules
    # For now, return a default character
    return 'ک'

def post_process_urdu_text(text):
    """Post-process Urdu text to fix common issues"""
    try:
        # Fix double characters using dynamic pattern matching
        double_chars = set()
        for i in range(len(text)-1):
            if text[i] == text[i+1]:
                double_chars.add(text[i:i+2])
        
        for double_char in double_chars:
            text = text.replace(double_char, double_char[0])
        
        # Fix spacing issues
        text = re.sub(r'\s+', ' ', text)  # Remove extra spaces
        text = text.strip()  # Remove leading/trailing spaces
        
        # Fix punctuation
        text = re.sub(r'([۔،؛!?])\s*', r'\1 ', text)  # Add space after punctuation
        text = re.sub(r'\s+([۔،؛!?])', r'\1', text)  # Remove space before punctuation
        
        # Fix common Urdu text patterns
        text = re.sub(r'([ا-ی])\1+', r'\1', text)  # Fix repeated characters
        text = re.sub(r'([ں])\1+', r'\1', text)  # Fix repeated noon ghunna
        text = re.sub(r'([ہ])\1+', r'\1', text)  # Fix repeated he
        
        return text
        
    except Exception as e:
        logging.warning(f"Post-processing failed: {str(e)}")
        return text

def generate_summary(text, chunk_size=1024, language='en'):
    try:
        if not text or not text.strip():
            raise Exception("Empty text provided for processing")
        
        # Initialize NLTK if needed
        try:
            nltk.data.find('tokenizers/punkt')
        except LookupError:
            nltk.download('punkt')
        
        # Clean input text
        text = re.sub(r'\s+', ' ', text).strip()
        
        if language == 'indic' or language == 'ur':
            # First translate the entire text to Urdu
            try:
                # Check if text is already in Urdu
                if any('\u0600' <= c <= '\u06FF' for c in text):
                    urdu_text = text
                else:
                    # Translate from Hindi to Urdu
                    urdu_text = translate_to_urdu(text)
                    if not urdu_text:
                        urdu_text = text
            except Exception as e:
                logging.error(f"Translation error: {str(e)}")
                urdu_text = text

            # Split text into smaller segments using multiple delimiters
            segments = re.split(r'[،,؛;۔.!?]', urdu_text)
            urdu_points = []
            
            for segment in segments:
                segment = segment.strip()
                if not segment or len(segment) < 10:  # Skip very short segments
                    continue
                
                # Further split long segments at conjunctions
                if len(segment) > 100:
                    sub_segments = re.split(r'\s+(?:اور|لیکن|مگر|کیونکہ|اس لیے|پھر|جب|تو|اگر|ورنہ)\s+', segment)
                    for sub in sub_segments:
                        sub = sub.strip()
                        if len(sub) >= 10:  # Only keep meaningful segments
                            if not sub.endswith(('.', '!', '?', '۔')):
                                sub += '۔'
                            urdu_points.append(f'• {sub}')
                else:
                    if not segment.endswith(('.', '!', '?', '۔')):
                        segment += '۔'
                    urdu_points.append(f'• {segment}')
            
            # If no bullet points were created, split the text into smaller chunks
            if not urdu_points and urdu_text:
                # Split text into chunks of roughly 100 characters
                chunks = [urdu_text[i:i+100] for i in range(0, len(urdu_text), 100)]
                for chunk in chunks:
                    chunk = chunk.strip()
                    if chunk:
                        if not chunk.endswith(('.', '!', '?', '۔')):
                            chunk += '۔'
                        urdu_points.append(f'• {chunk}')
            
            return urdu_points
        else:
            # For English, process text into bullet points
            sentences = nltk.sent_tokenize(text)
            bullet_points = []
            
            for sentence in sentences:
                sentence = sentence.strip()
                if not sentence:
                    continue
                
                # Clean up the sentence
                sentence = re.sub(r'\s+', ' ', sentence)
                
                # Add proper punctuation if missing
                if not sentence.endswith(('.', '!', '?')):
                    sentence += '.'
                
                # Capitalize first letter
                sentence = sentence[0].upper() + sentence[1:]
                
                # Split long sentences at conjunctions
                if len(sentence.split()) > 20:
                    parts = re.split(r'\s+(?:and|but|however|moreover|furthermore|additionally|also|plus|besides)\s+', sentence)
                    for part in parts:
                        part = part.strip()
                        if len(part.split()) >= 5:  # Only keep meaningful parts
                            if not part.endswith(('.', '!', '?')):
                                part += '.'
                            bullet_points.append(f"• {part}")
                else:
                    bullet_points.append(f"• {sentence}")
            
            # Remove duplicates while preserving order
            seen = set()
            unique_points = []
            for point in bullet_points:
                point_lower = point.lower()
                if point_lower not in seen:
                    seen.add(point_lower)
                    unique_points.append(point)
            
            return unique_points

    except Exception as e:
        logging.error(f"Fatal error in generate_summary: {str(e)}")
        raise Exception("Could not process transcript. Please try again.")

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
    conn = None
    try:
        user_data = request.get_json()
        name = user_data.get("name")
        email = user_data.get("email")
        password = user_data.get("password")
        google_id = user_data.get("google_id", None)
        picture = user_data.get("picture", None)

        # Input validation
        if not name or len(name.strip()) < 2:
            return jsonify({"error": "Name must be at least 2 characters long."}), 400

        # Email validation using regex
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not email or not re.match(email_pattern, email):
            return jsonify({"error": "Please enter a valid email address."}), 400

        # Password validation
        if not password or len(password) < 8:
            return jsonify({"error": "Password must be at least 8 characters long."}), 400
        
        if not (any(c.isupper() for c in password) and 
                any(c.islower() for c in password) and 
                any(c.isdigit() for c in password)):
            return jsonify({
                "error": "Password must contain at least one uppercase letter, one lowercase letter, and one number."
            }), 400

        # Hash the password
        password_hash = hash_password(password)
        password_binary = convert_password_to_binary(password_hash)

        # Establish database connection
        conn = connect_to_db()
        if not conn:
            return jsonify({"error": "Database connection error."}), 500

        cursor = conn.cursor()
        try:
            # First check if table exists and needs updates
            cursor.execute("""
                IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='Users1' AND xtype='U')
                BEGIN
                    CREATE TABLE Users1 (
                        userid INT IDENTITY(1,1),
                        name NVARCHAR(100) NOT NULL,
                        email NVARCHAR(100) NOT NULL,
                        password VARBINARY(MAX) NOT NULL,
                        password_version INT DEFAULT 1,
                        google_id NVARCHAR(255),
                        picture NVARCHAR(MAX),
                        created_at DATETIME DEFAULT GETDATE(),
                        last_login DATETIME NULL,
                        is_active BIT DEFAULT 1,
                        CONSTRAINT PK_Users1_New PRIMARY KEY (userid),
                        CONSTRAINT UQ_Users1_Email_New UNIQUE (email)
                    );

                    CREATE UNIQUE NONCLUSTERED INDEX IX_Users1_GoogleId 
                    ON Users1(google_id) 
                    WHERE google_id IS NOT NULL;
                END
                ELSE
                BEGIN
                    IF NOT EXISTS (SELECT * FROM sys.columns WHERE object_id = OBJECT_ID('Users1') AND name = 'password_version')
                    BEGIN
                        ALTER TABLE Users1 ADD password_version INT DEFAULT 1;
                    END
                END
            """)
            conn.commit()

            # Verify email doesn't already exist
            cursor.execute("SELECT COUNT(*) FROM Users1 WHERE email = ?", (email,))
            if cursor.fetchone()[0] > 0:
                return jsonify({"error": "This email address is already registered."}), 400

            # Verify google_id doesn't already exist (if provided)
            if google_id:
                cursor.execute("SELECT COUNT(*) FROM Users1 WHERE google_id = ?", (google_id,))
                if cursor.fetchone()[0] > 0:
                    return jsonify({"error": "This Google account is already registered."}), 400

            # Insert new user
            try:
                if google_id:
                    cursor.execute("""
                        INSERT INTO Users1 (name, email, password, google_id, picture, last_login, password_version) 
                        OUTPUT INSERTED.userid, INSERTED.name, INSERTED.email
                        VALUES (?, ?, ?, ?, ?, GETDATE(), 1)
                    """, (name, email, password_binary, google_id, picture))
                else:
                    cursor.execute("""
                        INSERT INTO Users1 (name, email, password, picture, last_login, password_version) 
                        OUTPUT INSERTED.userid, INSERTED.name, INSERTED.email
                        VALUES (?, ?, ?, ?, GETDATE(), 1)
                    """, (name, email, password_binary, picture))

                inserted_user = cursor.fetchone()
                if not inserted_user:
                    raise Exception("Failed to retrieve inserted user data")

                conn.commit()
                return jsonify({
                    "message": "Registration successful!",
                    "user": {
                        "id": inserted_user[0],
                        "name": inserted_user[1],
                        "email": inserted_user[2]
                    }
                }), 201

            except pyodbc.IntegrityError as ie:
                conn.rollback()
                error_msg = str(ie).lower()
                if "duplicate" in error_msg or "unique" in error_msg:
                    if "email" in error_msg:
                        return jsonify({"error": "This email address is already registered."}), 400
                    elif "google_id" in error_msg:
                        return jsonify({"error": "This Google account is already registered."}), 400
                return jsonify({"error": "Could not create account. Please try again."}), 400

        except Exception as e:
            if conn:
                conn.rollback()
            return jsonify({"error": "Database error occurred. Please try again."}), 500

    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({"error": "An unexpected error occurred. Please try again."}), 500

    finally:
        if conn:
            try:
                conn.close()
            except Exception:
                pass

@app.route("/signin", methods=["POST"])
def sign_in():
    conn = None
    try:
        user_data = request.get_json()
        email = user_data.get("email")
        password = user_data.get("password")

        # Input validation
        if not email or not password:
            return jsonify({"error": "Email and password are required."}), 400

        # Email validation
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(email_pattern, email):
            return jsonify({"error": "Please enter a valid email address."}), 400

        # Connect to the database
        conn = connect_to_db()
        if not conn:
            return jsonify({"error": "Database connection error."}), 500

        cursor = conn.cursor()
        try:
            # Check if user exists and is active
            cursor.execute("""
                SELECT userid, name, email, password, is_active, password_version 
                FROM Users1 
                WHERE email = ?
            """, (email,))
            
            row = cursor.fetchone()

            if not row:
                return jsonify({"error": "Invalid email or password"}), 401

            userid, name, db_email, stored_password, is_active, password_version = row

            if not is_active:
                return jsonify({"error": "Account is deactivated. Please contact support."}), 403

            # Verify password and check version
            if check_password_hash(stored_password, password):
                # Get current session's password version if it exists
                session_password_version = session.get('password_version')
                
                if session_password_version and session_password_version != password_version:
                    # Password has been changed, force logout
                    session.clear()
                    return jsonify({"error": "Your password has been changed. Please sign in again."}), 401

                # Update last login time and set session
                cursor.execute("""
                    UPDATE Users1 
                    SET last_login = GETDATE() 
                    WHERE userid = ?
                """, (userid,))
                conn.commit()

                # Set session data
                session.permanent = True
                session['user'] = {
                    'id': userid,
                    'name': name,
                    'email': email
                }
                session['password_version'] = password_version
                session.modified = True
                
                logging.info(f"User {email} signed in successfully. Session: {session}")
                return jsonify({
                    "message": "Sign-in successful",
                    "user": {
                        "id": userid,
                        "name": name,
                        "email": email
                    }
                }), 200
            else:
                return jsonify({"error": "Invalid email or password"}), 401

        except Exception as e:
            logging.error(f"Database error: {str(e)}")
            return jsonify({"error": "Database error occurred"}), 500
        finally:
            if conn:
                conn.close()

    except Exception as e:
        logging.error(f"Error occurred: {str(e)}")
        return jsonify({"error": "Internal Server Error"}), 500

@app.route('/api/history', methods=['GET'])
def get_history():
    global user_summaries
    try:
        # Get user ID from session
        if 'user' not in session:
            return jsonify({"error": "User not authenticated"}), 401

        user_id = session['user'].get('id')
        if not user_id:
            return jsonify({"error": "Invalid session"}), 401

        logging.info(f"Fetching history for user ID: {user_id}")
        
        # Check if this is a Google user
        conn = connect_to_db()
        if not conn:
            return jsonify({"error": "Database connection error"}), 500

        try:
            cursor = conn.cursor()
            # First check if this is a Google user
            cursor.execute("SELECT user_id FROM GoogleUsers WHERE google_id = ?", (str(user_id),))
            google_user = cursor.fetchone()
            
            if google_user:
                user_type = 'google'
                db_user_id = str(google_user[0])
                logging.info(f"Found Google user with DB ID: {db_user_id}")
            else:
                user_type = 'regular'
                db_user_id = str(user_id)
                logging.info(f"Using regular user ID: {db_user_id}")

            # Fetch summaries from database
            cursor.execute("""
                SELECT 
                    summary_id, 
                    source_type, 
                    source_title, 
                    summary_text,
                    urdu_summary,
                    created_at, 
                    language
                FROM UserSummaries
                WHERE userid = ? AND user_type = ?
                ORDER BY created_at DESC
            """, (db_user_id, user_type))
            
            db_summaries = []
            for row in cursor.fetchall():
                summary_id, source_type, title, summary_text, urdu_summary, created_at, language = row
                db_summaries.append({
                    'id': summary_id,
                    'source_type': source_type,
                    'source_title': title,
                    'summary': summary_text,
                    'urdu_summary': urdu_summary,
                    'date': created_at.strftime('%Y-%m-%d %H:%M:%S') if created_at else None,
                    'language': language or 'en'
                })
            
            logging.info(f"Found {len(db_summaries)} summaries in database")

            # Add in-memory summaries
            memory_summaries = []
            if user_id in user_summaries:
                for summary in reversed(user_summaries[user_id]):
                    memory_summaries.append({
                        'id': f"temp_{len(memory_summaries)}",
                        'source_type': summary['source_type'],
                        'source_title': summary['source_title'],
                        'summary': summary['summary_text'],
                        'urdu_summary': summary.get('urdu_summary'),
                        'date': summary['timestamp'].strftime('%Y-%m-%d %H:%M:%S'),
                        'language': summary.get('language', 'en')
                    })
            
            logging.info(f"Found {len(memory_summaries)} summaries in memory")

            # Combine both sources, removing duplicates
            seen_titles = set()
            combined_summaries = []
            
            # Add memory summaries first (most recent)
            for summary in memory_summaries:
                if summary['source_title'] not in seen_titles:
                    seen_titles.add(summary['source_title'])
                    combined_summaries.append(summary)
            
            # Add database summaries
            for summary in db_summaries:
                if summary['source_title'] not in seen_titles:
                    seen_titles.add(summary['source_title'])
                    combined_summaries.append(summary)

            logging.info(f"Returning {len(combined_summaries)} total summaries")
            return jsonify(combined_summaries)

        except Exception as e:
            logging.error(f"Error fetching history: {str(e)}")
            return jsonify({"error": "Failed to fetch history"}), 500
        finally:
            conn.close()

    except Exception as e:
        logging.error(f"Error in get_history: {str(e)}")
        return jsonify({"error": "Internal Server Error"}), 500

@app.route('/check-session', methods=['GET'])
def check_session():
    """Endpoint to check current session state and verify user still exists"""
    try:
        logging.info(f"Checking session. Current session data: {session}")
        if 'user' in session and session['user'].get('id'):
            user_id = session['user'].get('id')
            
            conn = connect_to_db()
            if conn:
                try:
                    cursor = conn.cursor()
                    
                    # First check if this is a Google user
                    cursor.execute("SELECT 1 FROM GoogleUsers WHERE google_id = ?", (str(user_id),))
                    is_google_user = cursor.fetchone() is not None
                    
                    if is_google_user:
                        # For Google users, we only need to verify they still exist
                        cursor.execute("SELECT 1 FROM GoogleUsers WHERE google_id = ?", (str(user_id),))
                        if not cursor.fetchone():
                            # User no longer exists, clear session
                            session.clear()
                            return jsonify({
                                "authenticated": False,
                                "message": "Account no longer exists",
                                "session_ended": True
                            }), 401
                    else:
                        # For regular users, check Users1 table
                        try:
                            # Convert user_id to integer only for regular users
                            regular_user_id = int(user_id)
                            cursor.execute("""
                                SELECT password_version, is_active 
                                FROM Users1 
                                WHERE userid = ?
                            """, (regular_user_id,))
                            
                            row = cursor.fetchone()
                            if not row:
                                # User no longer exists, clear session
                                session.clear()
                                return jsonify({
                                    "authenticated": False,
                                    "message": "Account no longer exists",
                                    "session_ended": True
                                }), 401
                                
                            password_version, is_active = row
                            
                            if not is_active:
                                session.clear()
                                return jsonify({
                                    "authenticated": False,
                                    "message": "Account has been deactivated",
                                    "session_ended": True
                                }), 401
                                
                            if password_version != session.get('password_version'):
                                session.clear()
                                return jsonify({
                                    "authenticated": False,
                                    "message": "Your password has been changed. Please sign in again.",
                                    "session_ended": True
                                }), 401
                        except ValueError:
                            # If user_id can't be converted to int, it's invalid
                            session.clear()
                            return jsonify({
                                "authenticated": False,
                                "message": "Invalid user session",
                                "session_ended": True
                            }), 401
                            
                except Exception as e:
                    logging.error(f"Error checking session: {str(e)}")
                    # On any database error, clear the session for safety
                    session.clear()
                    return jsonify({
                        "authenticated": False,
                        "message": "Session error occurred",
                        "session_ended": True
                    }), 401
                finally:
                    conn.close()
                    
            return jsonify({
                "authenticated": True,
                "user": session['user']
            }), 200
            
        # No valid session found
        return jsonify({
            "authenticated": False,
            "message": "No valid session found",
            "session_ended": True
        }), 401
    except Exception as e:
        logging.error(f"Error checking session: {str(e)}")
        # On any error, clear the session for safety
        session.clear()
        return jsonify({
            "authenticated": False,
            "message": "Session error occurred",
            "session_ended": True
        }), 401

@app.route("/delete-account", methods=["POST"])
def delete_account():
    """Endpoint to delete user account and all associated data"""
    try:
        if 'user' not in session:
            return jsonify({"error": "No active session"}), 401

        user_id = session['user'].get('id')
        if not user_id:
            return jsonify({"error": "Invalid session"}), 401

        conn = None
        try:
            conn = connect_to_db()
            if not conn:
                return jsonify({"error": "Database connection error"}), 500

            cursor = conn.cursor()
            deleted = False
            # Check if this is a Google user
            cursor.execute("SELECT user_id, google_id FROM GoogleUsers WHERE google_id = ?", (str(user_id).strip(),))
            google_user = cursor.fetchone()
            if google_user:
                numeric_user_id = google_user[0]
                google_id_db = google_user[1]
                try:
                    cursor.execute("BEGIN TRANSACTION")
                    # Delete user's summaries
                    summaries_deleted = cursor.execute("DELETE FROM UserSummaries WHERE userid = ?", (numeric_user_id,)).rowcount
                    # Delete from GoogleUsers table
                    users_deleted = cursor.execute("DELETE FROM GoogleUsers WHERE google_id = ?", (google_id_db,)).rowcount
                    cursor.execute("COMMIT")
                    logging.info(f"Summaries deleted: {summaries_deleted}, GoogleUsers deleted: {users_deleted}")
                    if users_deleted == 0:
                        logging.error(f"No Google user deleted for google_id: {user_id}")
                        return jsonify({"error": "Failed to delete Google user from database"}), 500
                    deleted = True
                except Exception as e:
                    cursor.execute("ROLLBACK")
                    logging.error(f"Error deleting Google user: {str(e)}")
                    return jsonify({"error": "Failed to delete account"}), 500
            else:
                try:
                    cursor.execute("BEGIN TRANSACTION")
                    # Delete user's summaries
                    summaries_deleted = cursor.execute("DELETE FROM UserSummaries WHERE userid = ?", (int(user_id),)).rowcount
                    # Delete from Users1 table
                    users_deleted = cursor.execute("DELETE FROM Users1 WHERE userid = ?", (int(user_id),)).rowcount
                    cursor.execute("COMMIT")
                    logging.info(f"Summaries deleted: {summaries_deleted}, Users1 deleted: {users_deleted}")
                    if users_deleted == 0:
                        logging.error(f"No regular user deleted for userid: {user_id}")
                        return jsonify({"error": "Failed to delete user from database"}), 500
                    deleted = True
                except Exception as e:
                    cursor.execute("ROLLBACK")
                    logging.error(f"Error deleting regular user: {str(e)}")
                    return jsonify({"error": "Failed to delete account"}), 500
            if deleted:
                session.clear()
                logging.info(f"User {user_id} and all associated data deleted successfully.")
                return jsonify({
                    "message": "Account and all associated data deleted successfully",
                    "session_ended": True,
                    "deleted": True
                }), 200
            else:
                return jsonify({"error": "User not found or not deleted"}), 404
        except Exception as e:
            if conn:
                conn.rollback()
            logging.error(f"Database error: {str(e)}")
            return jsonify({"error": "Database error occurred"}), 500
        finally:
            if conn:
                conn.close()
    except Exception as e:
        logging.error(f"Error in delete_account: {str(e)}")
        return jsonify({"error": "Internal Server Error"}), 500

if __name__ == '__main__':
    app.run(debug=True, use_reloader=True, reloader_type='stat')