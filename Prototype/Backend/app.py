from flask import Flask, request, jsonify, render_template
import networkx as nx
from nltk.tokenize import sent_tokenize
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

app = Flask(__name__)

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
    app.run(debug=True)
