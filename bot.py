import tweepy
import requests
import os
import random
import time
import json
import logging

# Set up basic logging for GitHub Actions visibility
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# --- 1. CONFIGURATION ---
# Keys are read from GitHub Actions Secrets via environment variables
TWITTER_CONSUMER_KEY = os.environ.get("TWITTER_CONSUMER_KEY")
TWITTER_CONSUMER_SECRET = os.environ.get("TWITTER_CONSUMER_SECRET")
TWITTER_ACCESS_TOKEN = os.environ.get("TWITTER_ACCESS_TOKEN")
TWITTER_ACCESS_TOKEN_SECRET = os.environ.get("TWITTER_ACCESS_TOKEN_SECRET")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")

# Gemini API Endpoint and Model
GEMINI_API_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-preview-09-2025:generateContent"

# --- 2. AI CONTENT GENERATION PROMPTS ---

# These topics are specifically tailored for high-engagement in AI/ML and Web3.
TOPIC_PROMPTS = [
    "Explain Zero-Knowledge Proofs (ZKPs) and why they matter for Web3 privacy in one sharp sentence.",
    "Draft a post asking the community: What is the most overhyped concept in Machine Learning right now?",
    "Generate a hot take about how Decentralized Autonomous Organizations (DAOs) will disrupt traditional company structures.",
    "Create a tweet summarizing a recent major breakthrough in LLM fine-tuning or model merging.",
    "Write a short, engaging debate-starter on the ethical dilemma of AI-generated creative content.",
    "Post a question: Which Web3 infrastructure layer (L1, L2, Storage) holds the key to mass adoption?",
    "Generate a 'Did You Know?' fact about Vector Databases and Retrieval-Augmented Generation (RAG).",
    "Describe the primary challenge facing the adoption of 'digital identity' in the blockchain space.",
    "Ask the audience: What single AI skill will be most valuable in 2026? #AISkills #FutureOfWork",
    "Tweet a concise, positive prediction about the future of decentralized computing.",
]

# System instruction guides the AI's persona and output format.
SYSTEM_PROMPT = (
    "You are a witty, enthusiastic, and knowledgeable expert in AI, Machine Learning, and Web3. "
    "Your goal is to write a single, engaging Twitter (X) post, under 250 characters. "
    "Include 2-3 relevant hashtags and a compelling call-to-action (question mark or emoji). "
    "Do not include any greeting, introduction, or signature. Just the tweet text."
)

# --- 3. CORE FUNCTIONS ---

def get_twitter_client():
    """Authenticates and returns the Tweepy Client (API v2)."""
    logging.info("Authenticating Twitter Client (v2)...")
    if not all([TWITTER_CONSUMER_KEY, TWITTER_CONSUMER_SECRET, TWITTER_ACCESS_TOKEN, TWITTER_ACCESS_TOKEN_SECRET]):
        logging.error("FATAL: Missing Twitter credentials. Cannot proceed.")
        return None
    try:
        # Authenticate using Twitter API v2 (Client)
        client = tweepy.Client(
            consumer_key=TWITTER_CONSUMER_KEY,
            consumer_secret=TWITTER_CONSUMER_SECRET,
            access_token=TWITTER_ACCESS_TOKEN,
            access_token_secret=TWITTER_ACCESS_TOKEN_SECRET
        )
        logging.info("Twitter Client (v2) created.")
        return client
    except Exception as e:
        logging.error(f"ERROR: Twitter Authentication Failed. Check API Keys/Permissions: {e}")
        return None

def generate_tweet_content(topic):
    """Calls the Gemini API to generate fresh content based on a topic."""
    logging.info(f"Generating content for topic: {topic}")
    
    payload = {
        "contents": [{"parts": [{"text": topic}]}],
        "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        # Enable Google Search for up-to-date information
        "tools": [{"google_search": {} }], 
    }
    
    headers = {'Content-Type': 'application/json'}
    max_retries = 3
    
    for attempt in range(max_retries):
        try:
            response = requests.post(
                f"{GEMINI_API_URL}?key={GEMINI_API_KEY}", 
                headers=headers, 
                data=json.dumps(payload)
            )
            response.raise_for_status() # Raise exception for 4xx or 5xx errors
            
            result = response.json()
            # Extract generated text safely
            tweet_text = result.get('candidates', [{}])[0].get('content', {}).get('parts', [{}])[0].get('text', '').strip()
            
            if tweet_text:
                logging.info("Content generated successfully.")
                return tweet_text
            
        except requests.exceptions.RequestException as e:
            logging.warning(f"Attempt {attempt + 1} failed (Gemini API). Retrying: {e}")
            time.sleep(2 ** attempt) # Exponential backoff
    
    return "AI generation failed. Posting a generic safety tweet. #BotFail #AI"

def post_tweet(client, tweet_text):
    """Posts a single tweet using API v2."""
    try:
        response = client.create_tweet(text=tweet_text)
        logging.info(f"SUCCESS: Tweet posted: {tweet_text}")
        logging.info(f"Response ID: {response.data['id']}")
        return True
    except tweepy.errors.TweepyException as e:
        logging.error(f"ERROR: Failed to post tweet to X: {e}")
        return False
    except Exception as e:
        logging.error(f"An unexpected error occurred during posting: {e}")
        return False

# --- 4. MAIN EXECUTION ---
if __name__ == "__main__":
    if not GEMINI_API_KEY:
        logging.error("FATAL: GEMINI_API_KEY is missing. AI generation will fail.")

    # 1. Get Twitter Client
    client = get_twitter_client()
    if not client:
        exit(1) # Terminate the action if Twitter auth fails
    
    # 2. Select Topic and Generate Content
    random_topic = random.choice(TOPIC_PROMPTS)
    final_tweet = generate_tweet_content(random_topic)
    
    # 3. Post to Twitter
    success = post_tweet(client, final_tweet)
    if not success:
        exit(1) # Fail the GitHub Action if posting fails

    logging.info("Script finished execution. Next run scheduled by GitHub Actions.")