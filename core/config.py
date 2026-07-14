from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    # API
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = False

    # Embedding
    embedding_model: str = "all-MiniLM-L6-v2"
    embedding_dim: int = 384
    embedding_batch_size: int = 32

    # FAISS index
    index_path: str = "./faiss_index"
    index_nlist: int = 100  # IVF clusters

    # IPFS
    ipfs_api_url: str = "http://127.0.0.1:5001"
    ipfs_gateway_url: str = "http://127.0.0.1:8080"

    # SQLite
    db_path: str = "./semantiz.db"

    # Redis (optional cache)
    redis_url: str = "redis://localhost:6379/0"
    cache_ttl: int = 3600

    # Crawler
    crawler_max_depth: int = 2
    crawler_max_pages: int = 100
    crawler_timeout: int = 10
    crawler_user_agent: str = (
        "semantiz-crawler/0.1 (+https://github.com/0xmrxp/semantiz-core)"
    )

    # Search
    search_top_k: int = 20
    search_rerank_top_n: int = 10

    # Node identity
    node_id: str = ""  # generated on first run if empty

    # PoC contract (optional)
    contract_address: str = ""
    rpc_url: str = "https://rpc.ankr.com/eth_sepolia"

    class Config:
        env_file = ".env"
        env_prefix = "SEMANTIZ_"


settings = Settings()
