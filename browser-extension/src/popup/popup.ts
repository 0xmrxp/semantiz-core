/**
 * semantiz popup script
 *
 * Fetches stats from the local semantiz-core API and renders them.
 * Falls back gracefully when the API is not running.
 */

const API_BASE = 'http://localhost:8000'

async function loadStats(): Promise<void> {
  const statusEl = document.getElementById('status')!
  const countEl = document.getElementById('count')!
  const sessionEl = document.getElementById('session')!

  try {
    const res = await fetch(`${API_BASE}/api/v1/index/stats`)
    if (res.ok) {
      const data = await res.json()

      statusEl.textContent = 'Connected'
      statusEl.className = 'text-green-400 font-medium'

      countEl.textContent = `${(data.total_documents as number).toLocaleString()} documents indexed`

      // Also read session counter from local storage
      const { pagesIndexed = 0 } = await chrome.storage.local.get('pagesIndexed')
      sessionEl.textContent = `${pagesIndexed} pages submitted this session`
    } else {
      throw new Error(`status ${res.status}`)
    }
  } catch {
    statusEl.textContent = 'API offline'
    statusEl.className = 'text-red-400 font-medium'
    countEl.textContent = 'Start semantiz-core to enable indexing'
    sessionEl.textContent = ''
  }
}

document.addEventListener('DOMContentLoaded', loadStats)
