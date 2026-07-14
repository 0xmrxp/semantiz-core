# Changelog

All notable changes to semantiz-core are recorded here.

Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)  
Versioning: [Semantic Versioning](https://semver.org/spec/v2.0.0.html)

---

## [Unreleased]

### Planned
- libp2p node: Kademlia DHT, Gossipsub, peer discovery
- Semantic Overlay Network (SON): k-means trie topology, chain-hop query routing
- IPNI-compatible advertisement chain for decentralized index distribution
- Testnet deployment of NodeRegistry and ProofOfContribution contracts
- Network statistics dashboard (full)

---

## [0.1.0] - 2026-07-14

### Added

**Core Python Engine**
- `CrawlerNode`: async BFS web crawler using aiohttp + BeautifulSoup; respects robots.txt; configurable depth and page limit
- `ContentExtractor`: HTML extraction pipeline — title, main text, meta description, word count; unicode normalization
- `EmbeddingService`: lazy-loading sentence-transformers wrapper (default: `all-MiniLM-L6-v2`, 384-dim); single and batch encode; L2 normalization
- `SemanticIndex`: FAISS `IndexFlatIP` vector index with aiosqlite metadata store; disk-persisted; cosine similarity search via normalized inner product
- `IPFSStorageAdapter`: async IPFS HTTP API client — add JSON, get by CID, pin, availability check, gateway URL helper
- `config.py`: `pydantic-settings` configuration with `.env` support and `SEMANTIZ_` prefix

**FastAPI Search API**
- `POST /api/v1/search`: semantic search with composite ranking score (`0.7 × cosine_similarity + 0.2 × reputation + 0.1 × freshness`)
- `GET /api/v1/index/stats`: total documents, index size, node ID, uptime, last indexed timestamp
- `POST /api/v1/index/submit`: submit URLs for background async crawl job
- `GET /api/v1/index/jobs/{job_id}`: crawl job status polling
- `GET /api/v1/nodes`: list known nodes with reputation scores
- `GET /api/v1/nodes/{node_id}`: node profile detail
- `POST /api/v1/nodes/heartbeat`: node liveness and stats update
- `GET /health`: health check endpoint
- FastAPI lifespan context manager: index initialization, IPFS connection, model loading on startup
- CORS middleware enabled for local development

**Solidity Contracts (Foundry)**
- `NodeRegistry.sol`: libp2p peer ID → on-chain node identity; register/deactivate; active node count
- `ProofOfContribution.sol`: epoch-based (1-day) proof submission; proportional coverage-weighted rewards; validator verification with slashing (10% penalty); pull-pattern `claimReward`
- `RewardDistributor.sol`: generic proportional ETH distribution utility
- `Deploy.s.sol`: broadcast deployment script for all three contracts
- `ProofOfContribution.t.sol`: 5 Forge unit tests covering registration, proof submission, double-submit revert, slash on invalid proof

**Frontend (React 18 + Vite + Tailwind CSS)**
- `SearchBar`: natural language query input; Enter-key submit; loading spinner
- `SearchResults`: result cards with title link, summary, score badge, CID, source node; skeleton loading state; empty state
- `NodeStats`: polls `GET /api/v1/index/stats`; shows document count, node ID, uptime
- `useSearch` hook: fetch wrapper with loading/error state
- Full dark UI layout with brand color system

**Browser Extension (Manifest V3)**
- Service Worker: listens for tab completion events; auto-submits visited page URLs to local API for indexing; silently skips if API is offline
- Popup: shows connection status (green/red) and total indexed document count

**Protobuf Schemas**
- `search.proto`: `QueryRequest`, `SearchHit`, `QueryResponse`
- `node.proto`: `AnnounceDocument`, `NodeHeartbeat`, `PeerExchangeRequest`, `PeerExchangeResponse`, `PeerInfo`

**Infrastructure**
- `docker-compose.yml`: `api` (port 8000), `ipfs` (ports 4001/5001/8080), `redis` (port 6379)
- `.github/workflows/ci.yml`: matrix CI — pytest (Python), forge test (Solidity), bun build (frontend)
- `Makefile`: `install`, `dev`, `test`, `lint`, `build-contracts`, `test-contracts`, `clean`
- `scripts/setup.sh`: dependency check and environment bootstrap
- `scripts/start-dev.sh`: starts IPFS daemon, API server, and frontend dev server concurrently
- `.env.example`: all configurable environment variables documented

**Tests**
- `test_embedding.py`: dimension check, batch encode, semantic similarity ordering
- `test_api.py`: health endpoint, mocked search endpoint response shape
