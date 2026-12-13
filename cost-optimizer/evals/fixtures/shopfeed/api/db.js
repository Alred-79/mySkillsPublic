// Postgres access for the order path.

const { Pool } = require("pg");
const pool = new Pool({ max: 10 });

async function getOrderItems(itemIds) {
  const out = [];
  for (const id of itemIds) {
    const { rows } = await pool.query("SELECT id, price FROM items WHERE id = $1", [id]);
    out.push(rows[0]);
  }
  return out;
}

async function getFxRate(currency) {
  const { rows } = await pool.query("SELECT rate FROM fx WHERE currency = $1", [currency]);
  if (!rows[0]) throw new Error("no rate");
  return rows[0].rate;
}

async function chargeCard(card, amount) {
  // calls the external payment provider; each call is billed per request by the provider
  return callPaymentProvider(card, amount);
}

// Settlement audit log: the only audit trail for money movement (regulatory and dispute evidence).
async function recordSettlement(orderId, amount, providerRef) {
  const { rows } = await pool.query(
    "INSERT INTO settlement_audit (order_id, amount, provider_ref, at) VALUES ($1,$2,$3, now()) RETURNING id",
    [orderId, amount, providerRef],
  );
  console.log("SETTLEMENT_AUDIT", JSON.stringify({ orderId, amount, providerRef, auditId: rows[0].id }));
  return rows[0].id;
}

function callPaymentProvider(card, amount) {
  return Promise.resolve({ id: "ch_stub" });
}

module.exports = { getOrderItems, chargeCard, getFxRate, recordSettlement };
