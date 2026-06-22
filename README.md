# Gen Academy Content Agent

> A multi-model AI marketing copy generator powered by **LangGraph**, **Groq**, and **Google Gemini** — built for the Gen Academy course platform.

---

## System Architecture

![Gen Academy Content Agent Architecture](architecture.png)

The agent runs a **stateful LangGraph pipeline** that fans out parallel product copy jobs, writes content with a selectable LLM, then scores each draft with a Llama 3.3-70B critic — all orchestrated through a Flask web API.

---

##  Features

-  **Parallel LangGraph pipeline** — all courses processed simultaneously via `fan_out`
-  **5 selectable writer models** — Gemini 2.0 Flash, Gemini 2.5 Flash, Llama 3.3 70B, Llama 3 8B, Mixtral 8x7B
-  **Groq-powered Llama critic** — scores every draft 1–10 with specific concerns
-  **EVAL dashboard** — automated rule-based checks (word counts, price factuality, CTA presence, exclamation marks)
-  **Multi-format downloads** — per-course Markdown, full JSON, campaign report
-  **Dark-mode glassmorphic UI** — live Flask web dashboard

---

## Project Structure

```
ca/
├── agent.py          # LangGraph state machine + multi-model writer registry
├── server.py         # Flask API (generate, eval, models, config endpoints)
├── eval.py           # Rule-based evaluation engine
├── templates/
│   ├── index.html    # Full dark-mode web UI
│   └── agent_architecture.png  # In-app architecture diagram
├── architecture.png  # Detailed system architecture (this diagram)
├── .gitignore
└── README.md
```

---

## Writer Models

| Model | Provider | Best For |
|-------|----------|----------|
| Gemini 2.0 Flash  | Google | Fast, high quality |
| Gemini 2.5 Flash  | Google | Most capable |
| **Llama 3.3 70B | Groq | **Recommended — reliable, free, no 503s** |
| Llama 3 8B  | Groq | Fastest generation |
| Mixtral 8x7B  | Groq | Balanced quality/speed |

---

##  Getting Started

### 1. Clone the repo
```bash
git clone https://github.com/barkathaafreen786/Content-Agent-.git
cd Content-Agent-
```

### 2. Create a virtual environment
```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
source .venv/bin/activate     # macOS/Linux
```

### 3. Install dependencies
```bash
pip install flask langgraph langchain-google-genai langchain-groq python-dotenv
```

### 4. Set up environment variables
Create a `.env` file in the root:
```env
GOOGLE_API_KEY=your_google_api_key_here
GROQ_API_KEY=your_groq_api_key_here
```

> Get your free keys:
> - Google: https://aistudio.google.com/apikey
> - Groq: https://console.groq.com/keys

### 5. Run the app
```bash
python server.py
```

Open **http://127.0.0.1:5000** in your browser.

---

##  EVAL Checks

Every generated campaign is automatically evaluated against:

| Check | Rule |
|-------|------|
| No exclamation marks | Fails if `!` found |
| LinkedIn post length | 150–200 words |
| Email body length | 120–180 words |
| Blog intro length | 80–100 words |
| Ad headline length | ≤ 30 characters |
| Ad description length | ≤ 90 characters |
| Price factuality | Correct price in copy |
| CTA presence | Call-to-action detected in ad |

---

##  API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Web dashboard UI |
| `/api/config` | GET | Default brief + catalog |
| `/api/models` | GET | Available writer models |
| `/api/generate` | POST | Run the LangGraph pipeline |
| `/api/existing` | GET | Load cached posts from disk |
| `/api/run-eval` | POST | Re-run EVAL on existing posts |

---

##  LangGraph Pipeline

```
CampaignState
    └── fan_out()
          ├── ProductState [GenAI Fundamentals]
          │     fetch → write (LLM) → score (Llama critic)
          ├── ProductState [Prompt Engineering Pro]
          │     fetch → write (LLM) → score (Llama critic)
          └── ProductState [Agentic Workflows & LangGraph]
                fetch → write (LLM) → score (Llama critic)
    └── merge results → generated_posts.json
```

---

## License

MIT
