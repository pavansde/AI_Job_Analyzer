import re
from typing import List

class SegmentationService:
    """
    Implements Bullet Segmentation Rules (Section 7.1).
    """
    @staticmethod
    def segment_bullets(text: str) -> List[str]:
        if not text:
            return []
            
        lines = text.split('\n')
        bullets = []
        
        # Regex for markers: starts with -, •, *, or digit+.
        # Captures the content after the marker (group 1)
        marker_pattern = re.compile(r'^\s*(?:[-•*]|\d+\.)\s*(.*)')
        
        found_bullets = False
        
        for line in lines:
            line_stripped = line.strip()
            if not line_stripped:
                continue
                
            match = marker_pattern.match(line_stripped)
            if match:
                content = match.group(1).strip()
                # Rule: Discard if <10 characters
                if len(content) >= 10:
                    bullets.append(content)
                    found_bullets = True
        
        # Fallback: If none found
        if not found_bullets:
            for line in lines:
                cleaned = line.strip()
                # Rule: Any line >20 characters treated as bullet
                if len(cleaned) > 20:
                    bullets.append(cleaned)
        
        # If still none, returns empty list (Rewrite disabled)
        return bullets
