from flask import Flask, request, jsonify, render_template
import networkx as nx
from nltk.tokenize import sent_tokenize
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import pyodbc 
import numpy as np
import base64
from flask_cors import CORS



app = Flask(__name__)
CORS(app)  # Enables CORS for all routes
conn = pyodbc.connect('DRIVER={SQL Server};SERVER=SHAYAN;DATABASE=VideoSummarizer;Trusted_Connection=yes')

def add_cors_headers(response):
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type'
    return response

@app.route('/api/web-benefits/<int:id>', methods=['GET'])
def get_web_benefit_by_id(id):
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT heading, description, image FROM webBenefits WHERE id = ?", (id,))

        row = cursor.fetchone()
        if row:
            heading = row[0]
            description = row[1]
            image_data = base64.b64encode(row[2]).decode('utf-8')

            benefit = {
                'heading': heading,
                'description': description,
                'image': image_data
            }

            return jsonify(benefit)
        else:
            return jsonify({"error": "Benefit not found"}), 404
    except Exception as e:
        print(f"Error occurred: {str(e)}")  # Log the error
        return jsonify({"error": "Internal Server Error"}), 500



@app.route('/api/usecases', methods=['GET'])
def get_usecase_cards():
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id, image, heading, text FROM usecase")

        rows = cursor.fetchall()
        usecases = []

        for row in rows:
            id = row[0]
            image_data = None
            if row[1]:  # Check if image data exists
                try:
                    image_data = base64.b64encode(row[1]).decode('utf-8')
                except Exception as e:
                    print(f"Error encoding image data: {str(e)}")

            heading = row[2]
            text = row[3]

            usecase = {
                'id': id,
                'image': image_data,
                'heading': heading,
                'text': text
            }
            usecases.append(usecase)

        return jsonify(usecases)
    except Exception as e:
        print(f"Error occurred: {str(e)}")  # Log the error
        return jsonify({"error": "Internal Server Error"}), 500



# TextRank Algorithm
def textrank(text):
    sentences = sent_tokenize(text)
    
    # Preprocess sentences and calculate similarity
    similarity_matrix = np.zeros((len(sentences), len(sentences)))
    for i in range(len(sentences)):
        for j in range(i+1, len(sentences)):
            similarity = calculate_similarity(sentences[i], sentences[j])
            similarity_matrix[i][j] = similarity
            similarity_matrix[j][i] = similarity
    
    # Create a weighted directed graph from the similarity matrix
    graph = nx.from_numpy_array(similarity_matrix)
    
    # Rank sentences using PageRank
    scores = nx.pagerank_numpy(graph)
    
    # Sort sentences based on score
    ranked_sentences = sorted(((scores[i], sentence) for i, sentence in enumerate(sentences)), reverse=True)
    
    return ranked_sentences

# Similarity Calculation
def calculate_similarity(sentence1, sentence2):
    # Convert sentences into vectors using TF-IDF
    vectorizer = TfidfVectorizer().fit_transform([sentence1, sentence2])
    vectors = vectorizer.toarray()
    
    # Calculate cosine similarity
    return cosine_similarity(vectors)[0, 1]

# Route for text summarization via form
@app.route('/')
def home():
    return render_template('index.html')

# Route for handling text submission via POST
@app.route('/summarize', methods=['POST'])
def summarize():
    text = request.form['text']
    ranked_sentences = textrank(text)
    
    # Extract the top N sentences for summary (e.g., top 30%)
    top_n = int(len(ranked_sentences) * 0.3)
    summary = ' '.join([sentence for score, sentence in ranked_sentences[:top_n]])
    
    return render_template('result.html', summary=summary)

# JSON API for text summarization
@app.route('/api/summarize', methods=['POST'])
def api_summarize():
    data = request.json
    text = data.get('text', '')
    if not text:
        return jsonify({'error': 'No text provided'}), 400
    
    ranked_sentences = textrank(text)
    
    # Extract the top N sentences for summary
    top_n = int(len(ranked_sentences) * 0.3)
    summary = ' '.join([sentence for score, sentence in ranked_sentences[:top_n]])
    
    return jsonify({'summary': summary})

if __name__ == '__main__':
    app.run(port=5000)
