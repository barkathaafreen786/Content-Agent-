import json
import time
import warnings
warnings.filterwarnings("ignore")

from dotenv import load_dotenv
from typing import TypedDict, List, Annotated
from operator import or_
from langgraph.graph import StateGraph, START, END
from langgraph.types import Send
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq

load_dotenv()

# ============================================================
# THE BRIEF — edit these fields for whatever campaign you're writing
# ============================================================
BRIEF = {
    "campaign": "Gen Academy Launch",
    "angle": "Position Gen Academy courses as the absolute simplest, most practical way for professionals to master generative AI and build real agents. Focus on immediate hands-on outcomes, not just theory.",
    "tone": "confident, plainspoken, educational, no hype, no exclamation marks",
    "products": ["GenAI Fundamentals", "Prompt Engineering Pro", "Agentic Workflows & LangGraph"],
}

# ============================================================
# THE CATALOG — one entry per product. All facts the writer can use.
# ============================================================
CATALOG = {
    "GenAI Fundamentals": {
        "price": "$0 / free forever",
        "key_features": "LLM basics, tokenization, model landscape (Gemini, Claude, GPT), open-source vs proprietary",
        "ideal_for": "beginners and curious professionals wanting a solid AI foundation",
        "proof_point": "completed by over 12,000 students globally",
    },
    "Prompt Engineering Pro": {
        "price": "$49",
        "key_features": "system instructions, few-shot prompting, chain-of-thought, XML tags, structured output schema, jailbreak defense",
        "ideal_for": "developers and power users looking to get deterministic results from LLMs",
        "proof_point": "backed by a 97% career promotion rating from 5,000+ graduates",
    },
    "Agentic Workflows & LangGraph": {
        "price": "$500",
        "key_features": "stateful graphs, cycle loops, tool calling nodes, human-in-the-loop checkpoints, multi-agent systems",
        "ideal_for": "software engineers building production-grade autonomous systems",
        "proof_point": "currently powering agent systems at 50+ tech companies",
    },
}

# ============================================================
# AVAILABLE WRITER MODELS — user can select via UI
# ============================================================
WRITER_MODELS = {
    "gemini-2.0-flash": {
        "label": "Gemini 2.0 Flash",
        "provider": "Google",
        "badge": "⚡ Fast",
        "factory": lambda: ChatGoogleGenerativeAI(model="gemini-2.0-flash", temperature=0.7),
    },
    "gemini-2.5-flash": {
        "label": "Gemini 2.5 Flash",
        "provider": "Google",
        "badge": "🧠 Smart",
        "factory": lambda: ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0.7),
    },
    "llama-3.3-70b-versatile": {
        "label": "Llama 3.3 70B",
        "provider": "Groq",
        "badge": "🦙 Reliable",
        "factory": lambda: ChatGroq(model="llama-3.3-70b-versatile", temperature=0.7),
    },
    "llama3-8b-8192": {
        "label": "Llama 3 8B",
        "provider": "Groq",
        "badge": "🚀 Fastest",
        "factory": lambda: ChatGroq(model="llama3-8b-8192", temperature=0.7),
    },
    "mixtral-8x7b-32768": {
        "label": "Mixtral 8x7B",
        "provider": "Groq",
        "badge": "🎯 Balanced",
        "factory": lambda: ChatGroq(model="mixtral-8x7b-32768", temperature=0.7),
    },
}

DEFAULT_WRITER_MODEL = "llama-3.3-70b-versatile"

# Fixed scorer — Groq Llama for reviewing drafts
scorer = ChatGroq(model="llama-3.3-70b-versatile", temperature=0.2)


def get_writer(model_key: str):
    """Factory: return a fresh LLM instance for the given model key."""
    if model_key not in WRITER_MODELS:
        model_key = DEFAULT_WRITER_MODEL
    return WRITER_MODELS[model_key]["factory"]()


def invoke_with_retry(llm, prompt, max_retries=4, base_delay=5):
    """Invoke an LLM with exponential backoff retry for 503/rate-limit errors."""
    for attempt in range(max_retries):
        try:
            return llm.invoke(prompt).content
        except Exception as e:
            err_str = str(e)
            is_retryable = "503" in err_str or "UNAVAILABLE" in err_str or "429" in err_str or "rate" in err_str.lower()
            if is_retryable and attempt < max_retries - 1:
                wait = base_delay * (2 ** attempt)  # 5s, 10s, 20s, 40s
                print(f"[Retry {attempt+1}/{max_retries}] API unavailable, waiting {wait}s... ({e})")
                time.sleep(wait)
            else:
                raise
    raise RuntimeError("Max retries exceeded calling LLM.")


class ProductState(TypedDict, total=False):
    product: str
    angle: str
    tone: str
    writer_model: str
    record: dict
    draft: dict
    review: dict


class CampaignState(TypedDict, total=False):
    angle: str
    tone: str
    products: List[str]
    writer_model: str
    results: Annotated[dict, or_]


def fetch(s):
    if s["product"] not in CATALOG:
        raise ValueError(f"Product not found in CATALOG: {s['product']}")
    return {"record": CATALOG[s["product"]]}


def write(s):
    r = s["record"]
    prompt = f"""You write marketing copy. Output ONLY a valid JSON object - no other text, no markdown, no code fences.

PRODUCT: {s['product']}
FACTS (use only these - never invent numbers, features, or quotes):
{json.dumps(r, indent=2)}

CAMPAIGN ANGLE: {s['angle']}
TONE: {s['tone']}

Output this exact JSON shape with all four formats:
{{
  "linkedin_post": "150-200 word LinkedIn post: hook first line, concrete proof, one CTA, end with 3 hashtags",
  "email": {{
    "subject": "max 50 chars, no exclamation",
    "preview": "preview line that appears next to the subject in inbox",
    "body": "120-180 words: hook, problem, solution with proof, CTA"
  }},
  "blog_post": {{
    "title": "8-12 words, specific",
    "intro": "first paragraph, 80-100 words",
    "outline": ["bullet 1", "bullet 2", "bullet 3", "bullet 4"]
  }},
  "ad_copy": {{
    "headline": "max 30 chars",
    "description": "max 90 chars",
    "cta": "2-4 word call to action"
  }}
}}"""
    # Pick the writer LLM dynamically from state
    llm = get_writer(s.get("writer_model", DEFAULT_WRITER_MODEL))
    raw = invoke_with_retry(llm, prompt)
    if isinstance(raw, list):
        raw_text = "".join([part.get("text", "") for part in raw if isinstance(part, dict) and "text" in part])
    else:
        raw_text = str(raw)
    body = raw_text[raw_text.find("{"):raw_text.rfind("}")+1]
    return {"draft": json.loads(body)}


def score(s):
    prompt = f"""You are a senior editor. Score this content 1-10 and name ONE concern.
Check: (1) every claim traces back to the facts, (2) tone matches, (3) all four formats are coherent.
Output ONLY valid JSON.

DRAFT: {json.dumps(s['draft'])}
FACTS the writer was given: {json.dumps(s['record'])}
TONE: {s['tone']}

Output: {{"score": <integer 1-10>, "concern": "one specific sentence"}}"""
    raw = invoke_with_retry(scorer, prompt)
    if isinstance(raw, list):
        raw_text = "".join([part.get("text", "") for part in raw if isinstance(part, dict) and "text" in part])
    else:
        raw_text = str(raw)
    body = raw_text[raw_text.find("{"):raw_text.rfind("}")+1]
    return {"review": json.loads(body)}


# Per-product subgraph: fetch -> write -> score
product_g = StateGraph(ProductState)
product_g.add_node("fetch", fetch)
product_g.add_node("write", write)
product_g.add_node("score", score)
product_g.add_edge(START, "fetch")
product_g.add_edge("fetch", "write")
product_g.add_edge("write", "score")
product_g.add_edge("score", END)
product_app = product_g.compile()


def run_product(s):
    result = product_app.invoke({
        "product": s["product"],
        "angle": s["angle"],
        "tone": s["tone"],
        "writer_model": s.get("writer_model", DEFAULT_WRITER_MODEL),
    })
    return {"results": {s["product"]: {"draft": result["draft"], "review": result["review"]}}}


def fan_out(s):
    return [Send("run_product", {
        "product": p,
        "angle": s["angle"],
        "tone": s["tone"],
        "writer_model": s.get("writer_model", DEFAULT_WRITER_MODEL),
    }) for p in s["products"]]


campaign_g = StateGraph(CampaignState)
campaign_g.add_node("run_product", run_product)
campaign_g.add_conditional_edges(START, fan_out, ["run_product"])
campaign_g.add_edge("run_product", END)
app = campaign_g.compile()


if __name__ == "__main__":
    out = app.invoke({
        "angle": BRIEF["angle"],
        "tone": BRIEF["tone"],
        "products": BRIEF["products"],
    })

    print(f"\n========== {BRIEF['campaign'].upper()} ==========\n")
    for product, r in out["results"].items():
        d = r["draft"]
        print("=" * 60)
        print(f"  {product}   |   score: {r['review']['score']}/10")
        print(f"  concern: {r['review']['concern']}")
        print("=" * 60 + "\n")

        print("LINKEDIN POST")
        print(d["linkedin_post"])
        print()

        print("EMAIL")
        print(f"  Subject: {d['email']['subject']}")
        print(f"  Preview: {d['email']['preview']}")
        print(f"  Body:    {d['email']['body']}")
        print()

        print("BLOG POST")
        print(f"  Title: {d['blog_post']['title']}")
        print(f"  Intro: {d['blog_post']['intro']}")
        print("  Outline:")
        for point in d["blog_post"]["outline"]:
            print(f"    - {point}")
        print()

        print("AD COPY")
        print(f"  Headline:    {d['ad_copy']['headline']}")
        print(f"  Description: {d['ad_copy']['description']}")
        print(f"  CTA:         {d['ad_copy']['cta']}")
        print()