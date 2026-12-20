-- Add an approximate nearest-neighbour index for tenant-scoped RAG retrieval.
-- pgvector applies row-level security before returning visible rows.
CREATE INDEX IF NOT EXISTS idx_knowledge_chunks_embedding_hnsw
ON knowledge_chunks
USING hnsw (embedding vector_cosine_ops)
WITH (m = 16, ef_construction = 64);
