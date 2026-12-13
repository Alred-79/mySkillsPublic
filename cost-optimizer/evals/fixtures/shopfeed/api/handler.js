// Order intake Lambda. Validates the order, charges the customer, fans out post-order work.

const { getOrderItems, chargeCard, getFxRate } = require("./db");

// --- retry helpers -------------------------------------------------------

async function retry(fn) {
  for (;;) {
    try {
      return await fn();
    } catch (e) {
      await sleep(1000);
    }
  }
}

async function retryWithJitter(fn, { maxAttempts = 4, budgetMs = 8000 } = {}) {
  const start = Date.now();
  let attempt = 0;
  for (;;) {
    try {
      return await fn();
    } catch (e) {
      attempt += 1;
      if (attempt >= maxAttempts || Date.now() - start > budgetMs) throw e;
      const base = Math.min(1000 * 2 ** attempt, 4000);
      await sleep(Math.random() * base);
    }
  }
}

function sleep(ms) {
  return new Promise((r) => setTimeout(r, ms));
}

// --- handler -------------------------------------------------------------

exports.handler = async (event) => {
  const order = JSON.parse(event.body);

  if (!order || !Array.isArray(order.items) || order.items.length === 0) {
    return { statusCode: 400, body: "invalid order" };
  }

  const items = await getOrderItems(order.items);
  const fx = await retryWithJitter(() => getFxRate(order.currency));
  const total = items.reduce((s, it) => s + it.price * fx, 0);

  console.log("ORDER_DEBUG", JSON.stringify({ order, items, fx, total }));

  const charge = await retry(() => chargeCard(order.card, total));

  return { statusCode: 200, body: JSON.stringify({ orderId: charge.id }) };
};
