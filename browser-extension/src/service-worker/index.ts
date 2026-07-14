/**
 * semantiz MV3 service worker
 *
 * Listens for completed page loads and forwards the URL to the local
 * semantiz-core API for indexing.  All failures are silent so the extension
 * never interferes with normal browsing.
 */

const API_BASE = 'http://localhost:8000'

// Track pages indexed in this session for the popup counter
async function incrementCounter(): Promise<void> {
  const { pagesIndexed = 0 } = await chrome.storage.local.get('pagesIndexed')
  await chrome.storage.local.set({ pagesIndexed: (pagesIndexed as number) + 1 })
}

chrome.tabs.onUpdated.addListener(async (tabId, changeInfo, tab) => {
  // Only act when the page has fully loaded and has a usable URL
  if (changeInfo.status !== 'complete' || !tab.url) return
  if (tab.url.startsWith('chrome://') || tab.url.startsWith('about:')) return
  if (tab.url.startsWith('chrome-extension://')) return

  try {
    const res = await fetch(`${API_BASE}/api/v1/index/submit`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ urls: [tab.url], depth: 1 }),
    })
    if (res.ok) {
      await incrementCounter()
    }
  } catch {
    // API not running locally — silently skip to avoid error noise
  }
})

// Initialise storage keys on first install
chrome.runtime.onInstalled.addListener(() => {
  chrome.storage.local.set({ pagesIndexed: 0, active: true })
})
