import google.generativeai as genai
import json
import logging
import time
import config
from pre_filter import clean_html

logger = logging.getLogger(__name__)

# Lazy initialization of the Gemini model
_model = None

def get_model():
    """Initializes and returns the generative model, utilizing the lazy pattern."""
    global _model
    if _model is None:
        if not config.GEMINI_API_KEY:
            logger.error("GEMINI_API_KEY is not configured in the environment variables.")
            raise ValueError("GEMINI_API_KEY is missing.")
            
        logger.info("Initializing Google Generative AI client...")
        genai.configure(api_key=config.GEMINI_API_KEY)
        _model = genai.GenerativeModel(config.GEMINI_MODEL)
    return _model

def clean_json_markdown(text):
    """Cleans markdown JSON code block formatting if returned by the model."""
    text = text.strip()
    if text.startswith("```json"):
        text = text[7:]
    elif text.startswith("```"):
        text = text[3:]
    if text.endswith("```"):
        text = text[:-3]
    return text.strip()

def analyze_batch(batch_posts):
    """
    Sends a batch of up to 15 posts to Gemini for semantic analysis.
    Returns:
        list: A list of dicts with semantic intelligence keys, or empty list on failure.
    """
    if not batch_posts:
        return []
        
    model = get_model()
    
    # 1. Compile prompt text
    posts_data = ""
    for idx, post in enumerate(batch_posts):
        content_excerpt = clean_html(post.get("content", ""))[:600]
        posts_data += f"[Post {idx}: r/{post['subreddit']} | Title: {post['title']} | Content: {content_excerpt}]\n"
        
    prompt = f"""You are a market intelligence analyst specializing in B2B SaaS and startup ecosystems. Analyze these {len(batch_posts)} Reddit posts and identify which represent genuine business pain points, marketing problems, or service opportunities.

For EACH post, return a JSON object with:
{{
  "post_index": 0,
  "is_valuable": true/false,
  "pain_summary": "1-sentence core problem",
  "category": "customer acquisition/lead generation/retention/pricing/product validation/SEO/content marketing/sales/founder frustration/marketing automation/conversion/other",
  "urgency": 1-10,
  "buying_intent": 1-10,
  "saas_relevance": 1-10,
  "solution_fit": 1-10,
  "opportunity_note": "1-sentence business opportunity insight",
  "suggested_outreach_angle": "1-sentence personalized outreach hook"
}}

Rules:
- is_valuable = false for: memes, vague rants, already-solved problems, pure self-promotion
- saas_relevance = 10 if the post is from a SaaS founder with 0-5 customers
- buying_intent = high (8-10) if they mention spending money, hiring, or frustration with current tools
- urgency = high (8-10) if they mention deadlines, runway, or "need this month"
- suggested_outreach_angle must reference their specific pain, never generic

Posts to analyze:
{posts_data}

Return ONLY a valid JSON array. No markdown, no explanation.
"""

    # 2. Run API call with retry once on error
    for attempt in range(2):
        try:
            logger.info(f"Sending batch of {len(batch_posts)} posts to Gemini API (Attempt {attempt + 1})...")
            
            # Configure response to guarantee JSON structure
            generation_config = {
                "temperature": 0.1,
                "max_output_tokens": 8192,
                "response_mime_type": "application/json"
            }
            
            response = model.generate_content(prompt, generation_config=generation_config)
            
            # Clean and parse JSON response
            cleaned_text = clean_json_markdown(response.text)
            parsed_response = json.loads(cleaned_text)
            
            if isinstance(parsed_response, list):
                logger.info("Successfully analyzed batch.")
                return parsed_response
            else:
                logger.error(f"Gemini did not return a JSON array list: {cleaned_text[:200]}")
                
        except Exception as e:
            logger.error(f"Error calling Gemini API on attempt {attempt + 1}: {e}")
            if attempt == 0:
                time.sleep(2) # brief sleep before retry
                
    return []

def process_all_batches(posts):
    """
    Splits all candidate posts into batches of 15 and processes them.
    Returns:
        list: Scored/analyzed posts list.
    """
    analyzed_posts = []
    
    # Chunk posts in lists of 15
    chunk_size = 15
    batches = [posts[i:i + chunk_size] for i in range(0, len(posts), chunk_size)]
    
    logger.info(f"Splitting {len(posts)} candidates into {len(batches)} batches of 15...")
    
    for batch_idx, batch in enumerate(batches):
        batch_results = analyze_batch(batch)
        
        # Match results back to posts by post_index
        for result in batch_results:
            try:
                post_idx = result.get("post_index")
                if post_idx is not None and 0 <= post_idx < len(batch):
                    post = batch[post_idx].copy()
                    
                    # Merge Gemini semantic analysis findings
                    post["is_valuable"] = result.get("is_valuable", False)
                    post["pain_summary"] = result.get("pain_summary", "")
                    post["category"] = result.get("category", "other")
                    post["urgency"] = int(result.get("urgency", 1))
                    post["buying_intent"] = int(result.get("buying_intent", 1))
                    post["saas_relevance"] = int(result.get("saas_relevance", 1))
                    post["solution_fit"] = int(result.get("solution_fit", 1))
                    post["opportunity_note"] = result.get("opportunity_note", "")
                    post["suggested_outreach_angle"] = result.get("suggested_outreach_angle", "")
                    
                    if post["is_valuable"]:
                        analyzed_posts.append(post)
            except Exception as e:
                logger.error(f"Error mapping Gemini batch result: {e}")
                continue
                
    logger.info(f"Processed all batches. Found {len(analyzed_posts)} valuable opportunities out of {len(posts)} candidates.")
    return analyzed_posts
