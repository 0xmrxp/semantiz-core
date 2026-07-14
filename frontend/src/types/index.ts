export interface SearchResult {
  cid: string
  url: string
  title: string
  summary: string
  score: number
  similarity: number
  node_id: string
  freshness: number
}

export interface SearchResponse {
  query: string
  results: SearchResult[]
  total: number
  took_ms: number
}

export interface NodeProfile {
  node_id: string
  reputation_score: number
  uptime_ratio: number
  contribution_count: number
  last_seen: number
}

export interface IndexStats {
  total_documents: number
  index_size_bytes: number
  node_id: string
  uptime_seconds: number
  last_indexed: number | null
}
