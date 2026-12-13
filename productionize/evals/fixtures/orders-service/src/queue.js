// In-process work queue for post-order side effects (emails, webhooks).

const pending = [];

function enqueue(job) {
  pending.push(job);
}

async function worker() {
  for (;;) {
    const job = pending.shift();
    if (job) {
      try {
        await job();
      } catch (e) {
        // swallow and continue
      }
    } else {
      await new Promise((r) => setTimeout(r, 50));
    }
  }
}

module.exports = { enqueue, worker, pending };
