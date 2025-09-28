import re
from typing import List, Tuple

class HTMLTextCleaner:
    def __init__(self):
        # Compile regex patterns for better performance
        self.patterns = {
            # Remove malformed CSS class attributes (like text-blue-200 font-bold...)
            'malformed_classes': re.compile(r'\b(?:text-[\w\-]+|font-[\w\-]+|border-[\w\-/]+|bg-[\w\-]+|p[tb]?-\d+|m[tb]?-\d+)(?:\s+(?:text-[\w\-]+|font-[\w\-]+|border-[\w\-/]+|bg-[\w\-]+|p[tb]?-\d+|m[tb]?-\d+))*">'),
            
            # Remove any remaining HTML tags
            'html_tags': re.compile(r'<[^>]+>'),
            
            # Remove isolated CSS class names that might be left
            'isolated_classes': re.compile(r'\b(?:text-blue-\d+|font-bold|border-blue-\d+/\d+|pb-\d+)\b'),
            
            # Clean up multiple spaces and line breaks
            'multiple_spaces': re.compile(r'\s+'),
            'multiple_newlines': re.compile(r'\n\s*\n\s*\n+'),
            
            # Remove markdown-like formatting that might be corrupted
            'corrupted_markdown': re.compile(r'\*\*([^*]+)\*\*(?:\s*text-[\w\-]+[^>]*>)?'),
        }
    
    def clean_text(self, text: str) -> str:
        """Main cleaning function"""
        # Step 1: Remove malformed CSS class attributes
        cleaned = self.patterns['malformed_classes'].sub('', text)
        
        # Step 2: Remove any remaining HTML tags
        cleaned = self.patterns['html_tags'].sub('', cleaned)
        
        # Step 3: Remove isolated CSS class names
        cleaned = self.patterns['isolated_classes'].sub('', cleaned)
        
        # Step 4: Fix corrupted markdown (keep the content, remove the formatting)
        cleaned = self.patterns['corrupted_markdown'].sub(r'**\1**', cleaned)
        
        # Step 5: Clean up whitespace
        cleaned = self.patterns['multiple_spaces'].sub(' ', cleaned)
        cleaned = self.patterns['multiple_newlines'].sub('\n\n', cleaned)
        
        # Step 6: Remove leading/trailing whitespace from each line
        lines = [line.strip() for line in cleaned.split('\n')]
        cleaned = '\n'.join(line for line in lines if line)
        
        return cleaned.strip()
    
    def clean_with_regex_only(self, text: str) -> str:
        """Simple regex-only approach"""
        # Single comprehensive regex to remove malformed HTML/CSS
        pattern = r'(?:text-|font-|border-|bg-|p[tb]?-|m[tb]?-)[\w\-]+(?:/\d+)?(?:\s+(?:text-|font-|border-|bg-|p[tb]?-|m[tb]?-)[\w\-]+(?:/\d+)?)*"?>?'
        cleaned = re.sub(pattern, '', text)
        
        # Remove any remaining HTML tags
        cleaned = re.sub(r'<[^>]+>', '', cleaned)
        
        # Clean up whitespace
        cleaned = re.sub(r'\s+', ' ', cleaned)
        cleaned = re.sub(r'\n\s*\n+', '\n\n', cleaned)
        
        return cleaned.strip()
    
    def extract_clean_content(self, text: str) -> str:
        """Extract only the meaningful content"""
        # Remove everything that looks like CSS classes or HTML attributes
        patterns_to_remove = [
            r'text-[\w\-]+(?:\s+[\w\-]+)*"?>',  # CSS classes starting with text-
            r'font-[\w\-]+',                    # Font classes
            r'border-[\w\-]+(?:/\d+)?',         # Border classes
            r'p[tb]?-\d+',                     # Padding classes
            r'm[tb]?-\d+',                     # Margin classes
            r'<[^>]*>',                        # HTML tags
        ]
        
        cleaned = text
        for pattern in patterns_to_remove:
            cleaned = re.sub(pattern, '', cleaned)
        
        # Fix common issues
        cleaned = re.sub(r'\*\*\s*\*\*', '**', cleaned)  # Fix broken bold formatting
        cleaned = re.sub(r'\s+', ' ', cleaned)            # Multiple spaces
        cleaned = re.sub(r'\n\s*\n+', '\n\n', cleaned)   # Multiple newlines
        
        return cleaned.strip()

def quick_clean(text: str) -> str:
    """Quick one-liner function for simple cleaning"""
    # Remove CSS classes and HTML tags
    cleaned = re.sub(r'(?:text-|font-|border-|bg-|[pm][tb]?-)[\w\-]+(?:/\d+)?(?:\s+(?:text-|font-|border-|bg-|[pm][tb]?-)[\w\-]+(?:/\d+)?)*"?>?|<[^>]*>', '', text)
    # Clean whitespace
    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
    return cleaned

def clean_chatbot_response(response: str) -> str:
    """Simple function to clean chatbot responses"""
    # Remove malformed CSS classes and HTML
    cleaned = re.sub(r'(?:text-|font-|border-|bg-|[pm][tb]?-)[\w\-]+(?:/\d+)?(?:\s+(?:text-|font-|border-|bg-|[pm][tb]?-)[\w\-]+(?:/\d+)?)*"?>?', '', response)
    cleaned = re.sub(r'<[^>]*>', '', cleaned)
    
    # Fix broken markdown
    cleaned = re.sub(r'\*\*([^*]*)\*\*\s*text-[\w\-]+[^>]*>', r'**\1**', cleaned)
    
    # Clean whitespace
    cleaned = re.sub(r'\s+', ' ', cleaned)
    cleaned = re.sub(r'\n\s*\n+', '\n\n', cleaned)
    
    return cleaned.strip()
