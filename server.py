from flask import Flask, send_from_directory, request, jsonify, session
from werkzeug.utils import secure_filename
import os
import tempfile
import uuid
import json
import threading
import time
from enhanced_video_chatbot import EnhancedVideoChatbot
from gcp_video_processor import GCPVideoProcessor
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = Flask(__name__, static_folder='.')
app.secret_key = os.getenv('FLASK_SECRET_KEY', 'your-secret-key-here')

# Initialize the chatbot
chatbot = EnhancedVideoChatbot()

# Initialize GCP processor (if credentials are available)
gcp_processor = None
try:
    bucket_name = os.getenv('GCP_BUCKET_NAME')
    service_account_path = os.getenv('GCP_SERVICE_ACCOUNT_PATH')
    if bucket_name and service_account_path and os.path.exists(service_account_path):
        gcp_processor = GCPVideoProcessor(bucket_name, service_account_path)
        print(f"✅ GCP Video Processor initialized with bucket: {bucket_name}")
    else:
        print("⚠️ GCP credentials not found. Manual JSON upload will be required.")
except Exception as e:
    print(f"⚠️ Failed to initialize GCP processor: {e}")
    gcp_processor = None

# Store uploaded videos temporarily
UPLOAD_FOLDER = tempfile.mkdtemp()
ALLOWED_EXTENSIONS = {'mp4', 'avi', 'mov', 'mkv', 'webm', 'flv'}

# Store processing status
processing_status = {}  # video_hash -> processing info

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

@app.route('/api/upload-video', methods=['POST'])
def upload_video():
    """Handle video upload with optional GCP processing"""
    try:
        if 'video' not in request.files:
            return jsonify({'error': 'No video file provided'}), 400
        
        file = request.files['video']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if file and allowed_file(file.filename):
            # Generate unique filename
            filename = secure_filename(file.filename)
            unique_filename = str(uuid.uuid4()) + '_' + filename
            filepath = os.path.join(UPLOAD_FOLDER, unique_filename)
            
            # Save the uploaded file
            file.save(filepath)
            
            # Check if GCP processing is requested and available
            use_gcp = request.form.get('use_gcp', 'true').lower() == 'true'
            
            if use_gcp and gcp_processor:
                # Start GCP processing in background
                def process_video_async():
                    video_hash = chatbot.get_video_hash(filepath)
                    try:
                        # Add delay to allow file upload to complete
                        time.sleep(5)
                        
                        gcs_uri, output_uri, local_json_path = gcp_processor.process_video_complete(
                            filepath, wait_for_completion=True
                        )
                        
                        # Update processing status
                        processing_status[video_hash] = {
                            'status': 'completed',
                            'gcs_uri': gcs_uri,
                            'output_uri': output_uri,
                            'local_json_path': local_json_path,
                            'message': 'Video processed successfully with GCP Video Intelligence'
                        }
                        
                        print(f"GCP processing completed for video: {video_hash[:8]}...")
                        
                    except Exception as e:
                        processing_status[video_hash] = {
                            'status': 'failed',
                            'error': str(e),
                            'message': f'GCP processing failed: {str(e)}'
                        }
                        print(f"GCP processing failed: {e}")
                        
                        # If GCP processing fails, try to continue with basic chatbot functionality
                        try:
                            print("Attempting to continue with basic video analysis...")
                            processing_status[video_hash]['fallback_available'] = True
                        except Exception as fallback_error:
                            print(f"Fallback also failed: {fallback_error}")
                
                # Start processing in background thread
                thread = threading.Thread(target=process_video_async)
                thread.daemon = True
                thread.start()
                
                # Initialize chatbot conversation
                initial_analysis, video_hash = chatbot.initialize_conversation(filepath)
                
                # Store video info in session
                session['video_path'] = filepath
                session['video_hash'] = video_hash
                
                # Set initial processing status
                processing_status[video_hash] = {
                    'status': 'processing',
                    'message': 'Video uploaded successfully. GCP Video Intelligence processing started...'
                }
                
                return jsonify({
                    'success': True,
                    'video_hash': video_hash,
                    'initial_analysis': initial_analysis,
                    'gcp_processing': True,
                    'message': 'Video uploaded and GCP processing started'
                })
            else:
                # Standard processing without GCP
                initial_analysis, video_hash = chatbot.initialize_conversation(filepath)
                
                # Store video info in session
                session['video_path'] = filepath
                session['video_hash'] = video_hash
                
                return jsonify({
                    'success': True,
                    'video_hash': video_hash,
                    'initial_analysis': initial_analysis,
                    'gcp_processing': False,
                    'message': 'Video uploaded and analyzed successfully (manual JSON upload required for full features)'
                })
        
        return jsonify({'error': 'Invalid file type'}), 400
        
    except Exception as e:
        print(f"Error uploading video: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/chat', methods=['POST'])
def chat_with_video():
    """Handle chat messages with the uploaded video"""
    try:
        data = request.get_json()
        
        if not data or 'message' not in data:
            return jsonify({'error': 'No message provided'}), 400
        
        user_message = data['message']
        
        # Check if we have video session data
        if 'video_path' not in session or 'video_hash' not in session:
            return jsonify({'error': 'No video session found. Please upload a video first.'}), 400
        
        video_path = session['video_path']
        video_hash = session['video_hash']
        
        # Get response from chatbot
        response = chatbot.chat_with_video(video_path, user_message, video_hash)
        
        return jsonify({
            'success': True,
            'response': response
        })
        
    except Exception as e:
        import traceback
        print(f"Error in chat: {e}")
        print(f"Full traceback: {traceback.format_exc()}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/clear-session', methods=['POST'])
def clear_session():
    """Clear the current video session"""
    try:
        if 'video_hash' in session:
            video_hash = session['video_hash']
            chatbot.clear_video_session(video_hash)
            
            # Clear GCP processing status
            if video_hash in processing_status:
                del processing_status[video_hash]
        
        # Clean up uploaded file
        if 'video_path' in session:
            video_path = session['video_path']
            if os.path.exists(video_path):
                os.remove(video_path)
        
        # Clear session
        session.clear()
        
        return jsonify({
            'success': True,
            'message': 'Session cleared successfully'
        })
        
    except Exception as e:
        print(f"Error clearing session: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/gcp-processing-status', methods=['GET'])
def get_gcp_processing_status():
    """Get GCP processing status for current video"""
    try:
        if 'video_hash' not in session:
            return jsonify({'error': 'No active video session'}), 400
        
        video_hash = session['video_hash']
        
        if video_hash in processing_status:
            status_info = processing_status[video_hash]
            return jsonify({
                'success': True,
                'processing_status': status_info
            })
        else:
            return jsonify({
                'success': True,
                'processing_status': {'status': 'not_started'}
            })
        
    except Exception as e:
        print(f"Error getting GCP processing status: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/download-gcp-json', methods=['GET'])
def download_gcp_json():
    """Download the GCP-generated JSON analysis"""
    try:
        if 'video_hash' not in session:
            return jsonify({'error': 'No active video session'}), 400
        
        video_hash = session['video_hash']
        
        if video_hash not in processing_status:
            return jsonify({'error': 'No GCP processing found for this video'}), 404
        
        status_info = processing_status[video_hash]
        
        if status_info['status'] != 'completed':
            return jsonify({'error': f"Processing not completed. Status: {status_info['status']}"}), 400
        
        if 'local_json_path' not in status_info:
            return jsonify({'error': 'JSON file not available'}), 404
        
        json_path = status_info['local_json_path']
        
        if not os.path.exists(json_path):
            return jsonify({'error': 'JSON file not found on server'}), 404
        
        # Read and return JSON content
        with open(json_path, 'r', encoding='utf-8') as f:
            json_data = json.load(f)
        
        return jsonify({
            'success': True,
            'json_data': json_data,
            'gcs_uri': status_info.get('gcs_uri', ''),
            'output_uri': status_info.get('output_uri', '')
        })
        
    except Exception as e:
        print(f"Error downloading GCP JSON: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/load-gcp-json', methods=['POST'])
def load_gcp_json_to_frontend():
    """Load GCP-generated JSON into the frontend visualization"""
    try:
        if 'video_hash' not in session:
            return jsonify({'error': 'No active video session'}), 400
        
        video_hash = session['video_hash']
        
        if video_hash not in processing_status:
            return jsonify({'error': 'No GCP processing found for this video'}), 404
        
        status_info = processing_status[video_hash]
        
        if status_info['status'] != 'completed':
            return jsonify({'error': f"Processing not completed. Status: {status_info['status']}"}), 400
        
        if 'local_json_path' not in status_info:
            return jsonify({'error': 'JSON file not available'}), 404
        
        json_path = status_info['local_json_path']
        
        if not os.path.exists(json_path):
            return jsonify({'error': 'JSON file not found on server'}), 404
        
        # Store JSON file path in session instead of the data itself
        session['gcp_json_path'] = json_path
        
        return jsonify({
            'success': True,
            'message': 'GCP JSON data loaded successfully',
            'json_path': json_path
        })
        
    except Exception as e:
        print(f"Error loading GCP JSON: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/video-info', methods=['GET'])
def get_video_info():
    """Get information about the current video session"""
    try:
        if 'video_hash' not in session:
            return jsonify({'error': 'No active video session'}), 400
        
        video_hash = session['video_hash']
        video_info = chatbot.get_video_info(video_hash)
        
        # Add GCP processing status if available
        if video_hash in processing_status:
            video_info['gcp_processing'] = processing_status[video_hash]
        
        return jsonify({
            'success': True,
            'video_info': video_info
        })
        
    except Exception as e:
        print(f"Error getting video info: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/get-json-data', methods=['GET'])
def get_json_data():
    """Get JSON data from stored file path"""
    try:
        if 'video_hash' not in session:
            return jsonify({'error': 'No active video session'}), 400
        
        # Check for GCP JSON path first
        if 'gcp_json_path' in session:
            json_path = session['gcp_json_path']
            if os.path.exists(json_path):
                with open(json_path, 'r', encoding='utf-8') as f:
                    json_data = json.load(f)
                return jsonify({
                    'success': True,
                    'json_data': json_data,
                    'source': 'gcp'
                })
        
        # Check for manual JSON data
        if 'manual_json_data' in session:
            return jsonify({
                'success': True,
                'json_data': session['manual_json_data'],
                'source': 'manual'
            })
        
        return jsonify({'error': 'No JSON data available'}), 404
        
    except Exception as e:
        print(f"Error getting JSON data: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/manual-json-upload', methods=['POST'])
def manual_json_upload():
    """Handle manual JSON file upload (fallback when GCP is not available)"""
    try:
        if 'json_file' not in request.files:
            return jsonify({'error': 'No JSON file provided'}), 400
        
        file = request.files['json_file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if file and file.filename.lower().endswith('.json'):
            # Read JSON content
            json_content = file.read().decode('utf-8')
            json_data = json.loads(json_content)
            
            # Store in session for frontend access (smaller data should be fine)
            session['manual_json_data'] = json_data
            
            return jsonify({
                'success': True,
                'message': 'JSON file uploaded successfully'
            })
        
        return jsonify({'error': 'Invalid file type. Please upload a JSON file.'}), 400
        
    except json.JSONDecodeError as e:
        return jsonify({'error': f'Invalid JSON format: {str(e)}'}), 400
    except Exception as e:
        print(f"Error uploading JSON: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/<path:path>')
def static_files(path):
    return send_from_directory('.', path)

if __name__ == '__main__':
    app.run(debug=True, port=5000)