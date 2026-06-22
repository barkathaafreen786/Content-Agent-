import os
import json
from flask import Flask, request, jsonify, send_from_directory
from agent import app as campaign_app, BRIEF, CATALOG, WRITER_MODELS, DEFAULT_WRITER_MODEL

# We import the evaluation function from eval.py
from eval import evaluate_campaign, run_evaluation_suite

server = Flask(__name__)

# File where we save/load existing posts
POSTS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "generated_posts.json")

# Simple HTML serving endpoint
@server.route("/")
def index():
    templates_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "templates")
    html_path = os.path.join(templates_dir, "index.html")
    if os.path.exists(html_path):
        with open(html_path, "r", encoding="utf-8") as f:
            return f.read()
    return "<h3>Error: templates/index.html not found!</h3>"

# Route to serve the generated architecture image
@server.route("/agent_architecture.png")
def get_architecture_image():
    templates_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "templates")
    return send_from_directory(templates_dir, "agent_architecture.png")

@server.route("/api/models", methods=["GET"])
def get_models():
    return jsonify({
        "default": DEFAULT_WRITER_MODEL,
        "models": {
            key: {
                "label": m["label"],
                "provider": m["provider"],
                "badge": m["badge"],
            }
            for key, m in WRITER_MODELS.items()
        }
    })

@server.route("/api/config", methods=["GET"])
def get_config():
    return jsonify({
        "brief": BRIEF,
        "catalog": CATALOG
    })

@server.route("/api/existing", methods=["GET"])
def get_existing():
    if os.path.exists(POSTS_FILE):
        try:
            with open(POSTS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            
            # Calculate evaluations dynamically on load
            eval_report = evaluate_campaign(data.get("brief", {}), data.get("results", {}))
            
            return jsonify({
                "exists": True,
                "posts": data.get("results", {}),
                "brief": data.get("brief", {}),
                "eval": eval_report
            })
        except Exception as e:
            return jsonify({"exists": False, "error": str(e)})
    return jsonify({"exists": False})

@server.route("/api/generate", methods=["POST"])
def generate():
    data = request.json or {}
    angle = data.get("angle", BRIEF["angle"])
    tone = data.get("tone", BRIEF["tone"])
    products = data.get("products", BRIEF["products"])
    campaign = data.get("campaign", BRIEF.get("campaign", "Gen Academy Launch"))
    writer_model = data.get("writer_model", DEFAULT_WRITER_MODEL)
    
    if not products:
        return jsonify({"error": "No products selected"}), 400
        
    try:
        # Invoke the LangGraph pipeline
        out = campaign_app.invoke({
            "angle": angle,
            "tone": tone,
            "products": products,
            "writer_model": writer_model,
        })
        
        # Calculate evaluations for the new generation
        brief_data = {
            "campaign": campaign,
            "angle": angle,
            "tone": tone,
            "products": products
        }
        eval_report = evaluate_campaign(brief_data, out["results"])
        
        # Save output to generated_posts.json
        save_data = {
            "brief": brief_data,
            "results": out["results"]
        }
        
        with open(POSTS_FILE, "w", encoding="utf-8") as f:
            json.dump(save_data, f, indent=2)
            
        return jsonify({
            "success": True,
            "posts": out["results"],
            "eval": eval_report
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

@server.route("/api/run-eval", methods=["POST"])
def run_eval():
    try:
        reports = run_evaluation_suite()
        return jsonify({
            "success": True,
            "reports": reports
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    # Run the Flask server locally on port 5000
    server.run(host="127.0.0.1", port=5000)
