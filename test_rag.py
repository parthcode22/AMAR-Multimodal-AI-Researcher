from rag_agent import RAGAgent


def test_basic_functionality():

    print("\n" + "=" * 80)
    print("🧪 TESTING RAG AGENT - BASIC FUNCTIONALITY")
    print("=" * 80 + "\n")


    rag = RAGAgent()


    test_papers = [
        {
            'url': 'https://arxiv.org/pdf/1706.03762.pdf',
            'paper_id': 'vaswani2017',
            'metadata': {
                'title': 'Attention Is All You Need',
                'authors': 'Vaswani et al.',
                'year': '2017'
            }
        },
        {
            'url': 'https://arxiv.org/pdf/1810.04805.pdf',
            'paper_id': 'devlin2018',
            'metadata': {
                'title': 'BERT: Pre-training of Deep Bidirectional Transformers',
                'authors': 'Devlin et al.',
                'year': '2018'
            }
        }
    ]


    for paper in test_papers:
        print(f"\n{'=' * 80}")
        print(f"Processing: {paper['metadata']['title']}")
        print(f"{'=' * 80}\n")

        success = rag.process_pdf(
            pdf_url=paper['url'],
            paper_id=paper['paper_id'],
            paper_metadata=paper['metadata']
        )

        if success:
            print(f"✅ Successfully processed: {paper['paper_id']}")
        else:
            print(f"❌ Failed to process: {paper['paper_id']}")

    return rag


def test_retrieval(rag: RAGAgent):


    print("\n" + "=" * 80)
    print("🧪 TESTING RETRIEVAL FUNCTIONALITY")
    print("=" * 80 + "\n")

    test_queries = [
        "What is self-attention mechanism?",
        "How does BERT work?",
        "What are the limitations of transformer models?",
        "Explain the architecture of transformers"
    ]

    for query in test_queries:
        print(f"\n{'─' * 80}")
        print(f"Query: {query}")
        print(f"{'─' * 80}\n")

        results = rag.retrieve(query, n_results=3)

        for i, result in enumerate(results, 1):
            print(f"\n📄 Result {i} - {result['provenance']}")
            print(f"   Distance: {result['distance']:.4f}")
            print(f"   Paper: {result['metadata'].get('title', 'N/A')}")
            print(f"   Text: {result['text'][:250]}...")
            print()


def test_filtered_retrieval(rag: RAGAgent):


    print("\n" + "=" * 80)
    print("🧪 TESTING FILTERED RETRIEVAL")
    print("=" * 80 + "\n")

    # Search only in BERT paper
    query = "What is masked language modeling?"
    filters = {'paper_id': 'devlin2018'}

    print(f"Query: {query}")
    print(f"Filter: Only search in BERT paper (devlin2018)\n")

    results = rag.retrieve(query, n_results=3, filters=filters)

    for i, result in enumerate(results, 1):
        print(f"\n📄 Result {i}")
        print(f"   Provenance: {result['provenance']}")
        print(f"   Paper: {result['metadata'].get('title', 'N/A')}")
        print(f"   Text: {result['text'][:200]}...")


def display_stats(rag: RAGAgent):


    print("\n" + "=" * 80)
    print("📊 KNOWLEDGE BASE STATISTICS")
    print("=" * 80 + "\n")

    stats = rag.get_stats()

    print(f"Collection Name: {stats['collection_name']}")
    print(f"Total Chunks: {stats['total_chunks']}")
    print(f"Embedding Model: {stats['embedding_model']}")
    print(f"Database Path: {stats['db_path']}")
    print()


def main():
    rag = test_basic_functionality()
    test_retrieval(rag)
    test_filtered_retrieval(rag)
    display_stats(rag)

    print("\n" + "=" * 80)
    print("✅ ALL TESTS COMPLETED!")
    print("=" * 80 + "\n")


if __name__ == "__main__":
    main()