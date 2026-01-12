import os
import time
import hashlib
import requests
from pathlib import Path
from typing import List, Dict, Any, Optional
import fitz
from sentence_transformers import SentenceTransformer
import chromadb
from chromadb.config import Settings
from tqdm import tqdm
import rag_config as config
from openai import OpenAI
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class RAGAgent:

    def __init__(self):
        print("🤖 Initializing RAG Agent...")

        # Load embedding model
        print(f"📦 Loading embedding model: {config.EMBEDDING_MODEL_NAME}")
        self.embedding_model = SentenceTransformer(config.EMBEDDING_MODEL_NAME)

        # Initialize ChromaDB
        print(f"🗄️  Initializing ChromaDB at: {config.CHROMA_DB_DIR}")
        self.chroma_client = chromadb.PersistentClient(
            path=str(config.CHROMA_DB_DIR),
            settings=Settings(anonymized_telemetry=False)
        )

        # Get or create collection
        self.collection = self.chroma_client.get_or_create_collection(
            name=config.COLLECTION_NAME,
            metadata={"description": "Research papers knowledge base"}
        )

        # Initialize LLM client for answer generation
        self.llm_client = OpenAI(
            api_key=os.getenv("OPENAI_API_KEY"),
            base_url=os.getenv("OPENAI_BASE_URL")
        )

        print("✅ RAG Agent initialized successfully!")
        print(f"📊 Current collection size: {self.collection.count()} chunks\n")

    def download_pdf(self, pdf_url: str, paper_id: Optional[str] = None) -> Optional[str]:
        try:
            if paper_id:
                filename = f"{paper_id}.pdf"
            else:
                url_hash = hashlib.md5(pdf_url.encode()).hexdigest()[:10]
                filename = f"paper_{url_hash}.pdf"

            filepath = config.PDF_STORAGE_DIR / filename

            if filepath.exists():
                print(f"✓ PDF already exists: {filename}")
                return str(filepath)

            print(f"⬇️  Downloading: {pdf_url}")
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }

            response = requests.get(
                pdf_url,
                headers=headers,
                timeout=config.DOWNLOAD_TIMEOUT,
                stream=True
            )
            response.raise_for_status()

            with open(filepath, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)

            print(f"✅ Downloaded successfully: {filename}")
            return str(filepath)

        except requests.exceptions.RequestException as e:
            print(f"❌ Download failed: {e}")
            return None
        except Exception as e:
            print(f"❌ Error downloading PDF: {e}")
            return None

    def extract_text_from_pdf(self, pdf_path: str) -> List[Dict[str, Any]]:
        pages_data = []

        try:
            print(f"📄 Extracting text from: {Path(pdf_path).name}")
            doc = fitz.open(pdf_path)

            for page_num in range(len(doc)):
                page = doc[page_num]
                text = page.get_text()
                text = text.strip()

                if text:
                    pages_data.append({
                        'page_number': page_num + 1,
                        'text': text,
                        'file_name': Path(pdf_path).name
                    })

            doc.close()
            print(f"✅ Extracted {len(pages_data)} pages")

        except Exception as e:
            print(f"❌ Error extracting text: {e}")

        return pages_data

    def chunk_text(self, text: str, chunk_size: int = None, overlap: int = None) -> List[str]:
        chunk_size = chunk_size or config.CHUNK_SIZE
        overlap = overlap or config.CHUNK_OVERLAP

        words = text.split()
        chunks = []

        for i in range(0, len(words), chunk_size - overlap):
            chunk = ' '.join(words[i:i + chunk_size])
            if len(chunk.strip()) > 50:
                chunks.append(chunk)

        return chunks

    def process_pdf(self, pdf_url: str, paper_id: Optional[str] = None,
                    paper_metadata: Optional[Dict] = None) -> bool:
        print(f"\n{'=' * 60}")
        print(f"🔄 Processing PDF from: {pdf_url}")
        print(f"{'=' * 60}\n")

        pdf_path = self.download_pdf(pdf_url, paper_id)
        if not pdf_path:
            return False

        pages_data = self.extract_text_from_pdf(pdf_path)
        if not pages_data:
            print("❌ No text extracted from PDF")
            return False

        all_chunks = []
        all_metadata = []
        chunk_id = 0

        print(f"✂️  Chunking text...")
        for page_data in tqdm(pages_data):
            chunks = self.chunk_text(page_data['text'])

            for chunk in chunks:
                all_chunks.append(chunk)

                metadata = {
                    'file_name': page_data['file_name'],
                    'page_number': page_data['page_number'],
                    'chunk_id': chunk_id,
                    'paper_id': paper_id or page_data['file_name']
                }

                if paper_metadata:
                    metadata.update({
                        'title': paper_metadata.get('title', ''),
                        'authors': paper_metadata.get('authors', ''),
                        'year': paper_metadata.get('year', '')
                    })

                all_metadata.append(metadata)
                chunk_id += 1

        print(f"✅ Created {len(all_chunks)} chunks")

        print(f"🧮 Generating embeddings...")
        embeddings = self.embedding_model.encode(
            all_chunks,
            show_progress_bar=True,
            convert_to_numpy=True
        )

        print(f"💾 Storing in ChromaDB...")

        # ✅ FIXED: Generate unique IDs with timestamp to avoid duplicates
        timestamp = int(time.time() * 1000)
        ids = [f"{paper_id or 'paper'}_{timestamp}_{i}" for i in range(len(all_chunks))]

        self.collection.add(
            ids=ids,
            embeddings=embeddings.tolist(),
            documents=all_chunks,
            metadatas=all_metadata
        )

        print(f"✅ Successfully stored {len(all_chunks)} chunks in database")
        print(f"📊 Total chunks in collection: {self.collection.count()}")

        return True

    def retrieve(self, query: str, n_results: int = None,
                 filters: Optional[Dict] = None) -> List[Dict[str, Any]]:
        n_results = n_results or config.TOP_K_RESULTS

        print(f"\n🔍 Searching for: '{query}'")

        query_embedding = self.embedding_model.encode([query])[0]

        results = self.collection.query(
            query_embeddings=[query_embedding.tolist()],
            n_results=n_results,
            where=filters
        )

        retrieved_chunks = []

        for i in range(len(results['ids'][0])):
            chunk_data = {
                'text': results['documents'][0][i],
                'metadata': results['metadatas'][0][i],
                'distance': results['distances'][0][i],
                'provenance': f"[{results['metadatas'][0][i].get('title', results['metadatas'][0][i].get('file_name', 'unknown'))}:"
                              f"p{results['metadatas'][0][i].get('page_number', '?')}]"
            }
            retrieved_chunks.append(chunk_data)

        print(f"✅ Retrieved {len(retrieved_chunks)} relevant chunks\n")

        return retrieved_chunks

    def answer_question(self, question: str, n_results: int = 5) -> Dict[str, Any]:
        """
        🆕 NEW METHOD: Generate a clean answer from retrieved chunks using LLM
        """
        # Retrieve relevant chunks
        retrieved_chunks = self.retrieve(question, n_results=n_results)

        if not retrieved_chunks:
            return {
                'answer': "I don't have any relevant information in the ingested papers to answer this question.",
                'sources': []
            }

        # Format context from chunks
        context_parts = []
        sources = []

        for i, chunk in enumerate(retrieved_chunks, 1):
            context_parts.append(f"[Source {i}] {chunk['provenance']}\n{chunk['text']}\n")
            sources.append({
                'provenance': chunk['provenance'],
                'title': chunk['metadata'].get('title', 'Unknown'),
                'page': chunk['metadata'].get('page_number', '?')
            })

        context = "\n".join(context_parts)

        # System prompt for answer generation
        system_prompt = """You are a helpful research assistant. Answer questions based ONLY on the provided context from research papers.

Rules:
- Give concise, direct answers (2-5 sentences)
- Cite sources using [Source N] notation when referencing information
- If the context doesn't contain enough information, say "The provided papers don't contain enough information about this topic."
- Focus on the actual research findings and methodology, NOT author lists or paper metadata
- Use clear, accessible language
- Synthesize information from multiple sources when relevant"""

        user_prompt = f"""Context from research papers:

{context}

Question: {question}

Answer the question based on the context above. Be concise and cite your sources."""

        try:
            # Generate answer using LLM
            response = self.llm_client.chat.completions.create(
                model=os.getenv("OPENAI_MODEL", "llama-3.3-70b-versatile"),
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.3,
                max_tokens=500
            )

            answer = response.choices[0].message.content

            return {
                'answer': answer,
                'sources': sources[:3]  # Return top 3 sources
            }

        except Exception as e:
            print(f"❌ Error generating answer: {e}")
            return {
                'answer': f"Sorry, I encountered an error generating the answer: {str(e)}",
                'sources': []
            }

    def get_stats(self) -> Dict[str, Any]:
        """Get statistics about the knowledge base"""
        return {
            'total_chunks': self.collection.count(),
            'collection_name': config.COLLECTION_NAME,
            'embedding_model': config.EMBEDDING_MODEL_NAME,
            'db_path': str(config.CHROMA_DB_DIR)
        }

    def clear_database(self):
        """Clear all data from the collection (use with caution!)"""
        response = input("⚠️  Are you sure you want to clear the database? (yes/no): ")
        if response.lower() == 'yes':
            self.chroma_client.delete_collection(config.COLLECTION_NAME)
            self.collection = self.chroma_client.create_collection(config.COLLECTION_NAME)
            print("✅ Database cleared")
        else:
            print("❌ Operation cancelled")


if __name__ == "__main__":
    # Initialize RAG Agent
    rag = RAGAgent()

    # Example: Process a PDF
    pdf_url = "https://arxiv.org/pdf/1706.03762.pdf"

    paper_metadata = {
        'title': 'Attention Is All You Need',
        'authors': 'Vaswani et al.',
        'year': '2017',
        'paper_id': 'vaswani2017'
    }

    success = rag.process_pdf(
        pdf_url=pdf_url,
        paper_id='vaswani2017',
        paper_metadata=paper_metadata
    )

    if success:
        # Test the new answer_question method
        question = "What is the self-attention mechanism?"
        result = rag.answer_question(question)

        print("\n" + "=" * 60)
        print("💬 QUESTION & ANSWER:")
        print("=" * 60 + "\n")
        print(f"Q: {question}\n")
        print(f"A: {result['answer']}\n")
        print(f"📚 Sources: {len(result['sources'])}")
        for i, source in enumerate(result['sources'], 1):
            print(f"  {i}. {source['title']} (Page {source['page']})")

        # Stats
        stats = rag.get_stats()
        print(f"\n📊 Knowledge Base Stats:")
        print(f"Total chunks: {stats['total_chunks']}")
        print(f"Model: {stats['embedding_model']}")