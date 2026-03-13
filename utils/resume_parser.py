# utils/resume_parser.py
import PyPDF2
import pdfplumber
import re
import json

# Try to load the English language model, fail gracefully if not available (will need `python -m spacy download en_core_web_sm`)
try:
    import spacy
    nlp = spacy.load("en_core_web_sm")
except Exception:
    print("Warning: spacy 'en_core_web_sm' model not found. Some NLP features may be limited.")
    nlp = None

# Initialize SentenceTransformer for embedding generation
embedding_model = None  # Will be loaded lazily when needed

def _load_embedding_model():
    """Lazy load the embedding model to avoid blocking imports."""
    global embedding_model
    if embedding_model is not None:
        return embedding_model
    
    try:
        from sentence_transformers import SentenceTransformer
        print("Loading embedding model...")
        # Using a small, fast model for CPU environments
        embedding_model = SentenceTransformer('all-MiniLM-L6-v2', device='cpu')
        print("Embedding model loaded.")
        return embedding_model
    except Exception as e:
        print(f"Warning: Could not load sentence-transformers model. {e}")
        embedding_model = None
        return None


# A basic list of skills to look for in the resume
SKILLS_DB = [
    'python', 'java', 'c++', 'sql', 'mysql', 'sqlite', 'html', 'css', 'javascript', 
    'react', 'angular', 'flask', 'django', 'machine learning', 'deep learning', 
    'opencv', 'nlp', 'data structures', 'algorithms'
]

def extract_text_from_pdf(pdf_path):
    """Extract text from a PDF file using pdfplumber."""
    text = ""
    try:
        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
    except Exception as e:
        print(f"Error reading PDF: {e}")
    return text

def extract_skills(text):
    """Extract skills from text based on a predefined list."""
    text_lower = text.lower()
    extracted_skills = []
    
    # Basic keyword matching
    for skill in SKILLS_DB:
        # Use regex to find whole words only
        if re.search(r'\b' + re.escape(skill) + r'\b', text_lower):
            extracted_skills.append(skill.capitalize())
            
    # Remove duplicates and return comma separated string
    return ", ".join(list(set(extracted_skills)))

def extract_emails(text):
    """Extract email addresses from text."""
    email_pattern = re.compile(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}')
    emails = email_pattern.findall(text)
    return emails[0] if emails else None

def extract_links(text):
    """Extract LinkedIn and GitHub links."""
    linkedin = None
    github = None
    
    words = text.split()
    for word in words:
        if 'linkedin.com/in/' in word.lower():
            linkedin = word
        elif 'github.com/' in word.lower():
            github = word
            
    return linkedin, github

def generate_embedding(text):
    """Generate an embedding vector for the text using SentenceTransformers."""
    model = _load_embedding_model()
    if not model or not text:
        return None
    try:
        # Generate the embedding (returns a numpy array)
        embedding = model.encode(text)
        # Convert to list and then JSON string for safe SQLite storage
        return json.dumps(embedding.tolist())
    except Exception as e:
        print(f"Error generating embedding: {e}")
        return None

def extract_resume_data(file_path):
    """
    Main function to process resume and extract key information.
    """
    text = extract_text_from_pdf(file_path)
    
    if not text:
        return {}
        
    skills = extract_skills(text)
    email = extract_emails(text)
    linkedin, github = extract_links(text)
    
    # We could implement more advanced NLP to extract education/projects,
    # but for simplicity, we'll store parts of the text or leave it empty for now.
    
    # Generate embedding for semantic search based on the entire resume text
    # In production, you might only embed the key skills/experience section to reduce noise.
    resume_embedding_str = generate_embedding(text)
    
    return {
        'skills': skills,
        'email': email,
        'linkedin': linkedin,
        'github': github,
        'education': "Data extraction pending advanced NLP", # Placeholder
        'projects': "Data extraction pending advanced NLP", # Placeholder
        'raw_text_Preview': text[:500], # Just the first 500 chars for debugging
        'resume_embedding': resume_embedding_str
    }
