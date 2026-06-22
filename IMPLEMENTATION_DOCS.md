# Gen Academy Content Agent — Implementation Docs

This document outlines the technical implementation details of the **Gen Academy Content Agent**. It serves as a developer guide for understanding the architecture, design choices, and flow of the application.

## 1. Core Architecture

The system is built on a **Stateful LangGraph Pipeline** exposed via a **Flask API backend** and served to a **Vanilla HTML/JS frontend**.

### 1.1 Tech Stack
- **Graph Framework:** LangGraph (Python)
- **Backend API:** Flask
- **LLM Integrations:** LangChain (`langchain-google-genai`, `langchain-groq`)
- **Frontend:** Vanilla HTML/CSS/JS (Dark-mode glassmorphic aesthetic)
- **Models Used:**
  - *Generators:* Gemini 2.5 Flash, Gemini Flash Latest, Llama 3.3 70B, Llama 3.1 8B.
  - *Critic/Evaluator:* Llama 3.3 70B (Hardcoded for stability and instruction following).

---

## 2. Component Deep Dive

### 2.1 `agent.py` — The Multi-Agent Pipeline
The `agent.py` file defines the core logic for content generation using `langgraph`.

**State Definitions:**
- `ProductState`: Tracks the lifecycle of a single course's copy generation (includes `product`, `angle`, `tone`, `writer_model`, `record` from catalog, `draft`, and `review`).
- `CampaignState`: Tracks the top-level inputs (`angle`, `tone`, list of `products`, and `writer_model`) and the accumulated `results`.

**Pipeline Flow:**
1. **`fan_out` Node:** The entry point of the `CampaignState` graph. It takes the list of requested products and maps them to multiple, parallel `run_product` sub-graphs using `Send`. This allows concurrent LLM generation across all selected courses.
2. **`fetch` Node:** Reads the `CATALOG` dictionary to grab hard facts (price, audience, features) about the specific product.
3. **`write` Node:** Dynamically instantiates the user-selected LLM (via `get_writer()` factory). Passes the facts, tone, and angle into a prompt enforcing a strict JSON schema with four output types (LinkedIn, Email, Blog, Ad).
4. **`score` Node:** Uses a hardcoded `Llama 3.3 70B` instance to review the draft. It grades the copy (1-10) and notes any specific concerns regarding factuality or tone.

**Resilience Features:**
- `invoke_with_retry(llm, prompt)`: Wraps LLM calls with an exponential backoff retry mechanism (max 4 retries: 5s, 10s, 20s, 40s). This intercepts and recovers from `503 UNAVAILABLE` and `429 RATE LIMIT` errors, which are common when using free-tier API keys.

### 2.2 `eval.py` — The Evaluation Engine
While `agent.py` uses an LLM-based critic to score quality, `eval.py` performs **deterministic, rule-based checks** to ensure strict constraint compliance.

**Implemented Checks:**
1. **Exclamation Marks:** Fails if the user requested "no exclamation marks" but `!` is found in the copy.
2. **Word/Character Limits:**
   - LinkedIn: 150-200 words
   - Email Body: 120-180 words
   - Blog Intro: 80-100 words
   - Ad Headline: Max 30 chars
   - Ad Description: Max 90 chars
3. **Factuality:** Checks if the correct price from the catalog (e.g., "$0" or "$49") actually appears in the text.
4. **Call to Action (CTA):** Naive check ensuring the Ad CTA string isn't empty.

The `run_evaluation_suite()` function parses the JSON outputs and aggregates an overall compliance score (percentage passed).

### 2.3 `server.py` — Flask API
The backend serves the frontend and proxies requests to the LangGraph application.

**Endpoints:**
- `GET /` — Serves the frontend UI (`index.html`).
- `GET /api/config` — Exposes the `BRIEF` defaults and `CATALOG` courses.
- `GET /api/models` — Returns the `WRITER_MODELS` registry so the frontend can dynamically render the model selector.
- `POST /api/generate` — Invokes the `campaign_app` graph, triggers the `eval.py` suite on the results, caches the data to `generated_posts.json`, and returns the payload to the frontend.
- `GET /api/existing` — Loads cached data from `generated_posts.json` if it exists, allowing immediate UI population on page refresh without re-running expensive LLM calls.
- `POST /api/run-eval` — Can be used to independently trigger the evaluator on cached copy.

### 2.4 Frontend (`templates/index.html`)
The frontend is built as a single-page application (SPA) using vanilla JavaScript.

**Design System:**
- A dark-mode aesthetic utilizing `#0f1117` for backgrounds, offset by indigo (`#4f46e5`) and cyan (`#06b6d4`) gradients.
- Glassmorphic panels using semi-transparent backgrounds with backdrop blur.

**Key Features:**
- **Dynamic Model Selector:** Polls `/api/models` on load and renders selectable pills with specific model provider badges.
- **EVAL Dashboard:** Renders the compliance statistics and LLM scores dynamically upon generation completion.
- **Markdown & JSON Export:** Client-side JavaScript blobs generate downloadable `.md` files per course, or for the whole campaign, ensuring the user can immediately port the copy to their CMS.

---

## 3. Future Extension Points

If the Gen Academy team wants to extend this agent in the future, consider the following integrations:
1. **Dynamic Catalog Retrieval:** Swap the hardcoded `CATALOG` dict in `agent.py` for a `RAG` approach, fetching course data directly from a Notion or Markdown knowledge base.
2. **Social Media Publishing:** Add a new node at the end of the `ProductState` graph to push approved LinkedIn drafts directly to the LinkedIn API.
3. **Human-in-the-Loop (HITL):** LangGraph natively supports breakpoints. The graph could be paused before the `score` node to allow a human manager to manually edit the draft before finalizing the JSON.
