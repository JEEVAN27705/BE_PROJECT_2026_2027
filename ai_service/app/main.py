
import os
import logging
import re
from pathlib import Path
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import httpx
import chromadb
from sentence_transformers import SentenceTransformer
from dotenv import load_dotenv


# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ai_service")


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

APP_DIR = Path(__file__).resolve().parent
SERVICE_DIR = APP_DIR.parent
PROJECT_ROOT = SERVICE_DIR.parent
load_dotenv(PROJECT_ROOT / ".env")

DEFAULT_DATA_DIR = SERVICE_DIR / "data" / "chroma_db"
FALLBACK_MODEL_DIR = PROJECT_ROOT / "model" / "processing" / "chroma_db"


def resolve_chroma_path() -> Path:

    env_path = os.getenv("CHROMA_PATH")

    if env_path:
        return Path(env_path)

    if DEFAULT_DATA_DIR.exists():
        return DEFAULT_DATA_DIR

    if FALLBACK_MODEL_DIR.exists():
        return FALLBACK_MODEL_DIR

    return DEFAULT_DATA_DIR


COLLECTION_NAME = os.getenv(
    "CHROMA_COLLECTION_NAME",
    "github_repository"
)

EMBEDDING_MODEL_NAME = os.getenv(
    "EMBEDDING_MODEL_NAME",
    "all-MiniLM-L6-v2"
)


# Ollama configuration
LLM_MODEL_NAME = os.getenv(
    "LLM_MODEL_NAME",
    "qwen2.5:3b"
)

NUM_CTX = int(os.getenv("OLLAMA_NUM_CTX", "8192"))
NUM_PREDICT = int(os.getenv("OLLAMA_NUM_PREDICT", "4096"))

OLLAMA_BASE_URL = os.getenv(
    "OLLAMA_BASE_URL",
    os.getenv("OLLAMA_URL", "http://localhost:11434")
).rstrip("/")

if OLLAMA_BASE_URL.endswith("/api/generate"):
    OLLAMA_GENERATE_URL = OLLAMA_BASE_URL
else:
    OLLAMA_GENERATE_URL = f"{OLLAMA_BASE_URL}/api/generate"


def resolve_llm_model() -> str:

    return LLM_MODEL_NAME.strip() or "qwen2.5:3b"


# --------------------------------------------------
# SINGLETONS
# --------------------------------------------------

embedding_model = None
chroma_client = None
chroma_collection = None


# --------------------------------------------------
# EMBEDDING MODEL
# --------------------------------------------------

def get_embedding_model():

    global embedding_model

    if embedding_model is None:

        logger.info(
            f"Loading embedding model: {EMBEDDING_MODEL_NAME}..."
        )

        try:
            import torch
            torch.set_num_threads(1)

        except Exception:
            pass

        try:

            embedding_model = SentenceTransformer(
                EMBEDDING_MODEL_NAME,
                local_files_only=True
            )

        except Exception:

            embedding_model = SentenceTransformer(
                EMBEDDING_MODEL_NAME
            )

        logger.info("Embedding model loaded successfully.")

    return embedding_model


# --------------------------------------------------
# CHROMADB CONNECTION
# --------------------------------------------------

def get_collection():

    global chroma_client, chroma_collection

    if chroma_collection is None:

        db_path = resolve_chroma_path()

        logger.info(
            f"Connecting to ChromaDB at: {db_path}..."
        )

        chroma_client = chromadb.PersistentClient(
            path=str(db_path)
        )

        try:

            chroma_collection = chroma_client.get_collection(
                name=COLLECTION_NAME
            )

            logger.info(
                f"Connected to collection '{COLLECTION_NAME}' "
                f"with {chroma_collection.count()} records."
            )

        except Exception as e:

            logger.warning(
                f"Could not load collection '{COLLECTION_NAME}': {e}. "
                "Creating if missing."
            )

            chroma_collection = chroma_client.get_or_create_collection(
                name=COLLECTION_NAME,
                metadata={"hnsw:space": "cosine"}
            )

    return chroma_collection


# --------------------------------------------------
# IDENTIFIER EXTRACTION
# --------------------------------------------------

def extract_identifier(question: str) -> Optional[str]:

    # Example:
    # Where is startNewGame() called?
    # Extracted identifier: startNewGame

    match = re.search(
        r"\b([A-Za-z_$][A-Za-z0-9_$]*)\s*\(",
        question
    )

    if match:
        return match.group(1)

    # Also support questions without parentheses:
    # Find all references to startNewGame
    # Where is startNewGame used?

    patterns = [
        r"references?\s+(?:to\s+)?([A-Za-z_$][A-Za-z0-9_$]*)",
        r"where\s+is\s+([A-Za-z_$][A-Za-z0-9_$]*)\s+used",
        r"find\s+(?:all\s+)?([A-Za-z_$][A-Za-z0-9_$]*)\s+references",
        r"occurrences?\s+of\s+([A-Za-z_$][A-Za-z0-9_$]*)"
    ]

    for pattern in patterns:

        match = re.search(
            pattern,
            question,
            re.IGNORECASE
        )

        if match:
            return match.group(1)

    return None


def is_reference_question(question: str) -> bool:

    reference_keywords = [
        "reference",
        "references",
        "occurrence",
        "occurrences",
        "where is",
        "where are",
        "where called",
        "where used",
        "all calls",
        "called",
        "used"
    ]

    question_lower = question.lower()

    return any(
        keyword in question_lower
        for keyword in reference_keywords
    )


# --------------------------------------------------
# EXACT IDENTIFIER REFERENCE DETECTION
# --------------------------------------------------


def find_identifier_references(question: str):

    identifier = extract_identifier(question)

    if not identifier:
        return []

    collection = get_collection()

    logger.info(
        f"Finding exact references for identifier: {identifier}"
    )

    # Get all indexed source code.
    all_records = collection.get(
        include=["documents", "metadatas"]
    )

    documents = all_records.get("documents", [])
    metadatas = all_records.get("metadatas", [])

    references = {}

    # Check whether the user specified a file.
    file_match = re.search(
        r"\b([A-Za-z0-9_.-]+\.(?:jsx?|tsx?|py))\b",
        question,
        re.IGNORECASE
    )

    requested_file = None

    if file_match:
        requested_file = file_match.group(1).lower()

    # Match the complete identifier only.
    identifier_pattern = re.compile(
        r"(?<![A-Za-z0-9_$])"
        + re.escape(identifier)
        + r"(?![A-Za-z0-9_$])"
    )

    # Ignore function and variable definitions.
    definition_pattern = re.compile(
        r"^\s*(?:"
        r"(?:const|let|var)\s+"
        + re.escape(identifier)
        + r"\b|"
        r"function\s+"
        + re.escape(identifier)
        + r"\b"
        r")"
    )

    for document, metadata in zip(documents, metadatas):

        if not document:
            continue

        metadata = metadata or {}

        file_path = metadata.get(
            "file_path",
            metadata.get("file", "Unknown file")
        )

        file_path = os.path.normcase(
            os.path.normpath(file_path)
        )

        # Filter by filename when provided.
        if requested_file:

            if os.path.basename(file_path).lower() != requested_file:
                continue

        try:

            start_line = int(
                metadata.get("start_line", 1)
            )

        except (ValueError, TypeError):

            start_line = 1

        lines = document.splitlines()

        for index, line in enumerate(lines):

            # Ignore definitions.
            if definition_pattern.search(line):
                continue

            matches = list(
                identifier_pattern.finditer(line)
            )

            for match in matches:

                line_number = start_line + index

                # Determine how the identifier is being used.
                remaining_text = line[match.end():].lstrip()

                if remaining_text.startswith("("):

                    reference_type = "Direct function call"

                else:

                    reference_type = "Callback or other reference"

                # Normalize whitespace to identify duplicate source lines.
                normalized_code = " ".join(line.strip().split())
                
                # Identify the occurrence within this line.
                
                occurrence_index = matches.index(match)
                
                # Deduplicate the same source line across overlapping chunks.
                unique_key = (
                    file_path,
                    line_number,
                    normalized_code,
                    occurrence_index
                )
                

                reference = {
                    "identifier": identifier,
                    "file_path": file_path,
                    "line_number": line_number,
                    "reference_type": reference_type,
                    "code": line.strip()
                }

                if unique_key not in references:

                    references[unique_key] = reference

                else:

                    # Keep the smallest available line number.
                    if line_number < references[unique_key]["line_number"]:

                        references[unique_key]["line_number"] = line_number

    result = list(references.values())

    result.sort(
        key=lambda item: (
            item["file_path"],
            item["line_number"]
        )
    )

    logger.info(
        f"Found {len(result)} exact references "
        f"for '{identifier}'."
    )

    return result



# --------------------------------------------------
# FORMAT EXACT REFERENCE ANSWER
# --------------------------------------------------

def generate_reference_answer(
    question: str,
    references: list
) -> str:

    identifier = extract_identifier(question)

    if not references:

        return (
            f"No references to '{identifier}' were found "
            "in the indexed repository evidence."
        )

    answer = []

    answer.append("## Answer")

    answer.append(
        f"Found {len(references)} references to "
        f"`{identifier}` in the indexed repository."
    )

    answer.append("\n## File Locations")

    for index, reference in enumerate(references, start=1):

        answer.append(
            f"\n### {index}. {reference['reference_type']}"
        )

        answer.append(
            f"- **File:** {reference['file_path']}"
        )

        answer.append(
            f"- **Line:** {reference['line_number']}"
        )

        answer.append(
            f"- **Code:** `{reference['code']}`"
        )

        if reference["reference_type"] == "Direct function call":

            answer.append(
                "- **Meaning:** The function is directly invoked here."
            )

        else:

            answer.append(
                "- **Meaning:** The function is referenced or passed "
                "as a callback rather than directly invoked on this line."
            )

    answer.append("\n## Important Note")

    answer.append(
        "This list is generated through exact identifier matching "
        "in the indexed ChromaDB source-code chunks. "
        "The function definition itself is excluded."
    )

    return "\n".join(answer)


# --------------------------------------------------
# HYBRID CODE RETRIEVAL
# --------------------------------------------------

def retrieve_code(question: str) -> Optional[str]:

    model = get_embedding_model()
    collection = get_collection()

    # PART 1: SEMANTIC SEARCH

    question_embedding = model.encode(question)

    results = collection.query(
        query_embeddings=[question_embedding.tolist()],
        n_results=5
    )

    retrieved_chunks = {}

    if results["ids"] and results["ids"][0]:

        for index in range(len(results["ids"][0])):

            chunk_id = results["ids"][0][index]
            metadata = results["metadatas"][0][index]
            code = results["documents"][0][index]
            distance = results["distances"][0][index]

            retrieved_chunks[chunk_id] = {
                "metadata": metadata,
                "code": code,
                "distance": distance,
                "method": "Semantic Search"
            }

            logger.info(
                f"Semantic result: {metadata.get('name')} "
                f"({metadata.get('start_line')}-"
                f"{metadata.get('end_line')})"
            )

    # PART 2: EXACT IDENTIFIER SEARCH

    identifier = extract_identifier(question)

    if identifier:

        logger.info(
            f"Performing exact identifier search for: {identifier}"
        )

        all_records = collection.get(
            include=["documents", "metadatas"]
        )

        identifier_pattern = re.compile(
            r"(?<![A-Za-z0-9_$])"
            + re.escape(identifier)
            + r"(?![A-Za-z0-9_$])"
        )

        exact_matches = 0

        for index in range(len(all_records["ids"])):

            chunk_id = all_records["ids"][index]
            metadata = all_records["metadatas"][index]
            code = all_records["documents"][index]

            if code and identifier_pattern.search(code):

                exact_matches += 1

                if chunk_id not in retrieved_chunks:

                    retrieved_chunks[chunk_id] = {
                        "metadata": metadata,
                        "code": code,
                        "distance": None,
                        "method": "Exact Identifier Search"
                    }

                logger.info(
                    f"Exact match: {metadata.get('name')} "
                    f"({metadata.get('start_line')}-"
                    f"{metadata.get('end_line')})"
                )

        logger.info(
            f"Exact identifier search found "
            f"{exact_matches} matching chunks."
        )

    # PART 3: COMBINE RESULTS

    if not retrieved_chunks:

        logger.info("No matching code found in ChromaDB.")

        return None

    final_chunks = []

    for chunk in retrieved_chunks.values():

        metadata = chunk["metadata"]
        code = chunk["code"]

        formatted_chunk = f"""
File path: {metadata.get('file_path', 'unknown')}
Function name: {metadata.get('name', 'unnamed')}
Code type: {metadata.get('node_type', 'unknown')}
Start line: {metadata.get('start_line', '?')}
End line: {metadata.get('end_line', '?')}
Retrieval method: {chunk['method']}
Distance: {chunk['distance']}

Source code:
{code}
"""

        final_chunks.append(formatted_chunk)

    retrieved_code = "\n\n".join(final_chunks)

    print("\nHYBRID RETRIEVAL RESULTS:")
    print("=" * 60)
    print(retrieved_code)
    print("=" * 60)

    return retrieved_code


# --------------------------------------------------
# LLM ANSWER GENERATION
# --------------------------------------------------

def generate_answer(
    question: str,
    retrieved_code: str
) -> str:

    prompt = f"""
You are an intelligent AI GitHub Repository Assistant.

Your responsibility is to help developers understand and navigate
an existing GitHub repository.

You must answer professionally, clearly, and accurately.

IMPORTANT RULES:

1. Use only the retrieved repository evidence.
2. Never invent file paths, function names, class names, or line numbers.
3. Never assume that a feature exists if it is not shown in the evidence.
4. If the retrieved evidence does not contain enough information,
   respond with:

   "The requested context is not available in the indexed
   GitHub repository."

5. Do not generate new code.
6. Do not modify or suggest changes to existing source code.
7. Do not answer unrelated general questions using your own knowledge.
8. Clearly distinguish verified information from information
   that cannot be established from the retrieved code.
9. The source code in the retrieved evidence is the original
   repository code. Do not change it.
10. Inspect all retrieved code chunks when answering questions
    about occurrences and references.
11. Include references inside function calls, JSX event handlers,
    component props, callbacks and variable assignments.
12. Do not count a function definition as a function call.
13. Never invent a reference that does not exist in the source code.

ANSWER FORMATTING:

For questions that can be answered, use this structure:

## Answer

Give a direct and clear answer.

## File Location

- **File:** Exact retrieved file path.
- **Function/Class/Component:** Exact retrieved name.
- **Lines:** Retrieved line range.

## Explanation

Explain what the code does in simple language.

## How to Navigate

Give numbered steps explaining how the developer
can locate the relevant code.

## Related Code

Display the retrieved source code.

IMPORTANT SOURCE CODE RULES:

- Copy the source code exactly as provided.
- Do not modify, rewrite, simplify, or generate code.
- Preserve original indentation and statements.
- Display code inside a fenced code block.
- Do not omit retrieved source code.
- If the retrieved evidence is incomplete, clearly say so.

For questions that cannot be answered, use:

## Context Not Available

The requested context is not available in the indexed
GitHub repository.

## What I Could Verify

Explain what information was retrieved and why it
does not establish the requested answer.

USER QUESTION:
{question}

RETRIEVED REPOSITORY EVIDENCE:
{retrieved_code}

Now generate the answer.
"""

    model_to_use = resolve_llm_model()

    payload = {
        "model": model_to_use,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0.1,
            "num_ctx": NUM_CTX,
            "num_predict": NUM_PREDICT
        }
    }

    logger.info(
        f"Calling Ollama at {OLLAMA_GENERATE_URL} "
        f"with model '{model_to_use}'..."
    )

    try:

        response = httpx.post(
            OLLAMA_GENERATE_URL,
            json=payload,
            timeout=180.0
        )

        response.raise_for_status()

        result = response.json()

    except httpx.HTTPStatusError as error:

        if error.response.status_code == 404:

            logger.warning(
                f"Model '{model_to_use}' not found on Ollama. "
                "Attempting auto-pull..."
            )

            try:

                pull_url = f"{OLLAMA_BASE_URL}/api/pull"

                pull_resp = httpx.post(
                    pull_url,
                    json={
                        "model": model_to_use,
                        "stream": False
                    },
                    timeout=300.0
                )

                if pull_resp.status_code == 200:

                    logger.info(
                        f"Model '{model_to_use}' pulled successfully! "
                        "Retrying generation..."
                    )

                    retry_resp = httpx.post(
                        OLLAMA_GENERATE_URL,
                        json=payload,
                        timeout=180.0
                    )

                    retry_resp.raise_for_status()

                    return retry_resp.json().get("response", "")

            except Exception as pull_err:

                logger.error(
                    f"Auto-pull of '{model_to_use}' failed: {pull_err}"
                )

            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=(
                    f"Ollama returned 404: Model '{model_to_use}' "
                    "is not installed. "
                    f"Please install it using: ollama pull {model_to_use}"
                )
            ) from error

        logger.error(
            f"Failed to communicate with Ollama service: {error}"
        )

        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Could not communicate with Ollama service: {error}"
        ) from error

    except httpx.HTTPError as error:

        logger.error(
            f"Failed to connect to Ollama service: {error}"
        )

        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=(
                f"Could not connect to Ollama service at "
                f"{OLLAMA_GENERATE_URL}: {error}"
            )
        ) from error

    except Exception as error:

        logger.error(
            f"Unexpected error communicating with Ollama: {error}"
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Unexpected error communicating with Ollama: {error}"
        ) from error

    if "response" not in result:

        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Ollama returned an unexpected response format."
        )

    return result["response"]


# --------------------------------------------------
# FASTAPI LIFESPAN
# --------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):

    logger.info("Initializing AI Service...")

    try:

        get_collection()
        get_embedding_model()

    except Exception as e:

        logger.warning(
            f"Deferred model loading due to error: {e}"
        )

    yield

    logger.info("Shutting down AI Service...")


# --------------------------------------------------
# FASTAPI APPLICATION
# --------------------------------------------------

app = FastAPI(
    title="AI Knowledge Retrieval Service",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


# --------------------------------------------------
# REQUEST AND RESPONSE MODELS
# --------------------------------------------------

class AskRequest(BaseModel):

    question: str = Field(..., min_length=1)


class AskResponse(BaseModel):

    answer: str
    source_code: Optional[str] = None


# --------------------------------------------------
# ROOT ENDPOINT
# --------------------------------------------------

@app.get("/")
def root():

    return {
        "message": "AI Knowledge Retrieval Service is running",
        "collection": COLLECTION_NAME,
        "model": resolve_llm_model()
    }


# --------------------------------------------------
# HEALTH ENDPOINT
# --------------------------------------------------

@app.get("/health")
def health():

    db_path = resolve_chroma_path()
    record_count = 0

    try:

        col = get_collection()
        record_count = col.count()

    except Exception as e:

        logger.warning(
            f"Health check collection error: {e}"
        )

    return {
        "status": "healthy",
        "chroma_path": str(db_path),
        "chroma_records": record_count,
        "collection": COLLECTION_NAME,
        "ollama_url": OLLAMA_GENERATE_URL,
        "model": resolve_llm_model()
    }


# --------------------------------------------------
# ASK ENDPOINT
# --------------------------------------------------

@app.post("/ask", response_model=AskResponse)
def ask(request: AskRequest):

    question = request.question.strip()

    if not question:

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Question cannot be empty."
        )

    # Step 1: Retrieve relevant code.
    retrieved_code = retrieve_code(question)

    if retrieved_code is None:

        return AskResponse(
            answer=(
                "The requested context is not available "
                "in the indexed GitHub repository."
            ),
            source_code=None
        )

    # Step 2: For reference questions, use Python
    # instead of depending on the LLM to count occurrences.

    if is_reference_question(question):

        identifier = extract_identifier(question)

        if identifier:

            references = find_identifier_references(question)

            answer = generate_reference_answer(
                question,
                references
            )

            return AskResponse(
                answer=answer,
                source_code=retrieved_code
            )

    # Step 3: For other questions, use the LLM normally.
    answer = generate_answer(
        question,
        retrieved_code
    )

    return AskResponse(
        answer=answer,
        source_code=retrieved_code
    )
