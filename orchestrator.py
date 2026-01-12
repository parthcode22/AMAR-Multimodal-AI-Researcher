"""
AMAR System Orchestrator - FINAL INTEGRATED VERSION
Coordinates all agents: Survey → RAG → Writer → Critic → Reviewer
"""

import os
import time
import json
from typing import Dict, List, Any, Optional
from datetime import datetime

# Import agents from current project
from survey_agent import SurveyAgent
from rag_agent import RAGAgent
from writer_agent import run_writer_agent
from critic_agent import run_critic_agent
from reviewer_agent import review_literature

# Import models for Writer Agent
from models import WriterInput, SubQuestion, EvidenceItem


class AMAROrchestrator:
    """
    Main orchestrator that manages the complete AMAR research pipeline
    """

    def __init__(self):
        """Initialize the orchestrator and all agents"""
        print("\n" + "=" * 100)
        print("🚀 AMAR SYSTEM - AUTONOMOUS MULTI-AGENT RESEARCHER")
        print("=" * 100 + "\n")

        print("⏳ Initializing all agents...\n")

        # Track initialization status
        self.agents_status = {
            'survey': False,
            'rag': False,
            'writer': True,  # Always available (function-based)
            'critic': True,  # Always available (function-based)
            'reviewer': True  # Always available (function-based)
        }

        # Initialize Survey and RAG agents
        self._initialize_survey_agent()
        self._initialize_rag_agent()

        # Store research results
        self.results = {
            'research_query': '',
            'timestamp': '',
            'papers_found': [],
            'papers_processed': [],
            'knowledge_base_stats': {},
            'literature_review': '',
            'critic_feedback': {},
            'reviewer_scores': {},
            'final_report': ''
        }

        print("\n✅ Orchestrator initialization complete!\n")
        self._print_agent_status()

    def _initialize_survey_agent(self):
        """Initialize Survey Agent"""
        try:
            print("1️⃣ Initializing Survey Agent...")
            self.survey_agent = SurveyAgent()
            self.agents_status['survey'] = True
            print("   ✅ Survey Agent ready\n")
        except Exception as e:
            print(f"   ❌ Survey Agent failed: {e}\n")
            self.survey_agent = None

    def _initialize_rag_agent(self):
        """Initialize RAG Agent"""
        try:
            print("2️⃣ Initializing RAG Agent...")
            self.rag_agent = RAGAgent()
            self.agents_status['rag'] = True
            print("   ✅ RAG Agent ready\n")
        except Exception as e:
            print(f"   ❌ RAG Agent failed: {e}\n")
            self.rag_agent = None

    def _print_agent_status(self):
        """Print status of all agents"""
        print("─" * 100)
        print("📊 Agent Status:")
        print("─" * 100)

        print(f"   ✅ Survey Agent    - {'Active' if self.agents_status['survey'] else 'Inactive'}")
        print(f"   ✅ RAG Agent       - {'Active' if self.agents_status['rag'] else 'Inactive'}")
        print(f"   ✅ Writer Agent    - Active")
        print(f"   ✅ Critic Agent    - Active")
        print(f"   ✅ Reviewer Agent  - Active")
        print("─" * 100 + "\n")

    def run_survey_agent(self, research_query: str, max_papers: int = 10) -> List[Dict]:
        """Run Survey Agent to find papers"""
        print("\n" + "=" * 100)
        print("📖 STEP 1: SURVEY AGENT - Finding Research Papers")
        print("=" * 100 + "\n")

        if not self.agents_status['survey']:
            print("❌ Survey Agent not available!")
            return []

        start_time = time.time()

        try:
            papers = self.survey_agent.get_papers_for_rag(
                query=research_query,
                max_results=max_papers
            )

            elapsed = time.time() - start_time

            print(f"\n✅ Survey Agent completed in {elapsed:.2f} seconds")
            print(f"📊 Found {len(papers)} papers with accessible PDFs\n")

            if papers:
                print("─" * 100)
                print("📚 Papers Found:")
                print("─" * 100)
                for i, paper in enumerate(papers, 1):
                    print(f"\n{i}. {paper['title']}")
                    print(f"   Authors: {paper['authors'][:80]}...")
                    print(f"   Year: {paper['year']} | Source: {paper['source']}")
                print("\n" + "─" * 100 + "\n")

            self.results['papers_found'] = papers
            return papers

        except Exception as e:
            print(f"❌ Survey Agent error: {e}")
            return []

    def run_rag_agent(self, papers: List[Dict]) -> bool:
        """Run RAG Agent to build knowledge base"""
        print("\n" + "=" * 100)
        print("🗄️  STEP 2: RAG AGENT - Building Knowledge Base")
        print("=" * 100 + "\n")

        if not self.agents_status['rag']:
            print("❌ RAG Agent not available!")
            return False

        if not papers:
            print("❌ No papers to process!")
            return False

        start_time = time.time()
        successful = 0
        failed = 0

        print(f"⏳ Processing {len(papers)} papers...\n")

        for i, paper in enumerate(papers, 1):
            print(f"[{i}/{len(papers)}] Processing: {paper['title'][:70]}...")

            try:
                success = self.rag_agent.process_pdf(
                    pdf_url=paper['pdf_url'],
                    paper_id=paper['paper_id'],
                    paper_metadata={
                        'title': paper['title'],
                        'authors': paper['authors'],
                        'year': paper['year'],
                        'source': paper['source']
                    }
                )

                if success:
                    successful += 1
                    self.results['papers_processed'].append(paper)
                    print(f"         ✅ Success\n")
                else:
                    failed += 1
                    print(f"         ❌ Failed\n")

            except Exception as e:
                failed += 1
                print(f"         ❌ Error: {e}\n")

        elapsed = time.time() - start_time

        stats = self.rag_agent.get_stats()
        self.results['knowledge_base_stats'] = stats

        print("─" * 100)
        print("📊 RAG Agent Summary:")
        print("─" * 100)
        print(f"   ✅ Papers processed successfully: {successful}/{len(papers)}")
        if failed > 0:
            print(f"   ❌ Papers failed: {failed}")
        print(f"   📦 Total chunks in knowledge base: {stats['total_chunks']}")
        print(f"   ⏱️  Processing time: {elapsed:.2f} seconds")
        print("─" * 100 + "\n")

        return successful > 0

    def run_writer_agent(self, research_query: str) -> str:
        """Run Writer Agent to generate literature review"""
        print("\n" + "=" * 100)
        print("✍️  STEP 3: WRITER AGENT - Generating Literature Review")
        print("=" * 100 + "\n")

        try:
            start_time = time.time()

            print("📝 Preparing sub-questions and evidence...")

            # Generate sub-questions from main query
            sub_questions = self._generate_sub_questions(research_query)

            # Retrieve evidence for each sub-question
            evidence = self._retrieve_evidence_for_subquestions(sub_questions)

            print(f"✅ Generated {len(sub_questions)} sub-questions")
            print(f"✅ Retrieved {len(evidence)} evidence chunks\n")

            # Create WriterInput
            writer_input = WriterInput(
                topic=research_query,
                sub_questions=sub_questions,
                evidence=evidence
            )

            print("📝 Calling Writer Agent...\n")

            # Call Writer Agent
            writer_output = run_writer_agent(writer_input)

            review_text = writer_output.review_text

            elapsed = time.time() - start_time

            print(f"✅ Literature review generated in {elapsed:.2f} seconds")
            print(f"📄 Review length: {len(review_text)} characters")
            print(f"📋 Sections: {', '.join(writer_output.sections.keys())}\n")

            self.results['literature_review'] = review_text
            self.results['writer_sections'] = writer_output.sections

            return review_text

        except Exception as e:
            print(f"❌ Writer Agent error: {e}\n")
            return ""

    def _generate_sub_questions(self, research_query: str) -> List[SubQuestion]:
        """Generate sub-questions from main research query"""
        # Simple heuristic-based sub-questions
        sub_questions = [
            SubQuestion(
                id="sq1",
                question=f"What are the main approaches in {research_query}?",
                priority=1
            ),
            SubQuestion(
                id="sq2",
                question=f"What are the key findings about {research_query}?",
                priority=2
            ),
            SubQuestion(
                id="sq3",
                question=f"What methods are commonly used in {research_query}?",
                priority=3
            ),
            SubQuestion(
                id="sq4",
                question=f"What are the limitations and challenges in {research_query}?",
                priority=4
            ),
            SubQuestion(
                id="sq5",
                question=f"What are future directions for {research_query}?",
                priority=5
            )
        ]
        return sub_questions

    def _retrieve_evidence_for_subquestions(self, sub_questions: List[SubQuestion]) -> List[EvidenceItem]:
        """Retrieve evidence chunks for each sub-question"""
        all_evidence = []

        for sq in sub_questions:
            # Query RAG Agent
            results = self.rag_agent.retrieve(sq.question, n_results=5)

            # Convert to EvidenceItem format
            for result in results:
                evidence = EvidenceItem(
                    sub_question_id=sq.id,
                    text=result['text'],
                    provenance=result['provenance'],
                    score=1 - result['distance']  # Convert distance to similarity score
                )
                all_evidence.append(evidence)

        return all_evidence

    def run_critic_agent(self, literature_review: str) -> Dict:
        """Run Critic Agent to review the draft"""
        print("\n" + "=" * 100)
        print("🔍 STEP 4: CRITIC AGENT - Reviewing Draft")
        print("=" * 100 + "\n")

        try:
            start_time = time.time()

            print("📝 Preparing evidence snippets for critic...\n")

            # Get evidence snippets (text only)
            evidence_snippets = [
                ev.text for ev in self._retrieve_evidence_for_subquestions(
                    self._generate_sub_questions(self.results['research_query'])
                )
            ]

            print("🔍 Calling Critic Agent...\n")

            # Call Critic Agent
            critic_feedback = run_critic_agent(
                review_text=literature_review,
                evidence_snippets=evidence_snippets
            )

            elapsed = time.time() - start_time

            print(f"✅ Critic analysis completed in {elapsed:.2f} seconds")
            print(f"📋 Issues identified: {len(critic_feedback.get('issues', []))}")
            print(f"💡 Suggestions: {len(critic_feedback.get('improvement_suggestions', []))}\n")

            # Display issues
            if critic_feedback.get('issues'):
                print("🔴 Issues Found:")
                for i, issue in enumerate(critic_feedback['issues'][:3], 1):  # Show first 3
                    print(f"   {i}. {issue}")
                print()

            self.results['critic_feedback'] = critic_feedback
            return critic_feedback

        except Exception as e:
            print(f"❌ Critic Agent error: {e}\n")
            return {"issues": [], "improvement_suggestions": []}

    def run_reviewer_agent(self, literature_review: str, critic_feedback: Dict) -> Dict:
        """Run Reviewer Agent to grade the final output"""
        print("\n" + "=" * 100)
        print("⭐ STEP 5: REVIEWER AGENT - Final Grading")
        print("=" * 100 + "\n")

        try:
            start_time = time.time()

            print("⭐ Calling Reviewer Agent...\n")

            # Call Reviewer Agent
            reviewer_scores = review_literature(
                review_text=literature_review,
                critic_report=critic_feedback
            )

            elapsed = time.time() - start_time

            print(f"✅ Review completed in {elapsed:.2f} seconds")
            print(f"📊 Decision: {reviewer_scores.get('decision', 'N/A')}\n")

            # Display scores
            if reviewer_scores.get('scores'):
                print("📊 Scores:")
                print("─" * 50)
                for criterion, details in reviewer_scores['scores'].items():
                    score = details.get('score', 'N/A')
                    print(f"   {criterion}: {score}/5")
                print("─" * 50 + "\n")

            self.results['reviewer_scores'] = reviewer_scores
            return reviewer_scores

        except Exception as e:
            print(f"❌ Reviewer Agent error: {e}\n")
            return {"scores": {}, "decision": "Error", "comments": str(e)}

    def run_complete_pipeline(self, research_query: str, max_papers: int = 10):
        """Run the complete AMAR pipeline"""
        print("\n" + "=" * 100)
        print(f"🎯 STARTING COMPLETE AMAR PIPELINE")
        print(f"📚 Research Query: {research_query}")
        print(f"📄 Max Papers: {max_papers}")
        print("=" * 100 + "\n")

        self.results['research_query'] = research_query
        self.results['timestamp'] = datetime.now().isoformat()

        start_time = time.time()

        # Step 1: Survey Agent
        papers = self.run_survey_agent(research_query, max_papers)
        if not papers:
            print("❌ Pipeline stopped: No papers found")
            return self.results

        # Step 2: RAG Agent
        success = self.run_rag_agent(papers)
        if not success:
            print("❌ Pipeline stopped: Failed to build knowledge base")
            return self.results

        # Step 3: Writer Agent
        literature_review = self.run_writer_agent(research_query)
        if not literature_review:
            print("❌ Pipeline stopped: Failed to generate review")
            return self.results

        # Step 4: Critic Agent
        critic_feedback = self.run_critic_agent(literature_review)

        # Step 5: Reviewer Agent
        reviewer_scores = self.run_reviewer_agent(literature_review, critic_feedback)

        total_time = time.time() - start_time

        # Print final summary
        self._print_final_summary(total_time)

        return self.results

    def _print_final_summary(self, total_time: float):
        """Print final pipeline summary"""
        print("\n" + "=" * 100)
        print("✅ AMAR PIPELINE COMPLETED!")
        print("=" * 100 + "\n")

        print("📊 Final Summary:")
        print("─" * 100)
        print(f"   Research Query: {self.results['research_query']}")
        print(f"   Papers Found: {len(self.results['papers_found'])}")
        print(f"   Papers Processed: {len(self.results['papers_processed'])}")
        print(f"   Knowledge Base Chunks: {self.results['knowledge_base_stats'].get('total_chunks', 0)}")
        print(f"   Review Length: {len(self.results.get('literature_review', ''))} characters")
        print(f"   Final Decision: {self.results.get('reviewer_scores', {}).get('decision', 'N/A')}")
        print(f"   Total Execution Time: {total_time:.2f} seconds ({total_time / 60:.1f} minutes)")
        print("─" * 100 + "\n")

        print("=" * 100 + "\n")

    def query_knowledge_base(self, query: str, n_results: int = 5):
        """Query the knowledge base directly"""
        if not self.agents_status['rag']:
            print("❌ RAG Agent not available!")
            return []

        print(f"\n🔍 Querying: '{query}'\n")
        results = self.rag_agent.retrieve(query, n_results=n_results)

        if not results:
            print("❌ No results found\n")
            return []

        print(f"📚 Top {len(results)} Results:\n")
        print("─" * 100)

        for i, result in enumerate(results, 1):
            print(f"\n{i}. {result['provenance']}")
            print(f"   Paper: {result['metadata'].get('title', 'N/A')[:70]}...")
            print(f"   Relevance: {(1 - result['distance']) * 100:.1f}%")
            print(f"   Text: {result['text'][:200]}...")

        print("\n" + "─" * 100 + "\n")
        return results

    def save_results(self, filename: str = "amar_results.json"):
        """Save results to JSON file"""
        try:
            # Convert results to JSON-serializable format
            save_data = {
                'research_query': self.results['research_query'],
                'timestamp': self.results['timestamp'],
                'papers_found_count': len(self.results['papers_found']),
                'papers_processed_count': len(self.results['papers_processed']),
                'knowledge_base_chunks': self.results['knowledge_base_stats'].get('total_chunks', 0),
                'literature_review': self.results.get('literature_review', ''),
                'critic_feedback': self.results.get('critic_feedback', {}),
                'reviewer_scores': self.results.get('reviewer_scores', {})
            }

            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(save_data, f, indent=2, ensure_ascii=False)
            print(f"✅ Results saved to {filename}")
        except Exception as e:
            print(f"❌ Failed to save results: {e}")


# ============================================================
# MAIN EXECUTION
# ============================================================
if __name__ == "__main__":
    orchestrator = AMAROrchestrator()

    research_query = "transformer architectures in natural language processing"

    results = orchestrator.run_complete_pipeline(
        research_query=research_query,
        max_papers=4  # Reduced for faster testing
    )

    # Save results
    orchestrator.save_results("amar_final_results.json")

    print("\n🎉 AMAR System execution complete!")