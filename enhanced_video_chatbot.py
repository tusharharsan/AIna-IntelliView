import json
import hashlib
import os
from google import genai
from google.genai import types
from typing import Dict, Optional, List
import time
from dotenv import load_dotenv
from html_text_cleaner import HTMLTextCleaner, clean_chatbot_response

# Load environment variables from .env file
load_dotenv()

class EnhancedVideoChatbot:
    def __init__(self):
        # Get API key from environment variables
        api_key = os.getenv("GOOGLE_AI_API_KEY") or os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError(
                "Google AI API key is required. Please set environment variable GOOGLE_AI_API_KEY or GEMINI_API_KEY\n"
                "Get your API key from: https://aistudio.google.com/app/apikey"
            )
        self.client = genai.Client(api_key=api_key)
        
        # Initialize HTML text cleaner
        self.html_cleaner = HTMLTextCleaner()
        
        # File management
        self.uploaded_files = {}  # video_hash -> uploaded_file
        self.file_status = {}     # Track file upload status
        
        # Caching system
        self.video_analysis_cache = {}  # video_hash -> initial analysis
        self.cache_file_path = "video_analysis_cache.json"
        
        # Conversation history
        self.conversation_history = {}  # video_hash -> conversation messages
        
        # Configuration
        self.max_file_size_mb = 20
        self.max_history_messages = 12  # Keep last 12 messages for context
        
        # Load existing cache
        self.load_cache()
    
    def load_cache(self):
        """Load cached video analyses from file"""
        if os.path.exists(self.cache_file_path):
            try:
                with open(self.cache_file_path, 'r', encoding='utf-8') as f:
                    self.video_analysis_cache = json.load(f)
                print(f"Loaded cache with {len(self.video_analysis_cache)} video analyses")
            except Exception as e:
                print(f"Error loading cache: {e}")
                self.video_analysis_cache = {}
    
    def save_cache(self):
        """Save video analyses to file"""
        try:
            with open(self.cache_file_path, 'w', encoding='utf-8') as f:
                json.dump(self.video_analysis_cache, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Error saving cache: {e}")
    
    def get_video_hash(self, video_path: str) -> str:
        """Generate hash of video file for caching"""
        hash_sha256 = hashlib.sha256()
        with open(video_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_sha256.update(chunk)
        return hash_sha256.hexdigest()
    
    def get_file_size_mb(self, video_path: str) -> float:
        """Get file size in MB"""
        return os.path.getsize(video_path) / (1024 * 1024)
    
    def upload_video_with_fallback(self, video_path: str):
        """Upload video with appropriate method based on file size"""
        video_hash = self.get_video_hash(video_path)
        file_size_mb = self.get_file_size_mb(video_path)
        
        print(f"Video size: {file_size_mb:.2f} MB")
        
        # Check if already uploaded
        if video_hash in self.uploaded_files:
            print("Using previously uploaded video file...")
            return self.uploaded_files[video_hash], video_hash
        
        try:
            if file_size_mb <= self.max_file_size_mb:
                print("Uploading video using file upload method...")
                # Method 1: File upload (for videos <= 20MB)
                uploaded_file = self.client.files.upload(path=video_path)
                print(f"Video uploaded successfully with ID: {uploaded_file.name}")
                
                # Wait for file to become ACTIVE
                print("Waiting for file to become active...")
                max_wait_time = 60  # 60 seconds max wait
                wait_time = 0
                while wait_time < max_wait_time:
                    file_info = self.client.files.get(name=uploaded_file.name)
                    if file_info.state == "ACTIVE":
                        print("File is now active and ready for processing")
                        break
                    elif file_info.state == "FAILED":
                        raise Exception(f"File upload failed with state: {file_info.state}")
                    
                    print(f"File state: {file_info.state}, waiting...")
                    time.sleep(2)
                    wait_time += 2
                
                if wait_time >= max_wait_time:
                    raise Exception("File did not become active within timeout period")
                
            else:
                print("Using inline data method for large video...")
                # Method 2: Inline data (fallback for larger files, though limited)
                with open(video_path, 'rb') as f:
                    video_bytes = f.read()
                
                # Create a pseudo file object for consistency
                uploaded_file = types.Blob(data=video_bytes, mime_type='video/mp4')
                print("Video loaded as inline data")
            
            # Cache the uploaded file reference
            self.uploaded_files[video_hash] = uploaded_file
            self.file_status[video_hash] = {
                'size_mb': file_size_mb,
                'upload_method': 'file_upload' if file_size_mb <= self.max_file_size_mb else 'inline_data',
                'upload_time': time.time()
            }
            
            return uploaded_file, video_hash
            
        except Exception as e:
            print(f"Error uploading video: {e}")
            if file_size_mb > self.max_file_size_mb:
                print("Large file upload failed. Consider compressing the video or splitting it into smaller segments.")
            raise
    
    def get_initial_analysis(self, video_path: str, video_hash: str, uploaded_file) -> str:
        """Get comprehensive initial analysis of video (cached)"""
        
        # Check if analysis is cached
        if video_hash in self.video_analysis_cache:
            print("Using cached video analysis...")
            return self.video_analysis_cache[video_hash]
        
        print("Generating initial video analysis...")
        
        try:
            # Determine content format based on upload method
            if self.file_status[video_hash]['upload_method'] == 'file_upload':
                # Use uploaded file reference
                contents = [uploaded_file, """IMPORTANT: Use ONLY plain text and simple markdown (**bold**, *italic*). NO HTML tags, NO CSS classes, NO < > characters.

Provide a comprehensive analysis of this video including:
                
**Content Summary:**
- Main topic and purpose of the video
- Key points and themes discussed
                
**Visual Elements:**
- Important scenes, locations, or visual content
- People, objects, or activities shown
                
**Audio/Dialogue:**
- Key conversations, narration, or audio content
- Important quotes or statements
                
**Timeline & Structure:**
- How the video is organized
- Key moments or transitions
                
**Context & Details:**
- Background information shown or mentioned
- Technical details, data, or specific information
                
This analysis will be used to answer detailed follow-up questions about the video.

CRITICAL: Use only plain text and simple markdown formatting. NO HTML or CSS."""]
            else:
                # Use inline data
                contents = types.Content(
                    parts=[
                        types.Part(inline_data=uploaded_file),
                            types.Part(text="""IMPORTANT: Use ONLY plain text and simple markdown (**bold**, *italic*). NO HTML tags, NO CSS classes, NO < > characters.

Provide a comprehensive analysis of this video including:
                
**Content Summary:**
- Main topic and purpose of the video
- Key points and themes discussed
                
**Visual Elements:**
- Important scenes, locations, or visual content
- People, objects, or activities shown
                
**Audio/Dialogue:**
- Key conversations, narration, or audio content
- Important quotes or statements
                
**Timeline & Structure:**
- How the video is organized
- Key moments or transitions
                
**Context & Details:**
- Background information shown or mentioned
- Technical details, data, or specific information
                
This analysis will be used to answer detailed follow-up questions about the video.

CRITICAL: Use only plain text and simple markdown formatting. NO HTML or CSS.""")
                    ]
                )
            
            # Generate analysis with retry logic for file state issues
            max_retries = 3
            retry_delay = 10  # seconds
            
            for attempt in range(max_retries):
                try:
                    response = self.client.models.generate_content(
                        model="gemini-2.5-flash",
                        contents=contents
                    )
                    
                    analysis = response.text
                    
                    # Clean the analysis text
                    analysis = self.html_cleaner.clean_text(analysis)
                    
                    # Cache the cleaned analysis
                    self.video_analysis_cache[video_hash] = analysis
                    self.save_cache()
                    
                    print("Initial analysis completed, cleaned, and cached.")
                    return analysis
                    
                except Exception as retry_error:
                    error_msg = str(retry_error)
                    if "not in an ACTIVE state" in error_msg and attempt < max_retries - 1:
                        print(f"File not active yet, retrying in {retry_delay} seconds... (attempt {attempt + 1}/{max_retries})")
                        time.sleep(retry_delay)
                        continue
                    else:
                        raise retry_error
            
        except Exception as e:
            error_msg = str(e)
            print(f"Error generating initial analysis: {e}")
            
            # Provide more helpful error messages
            if "not in an ACTIVE state" in error_msg:
                return "Video uploaded successfully, but it's still being processed by the system. Please wait a moment and try asking questions about the video."
            elif "FAILED_PRECONDITION" in error_msg:
                return "There was an issue processing the video file. You can still upload a JSON analysis file manually for full functionality."
            else:
                return f"Error analyzing video: {error_msg}. You can upload a JSON analysis file manually for full functionality."
    
    def initialize_conversation(self, video_path: str) -> tuple[str, str]:
        """Initialize conversation with a video"""
        
        # Upload video and get hash
        uploaded_file, video_hash = self.upload_video_with_fallback(video_path)
        
        # Get initial analysis (cached if available)
        initial_analysis = self.get_initial_analysis(video_path, video_hash, uploaded_file)
        
        # Initialize conversation history
        if video_hash not in self.conversation_history:
            self.conversation_history[video_hash] = []
        
        # Add initial analysis to conversation history
        self.conversation_history[video_hash].append({
            "role": "assistant",
            "content": f"Video loaded and analyzed. Here's what I found:\n\n{initial_analysis}",
            "timestamp": time.time(),
            "type": "initial_analysis"
        })
        
        return initial_analysis, video_hash
    
    def build_conversation_context(self, video_hash: str, max_messages: int = None) -> str:
        """Build conversation context from recent history"""
        if video_hash not in self.conversation_history:
            return ""
        
        if max_messages is None:
            max_messages = self.max_history_messages
        
        # Get recent messages
        recent_messages = self.conversation_history[video_hash][-max_messages:]
        
        context_parts = []
        for msg in recent_messages:
            if msg['type'] == 'initial_analysis':
                context_parts.append(f"[Initial Analysis]: {msg['content'][:500]}...")
            else:
                role = msg['role'].title()
                content = msg['content'][:300] + "..." if len(msg['content']) > 300 else msg['content']
                context_parts.append(f"{role}: {content}")
        
        return "\n\n".join(context_parts)
    
    def chat_with_video(self, video_path: str, user_query: str, video_hash: str = None) -> str:
        """Chat with video using hybrid approach (file reference + cached analysis + conversation history)"""
        
        # Initialize if needed
        if video_hash is None:
            _, video_hash = self.initialize_conversation(video_path)
        
        # Add user query to conversation history
        self.conversation_history[video_hash].append({
            "role": "user", 
            "content": user_query,
            "timestamp": time.time(),
            "type": "user_query"
        })
        
        # Build conversation context
        conversation_context = self.build_conversation_context(video_hash, 8)  # Last 8 messages
        
        # Get cached analysis for context
        cached_analysis = self.video_analysis_cache.get(video_hash, "No cached analysis available")
        
        try:
            # Method 1: Use cached analysis primarily (fastest)
            if len(user_query) < 100 and any(word in user_query.lower() for word in 
                   ['summary', 'about', 'main', 'key points', 'overview', 'what is']):
                
                # For simple questions, use cached analysis
                prompt = f"""IMPORTANT: Respond using ONLY plain text and simple markdown (**bold**, *italic*). NO HTML tags, NO CSS classes, NO < > characters.

Based on this video analysis:

{cached_analysis}

Recent conversation:
{conversation_context}

User question: {user_query}

Please provide a helpful response based on the video analysis and conversation history.

CRITICAL FORMATTING RULES:
- NEVER use HTML tags like <div>, <span>, <p>, etc.
- NEVER use CSS classes like text-blue-200, font-bold, etc.
- NEVER use any < > characters or HTML-like syntax
- Use ONLY simple markdown: **bold** and *italic*
- Use plain text for everything else
- If you need to emphasize something, use **bold** or *italic* ONLY
- For timestamps, use this exact JSON format:
  {{
    "timestamps": [
      {{"time": "MM:SS", "description": "What happens at this time"}}
    ]
  }}
- Write in plain English with simple formatting
- NO HTML, NO CSS, NO TAGS - ONLY PLAIN TEXT AND SIMPLE MARKDOWN"""
                
                response = self.client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=prompt
                )
                
                answer = response.text
                
                # Clean the response
                answer = self.html_cleaner.clean_text(answer)
                
            else:
                # Method 2: Use file reference for detailed/specific questions
                uploaded_file = self.uploaded_files[video_hash]
                
                if self.file_status[video_hash]['upload_method'] == 'file_upload':
                    # Use uploaded file reference
                    contents = [uploaded_file, f"""IMPORTANT: Respond using ONLY plain text and simple markdown (**bold**, *italic*). NO HTML tags, NO CSS classes, NO < > characters.

Previous video analysis:
{cached_analysis}

Recent conversation:
{conversation_context}

Current question: {user_query}

Please answer the question using both the video content and the conversation context. Be specific and detailed.

CRITICAL FORMATTING RULES:
- NEVER use HTML tags like <div>, <span>, <p>, etc.
- NEVER use CSS classes like text-blue-200, font-bold, etc.
- NEVER use any < > characters or HTML-like syntax
- Use ONLY simple markdown: **bold** and *italic*
- Use plain text for everything else
- If you need to emphasize something, use **bold** or *italic* ONLY
- For timestamps, use this exact JSON format:
  {{
    "timestamps": [
      {{"time": "MM:SS", "description": "What happens at this time"}}
    ]
  }}
- Write in plain English with simple formatting
- NO HTML, NO CSS, NO TAGS - ONLY PLAIN TEXT AND SIMPLE MARKDOWN
- When asked about timing or "when does X happen", always include timestamp information in the JSON format above"""]
                else:
                    # Use inline data
                    contents = types.Content(
                        parts=[
                            types.Part(inline_data=uploaded_file),
                            types.Part(text=f"""IMPORTANT: Respond using ONLY plain text and simple markdown (**bold**, *italic*). NO HTML tags, NO CSS classes, NO < > characters.

Previous video analysis:
{cached_analysis}

Recent conversation:
{conversation_context}

Current question: {user_query}

Please answer the question using both the video content and the conversation context. Be specific and detailed.

CRITICAL FORMATTING RULES:
- NEVER use HTML tags like <div>, <span>, <p>, etc.
- NEVER use CSS classes like text-blue-200, font-bold, etc.
- NEVER use any < > characters or HTML-like syntax
- Use ONLY simple markdown: **bold** and *italic*
- Use plain text for everything else
- If you need to emphasize something, use **bold** or *italic* ONLY
- For timestamps, use this exact JSON format:
  {{
    "timestamps": [
      {{"time": "MM:SS", "description": "What happens at this time"}}
    ]
  }}
- Write in plain English with simple formatting
- NO HTML, NO CSS, NO TAGS - ONLY PLAIN TEXT AND SIMPLE MARKDOWN
- When asked about timing or "when does X happen", always include timestamp information in the JSON format above""")
                        ]
                    )
                
                response = self.client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=contents
                )
                
                answer = response.text
                
                # Clean the response
                answer = self.html_cleaner.clean_text(answer)
            
            # Add response to conversation history
            self.conversation_history[video_hash].append({
                "role": "assistant",
                "content": answer,
                "timestamp": time.time(),
                "type": "response"
            })
            
            # Trim conversation history if too long
            if len(self.conversation_history[video_hash]) > self.max_history_messages * 2:
                # Keep initial analysis and recent messages
                initial_msgs = [msg for msg in self.conversation_history[video_hash] if msg['type'] == 'initial_analysis']
                recent_msgs = self.conversation_history[video_hash][-self.max_history_messages:]
                self.conversation_history[video_hash] = initial_msgs + recent_msgs
            
            return answer
            
        except Exception as e:
            import traceback
            error_msg = f"Error processing query: {str(e)}"
            print(f"Exception in chat_with_video: {error_msg}")
            print(f"Full traceback: {traceback.format_exc()}")
            print(f"Video hash: {video_hash}")
            print(f"User query: {user_query}")
            
            # Add error to history
            try:
                self.conversation_history[video_hash].append({
                    "role": "assistant",
                    "content": error_msg,
                    "timestamp": time.time(),
                    "type": "error"
                })
            except Exception as hist_error:
                print(f"Error adding to history: {hist_error}")
            
            return error_msg
    
    def get_video_info(self, video_hash: str) -> Dict:
        """Get information about uploaded video"""
        if video_hash in self.file_status:
            status = self.file_status[video_hash].copy()
            status['has_cached_analysis'] = video_hash in self.video_analysis_cache
            status['conversation_length'] = len(self.conversation_history.get(video_hash, []))
            return status
        return {}
    
    def clear_video_session(self, video_hash: str):
        """Clear specific video session data"""
        if video_hash in self.conversation_history:
            del self.conversation_history[video_hash]
        if video_hash in self.uploaded_files:
            del self.uploaded_files[video_hash]
        if video_hash in self.file_status:
            del self.file_status[video_hash]
        print(f"Cleared session data for video: {video_hash[:8]}...")


def main():
    """Example usage of the enhanced video chatbot"""
    chatbot = EnhancedVideoChatbot()
    
    print("🎥 Enhanced Video Chatbot")
    print("=" * 40)
    print("Features:")
    print("✓ File management (uploads once, reuses)")
    print("✓ Smart caching (analysis cached)")
    print("✓ Conversation history")
    print("✓ Handles videos <20MB and >20MB")
    print("✓ Hybrid query processing")
    print()
    
    video_path = input("Enter video file path: ").strip().strip('"')
    
    if not os.path.exists(video_path):
        print("❌ Video file not found!")
        return
    
    try:
        # Initialize conversation
        print("\n🔄 Initializing video conversation...")
        initial_analysis, video_hash = chatbot.initialize_conversation(video_path)
        
        # Show video info
        video_info = chatbot.get_video_info(video_hash)
        print(f"\n📊 Video Info:")
        print(f"   Size: {video_info['size_mb']:.2f} MB")
        print(f"   Upload Method: {video_info['upload_method']}")
        print(f"   Cached Analysis: {'✓' if video_info['has_cached_analysis'] else '✗'}")
        
        # Show initial analysis (truncated)
        print(f"\n📝 Initial Analysis:")
        preview = initial_analysis[:300] + "..." if len(initial_analysis) > 300 else initial_analysis
        print(preview)
        
        print(f"\n💬 Chat started! (Video hash: {video_hash[:8]}...)")
        print("Type 'quit' to exit, 'info' for video info, 'clear' to clear history")
        print("-" * 50)
        
        # Chat loop
        while True:
            user_input = input("\n🤔 Your question: ").strip()
            
            if user_input.lower() == 'quit':
                break
            elif user_input.lower() == 'info':
                info = chatbot.get_video_info(video_hash)
                print(f"\n📊 Current Session Info:")
                for key, value in info.items():
                    print(f"   {key}: {value}")
                continue
            elif user_input.lower() == 'clear':
                chatbot.clear_video_session(video_hash)
                print("🗑️ Session history cleared!")
                continue
            elif not user_input:
                continue
            
            print("\n🤖 Processing...")
            response = chatbot.chat_with_video(video_path, user_input, video_hash)
            print(f"\n🤖 Bot: {response}")
    
    except Exception as e:
        print(f"❌ Error: {str(e)}")
    
    print("\n👋 Thanks for using Enhanced Video Chatbot!")


if __name__ == "__main__":
    main()
