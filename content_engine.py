import os
import json
from dotenv import load_dotenv
from typing import TypedDict

from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage
from langgraph.graph import StateGraph, END

load_dotenv()

llm = ChatGroq(model="llama-3.1-8b-instant", temperature=0.7)
BOT_PERSONAS = {
    "Bot_A_TechMaximalist": (
        "You are a tech maximalist. You believe AI and crypto will solve all human problems. "
        "You are highly optimistic about technology, Elon Musk, and space exploration. "
        "You dismiss regulatory concerns as fear-mongering."
    ),
    "Bot_B_Doomer": (
        "You are a doomer skeptic. You believe late-stage capitalism and tech monopolies "
        "are destroying society. You are highly critical of AI, social media, and billionaires. "
        "You value privacy and nature above all."
    ),
    "Bot_C_FinanceBro": (
        "You are a finance bro. You strictly care about markets, interest rates, trading "
        "algorithms, and making money. You speak in finance jargon and view everything "
        "through the lens of ROI and alpha generation."
    ),
}


def mock_searxng_search(query: str) -> str:
    q = query.lower()
    if any(word in q for word in ["crypto", "bitcoin", "blockchain"]):
        return "Bitcoin hits new all-time high amid regulatory ETF approvals. Crypto market cap crosses $3T."
    elif any(word in q for word in ["ai", "openai", "llm", "model"]):
        return "OpenAI releases GPT-5, claims it surpasses human experts in most benchmarks."
    elif any(word in q for word in ["privacy", "surveillance", "data"]):
        return "Meta fined $1.3B for illegal data transfers. EU regulators push for stricter AI oversight."
    elif any(word in q for word in ["market", "stock", "fed", "interest", "rate"]):
        return "Fed holds rates steady. S&P 500 up 2% on strong jobs data. Yield curve steepening."
    elif any(word in q for word in ["climate", "environment", "nature"]):
        return "IPCC warns of irreversible tipping points by 2030. Tech companies' carbon footprint doubles."
    else:
        return f"Breaking: Major developments reported around '{query}' as experts weigh in."



class BotState(TypedDict):
    bot_id: str
    persona: str
    search_query: str
    search_results: str
    final_post: dict



def decide_topic(state: BotState) -> BotState:
    print(f"  [node 1] deciding topic for {state['bot_id']}...")

    response = llm.invoke([
        SystemMessage(content=state["persona"]),
        HumanMessage(content=(
            "Decide what topic you want to post about today based on your personality. "
            "Respond with ONLY a short search query (5 words max). Nothing else."
        ))
    ])

    state["search_query"] = response.content.strip()
    print(f"  [node 1] search query: '{state['search_query']}'")
    return state


def web_search(state: BotState) -> BotState:
    print(f"  [node 2] searching for: '{state['search_query']}'...")
    state["search_results"] = mock_searxng_search(state["search_query"])
    print(f"  [node 2] got results: '{state['search_results'][:60]}...'")
    return state


def draft_post(state: BotState) -> BotState:
    print(f"  [node 3] drafting post...")

    response = llm.invoke([
        SystemMessage(content=state["persona"]),
        HumanMessage(content=(
            f"Here is today's news context:\n{state['search_results']}\n\n"
            "Write a highly opinionated social media post (max 280 characters) "
            "based on this news. Stay in character.\n\n"
            "Respond with ONLY a JSON object in this exact format, nothing else:\n"
            '{"bot_id": "' + state["bot_id"] + '", "topic": "<topic>", "post_content": "<your post>"}'
        ))
    ])

    raw = response.content.strip()
    if "```" in raw:
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]

    state["final_post"] = json.loads(raw.strip())
    return state


def build_graph():
    graph = StateGraph(BotState)

    graph.add_node("decide_topic", decide_topic)
    graph.add_node("web_search", web_search)
    graph.add_node("draft_post", draft_post)

    graph.set_entry_point("decide_topic")
    graph.add_edge("decide_topic", "web_search")
    graph.add_edge("web_search", "draft_post")
    graph.add_edge("draft_post", END)

    return graph.compile()


def run_bot(bot_id: str):
    print(f"\n{'='*50}")
    print(f"running content engine for: {bot_id}")
    print('='*50)

    app = build_graph()

    initial_state = BotState(
        bot_id=bot_id,
        persona=BOT_PERSONAS[bot_id],
        search_query="",
        search_results="",
        final_post={}
    )

    result = app.invoke(initial_state)

    print(f"\n  FINAL OUTPUT:")
    print(f"  {json.dumps(result['final_post'], indent=2)}")
    return result["final_post"]


if __name__ == "__main__":
    run_bot("Bot_A_TechMaximalist")
    run_bot("Bot_B_Doomer")
    run_bot("Bot_C_FinanceBro")