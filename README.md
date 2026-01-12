# AMAR - Autonomous Multi-Agent Researcher

> An intelligent system that automates academic literature review generation through coordinated AI agents

## 🎯 What is AMAR?

AMAR is an automated research assistant that reads academic papers, understands their content, and writes comprehensive literature reviews. It uses five specialized AI agents working together to search, analyze, and synthesize research from multiple sources.

**Think of it as having a team of research assistants:**
- One finds the papers
- One reads and organizes them
- One writes the review
- One checks the quality
- One grades the final work

## ✨ Key Features

🔍 **Smart Paper Discovery** - Automatically searches arXiv and Semantic Scholar for relevant research  
📚 **Knowledge Base Builder** - Processes PDFs and creates a searchable database  
✍️ **Literature Review Generator** - Writes well-structured academic reviews with citations  
🔎 **Quality Assurance** - Multi-stage review and grading process  
💬 **Interactive Chat** - Ask questions about the ingested research papers  
🌐 **Web Dashboard** - Modern interface to control and monitor the entire process  

## 🏗️ How It Works

### The Five-Agent Pipeline

```
Research Topic → Survey Agent → RAG Agent → Writer Agent → Critic Agent → Reviewer Agent → Final Review
```

#### 1️⃣ Survey Agent
Searches academic databases and finds relevant papers with accessible PDFs. Collects metadata like titles, authors, publication year, and citation counts.

#### 2️⃣ RAG Agent (Knowledge Base)
Downloads papers, extracts text, breaks it into chunks, and stores everything in a vector database. This creates a searchable knowledge base of all the research.

#### 3️⃣ Writer Agent
Generates a comprehensive literature review by querying the knowledge base. Creates structured sections with proper citations and synthesizes information from multiple sources.

#### 4️⃣ Critic Agent
Reviews the generated draft for quality, coherence, and accuracy. Identifies gaps, suggests improvements, and ensures academic standards are met.

#### 5️⃣ Reviewer Agent
Grades the final review on six criteria (Clarity, Rigor, Novelty, Coherence, Evidence Use, Citation Correctness) and provides a decision: Accept, Minor Revision, Major Revision, or Reject.

## 🎨 User Interface

Modern web interface with three main sections:

**Research Pipeline**
- Enter research topic
- Set number of papers to analyze
- Monitor real-time progress
- View completion status

**Results Dashboard**
- Literature review overview
- Key findings and evidence snippets
- Quality evaluation scores
- Citation list

**Chat with RAG**
- Ask questions about the papers
- Get AI-generated answers with sources
- Explore specific topics in depth

## 📊 What AMAR Produces

### Literature Review Structure
- **Introduction** - Background and research significance
- **Current Approaches** - Overview of existing methods
- **Key Findings** - Important results from surveyed papers
- **Challenges & Limitations** - Open problems and obstacles
- **Future Directions** - Emerging trends and opportunities
- **Conclusion** - Summary and implications

### Quality Metrics
Each review is scored on:
- **Clarity** (1-5) - How easy to understand
- **Rigor** (1-5) - Depth of analysis
- **Novelty** (1-5) - Original insights
- **Coherence** (1-5) - Logical flow
- **Evidence Use** (1-5) - Support for claims
- **Citation Correctness** (1-5) - Accuracy of references

## 🛠️ Technologies

**AI & ML**
- Large Language Models (GPT-4, Llama)
- Sentence Transformers for embeddings
- Vector database (ChromaDB)

**Backend**
- Python & Flask
- OpenAI/Groq API integration
- PDF processing pipeline

**Frontend**
- Modern responsive design
- Real-time progress updates
- Interactive chat interface

**Academic APIs**
- arXiv API
- Semantic Scholar API

## 💡 Use Cases

📖 **Students** - Quickly understand a new research field  
🎓 **Researchers** - Get comprehensive literature overviews  
👨‍🏫 **Educators** - Prepare teaching materials on emerging topics  
🏢 **Organizations** - Stay updated on industry research trends  

## 📈 Performance Highlights

- Processes 6-10 research papers in under 5 minutes
- Generates 2000+ word literature reviews
- Creates searchable knowledge base with 1000+ text chunks
- Responds to chat queries in under 1 second
- Maintains citation accuracy and provenance tracking

## 🔮 Future Vision

🌍 **Multi-language Support** - Analyze papers in any language  
🤝 **Collaborative Features** - Team-based research workflows  
📄 **Export Options** - LaTeX, Word, PDF formats  
🔗 **More Databases** - PubMed, IEEE Xplore, Google Scholar  
✅ **Fact Verification** - Automated claim checking  
🤖 **CrewAI Migration** - Enhanced agent coordination  

## 🎥 Demo

> <img width="2531" height="1257" alt="Screenshot 2025-12-13 164315" src="https://github.com/user-attachments/assets/d0f22e6f-bca7-4ed4-82aa-59e0e32c7f33" />

## 🙏 Acknowledgments

Special thanks to:
- arXiv for open access to research papers
- Semantic Scholar for comprehensive academic search
- Our mentors and professors for guidance
- The open-source community for amazing tools

## 📧 Contact

Have questions or feedback? Reach out:

- 📧 Email: parthindulkar131@gmail.com

<div align="center">

**Built with ❤️ for the research community**

*Automating literature reviews, one paper at a time*

</div>
