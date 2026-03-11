
from core.market_scanner import fetch_market_updates
from core.trend_evaluator import evaluate_trends
from core.proposal_manager import save_proposal
from services.telegram_service import send_telegram_message

def run_daily_learning(chat_id):

    articles = fetch_market_updates()

    if not articles:
        send_telegram_message("No market updates found.", chat_id=chat_id)
        return

    evaluation = evaluate_trends(articles)

    proposal_id = save_proposal(evaluation)

    message = f"""
📊 DAILY RELAY MARKET INSIGHT

Trend: {evaluation.get("top_trend")}

Relevance: {evaluation.get("technical_relevance_to_relay")}
Business Scope: {evaluation.get("business_opportunity")}
Complexity: {evaluation.get("implementation_complexity")}

Recommended Action:
{evaluation.get("recommended_action")}

Reply:
APPROVE {proposal_id}
REJECT {proposal_id}
"""

    send_telegram_message(message, chat_id=chat_id)