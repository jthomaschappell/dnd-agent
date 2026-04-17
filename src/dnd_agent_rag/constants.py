COLLECTION_NAME = "dnd_rules_v1"

# Model id when calling OpenRouter's OpenAI-compatible `/v1/embeddings` route.
EMBEDDING_MODEL_OPENROUTER = "openai/text-embedding-3-small"
# Model id when calling the official OpenAI API (no OpenRouter).
EMBEDDING_MODEL_OPENAI = "text-embedding-3-small"

EMBEDDING_DIMENSIONS = 1536

OPENROUTER_EMBEDDINGS_BASE = "https://openrouter.ai/api/v1"

CHUNK_SIZE = 512
CHUNK_OVERLAP = 64

DEFAULT_TOP_K = 4
