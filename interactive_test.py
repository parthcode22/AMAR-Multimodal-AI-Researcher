from survey_agent import SurveyAgent
from rag_agent import RAGAgent


def main():


    print("\n" + "=" * 80)
    print("🎯 AMAR SYSTEM - INTERACTIVE TESTING")
    print("    Survey Agent + RAG Agent Integration")
    print("=" * 80 + "\n")


    print("Initializing agents...")
    survey = SurveyAgent()
    rag = RAGAgent()
    print("\n✅ Agents ready!\n")


    print("─" * 80)
    print("STEP 1: Define Your Research")
    print("─" * 80 + "\n")

    research_query = input("📚 Enter your research topic/question: ").strip()

    if not research_query:
        print("❌ No query entered. Exiting.")
        return

    print()
    max_papers_input = input("📄 How many papers to find? (default: 6): ").strip()
    max_papers = int(max_papers_input) if max_papers_input.isdigit() else 6


    print("\n" + "─" * 80)
    print("STEP 2: Finding Research Papers")
    print("─" * 80 + "\n")

    print(f"🔍 Searching for papers on: '{research_query}'")
    print(f"📊 Target: {max_papers} papers\n")

    papers = survey.get_papers_for_rag(query=research_query, max_results=max_papers)

    if not papers:
        print("\n❌ No papers found!")
        print("💡 Try:")
        print("   - A broader search term")
        print("   - Different keywords")
        print("   - Checking your internet connection")
        return


    print(f"\n✅ Found {len(papers)} papers with accessible PDFs:\n")
    print("─" * 80)

    for i, paper in enumerate(papers, 1):
        print(f"\n📄 Paper {i}:")
        print(f"   Title: {paper['title']}")
        print(f"   Authors: {paper['authors'][:80]}{'...' if len(paper['authors']) > 80 else ''}")
        print(f"   Year: {paper['year']}")
        print(f"   Source: {paper['source']}")

    print("\n" + "─" * 80)

    # Ask user confirmation
    proceed = input("\n🤔 Process these papers? (yes/no): ").strip().lower()

    if proceed not in ['yes', 'y']:
        print("❌ Operation cancelled.")
        return


    print("\n" + "─" * 80)
    print("STEP 3: Building Knowledge Base")
    print("─" * 80 + "\n")

    print("⏳ Processing papers... This may take a few minutes.\n")

    successful = 0
    failed = 0

    for i, paper in enumerate(papers, 1):
        print(f"[{i}/{len(papers)}] Processing: {paper['title'][:60]}...")

        success = rag.process_pdf(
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
            print(f"         ✅ Success\n")
        else:
            failed += 1
            print(f"         ❌ Failed\n")


    stats = rag.get_stats()

    print("─" * 80)
    print("📊 Knowledge Base Built Successfully!")
    print("─" * 80)
    print(f"\n✓ Papers processed: {successful}/{len(papers)}")
    if failed > 0:
        print(f"✗ Papers failed: {failed}")
    print(f"✓ Total text chunks: {stats['total_chunks']}")
    print(f"✓ Ready for queries!\n")


    print("=" * 80)
    print("STEP 4: Ask Questions About Your Research")
    print("=" * 80 + "\n")

    print("💡 Tips:")
    print("   - Ask specific questions about the papers")
    print("   - Type 'quit' or 'exit' to stop")
    print("   - Type 'stats' to see knowledge base info")
    print("   - Type 'papers' to list all papers\n")

    print("─" * 80 + "\n")

    question_count = 0

    while True:
        # Get question from user
        question = input("❓ Your question: ").strip()

        if not question:
            continue

        # Handle special commands
        if question.lower() in ['quit', 'exit', 'q']:
            print("\n👋 Thank you for using AMAR! Goodbye.\n")
            break

        if question.lower() == 'stats':
            print(f"\n📊 Knowledge Base Statistics:")
            print(f"   Total chunks: {stats['total_chunks']}")
            print(f"   Papers in database: {len(papers)}")
            print(f"   Embedding model: {stats['embedding_model']}")
            print(f"   Questions asked: {question_count}\n")
            continue

        if question.lower() == 'papers':
            print(f"\n📚 Papers in Knowledge Base:\n")
            for i, paper in enumerate(papers, 1):
                print(f"{i}. {paper['title']}")
                print(f"   {paper['authors'][:70]}... ({paper['year']})\n")
            continue


        question_count += 1
        print(f"\n🔍 Searching knowledge base...\n")

        results = rag.retrieve(question, n_results=5)

        if not results:
            print("❌ No relevant information found.")
            print("💡 Try rephrasing your question or asking about different topics.\n")
            continue


        print("─" * 80)
        print(f"📚 Found {len(results)} Relevant Chunks:")
        print("─" * 80 + "\n")

        for i, result in enumerate(results, 1):
            relevance = (1 - result['distance']) * 100

            print(f"Result {i}:")
            print(f"  📄 Source: {result['provenance']}")
            print(f"  📊 Relevance: {relevance:.1f}%")
            print(f"  📖 Paper: {result['metadata'].get('title', 'N/A')[:65]}...")
            print(f"  📅 Year: {result['metadata'].get('year', 'N/A')}")
            print(f"\n  💬 Content:")
            print(f"  {result['text'][:350]}...")
            print("\n" + "─" * 80 + "\n")


        more = input("Ask another question? (press Enter to continue, 'q' to quit): ").strip().lower()
        if more == 'q':
            print("\n👋 Thank you for using AMAR! Goodbye.\n")
            break
        print()


    print("\n" + "=" * 80)
    print("📊 SESSION SUMMARY")
    print("=" * 80)
    print(f"\nResearch Topic: {research_query}")
    print(f"Papers Processed: {successful}/{len(papers)}")
    print(f"Knowledge Base Chunks: {stats['total_chunks']}")
    print(f"Questions Asked: {question_count}")
    print("\n✅ Session completed successfully!")
    print("=" * 80 + "\n")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user. Goodbye!\n")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        print("Please check your configuration and try again.\n")