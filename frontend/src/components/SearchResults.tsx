import type { SearchResponse } from '../types'

interface SearchResultsProps {
  response: SearchResponse
  loading: boolean
}

// Skeleton card shown while a new query is in-flight
function SkeletonCard() {
  return (
    <div className="rounded-lg border border-gray-800 bg-gray-900 p-4 animate-pulse space-y-2">
      <div className="h-4 w-2/3 rounded bg-gray-700" />
      <div className="h-3 w-full rounded bg-gray-800" />
      <div className="h-3 w-5/6 rounded bg-gray-800" />
      <div className="flex gap-2 mt-2">
        <div className="h-3 w-16 rounded bg-gray-700" />
        <div className="h-3 w-24 rounded bg-gray-700" />
      </div>
    </div>
  )
}

export function SearchResults({ response, loading }: SearchResultsProps) {
  if (loading) {
    return (
      <div className="mt-6 space-y-3">
        {[0, 1, 2].map((i) => (
          <SkeletonCard key={i} />
        ))}
      </div>
    )
  }

  if (response.results.length === 0) {
    return (
      <p className="mt-8 text-center text-gray-500 text-sm">No results found.</p>
    )
  }

  return (
    <div className="mt-6 space-y-3">
      {/* Query meta row */}
      <p className="text-xs text-gray-500">
        {response.total} result{response.total !== 1 ? 's' : ''} for{' '}
        <span className="text-gray-300">"{response.query}"</span>{' '}
        — {response.took_ms.toFixed(1)} ms
      </p>

      {response.results.map((result) => (
        <article
          key={result.cid}
          className="rounded-lg border border-gray-800 bg-gray-900 p-4 hover:border-gray-700 transition-colors"
        >
          {/* Title / link */}
          <a
            href={result.url}
            target="_blank"
            rel="noopener noreferrer"
            className="text-brand-500 font-medium hover:underline line-clamp-1"
          >
            {result.title || result.url}
          </a>

          {/* URL */}
          <p className="text-xs text-gray-500 mt-0.5 truncate">{result.url}</p>

          {/* Summary */}
          <p className="text-gray-300 text-sm mt-2 line-clamp-2">{result.summary}</p>

          {/* Meta footer */}
          <div className="flex flex-wrap items-center gap-3 mt-3 text-xs text-gray-500">
            {/* Score badge */}
            <span className="rounded bg-gray-800 px-2 py-0.5 font-mono text-gray-300">
              score {result.score.toFixed(3)}
            </span>

            {/* CID */}
            <span className="font-mono text-gray-600 truncate max-w-[160px]" title={result.cid}>
              {result.cid}
            </span>

            {/* Node */}
            <span className="text-gray-600">
              node {result.node_id ? result.node_id.slice(0, 12) : 'unknown'}
            </span>
          </div>
        </article>
      ))}
    </div>
  )
}
