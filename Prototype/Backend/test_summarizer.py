import unittest
from app import (
    app, extract_video_id, get_video_transcript, generate_summary, 
    get_video_recommendations, hash_password, verify_password,
    check_password_hash, convert_password_to_binary, convert_binary_to_bytes
)
import json
from unittest.mock import patch, MagicMock
import os
import base64
from datetime import datetime
import socket
from YouTubeTranscriptApi import VideoUnavailable, NoTranscriptFound

class TestSummarizer(unittest.TestCase):
    def setUp(self):
        """Set up test environment before each test"""
        self.app = app.test_client()
        self.app.testing = True
        # Sample test data
        self.test_video_id = "dQw4w9WgXcQ"
        self.test_video_url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
        self.test_transcript = "This is a test transcript. It contains multiple sentences. We will use this for testing."
        self.test_summary = ["• This is a test summary point.", "• Another test summary point."]
        
        # Test user data
        self.test_user = {
            "name": "Test User",
            "email": "test@example.com",
            "password": "Test123!@#"
        }

        # Set up test session
        with self.app.session_transaction() as sess:
            sess['user'] = {'id': 'test_user_id', 'name': 'Test User'}
            sess['password_version'] = 1

    def test_extract_video_id(self):
        """Test video ID extraction from various URL formats"""
        test_cases = [
            ("https://www.youtube.com/watch?v=dQw4w9WgXcQ", "dQw4w9WgXcQ"),
            ("https://youtu.be/dQw4w9WgXcQ", "dQw4w9WgXcQ"),
            ("https://www.youtube.com/embed/dQw4w9WgXcQ", "dQw4w9WgXcQ"),
            ("dQw4w9WgXcQ", "dQw4w9WgXcQ"),
            ("", None),
            ("invalid_url", None)
        ]

        for url, expected_id in test_cases:
            with self.subTest(url=url):
                result = extract_video_id(url)
                self.assertEqual(result, expected_id)

    @patch('app.YouTubeTranscriptApi.get_transcript')
    def test_get_video_transcript(self, mock_get_transcript):
        """Test video transcript fetching"""
        # Mock successful transcript fetch with valid entries
        mock_get_transcript.return_value = [
            {"text": "First sentence.", "start": 0, "duration": 2},
            {"text": "Second sentence.", "start": 2, "duration": 2}
        ]

        with patch('app.socket.create_connection') as mock_socket, \
             patch('app.re.sub') as mock_re_sub, \
             patch('app.detect') as mock_detect:
            
            # Mock network connectivity
            mock_socket.return_value = True
            
            # Mock text processing
            def mock_re_sub_side_effect(text, pattern, repl):
                return text.strip()
            mock_re_sub.side_effect = mock_re_sub_side_effect
            
            # Mock language detection
            mock_detect.return_value = 'en'
            
            # Test English transcript
            transcript, language = get_video_transcript(self.test_video_id)
            self.assertIsNotNone(transcript)
            self.assertIsInstance(transcript, str)
            self.assertIn("First sentence", transcript)
            self.assertIn("Second sentence", transcript)
            self.assertEqual(language, 'en')

            # Test Hindi/Urdu transcript
            mock_get_transcript.return_value = [
                {"text": "हिंदी वाक्य।", "start": 0, "duration": 2},
                {"text": "اردو जमला।", "start": 2, "duration": 2}
            ]
            mock_detect.return_value = 'hi'
            
            transcript, language = get_video_transcript(self.test_video_id)
            self.assertIsNotNone(transcript)
            self.assertEqual(language, 'indic')

            # Test invalid video ID
            with self.assertRaises(ValueError) as context:
                get_video_transcript("invalid_id")
            self.assertIn("Invalid YouTube video ID format", str(context.exception))

            # Test None video ID
            with self.assertRaises(ValueError) as context:
                get_video_transcript(None)
            self.assertIn("Invalid video ID", str(context.exception))

            # Test empty transcript
            mock_get_transcript.return_value = []
            with self.assertRaises(ValueError) as context:
                get_video_transcript(self.test_video_id)
            self.assertIn("No suitable transcript found", str(context.exception))

            # Test network error
            mock_socket.side_effect = socket.error("Network error")
            with self.assertRaises(ValueError) as context:
                get_video_transcript(self.test_video_id)
            self.assertIn("Network Error", str(context.exception))

            # Test video unavailable
            mock_socket.return_value = True
            mock_get_transcript.side_effect = VideoUnavailable("Video unavailable")
            with self.assertRaises(ValueError) as context:
                get_video_transcript(self.test_video_id)
            self.assertIn("unavailable", str(context.exception))

            # Test no transcript found
            mock_get_transcript.side_effect = NoTranscriptFound("No transcript found")
            with self.assertRaises(ValueError) as context:
                get_video_transcript(self.test_video_id)
            self.assertIn("No captions are available", str(context.exception))

    def test_generate_summary(self):
        """Test summary generation for different languages"""
        # Test English summary
        english_text = "This is a test paragraph. It contains multiple sentences. We will use this for testing."
        english_summary = generate_summary(english_text, language='en')
        self.assertIsInstance(english_summary, list)
        self.assertTrue(len(english_summary) > 0)

        # Test Indic summary
        indic_text = "यह एक परीक्षण पैराग्राफ है। इसमें कई वाक्य हैं।"
        indic_summary = generate_summary(indic_text, language='indic')
        self.assertIsInstance(indic_summary, list)
        self.assertTrue(len(indic_summary) > 0)

        # Test empty input
        with self.assertRaises(Exception):
            generate_summary("", language='en')

    @patch('app.connect_to_db')
    def test_get_video_recommendations(self, mock_connect_db):
        """Test video recommendations generation"""
        # Mock database connection and cursor
        mock_cursor = MagicMock()
        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor
        mock_connect_db.return_value = mock_conn

        # Mock historical summaries
        mock_cursor.fetchall.return_value = [
            ("YouTube Video abc123", "Test summary 1", None),
            ("YouTube Video def456", "Test summary 2", None)
        ]

        recommendations = get_video_recommendations(
            "This is a test summary for recommendations",
            "test_user_id"
        )

        self.assertIsInstance(recommendations, list)
        if recommendations:
            self.assertIn('video_id', recommendations[0])
            self.assertIn('similarity_score', recommendations[0])

    def test_summarize_endpoint(self):
        """Test the /summarize endpoint"""
        with patch('app.get_video_transcript') as mock_transcript, \
             patch('app.generate_summary') as mock_summary, \
             patch('app.get_video_recommendations') as mock_recommendations, \
             patch('app.socket.create_connection') as mock_socket:

            mock_socket.return_value = True
            mock_transcript.return_value = (self.test_transcript, 'en')
            mock_summary.return_value = self.test_summary
            mock_recommendations.return_value = [
                {'video_id': 'test123', 'similarity_score': 0.8}
            ]

            # Test successful request
            response = self.app.post('/summarize',
                json={'video_url': self.test_video_url},
                content_type='application/json'
            )
            self.assertEqual(response.status_code, 200)
            data = json.loads(response.data)
            self.assertIn('summary', data)
            self.assertIn('recommendations', data)

            # Test invalid URL
            response = self.app.post('/summarize',
                json={'video_url': 'invalid_url'},
                content_type='application/json'
            )
            self.assertEqual(response.status_code, 400)

    def test_error_handling(self):
        """Test error handling in various scenarios"""
        # Test missing video URL
        response = self.app.post('/summarize',
            json={},
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertIn('error', data)
        self.assertEqual(data['error'], "YouTube URL is required.")

        # Test invalid request format
        response = self.app.post('/summarize',
            data='invalid json',
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertIn('error', data)
        self.assertEqual(data['error'], "Invalid request format. JSON expected.")

        # Test non-string video URL
        response = self.app.post('/summarize',
            json={'video_url': 123},
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertIn('error', data)
        self.assertEqual(data['error'], "YouTube URL is required.")

        # Test missing authentication
        with self.app.session_transaction() as sess:
            sess.clear()
        response = self.app.post('/summarize',
            json={'video_url': 'https://www.youtube.com/watch?v=dQw4w9WgXcQ'},
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 401)
        data = json.loads(response.data)
        self.assertIn('error', data)
        self.assertEqual(data['error'], "User not authenticated")

    def test_password_hashing(self):
        """Test password hashing and verification functions"""
        # Test password hashing
        password = "Test123!@#"
        hashed = hash_password(password)
        self.assertIsInstance(hashed, bytes)
        self.assertTrue(len(hashed) > 0)

        # Test password verification
        self.assertTrue(verify_password(hashed, password))
        self.assertFalse(verify_password(hashed, "WrongPassword"))

        # Test binary conversion
        binary_hash = convert_password_to_binary(hashed)
        self.assertIsInstance(binary_hash, (bytes, bytearray))  # Accept both bytes and bytearray
        
        # Test binary to bytes conversion
        bytes_hash = convert_binary_to_bytes(binary_hash)
        self.assertIsInstance(bytes_hash, bytes)

    @patch('app.connect_to_db')
    def test_signup(self, mock_connect_db):
        """Test user signup functionality"""
        mock_cursor = MagicMock()
        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor
        mock_connect_db.return_value = mock_conn

        # Mock successful user creation
        mock_cursor.fetchone.side_effect = [
            (0,),  # First call - no existing user
            (1, "Test User", "test@example.com")  # Second call - inserted user
        ]

        # Test successful signup
        response = self.app.post('/signup',
            json={
                "name": "Test User",
                "email": "test@example.com",
                "password": "Test123!@#"
            },
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 201)
        data = json.loads(response.data)
        self.assertIn('message', data)
        self.assertIn('user', data)
        self.assertEqual(data['user']['name'], "Test User")
        self.assertEqual(data['user']['email'], "test@example.com")

        # Test duplicate email
        mock_cursor.fetchone.side_effect = [
            (1,),  # User exists
        ]
        response = self.app.post('/signup',
            json={
                "name": "Test User",
                "email": "test@example.com",
                "password": "Test123!@#"
            },
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertIn('error', data)
        self.assertEqual(data['error'], "This email address is already registered.")

        # Test invalid name
        response = self.app.post('/signup',
            json={
                "name": "A",  # Too short
                "email": "test@example.com",
                "password": "Test123!@#"
            },
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertIn('error', data)
        self.assertEqual(data['error'], "Name must be at least 2 characters long.")

        # Test invalid email
        response = self.app.post('/signup',
            json={
                "name": "Test User",
                "email": "invalid-email",
                "password": "Test123!@#"
            },
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertIn('error', data)
        self.assertEqual(data['error'], "Please enter a valid email address.")

        # Test invalid password
        response = self.app.post('/signup',
            json={
                "name": "Test User",
                "email": "test@example.com",
                "password": "weak"  # Too short and missing requirements
            },
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertIn('error', data)
        self.assertEqual(data['error'], "Password must be at least 8 characters long.")

    @patch('app.connect_to_db')
    def test_signin(self, mock_connect_db):
        """Test user signin functionality"""
        mock_cursor = MagicMock()
        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor
        mock_connect_db.return_value = mock_conn

        # Mock user data
        mock_cursor.fetchone.return_value = (
            1,  # userid
            "Test User",  # name
            "test@example.com",  # email
            hash_password("Test123!@#"),  # password
            True,  # is_active
            1  # password_version
        )

        # Test successful signin
        response = self.app.post('/signin',
            json={
                "email": "test@example.com",
                "password": "Test123!@#"
            },
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn('message', data)
        self.assertIn('user', data)

        # Test invalid credentials
        response = self.app.post('/signin',
            json={
                "email": "test@example.com",
                "password": "WrongPassword"
            },
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 401)

    def test_file_upload(self):
        """Test file upload functionality"""
        # Create a test video file
        test_file_path = "test_video.mp4"
        with open(test_file_path, "wb") as f:
            f.write(b"test video content")

        try:
            with patch('app.extract_audio_from_video') as mock_extract, \
                 patch('app.audio_to_text') as mock_audio, \
                 patch('app.generate_summary') as mock_summary, \
                 patch('app.os.path.exists') as mock_exists, \
                 patch('app.os.remove') as mock_remove:
                
                mock_exists.return_value = True
                mock_extract.return_value = "test_audio.wav"
                mock_audio.return_value = [("Test transcript", "en")]
                mock_summary.return_value = self.test_summary

                # Test successful upload
                with open(test_file_path, "rb") as f:
                    response = self.app.post('/upload',
                        data={'file': (f, 'test_video.mp4')},
                        content_type='multipart/form-data'
                    )
                self.assertEqual(response.status_code, 200)
                data = json.loads(response.data)
                self.assertIn('message', data)
                self.assertIn('summary', data)

        finally:
            # Cleanup
            if os.path.exists(test_file_path):
                os.remove(test_file_path)

    @patch('app.connect_to_db')
    def test_history_endpoint(self, mock_connect_db):
        """Test history endpoint functionality"""
        mock_cursor = MagicMock()
        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor
        mock_connect_db.return_value = mock_conn

        # Mock history data
        mock_cursor.fetchall.return_value = [
            (1, "youtube", "Test Video", "Test Summary", datetime.now(), "en")
        ]

        # Test with session
        with self.app.session_transaction() as sess:
            sess['user'] = {'id': 'test_user_id'}

        response = self.app.get('/api/history')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIsInstance(data, list)

    @patch('app.connect_to_db')
    def test_web_benefits_endpoint(self, mock_connect_db):
        """Test web benefits endpoint"""
        mock_cursor = MagicMock()
        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor
        mock_connect_db.return_value = mock_conn

        # Mock benefit data
        mock_cursor.fetchone.return_value = (
            "Test Benefit",
            "Test Description",
            b"test image"  # Return bytes instead of base64 string
        )

        response = self.app.get('/api/web-benefits/1')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn('heading', data)
        self.assertIn('description', data)
        self.assertIn('image', data)

    @patch('app.connect_to_db')
    def test_usecases_endpoint(self, mock_connect_db):
        """Test usecases endpoint"""
        mock_cursor = MagicMock()
        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor
        mock_connect_db.return_value = mock_conn

        # Mock usecase data
        mock_cursor.fetchall.return_value = [
            (1, b"test image", "Test Usecase", "Test Text")  # Return bytes instead of base64 string
        ]

        response = self.app.get('/api/usecases')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIsInstance(data, list)
        self.assertTrue(len(data) > 0)

    def test_faqs_endpoint(self):
        """Test FAQs endpoint"""
        with patch('app.connect_to_db') as mock_connect_db:
            mock_cursor = MagicMock()
            mock_conn = MagicMock()
            mock_conn.cursor.return_value = mock_cursor
            mock_connect_db.return_value = mock_conn

            # Mock FAQ data
            mock_cursor.fetchall.return_value = [
                (1, "Test Question", "Test Answer", datetime.now())
            ]

            response = self.app.get('/api/faqs')
            self.assertEqual(response.status_code, 200)
            data = json.loads(response.data)
            self.assertIsInstance(data, list)
            self.assertTrue(len(data) > 0)

    def test_reviews_endpoint(self):
        """Test reviews endpoint"""
        with patch('app.connect_to_db') as mock_connect_db:
            mock_cursor = MagicMock()
            mock_conn = MagicMock()
            mock_conn.cursor.return_value = mock_cursor
            mock_connect_db.return_value = mock_conn

            # Mock review data
            mock_cursor.fetchall.return_value = [
                (1, "Test User", 5, "Test Review")
            ]

            # Test GET reviews
            response = self.app.get('/api/reviews')
            self.assertEqual(response.status_code, 200)
            data = json.loads(response.data)
            self.assertIsInstance(data, list)
            self.assertTrue(len(data) > 0)

            # Test POST review
            response = self.app.post('/api/reviews',
                json={
                    "user_name": "Test User",
                    "rating": 5,
                    "review_text": "Test Review"
                },
                content_type='application/json'
            )
            self.assertEqual(response.status_code, 201)

    def test_check_session(self):
        """Test session checking functionality"""
        # Test without session
        with self.app.session_transaction() as sess:
            sess.clear()
        response = self.app.get('/check-session')
        self.assertEqual(response.status_code, 401)
        data = json.loads(response.data)
        self.assertFalse(data['authenticated'])

        # Test with valid session
        with self.app.session_transaction() as sess:
            sess['user'] = {'id': 'test_user_id', 'name': 'Test User'}
            sess['password_version'] = 1

        with patch('app.connect_to_db') as mock_connect_db:
            mock_cursor = MagicMock()
            mock_conn = MagicMock()
            mock_conn.cursor.return_value = mock_cursor
            mock_connect_db.return_value = mock_conn
            
            # Mock user verification
            mock_cursor.fetchone.return_value = (1, True)  # password_version, is_active

            response = self.app.get('/check-session')
            self.assertEqual(response.status_code, 200)
            data = json.loads(response.data)
            self.assertTrue(data['authenticated'])

    @patch('app.connect_to_db')
    def test_delete_account(self, mock_connect_db):
        """Test account deletion functionality"""
        mock_cursor = MagicMock()
        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor
        mock_connect_db.return_value = mock_conn

        # Test with session
        with self.app.session_transaction() as sess:
            sess['user'] = {'id': 'test_user_id'}

        response = self.app.post('/delete-account')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertTrue(data['deleted'])
        self.assertTrue(data['session_ended'])

if __name__ == '__main__':
    unittest.main()
