const { pool } = require('./db');

async function liveness(req, res) {
  try {
    await pool.query('SELECT 1');
    res.status(200).send('ok');
  } catch (e) {
    res.status(500).send('db down');
  }
}

async function readiness(req, res) {
  try {
    await pool.query('SELECT 1');
    res.status(200).send('ready');
  } catch (e) {
    res.status(503).send('not ready');
  }
}

module.exports = { liveness, readiness };
