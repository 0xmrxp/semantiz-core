import { useEffect, useState } from 'react'
import type { IndexStats } from '../types'

export function NodeStats() {
  const [stats, setStats] = useState<IndexStats | null>(null)
  const [error, setError] = useState(false)

  useEffect(() => {
    async function load() {
      try {
        const res = await fetch('/api/v1/index/stats')
        if (!res.ok) throw new Error('non-ok')
        setStats(await res.json())
      } catch {
        setError(true)
      }
    }
    load()
  }, [])

  if (error || stats === null) {
    return (
      <span className="text-xs text-gray-600">
        {error ? 'node offline' : 'loading…'}
      </span>
    )
  }

  const uptimeHours = (stats.uptime_seconds / 3600).toFixed(1)
  const shortNodeId = stats.node_id ? stats.node_id.slice(0, 12) : '—'
  const lastIndexed = stats.last_indexed
    ? new Date(stats.last_indexed * 1000).toLocaleTimeString()
    : 'never'

  return (
    <div className="flex items-center gap-4 text-xs text-gray-500 font-mono">
      <span title="Total documents indexed">
        <span className="text-gray-300">{stats.total_documents.toLocaleString()}</span> docs
      </span>
      <span title="Node ID">
        node <span className="text-gray-300">{shortNodeId}</span>
      </span>
      <span title="Uptime">
        up <span className="text-gray-300">{uptimeHours}h</span>
      </span>
      <span title="Last indexed">
        last <span className="text-gray-300">{lastIndexed}</span>
      </span>
    </div>
  )
}
