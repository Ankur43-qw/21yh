import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import logging
from datetime import datetime
import config

logger = logging.getLogger(__name__)

def send_smtp_email(subject, text_body, html_body):
    """Sends email using ssl starttls credentials from config."""
    if not config.EMAIL_SENDER or not config.EMAIL_PASSWORD or not config.EMAIL_RECIPIENT:
        logger.error("Email configurations are incomplete in the .env.")
        return False
        
    try:
        msg = MIMEMultipart('alternative')
        msg['Subject'] = subject
        msg['From'] = config.EMAIL_SENDER
        msg['To'] = config.EMAIL_RECIPIENT
        
        msg.attach(MIMEText(text_body, 'plain'))
        msg.attach(MIMEText(html_body, 'html'))
        
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(config.EMAIL_SENDER, config.EMAIL_PASSWORD)
        server.sendmail(config.EMAIL_SENDER, config.EMAIL_RECIPIENT, msg.as_string())
        server.quit()
        logger.info(f"Successfully sent Market Gap email digest to {config.EMAIL_RECIPIENT}")
        return True
    except Exception as e:
        logger.error(f"Failed to send Market Gap email digest: {e}")
        return False

def send_market_gap_digest(posts, analyzed_count, rising_clusters=None):
    """Composes and delivers the market gap opportunities digest."""
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # Calculate counts
    total_opps = len(posts)
    hot_leads = sum(1 for p in posts if p.get("score", 0) >= 80)
    saas_leads = sum(1 for p in posts if p.get("saas_relevance", 0) >= 8)
    
    subject = f"Market Gap Radar — {total_opps} Opportunities | {saas_leads} 🚀 SaaS Hot Leads"
    
    # 1. Build Plain Text Fallback
    text_body = f"""MARKET GAP RADAR — SCAN REPORT
Time: {now_str}
Subreddits Scanned: 250
Posts Analyzed by Gemini: {analyzed_count}
Hot Leads Found: {hot_leads}
🚀 SaaS Priority Leads: {saas_leads}
{"=" * 40}

🔥 TOP OPPORTUNITIES
"""
    if total_opps == 0:
        text_body += "\nNo valuable business opportunities were found in this scan cycle.\n"
    else:
        for idx, post in enumerate(posts, 1):
            badges = []
            if post.get("score", 0) >= 80:
                badges.append("HOT LEAD")
            if post.get("saas_relevance", 0) >= 8:
                badges.append("🚀 SAAS PRIORITY")
            badge_str = " | ".join(badges)
            
            text_body += f"""
#{idx} | SCORE: {post['score']}/100 {f'({badge_str})' if badge_str else ''} | r/{post['subreddit']}
Title: {post['title']}
Author: u/{post['author']}
Link: {post['link']}

PAIN SUMMARY: {post.get('pain_summary', '')}
CATEGORY: {post.get('category', 'other')}
URGENCY: {post.get('urgency', 1)}/10 | BUYING INTENT: {post.get('buying_intent', 1)}/10 | SAAS RELEVANCE: {post.get('saas_relevance', 1)}/10

OPPORTUNITY: {post.get('opportunity_note', '')}
OUTREACH ANGLE: {post.get('suggested_outreach_angle', '')}
{"-" * 40}"""

    if rising_clusters:
        text_body += f"\n\n📈 RISING THEMES / CLUSTERS DETECTED\n"
        text_body += "="*40 + "\n"
        for idx, cls in enumerate(rising_clusters, 1):
            text_body += f"Theme #{idx}: {cls['theme_name']} | Count: {cls['post_count']} | Keywords: {', '.join(cls['keywords'])} | Avg Score: {cls['avg_score']:.1f}\n"

    text_body += "\n\nNext scan in 1 hour.\nMarket Gap Radar by Veltis"

    # 2. Build HTML Version
    html_body = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <style>
            body {{
                font-family: 'Outfit', 'Inter', -apple-system, sans-serif;
                background-color: #0b0914; color: #e2e8f0; margin: 0; padding: 0;
            }}
            .container {{
                max-width: 650px; margin: 20px auto; background-color: #120e22;
                border-radius: 16px; overflow: hidden; border: 1px solid #231c3c;
                box-shadow: 0 10px 30px rgba(0, 0, 0, 0.5);
            }}
            .header {{
                background: linear-gradient(135deg, #4f46e5 0%, #06b6d4 100%);
                padding: 35px 25px; text-align: center; color: white;
            }}
            .header h1 {{ margin: 0; font-size: 25px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.5px; }}
            .header p {{ margin: 6px 0 0 0; font-size: 13px; opacity: 0.9; }}
            .stats-bar {{
                background-color: #1a1433; padding: 15px 20px; font-size: 13px;
                border-bottom: 1px solid #231c3c; display: table; width: 100%; box-sizing: border-box;
            }}
            .stats-item {{ display: table-cell; text-align: center; color: #cbd5e1; width: 25%; }}
            .stats-label {{
                font-weight: bold; color: #818cf8; text-transform: uppercase;
                font-size: 10px; letter-spacing: 0.5px; display: block; margin-bottom: 2px;
            }}
            .stats-value {{ font-size: 16px; font-weight: 800; color: white; }}
            .content {{ padding: 30px 25px; }}
            .card {{
                background-color: #17122b; border: 1px solid #281f4a; border-radius: 12px;
                margin-bottom: 25px; overflow: hidden; box-shadow: 0 4px 6px rgba(0,0,0,0.15);
            }}
            .card-header {{
                background-color: #1e173b; padding: 15px 20px; border-bottom: 1px solid #281f4a;
                display: table; width: 100%; box-sizing: border-box;
            }}
            .title-cell {{ display: table-cell; vertical-align: middle; }}
            .score-cell {{ display: table-cell; width: 90px; text-align: right; vertical-align: middle; }}
            .sub-badge {{
                background-color: #3b82f6; color: white; font-size: 10px; font-weight: bold;
                padding: 2px 6px; border-radius: 4px; text-transform: uppercase; display: inline-block; margin-bottom: 4px;
            }}
            .badge-hot {{
                background-color: #ef4444; color: white; font-size: 10px; font-weight: bold;
                padding: 2px 6px; border-radius: 4px; text-transform: uppercase; display: inline-block; margin-left: 5px;
            }}
            .badge-saas {{
                background-color: #10b981; color: white; font-size: 10px; font-weight: bold;
                padding: 2px 6px; border-radius: 4px; text-transform: uppercase; display: inline-block; margin-left: 5px;
            }}
            .post-title {{ margin: 0; font-size: 16px; font-weight: bold; color: white; line-height: 1.4; }}
            .score-num {{
                font-size: 20px; font-weight: 800; color: #a78bfa;
            }}
            .score-sub {{ font-size: 9px; text-transform: uppercase; color: #94a3b8; display: block; }}
            .card-body {{ padding: 20px; }}
            .meta {{ font-size: 12px; color: #94a3b8; margin-bottom: 15px; }}
            .section-label {{
                font-size: 11px; font-weight: bold; color: #a5b4fc; text-transform: uppercase;
                margin-bottom: 4px; display: block; letter-spacing: 0.5px;
            }}
            .value-text {{ font-size: 14px; color: #cbd5e1; line-height: 1.5; margin: 0 0 15px 0; }}
            .panel {{
                background-color: #0f0b20; border-left: 3px solid #6366f1; padding: 12px 15px;
                border-radius: 0 8px 8px 0; margin-bottom: 15px;
            }}
            .panel-text {{ font-size: 13px; line-height: 1.5; color: #a5b4fc; margin: 0; font-style: italic; }}
            .stats-table {{ display: table; width: 100%; margin-bottom: 15px; }}
            .stats-col {{ display: table-cell; width: 33.3%; font-size: 12px; color: #94a3b8; }}
            .stats-val {{ font-weight: bold; color: white; }}
            .btn-link {{
                display: inline-block; background: linear-gradient(135deg, #6366f1 0%, #4338ca 100%);
                color: white !important; text-decoration: none; padding: 8px 16px; border-radius: 6px;
                font-size: 12px; font-weight: bold; text-align: center; box-shadow: 0 3px 6px rgba(99, 102, 241, 0.2);
            }}
            .section-title {{
                font-size: 17px; font-weight: bold; color: white; border-bottom: 2px solid #6366f1;
                padding-bottom: 6px; margin-top: 35px; margin-bottom: 15px; text-transform: uppercase;
            }}
            .cluster-card {{
                background-color: #17112d; border: 1px solid #33245c; border-radius: 8px; padding: 15px; margin-bottom: 12px;
            }}
            .footer {{
                background-color: #07050d; padding: 20px; text-align: center;
                font-size: 11px; color: #64748b; border-top: 1px solid #231c3c;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>Market Gap Radar</h1>
                <p>Gemini Semantic Intelligence Platform</p>
            </div>
            
            <div class="stats-bar">
                <div class="stats-item">
                    <span class="stats-label">Scanned</span>
                    <span class="stats-value">250 Feeds</span>
                </div>
                <div class="stats-item">
                    <span class="stats-label">LLM Analyzed</span>
                    <span class="stats-value">{analyzed_count}</span>
                </div>
                <div class="stats-item">
                    <span class="stats-label">Hot Leads</span>
                    <span class="stats-value">{hot_leads}</span>
                </div>
                <div class="stats-item">
                    <span class="stats-label">🚀 SaaS Priority</span>
                    <span class="stats-value">{saas_leads}</span>
                </div>
            </div>
            
            <div class="content">
    """
    
    if total_opps == 0:
        html_body += """
                <div class="card" style="text-align: center; padding: 40px 20px; border: 1px dashed #6366f1;">
                    <div style="font-size: 16px; color: #f43f5e; font-weight: bold; margin-bottom: 6px;">No Opportunities Found</div>
                    <div style="color: #94a3b8; font-size: 13px;">No posts passed the pre-filters and scored higher than the threshold in this cycle.</div>
                </div>
        """
    else:
        for idx, post in enumerate(posts, 1):
            badges_html = ""
            if post.get("score", 0) >= 80:
                badges_html += '<span class="badge-hot">HOT LEAD</span>'
            if post.get("saas_relevance", 0) >= 8:
                badges_html += '<span class="badge-saas">🚀 SAAS PRIORITY</span>'
                
            html_body += f"""
                <div class="card">
                    <div class="card-header">
                        <div class="title-cell">
                            <span class="sub-badge">r/{post['subreddit']}</span>{badges_html}
                            <h2 class="post-title">#{idx} | {post['title']}</h2>
                        </div>
                        <div class="score-cell">
                            <span class="score-num">{post['score']:.1f}</span>
                            <span class="score-sub">GAP SCORE</span>
                        </div>
                    </div>
                    
                    <div class="card-body">
                        <div class="meta">
                            Submitted by u/{post['author']}
                        </div>
                        
                        <span class="section-label">Core Pain Summary</span>
                        <p class="value-text">"{post.get('pain_summary', '')}"</p>
                        
                        <div class="stats-table">
                            <div class="stats-col">Urgency: <span class="stats-val">{post.get('urgency', 1)}/10</span></div>
                            <div class="stats-col">Buying Intent: <span class="stats-val">{post.get('buying_intent', 1)}/10</span></div>
                            <div class="stats-col">SaaS Relevance: <span class="stats-val">{post.get('saas_relevance', 1)}/10</span></div>
                        </div>
                        
                        <div class="panel">
                            <span class="section-label" style="color:#818cf8; margin-bottom: 2px;">Market Opportunity Insight</span>
                            <p class="panel-text">"{post.get('opportunity_note', '')}"</p>
                        </div>
                        
                        <div style="margin-bottom: 20px;">
                            <span class="section-label" style="color:#34d399;">Outreach Direction</span>
                            <p class="value-text" style="margin-bottom: 0;">"{post.get('suggested_outreach_angle', '')}"</p>
                        </div>
                        
                        <a href="{post['link']}" class="btn-link" target="_blank">Analyze Lead on Reddit</a>
                    </div>
                </div>
            """
            
    if rising_clusters:
        html_body += """
                <div class="section-title">📈 Rising Themes Detected</div>
        """
        for idx, cls in enumerate(rising_clusters, 1):
            keywords_tags = "".join([f'<span style="background-color:#2a1c4d;color:#c084fc;font-size:10px;padding:2px 6px;border-radius:4px;margin-right:4px;">{kw}</span>' for kw in cls['keywords']])
            html_body += f"""
                <div class="cluster-card">
                    <div style="display:table;width:100%;">
                        <div style="display:table-cell;font-weight:bold;color:white;font-size:14px;">
                            Theme #{idx}: {cls['theme_name']}
                        </div>
                        <div style="display:table-cell;text-align:right;font-weight:bold;color:#10b981;font-size:13px;">
                            {cls['post_count']} Posts &bull; Avg Score: {cls['avg_score']:.1f}
                        </div>
                    </div>
                    <div style="margin-top: 8px;">
                        {keywords_tags}
                    </div>
                </div>
            """
            
    html_body += """
            </div>
            <div class="footer">
                Market Gap Radar &bull; Dynamic Opportunity Scanning
            </div>
        </div>
    </body>
    </html>
    """
    
    return send_smtp_email(subject, text_body, html_body)
