SKILL_GROUPS_VERSION = "1.1"

# Maps specific skills to their Canonical Concept.
# Rules:
# 1. Target must be a concrete skill, NOT an abstraction category.
# 2. Target must match CONCEPT_MAPPINGS in CanonicalizationService (e.g. "nlp", not "natural_language_processing").
# 3. No grouping of distinct tools (e.g. do NOT map "openai" to "llm_providers").

SKILL_GROUPS = {
    # NLP Subskills -> Canonical NLP
    "tokenization": "nlp",
    "named entity recognition": "nlp",
    "ner": "nlp",
    "summarization": "nlp",
    "text classification": "nlp",
    "sentiment analysis": "nlp",

    # RAG Variations -> Canonical RAG
    "rag pipelines": "retrieval augmented generation",
    "retrieval augmented generation": "retrieval augmented generation",
    
    # Cloud Variations -> Canonical Provider
    "google cloud platform": "google cloud",
    "gcp": "google cloud",
    "amazon web services": "amazon web services",
    "aws": "amazon web services",
    
    # ML Variations
    "deep learning": "machine learning",
    "neural networks": "machine learning",
    
    # Frameworks (Map to themselves or canonical name, do NOT map to "llm_frameworks")
    # Ensuring explicit mapping for common variations
    "langchain python": "langchain",
    "langchain js": "langchain",
    
    # Specific Tool Normalization
    "chatgpt": "openai",
    "gpt-4": "openai",
    "gpt-3.5": "openai"
}
