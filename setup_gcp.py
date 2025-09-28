#!/usr/bin/env python3
"""
Setup script for GCP Video Intelligence integration
"""

import os
import sys
import json
import subprocess
from pathlib import Path

def check_python_version():
    """Check if Python version is compatible"""
    if sys.version_info < (3, 8):
        print("❌ Python 3.8 or higher is required")
        return False
    print(f"✅ Python {sys.version.split()[0]} detected")
    return True

def install_requirements():
    """Install required packages"""
    print("\n📦 Installing required packages...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✅ All packages installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install packages: {e}")
        return False

def create_env_file():
    """Create .env file from template"""
    env_template_path = Path("env_template.txt")
    env_path = Path(".env")
    
    if env_path.exists():
        print("⚠️  .env file already exists. Skipping creation.")
        return True
    
    if not env_template_path.exists():
        print("❌ env_template.txt not found")
        return False
    
    try:
        # Read template
        with open(env_template_path, 'r') as f:
            template_content = f.read()
        
        print("\n🔧 Setting up environment configuration...")
        
        # Get user inputs
        bucket_name = input("Enter your GCP bucket name (default: objectdetection2234): ").strip()
        if not bucket_name:
            bucket_name = "objectdetection2234"
        
        service_account_path = input("Enter path to your GCP service account JSON file: ").strip()
        
        google_ai_key = input("Enter your Google AI API key (for chatbot): ").strip()
        
        flask_secret = input("Enter Flask secret key (press Enter for default): ").strip()
        if not flask_secret:
            flask_secret = "your-secret-key-change-in-production"
        
        # Replace placeholders
        env_content = template_content.replace("objectdetection2234", bucket_name)
        env_content = env_content.replace("path/to/your/service-account.json", service_account_path)
        env_content = env_content.replace("your_google_ai_api_key_here", google_ai_key)
        env_content = env_content.replace("your-secret-key-here", flask_secret)
        
        # Write .env file
        with open(env_path, 'w') as f:
            f.write(env_content)
        
        print("✅ .env file created successfully")
        return True
        
    except Exception as e:
        print(f"❌ Failed to create .env file: {e}")
        return False

def verify_gcp_setup():
    """Verify GCP setup"""
    print("\n🔍 Verifying GCP setup...")
    
    env_path = Path(".env")
    if not env_path.exists():
        print("❌ .env file not found")
        return False
    
    # Load environment variables
    from dotenv import load_dotenv
    load_dotenv()
    
    bucket_name = os.getenv('GCP_BUCKET_NAME')
    service_account_path = os.getenv('GCP_SERVICE_ACCOUNT_PATH')
    
    if not bucket_name:
        print("❌ GCP_BUCKET_NAME not set in .env")
        return False
    
    if not service_account_path:
        print("❌ GCP_SERVICE_ACCOUNT_PATH not set in .env")
        return False
    
    if not os.path.exists(service_account_path):
        print(f"❌ Service account file not found: {service_account_path}")
        return False
    
    # Verify service account JSON format
    try:
        with open(service_account_path, 'r') as f:
            service_account_data = json.load(f)
        
        required_fields = ['type', 'project_id', 'private_key_id', 'private_key', 'client_email']
        missing_fields = [field for field in required_fields if field not in service_account_data]
        
        if missing_fields:
            print(f"❌ Service account JSON missing fields: {missing_fields}")
            return False
        
        print(f"✅ Service account file valid: {service_account_data.get('client_email', 'N/A')}")
        
    except json.JSONDecodeError:
        print("❌ Service account file is not valid JSON")
        return False
    except Exception as e:
        print(f"❌ Error reading service account file: {e}")
        return False
    
    # Test GCP connection
    try:
        print("🧪 Testing GCP connection...")
        from gcp_video_processor import GCPVideoProcessor
        
        processor = GCPVideoProcessor(bucket_name, service_account_path)
        print("✅ GCP connection successful")
        return True
        
    except Exception as e:
        print(f"❌ GCP connection failed: {e}")
        print("   Make sure your service account has the following permissions:")
        print("   - Storage Admin (or Storage Object Admin)")
        print("   - Video Intelligence API User")
        return False

def create_sample_script():
    """Create a sample script for testing"""
    sample_script = '''#!/usr/bin/env python3
"""
Sample script to test GCP Video Intelligence processing
"""

import os
from gcp_video_processor import GCPVideoProcessor
from dotenv import load_dotenv

def main():
    # Load environment variables
    load_dotenv()
    
    bucket_name = os.getenv('GCP_BUCKET_NAME')
    service_account_path = os.getenv('GCP_SERVICE_ACCOUNT_PATH')
    
    # Initialize processor
    processor = GCPVideoProcessor(bucket_name, service_account_path)
    
    # Get video path from user
    video_path = input("Enter path to your video file: ").strip().strip('"')
    
    if not os.path.exists(video_path):
        print("❌ Video file not found!")
        return
    
    try:
        print("🚀 Starting video processing...")
        gcs_uri, output_uri, local_json_path = processor.process_video_complete(
            video_path, 
            wait_for_completion=True
        )
        
        print("\\n" + "="*50)
        print("✅ PROCESSING COMPLETE!")
        print(f"Input video: {gcs_uri}")
        print(f"Results: {output_uri}")
        print(f"Local JSON: {local_json_path}")
        print("="*50)
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()
'''
    
    try:
        with open("test_gcp_processing.py", "w") as f:
            f.write(sample_script)
        print("✅ Sample test script created: test_gcp_processing.py")
        return True
    except Exception as e:
        print(f"❌ Failed to create sample script: {e}")
        return False

def main():
    """Main setup function"""
    print("🎥 GCP Video Intelligence Setup")
    print("=" * 40)
    
    # Check Python version
    if not check_python_version():
        sys.exit(1)
    
    # Install requirements
    if not install_requirements():
        sys.exit(1)
    
    # Create .env file
    if not create_env_file():
        print("⚠️  Please create .env file manually using env_template.txt")
    
    # Verify GCP setup
    if verify_gcp_setup():
        print("\n🎉 Setup completed successfully!")
        print("\n📋 Next steps:")
        print("1. Run: python server.py")
        print("2. Open: http://localhost:5000")
        print("3. Upload a video to test automatic processing")
        print("\n🧪 To test GCP processing separately:")
        print("   python test_gcp_processing.py")
    else:
        print("\n⚠️  Setup completed with warnings.")
        print("   Please fix GCP configuration issues above.")
        print("   The system will fall back to manual JSON upload.")
    
    # Create sample script
    create_sample_script()

if __name__ == "__main__":
    main()

