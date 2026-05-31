import logging

logger = logging.getLogger(__name__)

def calculate_market_gap_score(post):
    """
    Calculates the SaaS-Weighted Final Opportunity Score (0-100) based on Gemini analysis.
    Returns:
        tuple: (final_score, is_hot_lead, is_saas_priority)
    """
    # 1. Base Score (solution_fit mapped to 0-100)
    solution_fit = post.get("solution_fit", 1) # 1-10
    base_score = float(solution_fit * 10)
    
    # 2. Multipliers
    saas_relevance = post.get("saas_relevance", 1) # 1-10
    buying_intent = post.get("buying_intent", 1) # 1-10
    urgency = post.get("urgency", 1) # 1-10
    category = post.get("category", "other").lower().strip()
    
    multiplier = 1.0
    
    # SaaS Relevance 50% boost
    if saas_relevance >= 8:
        multiplier *= 1.5
        
    # Buying Intent 30% boost
    if buying_intent >= 8:
        multiplier *= 1.3
        
    # Urgency 20% boost
    if urgency >= 8:
        multiplier *= 1.2
        
    # Category modifiers
    if category in ["customer acquisition", "lead generation"]:
        multiplier *= 1.1
    elif category == "tool discovery":
        multiplier *= 0.8
    elif category == "general discussion":
        multiplier *= 0.6
        
    # Compute Final Score
    final_score = base_score * multiplier
    
    # Round to 1 decimal place and clamp between 0 and 100
    final_score = max(0.0, min(100.0, round(final_score, 1)))
    
    is_hot_lead = (final_score >= 80.0)
    is_saas_priority = (saas_relevance >= 8)
    
    logger.debug(
        f"Scoring post: '{post['title'][:30]}...' | Base: {base_score} | "
        f"Multiplier: {multiplier:.2f} | Final: {final_score} | "
        f"Hot: {is_hot_lead} | SaaS Pri: {is_saas_priority}"
    )
    
    return final_score, is_hot_lead, is_saas_priority
