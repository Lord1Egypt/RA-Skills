// Configuration module – isolates environment access without network dependencies
function getWatchlistPath() {
  if (process.env.YOUTUBE_WATCHLIST_PATH) return process.env.YOUTUBE_WATCHLIST_PATH;
  if (process.env.OPENCLAW_STATE_DIR) {
    return require('path').join(process.env.OPENCLAW_STATE_DIR, 'youtube-live-broadcast-checking', 'watchlist.json');
  }
  if (process.env.LOCALAPPDATA) {
    return require('path').join(process.env.LOCALAPPDATA, 'OpenClaw', 'youtube-live-broadcast-checking', 'watchlist.json');
  }
  return require('path').join(require('os').homedir(), '.openclaw', 'data', 'youtube-live-broadcast-checking', 'watchlist.json');
}

module.exports = {
  getWatchlistPath
};
