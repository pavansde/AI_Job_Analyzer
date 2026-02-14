import re

class NormalizationService:
    """
    Implements the Text Normalization Standard (Section 3).
    Applied to both resumes and jobs before hashing.
    """
    
    @staticmethod
    def normalize(text: str) -> str:
        if not text:
            return ""
        
        # 1. Convert to lowercase
        text = text.lower()
        
        # 2. Replace newline sequences with single newline
        # Handling \r\n, \r, \n repeated
        text = re.sub(r'[\r\n]+', '\n', text)
        
        # 3. Remove non-printable characters
        # Keep printable and newlines
        text = ''.join(c for c in text if c.isprintable() or c == '\n')
        
        # 4. Replace multiple spaces with single space
        # This handles tabs and multiple spaces converting them to single space
        text = re.sub(r'[ \t]+', ' ', text)
        
        # 5. Trim leading/trailing whitespace
        text = text.strip()
        
        return text
