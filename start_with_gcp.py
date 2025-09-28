#!/usr/bin/env python3
"""
Enhanced startup script with GCP status checking
"""

import os
import sys
from pathlib import Path

def check_requirements():
    """Check if all requirements are met"""
    print("🔍 Checking system requirements...")
    
    # Check if .env exists
    if not Path(".env").exists():
        print("❌ .env file not found!")
        print("   Run: python setup_gcp.py")
        return False
    
    # Check if required packages are installed
    try:
        import flask
        import google.cloud.storage
        import google.cloud.videointelligence
        import google.genai
        from dotenv import load_dotenv
        print("✅ All required packages installed")
    except ImportError as e:
        print(f"❌ Missing package: {e}")
        print("   Run: pip install -r requirements.txt")
        return False
    
    # Load and check environment variables
    load_dotenv()
    
    bucket_name = os.getenv('GCP_BUCKET_NAME')
    service_account_path = os.getenv('GCP_SERVICE_ACCOUNT_PATH')
    google_ai_key = os.getenv('GOOGLE_AI_API_KEY')
    
    if not google_ai_key:
        print("⚠️  GOOGLE_AI_API_KEY not set - chatbot may not work")
    
    if not bucket_name or not service_account_path:
        print("⚠️  GCP configuration incomplete - will use manual JSON upload")
        return True  # Still allow startup
    
    if not os.path.exists(service_account_path):
        print(f"⚠️  Service account file not found: {service_account_path}")
        print("   Will use manual JSON upload mode")
        return True  # Still allow startup
    
    print(f"✅ GCP configured with bucket: {bucket_name}")
    return True

def start_server():
    """Start the server with proper configuration"""
    print("\n🚀 Starting AIna Video Intelligence Server...")
    print("=" * 50)
    
    try:
        # Import and run server
        from server import app
        
        print("🌐 Server starting on http://localhost:5000")
        print("\n📋 Features available:")
        print("   • Automatic GCP video processing")
        print("   • AI-powered video chatbot")
        print("   • Interactive video analysis")
        print("   • Manual JSON upload fallback")
        print("\n⏹️  Press Ctrl+C to stop the server")
        print("=" * 50)
        
        app.run(
            host='0.0.0.0',
            port=5000,
            debug=os.getenv('FLASK_DEBUG', 'False').lower() == 'true'
        )
        
    except KeyboardInterrupt:
        print("\n\n👋 Server stopped by user")
    except Exception as e:
        print(f"\n❌ Error starting server: {e}")
        sys.exit(1)

def main():
    """Main function"""
    print("🎥 AIna - Video Intelligence with GCP Integration")
    print("=" * 50)
    
    if not check_requirements():
        print("\n❌ Requirements not met. Please fix the issues above.")
        sys.exit(1)
    
    start_server()

if __name__ == "__main__":
    main()

