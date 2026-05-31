import sqlite3
import time
import logging
from datetime import datetime
import config

logger = logging.getLogger(__name__)

def get_connection():
    """Establishes connection to SQLite database. Re-tries if database is locked."""
    retries = 5
    for attempt in range(retries):
        try:
            conn = sqlite3.connect(config.DATABASE_PATH, timeout=10.0)
            return conn
        except sqlite3.OperationalError as e:
            if "locked" in str(e).lower():
                logger.warning(f"Database locked. Attempt {attempt + 1}/{retries}. Retrying in 5 seconds...")
                time.sleep(5)
            else:
                raise e
    raise sqlite3.OperationalError("Could not connect to database after several attempts (Database Locked).")

def initialize():
    """Initializes the database schema and populates the 250-subreddit registry if empty."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        
        # 1. Subreddits registry table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS subreddits (
                name TEXT PRIMARY KEY,
                category TEXT,
                priority INTEGER,
                active BOOLEAN DEFAULT 1,
                avg_posts_per_scan INTEGER DEFAULT 0
            )
        """)
        
        # 2. Seen posts table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS seen_posts (
                post_url TEXT PRIMARY KEY,
                first_seen TEXT,
                last_seen TEXT,
                gemini_score REAL,
                emailed BOOLEAN DEFAULT 0
            )
        """)
        
        # 3. Themes / Clusters table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS clusters (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                theme_name TEXT,
                keywords TEXT,
                post_count INTEGER DEFAULT 1,
                last_active TEXT,
                avg_score REAL
            )
        """)
        
        # 4. Association table between posts and clusters
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS cluster_posts (
                post_url TEXT PRIMARY KEY,
                cluster_id INTEGER
            )
        """)
        
        conn.commit()
        
        # Populate subreddits registry if empty
        cursor.execute("SELECT COUNT(*) FROM subreddits")
        if cursor.fetchone()[0] == 0:
            logger.info("Subreddit registry is empty. Populating 250 curated subreddits...")
            for sub in config.SUBREDDIT_REGISTRY:
                cursor.execute(
                    """
                    INSERT INTO subreddits (name, category, priority, active, avg_posts_per_scan)
                    VALUES (?, ?, ?, 1, 0)
                    """,
                    (sub["name"], sub["category"], sub["priority"])
                )
            conn.commit()
            logger.info(f"Loaded {len(config.SUBREDDIT_REGISTRY)} subreddits successfully.")
            
    except Exception as e:
        logger.error(f"Error initializing database: {e}", exc_info=True)
        raise e
    finally:
        conn.close()

def get_active_subreddits():
    """Returns active subreddits from the registry."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT name, category, priority FROM subreddits WHERE active = 1")
        return [{"name": r[0], "category": r[1], "priority": r[2]} for r in cursor.fetchall()]
    except Exception as e:
        logger.error(f"Error getting active subreddits: {e}")
        return []
    finally:
        conn.close()

def is_seen(post_url):
    """Checks if a post has already been processed."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT 1 FROM seen_posts WHERE post_url = ?", (post_url,))
        return cursor.fetchone() is not None
    except Exception as e:
        logger.error(f"Error checking seen post: {e}")
        return False
    finally:
        conn.close()

def add_seen_post(post_url, score, emailed=False):
    """Inserts a new processed post into seen_posts."""
    conn = get_connection()
    now_str = datetime.utcnow().isoformat()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT OR REPLACE INTO seen_posts (post_url, first_seen, last_seen, gemini_score, emailed)
            VALUES (?, ?, ?, ?, ?)
            """,
            (post_url, now_str, now_str, score, 1 if emailed else 0)
        )
        conn.commit()
    except Exception as e:
        logger.error(f"Error saving seen post {post_url}: {e}")
    finally:
        conn.close()

def mark_as_emailed(post_url):
    """Flags a post as emailed."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("UPDATE seen_posts SET emailed = 1 WHERE post_url = ?", (post_url,))
        conn.commit()
    except Exception as e:
        logger.error(f"Error marking post as emailed: {e}")
    finally:
        conn.close()

def get_all_clusters():
    """Retrieves all active keyword clusters from the database."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id, theme_name, keywords, post_count, last_active, avg_score FROM clusters")
        return [
            {
                "id": r[0],
                "theme_name": r[1],
                "keywords": [kw.strip() for kw in r[2].split(",") if kw.strip()],
                "post_count": r[3],
                "last_active": r[4],
                "avg_score": r[5]
            } for r in cursor.fetchall()
        ]
    except Exception as e:
        logger.error(f"Error getting clusters: {e}")
        return []
    finally:
        conn.close()

def create_cluster(theme_name, keywords_list, initial_score):
    """Creates a new opportunity cluster."""
    conn = get_connection()
    now_str = datetime.utcnow().isoformat()
    kws_str = ",".join(keywords_list)
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO clusters (theme_name, keywords, post_count, last_active, avg_score)
            VALUES (?, ?, 1, ?, ?)
            """,
            (theme_name, kws_str, now_str, initial_score)
        )
        conn.commit()
        return cursor.lastrowid
    except Exception as e:
        logger.error(f"Error creating cluster: {e}")
        return None
    finally:
        conn.close()

def add_post_to_cluster(post_url, cluster_id, post_score):
    """Associates a post with a cluster, updating post counts and average scores."""
    conn = get_connection()
    now_str = datetime.utcnow().isoformat()
    try:
        cursor = conn.cursor()
        
        # Insert connection
        cursor.execute(
            "INSERT OR REPLACE INTO cluster_posts (post_url, cluster_id) VALUES (?, ?)",
            (post_url, cluster_id)
        )
        
        # Calculate new average score and count for cluster
        cursor.execute("SELECT post_count, avg_score FROM clusters WHERE id = ?", (cluster_id,))
        row = cursor.fetchone()
        if row:
            count, avg_score = row
            new_count = count + 1
            new_avg = ((avg_score * count) + post_score) / new_count
            cursor.execute(
                """
                UPDATE clusters 
                SET post_count = ?, last_active = ?, avg_score = ?
                WHERE id = ?
                """,
                (new_count, now_str, new_avg, cluster_id)
            )
            
        conn.commit()
    except Exception as e:
        logger.error(f"Error adding post to cluster: {e}")
    finally:
        conn.close()
