// Retry helpers used across the service.

// Fixed-delay retry.
async function retry(fn, attempts = 3, delayMs = 200) {
  let lastErr;
  for (let i = 0; i < attempts; i++) {
    try {
      return await fn();
    } catch (err) {
      lastErr = err;
      await new Promise((r) => setTimeout(r, delayMs));
    }
  }
  throw lastErr;
}

// Retry with backoff and a deadline, used for the exchange-rate read.
async function retryWithJitter(fn, { attempts = 4, baseMs = 100, deadlineMs = 2000 } = {}) {
  const start = Date.now();
  let lastErr;
  for (let i = 0; i < attempts; i++) {
    if (Date.now() - start > deadlineMs) break; // retry budget: stop before the deadline
    try {
      return await fn();
    } catch (err) {
      lastErr = err;
      const backoff = baseMs * 2 ** i;
      const sleep = Math.random() * backoff;
      await new Promise((r) => setTimeout(r, sleep));
    }
  }
  throw lastErr;
}

module.exports = { retry, retryWithJitter };
