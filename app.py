"""
AMAR System - Flask Backend (FIXED RAG CHAT)
"""

import os
import json
import time
import threading
from flask import Flask, render_template, request, jsonify, send_from_directory
from werkzeug.utils import secure_filename
from datetime import datetime
import re
from rag_agent import RAGAgent
from flask_cors import CORS

# Import the orchestrator
from orchestrator import AMAROrchestrator

# Initialize Flask app
app = Flask(__name__)
CORS(app)
rag_agent = RAGAgent()


# Add security headers to allow JavaScript
@app.after_request
def add_security_headers(response):
    response.headers['Content-Security-Policy'] = "default-src 'self' 'unsafe-inline' 'unsafe-eval' https://cdnjs.cloudflare.com https://cdn.jsdelivr.net"
    return response

# Configuration
UPLOAD_FOLDER = 'uploads'
RESULTS_FOLDER = 'results'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(RESULTS_FOLDER, exist_ok=True)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['RESULTS_FOLDER'] = RESULTS_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16 MB

# Global orchestrator instance
orchestrator = None
current_job = {
    'status': 'idle',
    'progress': 0,
    'message': '',
    'results': {}
}


def initialize_orchestrator():
    """Initialize the orchestrator on startup"""
    global orchestrator
    try:
        print("🚀 Initializing AMAR Orchestrator...")
        orchestrator = AMAROrchestrator()
        print("✅ Orchestrator ready!")
        return True
    except Exception as e:
        print(f"❌ Failed to initialize orchestrator: {e}")
        return False


def run_research_pipeline(research_query, max_papers=6):
    """Run the research pipeline in a background thread"""
    global current_job, orchestrator

    try:
        current_job['status'] = 'running'
        current_job['progress'] = 5
        current_job['message'] = 'Starting research pipeline...'

        # Step 1: Survey Agent
        current_job['message'] = 'Searching for research papers...'
        current_job['progress'] = 15

        papers = orchestrator.run_survey_agent(research_query, max_papers)

        if not papers:
            current_job['status'] = 'error'
            current_job['message'] = 'No papers found. Try a different query.'
            return

        current_job['progress'] = 30

        # Step 2: RAG Agent
        current_job['message'] = f'Processing {len(papers)} papers into knowledge base...'
        current_job['progress'] = 40

        success = orchestrator.run_rag_agent(papers)

        if not success:
            current_job['status'] = 'error'
            current_job['message'] = 'Failed to build knowledge base.'
            return

        current_job['progress'] = 55

        # Step 3: Writer Agent
        current_job['message'] = 'Generating literature review...'
        current_job['progress'] = 65

        literature_review = orchestrator.run_writer_agent(research_query)

        if not literature_review:
            current_job['status'] = 'error'
            current_job['message'] = 'Failed to generate literature review.'
            return

        current_job['progress'] = 80

        # Step 4: Critic Agent
        current_job['message'] = 'Reviewing draft for quality...'
        current_job['progress'] = 85

        critic_feedback = orchestrator.run_critic_agent(literature_review)
        current_job['progress'] = 90

        # Step 5: Reviewer Agent
        current_job['message'] = 'Final evaluation and scoring...'
        current_job['progress'] = 95

        reviewer_scores = orchestrator.run_reviewer_agent(literature_review, critic_feedback)

        # Format results for frontend
        results = format_results_for_frontend(orchestrator.results)

        # Save results
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        results_file = os.path.join(RESULTS_FOLDER, f"results_{timestamp}.json")

        with open(results_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)

        # Update job status
        current_job['status'] = 'completed'
        current_job['progress'] = 100
        current_job['message'] = 'Research completed successfully!'
        current_job['results'] = results

    except Exception as e:
        current_job['status'] = 'error'
        current_job['message'] = f'Error: {str(e)}'
        print(f"❌ Pipeline error: {e}")
        import traceback
        traceback.print_exc()


def clean_citations_in_text(text: str, papers_processed: list) -> str:
    """Replace ugly citations like [3206396dfe.pdf:p4:c3] with clean [1], [2], etc."""
    paper_id_to_number = {}
    for i, paper in enumerate(papers_processed, 1):
        paper_id = paper.get('paper_id', '')
        if paper_id:
            paper_id_to_number[paper_id] = i

    citation_pattern = r'\[([a-zA-Z0-9\-_]+?)(?:\.pdf)?:p\d+:c\d+\]'

    def replace_citation(match):
        paper_id = match.group(1)
        for pid, num in paper_id_to_number.items():
            if paper_id in pid or pid in paper_id:
                return f'[{num}]'
        return '[?]'

    cleaned_text = re.sub(citation_pattern, replace_citation, text)
    return cleaned_text


def format_results_for_frontend(raw_results):
    """Format orchestrator results for frontend display with clean citations"""
    kb_stats = raw_results.get('knowledge_base_stats', {})
    papers_processed = raw_results.get('papers_processed', [])
    literature_review = raw_results.get('literature_review', '')
    critic_feedback = raw_results.get('critic_feedback', {})
    reviewer_scores = raw_results.get('reviewer_scores', {})

    citations = []
    for i, paper in enumerate(papers_processed, 1):
        authors = paper.get('authors', 'Unknown')
        if len(authors) > 50:
            authors = authors[:50] + "..."
        citation = f"[{i}] {authors}, \"{paper.get('title', 'Unknown')}\", {paper.get('year', 'N/A')}."
        citations.append(citation)

    if literature_review:
        literature_review = clean_citations_in_text(literature_review, papers_processed)

    if literature_review:
        paragraphs = literature_review.split('\n\n')
        overview = paragraphs[0] if paragraphs else literature_review[:500] + "..."
    else:
        overview = f"Analyzed {len(papers_processed)} research papers on '{raw_results.get('research_query', 'the topic')}'. "
        overview += f"Built a knowledge base with {kb_stats.get('total_chunks', 0)} text chunks. "
        overview += "Generated comprehensive literature review with full citations."

    snippets = []
    if literature_review:
        lines = literature_review.split('\n')
        for line in lines:
            if line.strip().startswith(('-', '•', '*')) or (len(line) > 20 and len(line) < 300):
                snippet = line.strip().lstrip('-•*').strip()
                if len(snippet) > 50:
                    snippets.append(snippet)
                    if len(snippets) >= 5:
                        break

    if not snippets:
        snippets = [
            f"Successfully processed {len(papers_processed)} research papers with comprehensive analysis.",
            f"Knowledge base contains {kb_stats.get('total_chunks', 0)} searchable text chunks with full provenance.",
            f"Literature review generated with {len(citations)} cited sources.",
            f"Quality review completed with {len(critic_feedback.get('issues', []))} issues identified.",
            f"Final evaluation: {reviewer_scores.get('decision', 'In Progress')}"
        ]

    scores_dict = reviewer_scores.get('scores', {})

    if scores_dict:
        avg_score = sum(s.get('score', 0) for s in scores_dict.values()) / len(scores_dict)
        score_str = f"{avg_score:.1f} / 5.0"
    else:
        avg_score = 0
        score_str = "N/A"

    strengths = []
    weaknesses = []

    for criterion, details in scores_dict.items():
        score = details.get('score', 0)
        justification = details.get('justification', '')

        if score >= 4:
            strengths.append(f"{criterion}: {justification}")
        elif score <= 2:
            weaknesses.append(f"{criterion}: {justification}")

    strengths_text = " ".join(strengths[:3]) if strengths else "Well-structured literature review with proper citations and evidence-based analysis."
    weaknesses_text = " ".join(weaknesses[:3]) if weaknesses else "Minor improvements needed based on critic feedback."

    if critic_feedback.get('issues'):
        weaknesses_text += f" Critic identified {len(critic_feedback['issues'])} areas for improvement."

    evaluation = {
        "score": score_str,
        "strengths": strengths_text,
        "weaknesses": weaknesses_text,
        "recommendation": reviewer_scores.get('comments', 'Comprehensive research analysis completed successfully.')
    }

    meta = {
        "papers": len(papers_processed),
        "snippets": len(snippets),
        "chunks": kb_stats.get('total_chunks', 0),
        "overallRating": score_str,
        "timestamp": raw_results.get('timestamp', datetime.now().isoformat()),
        "decision": reviewer_scores.get('decision', 'In Progress')
    }

    return {
        "citations": citations,
        "overview": overview,
        "snippets": snippets[:5],
        "evaluation": evaluation,
        "meta": meta,
        "full_review": literature_review,
        "critic_report": critic_feedback,
        "reviewer_report": reviewer_scores
    }


# ============================================================
# ROUTES
# ============================================================

@app.route("/")
def home():
    """Serve the main HTML page"""
    return render_template("index.html")


@app.route("/static/<path:filename>")
def serve_static(filename):
    """Serve static files (CSS, JS)"""
    return send_from_directory("static", filename)


@app.route("/api/amar/run", methods=["POST"])
def amar_run():
    """Main endpoint to start the research pipeline"""
    global current_job

    if current_job['status'] == 'running':
        return jsonify({
            "error": "A research job is already running. Please wait."
        }), 400

    query = request.form.get("query", "").strip()
    max_papers = request.form.get("max_papers", "6")

    if not query:
        return jsonify({
            "error": "No research query provided"
        }), 400

    try:
        max_papers = int(max_papers)
        if max_papers < 1 or max_papers > 20:
            max_papers = 6
    except:
        max_papers = 6

    current_job = {
        'status': 'running',
        'progress': 0,
        'message': 'Initializing...',
        'results': {}
    }

    thread = threading.Thread(
        target=run_research_pipeline,
        args=(query, max_papers)
    )
    thread.daemon = True
    thread.start()

    return jsonify({
        "status": "started",
        "message": "Research pipeline started",
        "job_id": "current"
    })


@app.route("/api/amar/status", methods=["GET"])
def amar_status():
    """Get current job status"""
    return jsonify({
        "status": current_job['status'],
        "progress": current_job['progress'],
        "message": current_job['message']
    })


@app.route("/api/amar/result", methods=["GET"])
def amar_result():
    """Get final results"""
    if current_job['status'] != 'completed':
        return jsonify({
            "error": "Job not completed yet",
            "status": current_job['status']
        }), 400

    return jsonify(current_job['results'])


# ✅ FIXED: Use answer_question() instead of retrieve()
# Replace your /api/amar/chat endpoint in app.py with this:

@app.route("/api/amar/chat", methods=["POST"])
def amar_chat():
    """Chat with RAG - Returns clean, formatted answers"""
    if not orchestrator:
        return jsonify({
            "success": False,
            "answer": "System not initialized. Please restart the server.",
            "sources": []
        }), 200  # Return 200 so frontend displays the message

    data = request.get_json()
    question = data.get("question") or data.get("query") or data.get("q", "")
    question = question.strip()

    if not question:
        return jsonify({
            "success": False,
            "answer": "Please provide a question.",
            "sources": []
        }), 200

    # Check if RAG agent is initialized
    if not orchestrator.agents_status.get('rag'):
        return jsonify({
            "success": False,
            "answer": "⚠️ Please run the research pipeline first to ingest papers and build the knowledge base.",
            "sources": []
        }), 200  # ✅ Changed to 200 so message is displayed

    try:
        print(f"\n💬 User question: {question}")

        # Use answer_question() for clean formatted response
        result = orchestrator.rag_agent.answer_question(question, n_results=5)

        print(f"✅ Generated answer: {result['answer'][:100]}...")
        print(f"📚 Sources: {len(result['sources'])}")

        return jsonify({
            "success": True,
            "question": question,
            "answer": result['answer'],
            "sources": result['sources']
        }), 200

    except Exception as e:
        print(f"❌ Chat error: {e}")
        import traceback
        traceback.print_exc()

        return jsonify({
            "success": False,
            "answer": f"Sorry, I encountered an error: {str(e)}",
            "sources": []
        }), 200  # ✅ Return 200 so error message is displayed

# Legacy endpoint for backward compatibility
@app.route("/api/amar/query", methods=["POST"])
def amar_query():
    """Query the knowledge base - redirects to chat endpoint"""
    return amar_chat()


@app.route("/api/amar/reset", methods=["POST"])
def amar_reset():
    """Reset the current job"""
    global current_job

    if current_job['status'] == 'running':
        return jsonify({"error": "Cannot reset while job is running"}), 400

    current_job = {
        'status': 'idle',
        'progress': 0,
        'message': '',
        'results': {}
    }

    return jsonify({"status": "reset"})


@app.route("/download/<filename>")
def download_file(filename):
    """Download results file"""
    return send_from_directory(
        RESULTS_FOLDER,
        filename,
        as_attachment=True
    )


# ============================================================
# STARTUP
# ============================================================

if __name__ == "__main__":
    print("\n" + "="*100)
    print("🚀 AMAR SYSTEM - STARTING FLASK SERVER")
    print("="*100 + "\n")

    if initialize_orchestrator():
        print("\n✅ System ready!")
        print("📡 Starting Flask server on http://localhost:5000")
        print("="*100 + "\n")

        app.run(debug=True, host='0.0.0.0', port=5000)
    else:
        print("\n❌ Failed to initialize system. Please check your configuration.")