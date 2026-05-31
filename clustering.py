import re
import logging
import database

logger = logging.getLogger(__name__)

STOP_WORDS = {
    "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for", "with", "by", 
    "of", "about", "is", "are", "was", "were", "from", "that", "this", "it", "how", "why", 
    "what", "their", "our", "your", "my", "me", "i", "you", "we", "he", "she", "they", "them", 
    "him", "her", "his", "can", "will", "would", "should", "could", "have", "has", "had", 
    "do", "does", "did", "not", "no", "yes", "so", "up", "down", "out", "off", "into", "over", 
    "under", "again", "further", "then", "once", "here", "there", "when", "where", "all", 
    "any", "both", "each", "few", "more", "most", "other", "some", "such", "own", "same", 
    "than", "too", "very", "s", "t", "just", "now", "only", "also", "get", "got", "make", 
    "made", "build", "built", "work", "worked", "finding", "help", "need", "struggling", 
    "problem", "issue", "leads", "customers", "sales", "revenue", "startup", "saas", "client", 
    "clients", "people", "product", "tool"
}

def extract_keywords(text):
    """Extracts up to 3 unique keywords from a text string, filtering out stop words."""
    if not text:
        return []
    # Clean text (remove punctuation, lowercase)
    cleaned = re.sub(r'[^\w\s]', '', text.lower())
    words = cleaned.split()
    
    unique_keywords = []
    for w in words:
        if w not in STOP_WORDS and len(w) > 2:
            if w not in unique_keywords:
                unique_keywords.append(w)
                if len(unique_keywords) == 3:
                    break
                    
    # Fill with generic placeholders if we don't have 3
    fallbacks = ["marketing", "growth", "opportunity"]
    for fb in fallbacks:
        if len(unique_keywords) == 3:
            break
        if fb not in unique_keywords:
            unique_keywords.append(fb)
            
    return unique_keywords

def cluster_post(post_url, pain_summary, score):
    """
    Groups a post into a cluster based on keyword overlaps.
    Updates existing cluster or creates a new one.
    """
    if not pain_summary:
        return
        
    # 1. Extract 3 keywords from the post summary
    post_keywords = extract_keywords(pain_summary)
    
    # 2. Retrieve all active clusters
    clusters = database.get_all_clusters()
    
    matched_cluster_id = None
    
    # 3. Check for intersection of 2+ keywords
    for cluster in clusters:
        cluster_kws = cluster["keywords"]
        # Find intersection
        overlap = set(post_keywords).intersection(set(cluster_kws))
        if len(overlap) >= 2:
            matched_cluster_id = cluster["id"]
            logger.info(f"Matched post to cluster #{matched_cluster_id} ('{cluster['theme_name']}') on overlap: {list(overlap)}")
            database.add_post_to_cluster(post_url, matched_cluster_id, score)
            break
            
    # 4. If no overlap, create a new cluster
    if matched_cluster_id is None:
        # Construct a nice theme name
        theme_words = [kw.capitalize() for kw in post_keywords[:2]]
        theme_name = f"Struggles with {' & '.join(theme_words)}"
        
        new_cluster_id = database.create_cluster(theme_name, post_keywords, score)
        if new_cluster_id:
            logger.info(f"Created new cluster #{new_cluster_id} ('{theme_name}') for keywords: {post_keywords}")
            database.add_post_to_cluster(post_url, new_cluster_id, score)
