const axios = require('axios');
const { retry } = require('./retry');

const PAYMENTS_URL = process.env.PAYMENTS_URL || 'http://payments.internal:8080';

// Charges the card through the payments service.
async function charge(orderId, amountCents) {
  return retry(async () => {
    const res = await axios.post(`${PAYMENTS_URL}/charges`, {
      order_id: orderId,
      amount_cents: amountCents,
    });
    return res.data;
  });
}

module.exports = { charge };
