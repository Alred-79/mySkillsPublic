// HTTP fetching for the web side.

const request = require("request");

function getUser(id, cb) {
  request.get(
    { url: `https://api.example.com/users/${id}`, json: true },
    (err, res, body) => {
      if (err) return cb(err);
      cb(null, body);
    }
  );
}

function listOrders(userId, cb) {
  request.get(
    { url: `https://api.example.com/users/${userId}/orders`, json: true },
    (err, res, body) => {
      if (err) return cb(err);
      cb(null, body);
    }
  );
}

function postEvent(event, cb) {
  request.post(
    { url: "https://api.example.com/events", json: event },
    (err, res, body) => {
      if (err) return cb(err);
      cb(null, body);
    }
  );
}

module.exports = { getUser, listOrders, postEvent };
