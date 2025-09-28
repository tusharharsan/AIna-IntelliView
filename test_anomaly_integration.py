#!/usr/bin/env python3
"""
Test script for anomaly detection integration
This script simulates the anomaly detection API for testing purposes
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import random
import time
import os

app = Flask(__name__)
CORS(app)  # Enable CORS for all routes

# Simulate different response scenarios
RESPONSE_SCENARIOS = [
    {"prediction": 0, "confidence": 0.95, "message": "Normal video detected"},
    {"prediction": 1, "confidence": 0.87, "message": "Anomaly detected"},
    {"result": "normal", "details": "No unusual activity found"},
    {"result": "anomaly detected", "details": "Suspicious behavior identified"},
]

@app.route('/predict_video_with_npy', methods=['POST'])
def predict_video():
    """
    Mock anomaly detection endpoint that simulates the real API
    """
    try:
        # Check if file is present
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        # Simulate processing time
        time.sleep(random.uniform(2, 5))  # 2-5 seconds processing time
        
        # Get file info
        file_size = len(file.read())
        file.seek(0)  # Reset file pointer
        
        print(f"Processing video: {file.filename} ({file_size} bytes)")
        
        # Randomly select a response scenario
        response = random.choice(RESPONSE_SCENARIOS).copy()
        
        # Add some metadata
        response.update({
            'filename': file.filename,
            'file_size': file_size,
            'processing_time': random.uniform(2, 5),
            'model_version': '1.0.0',
            'timestamp': time.time()
        })
        
        print(f"Returning response: {response}")
        return jsonify(response)
        
    except Exception as e:
        print(f"Error processing request: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'service': 'anomaly-detection-mock',
        'version': '1.0.0',
        'timestamp': time.time()
    })

@app.route('/', methods=['GET'])
def info():
    """Service information endpoint"""
    return jsonify({
        'service': 'Anomaly Detection Mock API',
        'version': '1.0.0',
        'endpoints': {
            '/predict_video_with_npy': 'POST - Upload video for anomaly detection',
            '/health': 'GET - Health check',
            '/': 'GET - Service information'
        },
        'supported_formats': ['.mp4', '.avi', '.mov', '.mkv', '.wmv', '.flv', '.webm'],
        'max_file_size': '100MB',
        'expected_request': {
            'method': 'POST',
            'content_type': 'multipart/form-data',
            'parameter': 'file'
        },
        'response_formats': [
            {'prediction': '0 or 1', 'confidence': 'float'},
            {'result': 'string description'}
        ]
    })

if __name__ == '__main__':
    print("🚀 Starting Anomaly Detection Mock API...")
    print("📡 This mock API simulates the anomaly detection service")
    print("🔗 Endpoint: http://localhost:8000/predict_video_with_npy")
    print("📋 Use this for testing the integration without the real anomaly detection service")
    print("=" * 60)
    
    app.run(host='0.0.0.0', port=8000, debug=True)