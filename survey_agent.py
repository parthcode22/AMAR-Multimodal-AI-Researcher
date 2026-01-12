import arxiv
import requests
import time
import os
import re
from typing import List, Dict, Optional
from dotenv import load_dotenv

load_dotenv()
SEMANTIC_BASE = "https://api.semanticscholar.org/graph/v1/paper/search"
SEMANTIC_FIELDS = "title,authors,abstract,year,externalIds,url,openAccessPdf"
SEMANTIC_API_KEY = os.getenv("SEMANTIC_API_KEY")


def clean_query(query: str) -> str:
    """
    Clean conversational queries to better academic search terms.
    Removes question words and focuses on key technical terms.
    """
    # Remove common question words
    question_words = ['what', 'is', 'are', 'the', 'how', 'why', 'when', 'where', 'who', 'which', 'can', 'does']

    # Convert to lowercase and split
    words = query.lower().split()

    # Remove question words
    cleaned_words = [w for w in words if w not in question_words and len(w) > 2]

    # Rejoin
    cleaned = ' '.join(cleaned_words)

    # If query was too conversational and resulted in very short query, use original
    if len(cleaned) < 5 and len(query) > 10:
        cleaned = query

    print(f"🔧 Query cleaning: '{query}' -> '{cleaned}'")
    return cleaned


def rate_limited(min_interval: float):
    def deco(f):
        last = {"t": 0.0}

        def wrapper(*args, **kwargs):
            now = time.time()
            elapsed = now - last["t"]
            wait = min_interval - elapsed
            if wait > 0:
                time.sleep(wait)
            res = f(*args, **kwargs)
            last["t"] = time.time()
            return res

        return wrapper

    return deco


def download_pdf(url: str, save_path: str) -> bool:
    """Download PDF from URL and save to local path"""
    try:
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        with open(save_path, 'wb') as f:
            f.write(response.content)
        print(f"✅ Downloaded: {os.path.basename(save_path)}")
        return True
    except Exception as e:
        print(f"❌ Failed to download {url}: {e}")
        return False


@rate_limited(3.0)
def search_arxiv(
        query: str,
        max_results: int = 5,
        download_pdfs: bool = False,
        download_folder: str = "arxiv_pdfs"
) -> List[Dict]:
    os.makedirs(download_folder, exist_ok=True)

    # Clean the query for better results
    cleaned_query = clean_query(query)
    print(f"🔍 Searching arXiv for: '{cleaned_query}'")

    search = arxiv.Search(
        query=cleaned_query,
        max_results=max_results,
        sort_by=arxiv.SortCriterion.Relevance
    )

    out = []
    for r in search.results():
        pdf_path = None
        if download_pdfs:
            pdf_filename = f"{r.get_short_id()}.pdf"
            pdf_path = os.path.join(download_folder, pdf_filename)
            success = download_pdf(r.pdf_url, pdf_path)
            if not success:
                pdf_path = None

        out.append({
            "source": "arXiv",
            "id": r.get_short_id(),
            "paper_id": r.get_short_id(),
            "title": r.title.strip(),
            "authors": ", ".join([a.name for a in r.authors]),
            "abstract": r.summary.strip(),
            "pdf_url": r.pdf_url,
            "year": str(r.published.year),
            "published": r.published.isoformat(),
            "pdf_path": pdf_path
        })

    print(f"✅ Found {len(out)} papers from arXiv\n")
    return out


@rate_limited(0.5)
def search_semantic_scholar(
        query: str,
        max_results: int = 5,
        api_key: Optional[str] = SEMANTIC_API_KEY,
        download_pdfs: bool = False,
        download_folder: str = "semantic_pdfs"
) -> List[Dict]:
    os.makedirs(download_folder, exist_ok=True)

    # Clean the query for better results
    cleaned_query = clean_query(query)
    print(f"🔍 Searching Semantic Scholar for: '{cleaned_query}'")

    params = {
        "query": cleaned_query,
        "limit": max_results,
        "fields": SEMANTIC_FIELDS
    }

    headers = {}
    if api_key:
        headers["x-api-key"] = api_key

    resp = requests.get(SEMANTIC_BASE, params=params, headers=headers, timeout=15)
    resp.raise_for_status()

    data = resp.json().get("data", [])
    out = []

    for p in data:
        authors = [a.get("name") for a in p.get("authors", [])]
        pdf_url = None
        pdf_path = None

        # Try to get PDF URL
        external_ids = p.get("externalIds", {})
        if "ArXiv" in external_ids:
            arxiv_id = external_ids.get("ArXiv")
            if arxiv_id:
                pdf_url = f"https://arxiv.org/pdf/{arxiv_id}.pdf"
        elif p.get("openAccessPdf"):
            pdf_url = p.get("openAccessPdf", {}).get("url")

        # Download PDF if requested
        if download_pdfs and pdf_url:
            pdf_filename = f"{p.get('paperId', 'unknown')[:10]}.pdf"
            pdf_path = os.path.join(download_folder, pdf_filename)
            success = download_pdf(pdf_url, pdf_path)
            if not success:
                pdf_path = None

        out.append({
            "source": "SemanticScholar",
            "id": p.get("paperId"),
            "paper_id": p.get("paperId")[:10] if p.get("paperId") else "unknown",
            "title": p.get("title"),
            "authors": ", ".join(authors),
            "abstract": p.get("abstract") or "",
            "url": p.get("url"),
            "pdf_url": pdf_url,
            "year": str(p.get("year")) if p.get("year") else "N/A",
            "pdf_path": pdf_path
        })

    print(f"✅ Found {len(out)} papers from Semantic Scholar\n")
    return out


class SurveyAgent:

    def __init__(self, semantic_api_key: Optional[str] = None):
        """
        Initialize Survey Agent

        Args:
            semantic_api_key: Optional API key for Semantic Scholar
        """
        self.semantic_api_key = semantic_api_key or SEMANTIC_API_KEY
        print("📚 Survey Agent initialized")

    def search_papers(
            self,
            query: str,
            max_results_per_source: int = 5,
            sources: List[str] = ["arxiv", "semantic_scholar"],
            download_pdfs: bool = False
    ) -> List[Dict]:

        print("\n" + "=" * 80)
        print(f"📖 SURVEY AGENT: Searching for '{query}'")
        print("=" * 80 + "\n")

        all_papers = []

        if "arxiv" in sources:
            try:
                arxiv_papers = search_arxiv(
                    query=query,
                    max_results=max_results_per_source,
                    download_pdfs=download_pdfs,
                    download_folder="arxiv_pdfs"
                )
                all_papers.extend(arxiv_papers)
            except Exception as e:
                print(f"❌ arXiv search failed: {e}\n")

        if "semantic_scholar" in sources:
            try:
                semantic_papers = search_semantic_scholar(
                    query=query,
                    max_results=max_results_per_source,
                    api_key=self.semantic_api_key,
                    download_pdfs=download_pdfs,
                    download_folder="semantic_pdfs"
                )
                all_papers.extend(semantic_papers)
            except Exception as e:
                print(f"❌ Semantic Scholar search failed: {e}\n")

        all_papers = self._deduplicate_papers(all_papers)

        print(f"\n📊 Total unique papers found: {len(all_papers)}")
        print("=" * 80 + "\n")

        return all_papers

    def _deduplicate_papers(self, papers: List[Dict]) -> List[Dict]:

        if not papers:
            return []

        unique_papers = []
        seen_titles = set()

        for paper in papers:
            title_normalized = paper.get("title", "").lower().strip()
            if title_normalized and title_normalized not in seen_titles:
                seen_titles.add(title_normalized)
                unique_papers.append(paper)

        if len(papers) > len(unique_papers):
            print(f"🔄 Removed {len(papers) - len(unique_papers)} duplicate papers")

        return unique_papers

    def get_papers_for_rag(self, query: str, max_results: int = 10) -> List[Dict]:
        """
        Get papers formatted for RAG Agent with query cleaning
        """
        # Split between sources
        per_source = max_results // 2

        papers = self.search_papers(
            query=query,
            max_results_per_source=per_source,
            sources=["arxiv", "semantic_scholar"],
            download_pdfs=False  # RAG Agent will download
        )

        rag_formatted = []
        for paper in papers[:max_results]:
            # Only include papers with PDF URLs
            if paper.get("pdf_url"):
                rag_formatted.append({
                    "pdf_url": paper["pdf_url"],
                    "paper_id": paper["paper_id"],
                    "title": paper["title"],
                    "authors": paper["authors"],
                    "year": paper["year"],
                    "source": paper["source"]
                })

        print(f"\n✅ Prepared {len(rag_formatted)} papers for RAG Agent")
        return rag_formatted


if __name__ == "__main__":
    # Initialize Survey Agent
    survey = SurveyAgent()

    # Test with conversational query
    query = "what is single phase transformer"
    papers = survey.search_papers(query, max_results_per_source=3)

    # Display results
    print("\n" + "=" * 80)
    print("📚 SEARCH RESULTS")
    print("=" * 80 + "\n")

    for i, paper in enumerate(papers, 1):
        print(f"{i}. {paper['title']}")
        print(f"   Authors: {paper['authors']}")
        print(f"   Year: {paper['year']}")
        print(f"   Source: {paper['source']}")
        print(f"   PDF: {paper.get('pdf_url', 'Not available')}")
        print()

    print("\n" + "=" * 80)
    print("🔗 RAG-FORMATTED PAPERS")
    print("=" * 80 + "\n")

    rag_papers = survey.get_papers_for_rag(query, max_results=5)
    for paper in rag_papers:
        print(f"✓ {paper['title'][:60]}... [{paper['source']}]")