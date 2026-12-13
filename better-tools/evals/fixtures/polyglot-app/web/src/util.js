// Utility helpers for dashboard rows.

const _ = require("lodash");

function topCategories(rows) {
  const grouped = _.groupBy(rows, "category");
  return _.map(grouped, (items, category) => ({
    category,
    count: items.length,
  }));
}

function uniqueUsers(rows) {
  return _.uniq(_.map(rows, "userId"));
}

module.exports = { topCategories, uniqueUsers };
