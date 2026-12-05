// Offline test preload. The CLI uses fetch; an unexpected send must never reach it.
globalThis.fetch = async () => {
  throw new Error('OFFLINE_TEST_UNEXPECTED_FETCH');
};
