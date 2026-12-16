/* Demo pickup slot feed for Hollow Creek Farm Stand, as the API returns it. */
(function (root) {
  "use strict";

  var feed = {
    farm: { id: "hollow-creek", name: "Hollow Creek Farm Stand", timeZone: "America/Chicago" },
    generatedAt: "2026-06-03T12:00:00Z",
    slots: [
      { id: "hc-0605-1600", start: "2026-06-05T21:00:00Z", end: "2026-06-05T21:30:00Z", capacity: 6, booked: 1 },
      { id: "hc-0605-1630", start: "2026-06-05T21:30:00Z", end: "2026-06-05T22:00:00Z", capacity: 6, booked: 0 },
      { id: "hc-0605-1700", start: "2026-06-05T22:00:00Z", end: "2026-06-05T22:30:00Z", capacity: 6, booked: 6 },
      { id: "hc-0605-1730", start: "2026-06-05T22:30:00Z", end: "2026-06-05T23:00:00Z", capacity: 6, booked: 6 },
      { id: "hc-0605-1800", start: "2026-06-05T23:00:00Z", end: "2026-06-05T23:30:00Z", capacity: 6, booked: 0 },
      { id: "hc-0604-0900", start: "2026-06-04T14:00:00Z", end: "2026-06-04T14:30:00Z", capacity: 6, booked: 2 },
      { id: "hc-0604-0930", start: "2026-06-04T14:30:00Z", end: "2026-06-04T15:00:00Z", capacity: 6, booked: 0 },
      { id: "hc-0604-1000", start: "2026-06-04T15:00:00Z", end: "2026-06-04T15:30:00Z", capacity: 6, booked: 6 },
      { id: "hc-0604-1030", start: "2026-06-04T15:30:00Z", end: "2026-06-04T16:00:00Z", capacity: 6, booked: 5 },
      { id: "hc-0604-1100", start: "2026-06-04T16:00:00Z", end: "2026-06-04T16:30:00Z", capacity: 6, booked: 0 },
      { id: "hc-0606-0800", start: "2026-06-06T13:00:00Z", end: "2026-06-06T13:30:00Z", capacity: 6, booked: 6 },
      { id: "hc-0606-0830", start: "2026-06-06T13:30:00Z", end: "2026-06-06T14:00:00Z", capacity: 6, booked: 0 },
      { id: "hc-0606-0900", start: "2026-06-06T14:00:00Z", end: "2026-06-06T14:30:00Z", capacity: 6, booked: 4 },
      { id: "hc-0606-0930", start: "2026-06-06T14:30:00Z", end: "2026-06-06T15:00:00Z", capacity: 6, booked: 0 },
      { id: "hc-0606-1000", start: "2026-06-06T15:00:00Z", end: "2026-06-06T15:30:00Z", capacity: 6, booked: 0 },
      { id: "hc-0606-1030", start: "2026-06-06T15:30:00Z", end: "2026-06-06T16:00:00Z", capacity: 6, booked: 0 },
      { id: "hc-0606-1900", start: "2026-06-07T00:00:00Z", end: "2026-06-07T00:30:00Z", capacity: 6, booked: 3 }
    ]
  };

  if (typeof module === "object" && module.exports) {
    module.exports = feed;
  } else {
    root.DEMO_FEED = feed;
  }
})(this);
