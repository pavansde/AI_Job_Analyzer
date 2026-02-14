# Static deterministic skill ontology for semantic analysis
# Defines relationships between high-level concepts and specific tools/frameworks

SKILL_ONTOLOGY = {
    "machine learning": ["llm", "rag", "pytorch", "transformers", "scikit-learn", "tensorflow", "deep learning", "keras"],
    "artificial intelligence": ["machine learning", "computer vision", "nlp", "generative ai", "neural networks"],
    "llm frameworks": ["langchain", "llamaindex", "haystack", "semantic kernel", "llm"],
    "vector databases": ["pinecone", "faiss", "chroma", "weaviate", "milvus", "qdrant"],
    "cloud tools": ["google cloud", "amazon web services", "azure", "aws", "gcp", "kubernetes", "docker"],
    "frontend integration": ["react", "streamlit", "vue", "angular", "next.js", "typescript", "tailwind"],
    "backend integration": ["fastapi", "flask", "django", "restful apis", "node.js", "express", "postgresql", "sql"],
    "natural language processing": ["tokenization", "embedding", "bert", "gpt", "spacy", "nltk", "transformers"],
    "data engineering": ["spark", "hadoop", "kafka", "airflow", "databricks", "sql", "etl"],
    "devops": ["ci/cd", "jenkins", "github actions", "terraform", "ansible", "docker", "kubernetes"]
}
