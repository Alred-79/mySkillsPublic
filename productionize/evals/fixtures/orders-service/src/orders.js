const { pool } = require('./db');
const amqp = require('amqplib');

let channel;
async function initBus() {
  const conn = await amqp.connect(process.env.AMQP_URL || 'amqp://localhost');
  channel = await conn.createChannel();
  await channel.assertExchange('orders', 'topic', { durable: true });
}

async function createOrder(order) {
  const { rows } = await pool.query(
    'INSERT INTO orders (customer_id, amount_cents, status) VALUES ($1, $2, $3) RETURNING id',
    [order.customerId, order.amountCents, 'created']
  );
  const id = rows[0].id;

  channel.publish('orders', 'order.created', Buffer.from(JSON.stringify({ id, ...order })));

  return id;
}

module.exports = { initBus, createOrder };
