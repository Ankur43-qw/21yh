import logging
import sys
import time
from datetime import datetime
import xml.etree.ElementTree as ET
import requests
import schedule
import config
import database
import pre_filter
import gemini_client
import scorer
import clustering
import emailer

# Setup Logging
log_formatter = logging.Formatter('%(asctime)s - %(name)s - [%(levelname)s] - %(message)s')

# File handler
file_handler = logging.FileHandler(config.LOG_PATH, encoding='utf-8')
file_handler.setFormatter(log_formatter)
file_handler.setLevel(logging.INFO)

# Console handler
console_handler = logging.StreamHandler(sys.stdout)
console_handler.setFormatter(log_formatter)
console_handler.setLevel(logging.INFO)

logging.basicConfig(
    level=logging.INFO,
    handlers=[file_handler, console_handler]
)

logger = logging.getLogger("MarketGapRadar")

def fetch_subreddit_rss(subreddit_name):
    """Fetches a subreddit's RSS feed with custom User-Agent and handles 429 retries."""
    url = f"https://www.reddit.com/r/{subreddit_name}/new/.rss"
    headers = {"User-Agent": config.USER_AGENT}
    try:
        response = requests.get(url, headers=headers, timeout=config.REQUEST_TIMEOUT_SECONDS)
        
        # 429 Rate Limit Recovery
        if response.status_code == 429:
            logger.warning(f"Reddit returned 429 (Rate Limited) for r/{subreddit_name}. Waiting 60s to retry...")
            time.sleep(60)
            response = requests.get(url, headers=headers, timeout=config.REQUEST_TIMEOUT_SECONDS)
            
        if response.status_code == 429:
            return None, True
            
        response.raise_for_status()
        return response.text, False
    except Exception as e:
        logger.error(f"Failed to fetch feed for r/{subreddit_name}: {e}")
        is_429 = False
        if isinstance(e, requests.exceptions.HTTPError) and e.response is not None:
            if e.response.status_code == 429:
                is_429 = True
        elif "429" in str(e):
            is_429 = True
        return None, is_429

def parse_subreddit_rss(xml_string, subreddit_name):
    """Parses Atom XML strings and returns parsed post objects."""
    posts = []
    ns = {'atom': 'http://www.w3.org/2005/Atom'}
    try:
        root = ET.fromstring(xml_string)
        entries = root.findall('atom:entry', ns) or root.findall('.//entry') or root.findall('.//item')
        
        for entry in entries:
            try:
                # 1. Title
                title_el = entry.find('atom:title', ns) or entry.find('title')
                title = title_el.text if title_el is not None else ""
                
                # 2. Link
                link_el = entry.find('atom:link', ns) or entry.find('link')
                link = ""
                if link_el is not None:
                    link = link_el.attrib.get('href', '') or link_el.text or ""
                    
                # 3. Updated
                updated_el = entry.find('atom:updated', ns) or entry.find('updated') or entry.find('pubDate')
                updated = updated_el.text if updated_el is not None else datetime.utcnow().isoformat()
                
                # 4. Author
                author_name = "anonymous"
                author_el = entry.find('atom:author', ns) or entry.find('author')
                if author_el is not None:
                    name_el = author_el.find('atom:name', ns) or author_el.find('name')
                    author_name = name_el.text if name_el is not None else author_el.text or "anonymous"
                
                if author_name.startswith("/u/"):
                    author_name = author_name[3:]
                elif author_name.startswith("u/"):
                    author_name = author_name[2:]
                    
                # 5. Content
                content_el = entry.find('atom:content', ns) or entry.find('content') or entry.find('description')
                content = content_el.text if content_el is not None else ""
                
                posts.append({
                    "title": title.strip() if title else "No Title",
                    "link": link.strip(),
                    "updated": updated.strip(),
                    "author": author_name.strip(),
                    "content": content.strip() if content else "",
                    "subreddit": subreddit_name
                })
            except Exception as entry_err:
                logger.error(f"Error parsing entry in r/{subreddit_name}: {entry_err}")
                continue
    except Exception as e:
        logger.error(f"Error parsing RSS content for r/{subreddit_name}: {e}")
        
    return posts

def run_scan_cycle():
    """Runs a complete Market Gap Radar scan cycle over all 250 subreddits."""
    logger.info("="*60)
    logger.info("Starting Market Gap Radar scan cycle...")
    logger.info("="*60)
    
    # 1. Retrieve subreddits registry
    subreddits = database.get_active_subreddits()
    if not subreddits:
        logger.error("No active subreddits found in database registry. Skipping scan.")
        return
        
    logger.info(f"Loaded {len(subreddits)} active subreddits to scan.")
    
    raw_posts_collected = 0
    candidate_posts = []
    
    # 2. Scrape subreddits with rate limiting
    rate_limited = False
    for idx, sub in enumerate(subreddits):
        sub_name = sub["name"]
        
        if rate_limited:
            continue
            
        if idx > 0:
            time.sleep(config.DELAY_BETWEEN_FEEDS_SECONDS)
            
        xml_text, is_429 = fetch_subreddit_rss(sub_name)
        if is_429:
            logger.warning("Persistent Rate Limit (429) hit. Skipping remaining feeds in this cycle to avoid long hangs.")
            rate_limited = True
            continue
            
        if not xml_text:
            continue
            
        posts = parse_subreddit_rss(xml_text, sub_name)
        raw_posts_collected += len(posts)
        
        # 3. Apply 3-Layer Pre-Filter
        for post in posts:
            url = post["link"]
            
            # Skip if already processed in database
            if database.is_seen(url):
                continue
                
            passed, is_high_priority = pre_filter.run_pre_filter(post)
            if passed:
                post["high_priority"] = is_high_priority
                candidate_posts.append(post)
                
    logger.info(f"Fetch phase complete. Total posts fetched: {raw_posts_collected}")
    logger.info(f"Noise Filter complete. Kept {len(candidate_posts)} candidate posts (Dropped: {raw_posts_collected - len(candidate_posts)} posts).")
    
    if not candidate_posts:
        logger.info("No candidates passed the pre-filters. Sending empty digest.")
        emailer.send_market_gap_digest([], 0)
        return
        
    # 4. Process candidates in batches of 15 using Gemini API
    analyzed_posts = gemini_client.process_all_batches(candidate_posts)
    
    # 5. Score and Cluster valuable opportunities
    final_leads = []
    for post in analyzed_posts:
        url = post["link"]
        pain_summary = post.get("pain_summary", "")
        
        # Score post using SaaS-weighted logic
        score, is_hot, is_saas = scorer.calculate_market_gap_score(post)
        post["score"] = score
        post["is_hot"] = is_hot
        post["is_saas_priority"] = is_saas
        
        # Register in database seen posts
        database.add_seen_post(url, score, emailed=False)
        
        # Perform local clustering
        clustering.cluster_post(url, pain_summary, score)
        
        # Only keep posts scoring higher than configured threshold
        if score >= config.MIN_GEMINI_SCORE:
            final_leads.append(post)
            
    # 6. Sort by final opportunity score descending
    final_leads.sort(key=lambda x: x["score"], reverse=True)
    top_leads = final_leads[:config.MAX_POSTS_PER_EMAIL]
    
    logger.info(f"Opportunities compiled. Found {len(final_leads)} leads >= {config.MIN_GEMINI_SCORE}. Emailing top {len(top_leads)}.")
    
    # 7. Query rising clusters
    all_clusters = database.get_all_clusters()
    rising_clusters = []
    for cls in all_clusters:
        # Theme count >= 5 OR avg_score > 75
        if cls["post_count"] >= 5 or cls["avg_score"] > 75:
            # Query posts associated with this cluster
            conn = database.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT post_url FROM cluster_posts WHERE cluster_id = ?", (cls["id"],))
            post_urls = [r[0] for r in cursor.fetchall()]
            conn.close()
            
            # Check if any post in the cluster was found in the current scan cycle
            scanned_urls = set(p["link"] for p in top_leads)
            if scanned_urls.intersection(set(post_urls)):
                rising_clusters.append(cls)
                
    # 8. Send HTML Email Digest
    email_sent = emailer.send_market_gap_digest(top_leads, len(analyzed_posts), rising_clusters)
    
    # 9. Mark emailed leads to prevent duplicates
    if email_sent and len(top_leads) > 0:
        for post in top_leads:
            database.mark_as_emailed(post["link"])
            
    logger.info("Market Gap Radar scan cycle completed successfully.")

def main():
    logger.info("Initializing Market Gap Radar - Gemini Edition...")
    
    # Initialize database schemas and population
    try:
        database.initialize()
    except Exception as e:
        logger.critical(f"Failed to initialize database: {e}. Exiting.")
        sys.exit(1)
        
    # Send test email digest immediately on startup
    logger.info("Running initial test scan immediately on startup...")
    run_scan_cycle()
    
    # Setup hourly scheduler
    logger.info(f"Scheduling scan jobs to run every {config.SCHEDULE_INTERVAL_HOURS} hour(s).")
    schedule.every(config.SCHEDULE_INTERVAL_HOURS).hours.do(run_scan_cycle)
    
    # Scheduler Loop
    while True:
        try:
            schedule.run_pending()
        except KeyboardInterrupt:
            logger.info("Scheduler stopped by user request. Exiting.")
            break
        except Exception as e:
            logger.error(f"Error in scheduler execution loop: {e}")
            
        time.sleep(10)

if __name__ == "__main__":
    main()
