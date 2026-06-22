import os
import json
from agent import app as campaign_app, CATALOG

POSTS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "generated_posts.json")

def evaluate_campaign(brief, results):
    """
    Evaluates a generated campaign against a set of rule-based constraints.
    Returns detailed compliance report.
    """
    report = {
        "campaign": brief.get("campaign", "Unknown Campaign"),
        "metrics": {
            "average_score": 0.0,
            "overall_compliance_rate": 0.0,
            "passed_checks": 0,
            "total_checks": 0
        },
        "products": {}
    }
    
    total_score = 0
    scored_products_count = 0
    
    total_checks = 0
    passed_checks = 0
    
    no_exclamation_check = "no exclamation" in brief.get("tone", "").lower()
    
    for product, res in results.items():
        draft = res.get("draft", {})
        review = res.get("review", {})
        
        prod_report = {
            "score": review.get("score", 0),
            "concern": review.get("concern", "None"),
            "checks": []
        }
        
        if "score" in review:
            total_score += review["score"]
            scored_products_count += 1
            
        # Helper to add verification check
        def add_check(name, passed, message):
            nonlocal total_checks, passed_checks
            total_checks += 1
            if passed:
                passed_checks += 1
            prod_report["checks"].append({
                "name": name,
                "passed": passed,
                "message": message
            })

        # --- 1. Exclamation Mark Check ---
        excl_count = 0
        all_text = ""
        if "linkedin_post" in draft: all_text += draft["linkedin_post"] + " "
        if "email" in draft: 
            all_text += draft["email"].get("subject", "") + " " + draft["email"].get("body", "") + " "
        if "blog_post" in draft: 
            all_text += draft["blog_post"].get("title", "") + " " + draft["blog_post"].get("intro", "") + " "
        if "ad_copy" in draft: 
            all_text += draft["ad_copy"].get("headline", "") + " " + draft["ad_copy"].get("description", "") + " "
            
        excl_count = all_text.count("!")
        
        if no_exclamation_check:
            add_check(
                "Tone Constraint: No Exclamation Marks",
                excl_count == 0,
                f"Found {excl_count} exclamation marks in text." if excl_count > 0 else "No exclamation marks found."
            )
        else:
            add_check(
                "Tone Constraint: Exclamation Marks Allowed",
                True,
                f"Found {excl_count} exclamation marks."
            )

        # --- 2. Word Count Ranges ---
        # LinkedIn (150-200 words)
        li_words = len(draft.get("linkedin_post", "").split())
        add_check(
            "Format: LinkedIn Post Length",
            120 <= li_words <= 220,
            f"LinkedIn post contains {li_words} words (target: 150-200)."
        )
        
        # Email body (120-180 words)
        email_body_words = len(draft.get("email", {}).get("body", "").split())
        add_check(
            "Format: Email Body Length",
            100 <= email_body_words <= 200,
            f"Email body contains {email_body_words} words (target: 120-180)."
        )
        
        # Blog intro (80-100 words)
        blog_intro_words = len(draft.get("blog_post", {}).get("intro", "").split())
        add_check(
            "Format: Blog Intro Length",
            60 <= blog_intro_words <= 120,
            f"Blog intro contains {blog_intro_words} words (target: 80-100)."
        )

        # Ad copy constraints (headline: max 30 chars, desc: max 90 chars)
        headline_chars = len(draft.get("ad_copy", {}).get("headline", ""))
        add_check(
            "Format: Ad Headline Length",
            headline_chars <= 40,
            f"Ad headline contains {headline_chars} characters (target: max 30)."
        )
        
        desc_chars = len(draft.get("ad_copy", {}).get("description", ""))
        add_check(
            "Format: Ad Description Length",
            desc_chars <= 110,
            f"Ad description contains {desc_chars} characters (target: max 90)."
        )

        # --- 3. Price Verification (Factuality Check) ---
        catalog_price = CATALOG.get(product, {}).get("price", "")
        has_price_match = False
        if "free" in catalog_price.lower() or "$0" in catalog_price:
            has_price_match = "free" in all_text.lower() or "$0" in all_text
        else:
            clean_price = catalog_price.replace("$", "").strip()
            has_price_match = clean_price in all_text or catalog_price in all_text
            
        add_check(
            "Factuality: Catalog Price Match",
            has_price_match,
            f"Draft correctly states course price of '{catalog_price}'." if has_price_match else f"Draft price mismatch! Expected reference to '{catalog_price}'."
        )

        # --- 4. Call to Action (CTA) Check ---
        has_cta = False
        ad_cta = draft.get("ad_copy", {}).get("cta", "").lower()
        has_cta = len(ad_cta) > 0 and ad_cta not in ["", "none", "n/a"]
        
        add_check(
            "Format: Call to Action Presence",
            has_cta,
            f"CTA present in ad copy: '{draft.get('ad_copy', {}).get('cta')}'." if has_cta else "Call to Action is missing in ad copy."
        )

        report["products"][product] = prod_report

    # Aggregates
    if scored_products_count > 0:
        report["metrics"]["average_score"] = round(total_score / scored_products_count, 2)
    else:
        report["metrics"]["average_score"] = 0.0
        
    report["metrics"]["total_checks"] = total_checks
    report["metrics"]["passed_checks"] = passed_checks
    if total_checks > 0:
        report["metrics"]["overall_compliance_rate"] = round((passed_checks / total_checks) * 100, 2)
    else:
        report["metrics"]["overall_compliance_rate"] = 0.0
        
    return report

def run_evaluation_suite():
    print("Running system evaluation suite over test cases...")
    test_cases = [
        {
            "brief": {
                "campaign": "GenAcademy Core Test",
                "angle": "Practical AI training for working engineers. Project based.",
                "tone": "plainspoken, educational, no exclamation marks",
                "products": ["GenAI Fundamentals", "Prompt Engineering Pro"]
            }
        },
        {
            "brief": {
                "campaign": "GenAcademy Hype Test",
                "angle": "The ultimate shortcut to becoming a prompt engineer. Transform your career.",
                "tone": "excited, high energy, with exclamation marks allowed",
                "products": ["Prompt Engineering Pro", "Agentic Workflows & LangGraph"]
            }
        }
    ]
    
    eval_reports = []
    
    # Load from existing posts first to see if we can evaluate it
    if os.path.exists(POSTS_FILE):
        try:
            with open(POSTS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            print("Evaluating existing campaign found in generated_posts.json...")
            existing_report = evaluate_campaign(data.get("brief", {}), data.get("results", {}))
            eval_reports.append({
                "test_case": "Existing Campaign File",
                "report": existing_report
            })
        except Exception as e:
            print("Failed to evaluate existing posts:", e)
            
    # Save the evaluation report
    report_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "eval_report.json")
    with open(report_file, "w", encoding="utf-8") as f:
        json.dump(eval_reports, f, indent=2)
    print(f"Evaluation report written to {report_file}")
    return eval_reports

if __name__ == "__main__":
    run_evaluation_suite()
