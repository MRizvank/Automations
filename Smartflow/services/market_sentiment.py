# market_sentiment.py
import os
import sys
import json
import re

# Ensure we can import from the root
sys.path.append(os.getcwd())

from tools.web_tools import web_search, web_get_content
from services.llm_service import ask_llm
from core.reliability import safe_execute
from core.logger import log

class MarketSentimentService:
    """v3.2 Advanced Market Sentiment Analysis Service."""
    
    def __init__(self):
        self.version = "3.2"

    def analyze_topic(self, topic: str):
        """Perform a full research and sentiment analysis on a topic."""
        log(f"🧠 Starting Market Sentiment Analysis for: {topic}")
        
        # 1. Web Search
        search_results = safe_execute(web_search, f"current sentiment and news for {topic}")
        if not search_results or "found" not in search_results.lower():
            return {"error": "Could not find recent news on the topic."}

        # 2. Extract URLs (Simplified regex for this demo)
        urls = re.findall(r'https?://[^\s<>"]+|www\.[^\s<>"]+', search_results)
        top_urls = list(set(urls))[:2] # Top 2 unique URLs
        
        all_content = []
        for url in top_urls:
            log(f"🌐 Extracting details from: {url}")
            content = safe_execute(web_get_content, url)
            if content and len(content) > 200:
                all_content.append(f"SOURCE: {url}\nCONTENT: {content[:1500]}") # Cap per source

        if not all_content:
            return {"error": "Could not extract detailed content from search results."}

        # 3. LLM Synthesis
        context = "\n\n---\n\n".join(all_content)
        prompt = f"""
        Analyze the following market research data for '{topic}'.
        
        DATA:
        {context}
        
        TASK:
        1. Summarize the current market sentiment (Bullish/Bearish/Neutral).
        2. Identify the top 3 key drivers for this sentiment.
        3. Provide an 'Actionable Insight' for a strategic lead.
        
        FORMAT:
        Return as a structured JSON object.
        """
        
        response = ask_llm(prompt, model_hint="researcher")
        
        # Extract JSON from response
        try:
            # Look for JSON block
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
            return {"raw_analysis": response}
        except Exception as e:
            log(f"⚠️ Failed to parse LLM response as JSON: {e}")
            return {"analysis": response, "parse_error": str(e)}

def run_test():
    service = MarketSentimentService()
    # Let's analyze a clear and broad topic
    topic = "Microsoft AI strategy 2026"
    result = service.analyze_topic(topic)
    
    print("\n📊 --- MARKET SENTIMENT REPORT ---")
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    run_test()
