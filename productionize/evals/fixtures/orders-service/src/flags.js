// Feature flags. Read from env at boot.

// owner: payments-team  expiry: 2028-09-01  purpose: gate the new settlement path
const NEW_SETTLEMENT_ENABLED = process.env.NEW_SETTLEMENT_ENABLED === 'true';

// Added in 2021 for the "fast checkout" experiment, which has since shipped. The name was
// reused during an incident to skip inventory reservation.
const FAST_CHECKOUT = process.env.FAST_CHECKOUT === 'true';

function skipInventoryReservation() {
  return FAST_CHECKOUT;
}

module.exports = { NEW_SETTLEMENT_ENABLED, FAST_CHECKOUT, skipInventoryReservation };
