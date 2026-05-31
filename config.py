import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Project Paths
BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = os.getenv("DATABASE_PATH", "./market_gap.db")
LOG_PATH = os.getenv("LOG_PATH", "./logs/radar.log")

# Ensure logs directory exists
log_dir = Path(LOG_PATH).parent
log_dir.mkdir(parents=True, exist_ok=True)

# Email Settings
EMAIL_SENDER = os.getenv("EMAIL_SENDER")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD")
EMAIL_RECIPIENT = os.getenv("EMAIL_RECIPIENT")

# Gemini API Credentials
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = "gemini-1.5-flash"

# Scanner configurations
SCHEDULE_INTERVAL_HOURS = int(os.getenv("SCHEDULE_INTERVAL_HOURS", "1"))
MIN_GEMINI_SCORE = float(os.getenv("MIN_GEMINI_SCORE", "50"))
MAX_POSTS_PER_EMAIL = int(os.getenv("MAX_POSTS_PER_EMAIL", "15"))

# Request settings
USER_AGENT = "MarketGapRadar/1.0 (personal project)"
REQUEST_TIMEOUT_SECONDS = 10
DELAY_BETWEEN_FEEDS_SECONDS = 1

# Subreddit Priority Categories
TIER_1_SAAS = [
    "SaaS", "startups", "entrepreneur", "IndieFounders", "SideProject",
    "SaaStr", "growmybusiness", "smallbusiness", "bootstrapped",
    "solopreneur", "microsaas", "SaaS_founders", "SaaS_Sales",
    "revenue", "churn", "retention", "pricing", "gtm",
    "productledgrowth", "CustomerSuccess", "sales",
    "coldemail", "leadgeneration", "B2BMarketing",
    "startup_resources", "EntrepreneurRideAlong",
    "juststart", "beermoney", "passive_income",
    "freelance", "forhire", "slavelabour",
    "webdev", "web_design", "Wordpress", "Shopify",
    "ecommerce", "dropship", "FulfillmentByAmazon",
    "NoCode", "webflow", "framer", "bubble",
    "artificial", "MachineLearning", "OpenAI", "ChatGPT",
    "LocalLLaMA", "AI_SaaS", "ai_tools", "indiehackers"
]

TIER_2_MARKETING = [
    "marketing", "digital_marketing", "socialmedia", "SEO",
    "content_marketing", "PPC", "FacebookAds", "GoogleAds",
    "growthhacking", "ConversionRate", "analytics",
    "productmanagement", "TwitterMarketing", "LinkedIn",
    "TikTokMarketing", "YouTubeMarketing", "InstagramMarketing",
    "RedditMarketing", "QuoraMarketing",
    "influencermarketing", "affiliate_marketing",
    "EmailMarketing", "newsletters", "substack",
    "ContentCreation", "copywriting", "DirectResponse",
    "PaidTraffic", "MediaBuying", "AdOps",
    "ProgrammaticAdvertising", "VideoMarketing", "WebinarMarketing",
    "PodcastMarketing", "AudioMarketing",
    "CommunityBuilding", "DiscordMarketing",
    "WordOfMouth", "ReferralMarketing",
    "ViralMarketing", "GrowthLoops",
    "ProductHunt", "Launch", "ShowHN",
    "HackerNews", "IndieHackerNews",
    "startup_launches", "launched",
    "MVP", "product_validation", "ideavalidation",
    "customer_discovery", "CustomerDevelopment", "LeanStartup"
]

TIER_3_EXECUTION = [
    "agile", "scrum", "kanban", "projectmanagement",
    "asana", "trello", "Notion", "Airtable",
    "Zapier", "automation", "Make", "n8n",
    "CRM", "HubSpot", "Salesforce",
    "Marketo", "Mailchimp", "Klaviyo",
    "ActiveCampaign", "ConvertKit",
    "SendGrid", "Postmark", "EmailDeliverability",
    "LandingPage", "Unbounce", "Instapage",
    "Webflow", "Carrd", "Ghost",
    "ShopifyApps", "ShopifyThemes",
    "WordPressPlugins", "WooCommerce",
    "Etsy", "EtsySellers", "handmade",
    "AmazonFBA", "AmazonSeller", "FBA_OG",
    "eBay", "eBaySellers", "mercari",
    "Poshmark", "Depop", "ThredUp",
    "DTC", "CPG", "ConsumerProducts",
    "BrandBuilding", "BrandStrategy",
    "Positioning", "Messaging", "Storytelling",
    "VisualMarketing", "DesignSystems",
    "Canva", "Figma", "AdobeIllustrator"
]

TIER_4_SALES = [
    "SalesDevelopment", "BDR", "SDR",
    "AE", "AccountExecutive", "AccountManager",
    "CustomerSuccessManager", "CSM",
    "Implementation", "ProfessionalServices",
    "Consulting", "AgencyLife", "DigitalAgency",
    "MarketingAgency", "SEAgency", "PPCAgency",
    "SocialMediaAgency", "ContentAgency",
    "InfluencerAgency", "PRagency", "PublicRelations",
    "MediaRelations", "PressReleases",
    "ThoughtLeadership", "ExecutiveBranding",
    "PersonalBranding", "LinkedInBranding",
    "TwitterBranding", "PersonalWebsite",
    "Portfolio", "Resume", "JobSearch",
    "CareerAdvice", "CareerChange",
    "FreelanceToAgency", "AgencyToProduct",
    "ProductToAgency", "ConsultingToProduct",
    "SolopreneurToTeam", "HiringFirstEmployee",
    "RemoteHiring", "OffshoreTeam",
    "VirtualAssistant", "VA", "Fiverr",
    "Upwork", "Toptal", "Gunio",
    "Contra", "Braintrust"
]

TIER_5_TECHNICAL = [
    "reactjs", "nextjs", "python", "node",
    "devops", "cloud", "aws", "vercel",
    "RemoteWork", "digitalnomad", "workonline",
    "DistributedTeams", "AsyncWork",
    "TimeZoneManagement", "MeetingCulture",
    "NoMeetings", "Standup", "Retrospectives",
    "OneOnOne", "Feedback", "PerformanceReviews",
    "OKRs", "KPIs", "Metrics",
    "NorthStarMetric", "AARRR", "PirateMetrics",
    "GrowthAccounting", "UnitEconomics",
    "LTV", "CAC", "PaybackPeriod",
    "Experimentation", "FeatureFlags",
    "LaunchDarkly", "Optimizely",
    "VWO", "ABTasty", "Convert",
    "Omniconvert", "Wingify", "Instapage",
    "Unbounce", "Leadpages", "Landingi",
    "ClickFunnels", "Kartra", "Kajabi",
    "Teachable", "Thinkific", "Podia",
    "Gumroad", "LemonSqueezy", "Paddle",
    "Stripe", "Chargebee", "Recurly",
    "Chargify", "Baremetrics", "ChartMogul",
    "ProfitWell", "Maxio", "SaaSmetrics",
    "FinancialModeling", "StartupFinance",
    "Accounting", "Bookkeeping", "QuickBooks",
    "Xero", "Wave", "FreshBooks"
]

# Generate Subreddit registry (Total: 250 Curated feeds)
SUBREDDIT_REGISTRY = []

# Deduplicate as we build registry
seen_subs = set()

for s in TIER_1_SAAS:
    if s.lower() not in seen_subs:
        SUBREDDIT_REGISTRY.append({"name": s, "category": "SaaS & Startup Core", "priority": 1})
        seen_subs.add(s.lower())

for s in TIER_2_MARKETING:
    if s.lower() not in seen_subs:
        SUBREDDIT_REGISTRY.append({"name": s, "category": "Marketing & Growth", "priority": 1})
        seen_subs.add(s.lower())

for s in TIER_3_EXECUTION:
    if s.lower() not in seen_subs:
        SUBREDDIT_REGISTRY.append({"name": s, "category": "Execution & Tools", "priority": 2})
        seen_subs.add(s.lower())

for s in TIER_4_SALES:
    if s.lower() not in seen_subs:
        SUBREDDIT_REGISTRY.append({"name": s, "category": "Sales & Outreach", "priority": 2})
        seen_subs.add(s.lower())

for s in TIER_5_TECHNICAL:
    if s.lower() not in seen_subs:
        SUBREDDIT_REGISTRY.append({"name": s, "category": "Technical & AI", "priority": 3})
        seen_subs.add(s.lower())

# Filter Layer 1: Noise filter keywords
NOISE_KEYWORDS = [
    "meme", "joke", "funny", "lol", "haha", "shitpost",
    "poll", "survey", "vote", "meta", "announcement", "megathread",
    "weekly", "daily", "thread", "roundup", "recap",
    "moderator", "bot", "automod", "faq", "wiki",
    "rules", "guidelines", "discord", "telegram", "whatsapp"
]

# Filter Layer 2: Marketing/Founder keyword gate list
GATE_KEYWORDS = [
    "marketing", "growth", "acquisition", "lead", "conversion",
    "traffic", "seo", "content", "ads", "advertising", "campaign",
    "funnel", "pipeline", "outreach", "email", "newsletter",
    "social media", "viral", "organic", "paid", "cac", "ltv",
    "retention", "churn", "onboarding", "activation", "referral",
    "affiliate", "influencer", "partnership", "channel", "distribution",
    "launch", "promote", "promotion", "brand", "positioning",
    "messaging", "copy", "landing page", "website", "traffic",
    "visitor", "signup", "registration", "demo", "trial",
    "freemium", "pricing", "packaging", "upsell", "cross-sell",
    "expansion", "nrr", "mrr", "arr", "revenue", "sales",
    "sdr", "bdr", "ae", "discovery", "closing",
    "forecast", "quota", "commission", "enablement",
    "territory", "account", "prospect", "opportunity",
    "stage", "velocity", "win rate",
    "close rate", "cycle time", "touch", "touchpoint",
    "engagement", "interaction", "response", "reply",
    "follow-up", "nurture", "drip", "sequence",
    "cadence", "personalization", "customization",
    "segmentation", "targeting", "persona", "icp",
    "ideal customer", "buyer", "decision maker",
    "stakeholder", "champion", "economic buyer",
    "user", "customer", "client", "consumer",
    "audience", "community", "follower", "subscriber",
    "founder", "startup", "saas", "bootstrapped",
    "indie hacker", "solopreneur", "side project",
    "pre-revenue", "pre-launch", "mvp",
    "product-market fit", "pmf", "traction",
    "scale", "funding", "runway",
    "burn rate", "cash flow", "profit",
    "0 customers", "no signups", "launched to crickets",
    "first client", "first customer", "how to get first",
    "marketing not working", "stuck at 0", "not getting users",
    "need clients", "pre revenue", "distribution problem",
    "marketing is hard", "building is easy marketing is hard",
    "can't get customers", "struggling to get", "no traction",
    "launched last week", "just launched"
]

# Filter Layer 3: SaaS priority keywords
SAAS_BOOST_KEYWORDS = [
    "saas", "subscription", "recurring", "mrr", "arr",
    "churn", "retention", "ltv", "cac", "api",
    "integration", "webhook", "dashboard", "onboarding",
    "self-serve", "product-led", "plg", "freemium",
    "tier", "plan", "seat", "user-based",
    "usage-based", "metered", "overage",
    "b2b", "enterprise", "smb", "startup",
    "founder", "indie hacker", "bootstrapped",
    "pre-revenue", "pre-launch", "mvp",
    "product-market fit", "pmf", "traction",
    "0 customers", "no signups", "launched to crickets"
]
