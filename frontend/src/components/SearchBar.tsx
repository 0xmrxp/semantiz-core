import { useState, type KeyboardEvent, type ChangeEvent } from 'react'

interface SearchBarProps {
  onSearch: (query: string) => void
  loading: boolean
}

export function SearchBar({ onSearch, loading }: SearchBarProps) {
  const [value, setValue] = useState('')

  function handleKeyDown(e: KeyboardEvent<HTMLInputElement>) {
    if (e.key === 'Enter' && !loading) {
      onSearch(value)
    }
  }

  function handleChange(e: ChangeEvent<HTMLInputElement>) {
    setValue(e.target.value)
  }

  return (
    <div className="relative w-full">
      <input
        type="text"
        value={value}
        onChange={handleChange}
        onKeyDown={handleKeyDown}
        placeholder="Search anything, semantically..."
        disabled={loading}
        className="
          w-full rounded-lg border border-gray-700 bg-gray-900
          px-4 py-3 pr-12 text-gray-100 placeholder-gray-500
          outline-none transition-colors
          focus:border-brand-500 focus:ring-1 focus:ring-brand-500
          disabled:opacity-50
        "
      />
      {/* Search button / spinner */}
      <button
        onClick={() => onSearch(value)}
        disabled={loading || !value.trim()}
        aria-label="Search"
        className="
          absolute right-3 top-1/2 -translate-y-1/2
          text-gray-400 hover:text-brand-500 disabled:opacity-40
          transition-colors
        "
      >
        {loading ? (
          // Spinner ring
          <svg
            className="h-5 w-5 animate-spin"
            xmlns="http://www.w3.org/2000/svg"
            fill="none"
            viewBox="0 0 24 24"
          >
            <circle
              className="opacity-25"
              cx="12"
              cy="12"
              r="10"
              stroke="currentColor"
              strokeWidth="4"
            />
            <path
              className="opacity-75"
              fill="currentColor"
              d="M4 12a8 8 0 018-8v4a4 4 0 00-4 4H4z"
            />
          </svg>
        ) : (
          // Magnifier icon
          <svg
            className="h-5 w-5"
            xmlns="http://www.w3.org/2000/svg"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
            strokeWidth={2}
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              d="M21 21l-4.35-4.35M17 11A6 6 0 1 1 5 11a6 6 0 0 1 12 0z"
            />
          </svg>
        )}
      </button>
    </div>
  )
}
