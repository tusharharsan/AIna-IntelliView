# 🎥 AIna - Automated GCP Video Intelligence Integration

This system now supports **automatic video processing** using Google Cloud Platform's Video Intelligence API. Upload a video and it will automatically:

1. ✅ Upload to GCP Storage bucket
2. ✅ Process with Video Intelligence API (object tracking, face detection, speech transcription, etc.)
3. ✅ Download the JSON results
4. ✅ Load them into the visualization system
5. ✅ Start the AI chatbot with full video analysis

## 🚀 Quick Setup

### Method 1: Automated Setup (Recommended)
```bash
python setup_gcp.py
```

### Method 2: Manual Setup

1. **Install dependencies:**
```bash
pip install -r requirements.txt
```

2. **Create `.env` file** (copy from `env_template.txt`):
```bash
# GCP Configuration
GCP_BUCKET_NAME=your-bucket-name
GCP_SERVICE_ACCOUNT_PATH=path/to/your/service-account.json

# Google AI Configuration (for chatbot)
GOOGLE_AI_API_KEY=your_google_ai_api_key_here

# Flask Configuration
FLASK_SECRET_KEY=your-secret-key-here
```

## 🔧 GCP Prerequisites

### 1. Create GCP Project & Enable APIs
```bash
# Enable required APIs
gcloud services enable videointelligence.googleapis.com
gcloud services enable storage.googleapis.com
```

### 2. Create Service Account
```bash
# Create service account
gcloud iam service-accounts create video-intelligence-sa \
    --description="Service account for video intelligence processing" \
    --display-name="Video Intelligence SA"

# Grant necessary permissions
gcloud projects add-iam-policy-binding YOUR_PROJECT_ID \
    --member="serviceAccount:video-intelligence-sa@YOUR_PROJECT_ID.iam.gserviceaccount.com" \
    --role="roles/storage.admin"

gcloud projects add-iam-policy-binding YOUR_PROJECT_ID \
    --member="serviceAccount:video-intelligence-sa@YOUR_PROJECT_ID.iam.gserviceaccount.com" \
    --role="roles/videointelligence.admin"

# Create and download key
gcloud iam service-accounts keys create service-account-key.json \
    --iam-account=video-intelligence-sa@YOUR_PROJECT_ID.iam.gserviceaccount.com
```

### 3. Create GCS Bucket
```bash
# Create bucket (must be globally unique)
gsutil mb gs://your-unique-bucket-name

# Set permissions (if needed)
gsutil iam ch serviceAccount:video-intelligence-sa@YOUR_PROJECT_ID.iam.gserviceaccount.com:objectAdmin gs://your-unique-bucket-name
```

## 🎯 How It Works

### Automatic Processing Flow:
1. **Upload Video** → Frontend uploads to Flask server
2. **GCP Upload** → Server uploads video to GCS bucket
3. **AI Processing** → Video Intelligence API processes video
4. **Download Results** → JSON results downloaded automatically
5. **Load Visualization** → Results loaded into frontend
6. **AI Chatbot Ready** → Full conversation capabilities enabled

### Manual Fallback:
If GCP processing fails or isn't configured, the system falls back to manual JSON upload (original behavior).

## 🚀 Usage

### Start the Server:
```bash
python server.py
```

### Open Browser:
```
http://localhost:5000
```

### Upload Video:
- Drag & drop or click to upload your video
- System automatically processes with GCP Video Intelligence
- Wait for processing to complete (usually 1-5 minutes depending on video length)
- All features become available automatically

## 🧪 Testing GCP Integration

### Test GCP Processing Separately:
```bash
python test_gcp_processing.py
```

### Test Individual Components:
```python
from gcp_video_processor import GCPVideoProcessor

# Initialize
processor = GCPVideoProcessor("your-bucket", "path/to/service-account.json")

# Process video
gcs_uri, output_uri, json_path = processor.process_video_complete("video.mp4")
```

## 📊 Supported Video Intelligence Features

The system automatically processes videos with these AI features:
- 🎯 **Object Tracking** - Track objects throughout the video
- 🏷️ **Label Detection** - Identify scenes, objects, and activities
- 🗣️ **Speech Transcription** - Convert speech to text with timestamps
- 👤 **Face Detection** - Detect and track faces
- 🚶 **Person Detection** - Detect and track people
- 📝 **Text Detection** - Extract text from video frames
- 🏢 **Logo Recognition** - Identify brand logos
- 🔞 **Explicit Content Detection** - Content safety analysis
- 🎬 **Shot Detection** - Identify scene changes

## 🔍 Troubleshooting

### Common Issues:

1. **"GCP credentials not found"**
   - Verify `.env` file exists and has correct paths
   - Check service account JSON file exists and is valid

2. **"Permission denied" errors**
   - Ensure service account has Storage Admin and Video Intelligence permissions
   - Check bucket permissions

3. **"Processing timeout"**
   - Large videos take longer (up to 30 minutes)
   - Check GCP quotas and limits

4. **"Bucket not found"**
   - Verify bucket name in `.env` file
   - Ensure bucket exists and is accessible

### Debug Mode:
```bash
FLASK_DEBUG=True python server.py
```

### Check Processing Status:
The frontend automatically polls processing status and shows:
- ⏳ Processing in progress
- ✅ Processing complete
- ❌ Processing failed

## 💡 Tips

1. **Video Size**: Optimal size is under 100MB for faster processing
2. **Formats**: MP4, MOV, AVI, WebM are well supported
3. **Duration**: Shorter videos (under 10 minutes) process faster
4. **Quality**: Higher quality videos provide better AI analysis results

## 🔒 Security Notes

- Keep your service account JSON file secure
- Don't commit `.env` file to version control
- Use IAM roles with minimal required permissions
- Consider using GCP Secret Manager for production

## 📞 Support

If you encounter issues:
1. Check the console output for error messages
2. Verify all prerequisites are met
3. Test with a small sample video first
4. Check GCP billing and quotas

---

## 🎉 Enjoy Automated Video Intelligence!

Your videos will now be automatically processed with Google Cloud's powerful AI capabilities, giving you instant access to:
- Intelligent video search
- Automated transcriptions
- Object and face tracking
- Content analysis
- AI-powered chatbot conversations

No more manual JSON uploads needed! 🚀

