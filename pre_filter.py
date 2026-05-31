import logging
import re
from html import unescape
import config

logger = logging.getLogger(__name__)

def clean_html(html_content):
    """Utility to clean HTML tags from RSS content."""
    if not html_content:
        return ""
    text = unescape(html_content)
    text = re.sub(r'<[^>]+>', ' ', text)
    text = re.sub(r'\s+', ' ', text)
    return text.strip()

def run_pre_filter(post):
    """
    Executes the 3-Layer Pre-Filter to aggressively drop noise posts.
    Returns:
        tuple: (passed_filter_bool, is_high_priority_bool)
    """
    title = post.get("title", "")
    content = clean_html(post.get("content", ""))
    author = post.get("author", "")
    
    # --- LAYER 1: RSS Noise Filter (Drop ~50%) ---
    # Skip if title < 20 characters
    if len(title) < 20:
        return False, False
        
    # Skip if title is ALL CAPS
    if title.isupper() and len(re.findall(r'[a-zA-Z]', title)) > 5:
        return False, False
        
    # Skip if author is AutoModerator or contains bot
    author_lower = author.lower()
    if author_lower == "automoderator" or "bot" in author_lower:
        return False, False
        
    # Skip if title contains noise keyword
    title_lower = title.lower()
    for noise_word in config.NOISE_KEYWORDS:
        if noise_word in title_lower:
            return False, False

    # --- LAYER 2: Marketing/Founder Keyword Gate (Drop ~30% more) ---
    combined_text = (title + " " + content).lower()
    
    has_gate_keyword = False
    for kw in config.GATE_KEYWORDS:
        # Check as a substring match for simplicity and phrase support
        if kw in combined_text:
            has_gate_keyword = True
            break
            
    if not has_gate_keyword:
        return False, False

    # --- LAYER 3: SaaS Priority Boost ---
    saas_matches = 0
    for kw in config.SAAS_BOOST_KEYWORDS:
        if kw in combined_text:
            saas_matches += 1
            if saas_matches >= 2:
                break
                
    is_high_priority = (saas_matches >= 2)
    
    return True, is_high_priority
