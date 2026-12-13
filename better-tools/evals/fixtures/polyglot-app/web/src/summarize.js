// Per-user summaries for the dashboard.

const _ = require("underscore");

function summarize(rows) {
  const byUser = _.groupBy(rows, "userId");
  return _.map(byUser, (items, userId) => ({
    userId,
    total: _.reduce(items, (sum, r) => sum + Number(r.amount), 0),
  }));
}

module.exports = { summarize };
