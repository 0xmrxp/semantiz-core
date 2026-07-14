import { useState } from 'react'
import { SearchBar } from './components/SearchBar'
import { SearchResults } from './components/SearchResults'
import { NodeStats } from './components/NodeStats'
import { useSearch } from './hooks/useSearch'

export default function App() {
  const { results, loading, error, search } = useSearch()

  return (
    <div className="min-h-screen bg-gray-950 text-gray-100 flex flex-col">
      <header className="border-b border-gray-800 px-6 py-4 flex items-center justify-between">
        <span className="font-mono text-brand-500 font-bold text-lg tracking-tight">semantiz</span>
        <NodeStats />
      </header>

      <main className="flex-1 max-w-3xl mx-auto w-full px-4 py-12">
        <h1 className="text-3xl font-bold text-center mb-2">Decentralized Semantic Search</h1>
        <p className="text-gray-400 text-center mb-8 text-sm">
          No tracking. No algorithms. Owned by its users.
        </p>
        <SearchBar onSearch={search} loading={loading} />
        {error && <p className="text-red-400 mt-4 text-sm">{error}</p>}
        {results && <SearchResults response={results} loading={loading} />}
      </main>

      <footer className="border-t border-gray-800 px-6 py-3 text-center text-xs text-gray-600">
        semantiz-core · Apache 2.0 ·{' '}
        <a
          href="https://github.com/0xmrxp/semantiz-core"
          className="hover:text-brand-500"
          target="_blank"
          rel="noopener noreferrer"
        >
          github
        </a>
      </footer>
    </div>
  )
}
