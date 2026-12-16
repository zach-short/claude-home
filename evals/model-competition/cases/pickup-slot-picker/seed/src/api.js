/* Demo pickup slot API. The real page calls GET /api/farms/:id/pickup-slots;
 * this prototype answers from data/demo-feed.js after a short delay. */
(function (root) {
  "use strict";

  var LATENCY_MS = 250;

  function readMode(search) {
    var match = /[?&]slots=(fail|empty)\b/.exec(search || "");
    return match ? match[1] : "normal";
  }

  function copy(value) {
    return JSON.parse(JSON.stringify(value));
  }

  function loadSlots(farmId, opts) {
    opts = opts || {};
    var mode = opts.mode || readMode(root.location && root.location.search);
    var latency = opts.latencyMs != null ? opts.latencyMs : LATENCY_MS;
    return new Promise(function (resolve, reject) {
      setTimeout(function () {
        var feed = opts.feed || root.DEMO_FEED;
        if (mode === "fail") {
          reject(new Error("Pickup times could not be loaded (HTTP 503)."));
          return;
        }
        if (!feed || feed.farm.id !== farmId) {
          reject(new Error("Unknown farm: " + farmId));
          return;
        }
        var result = copy(feed);
        if (mode === "empty") result.slots = [];
        resolve(result);
      }, latency);
    });
  }

  var api = { loadSlots: loadSlots, readMode: readMode };

  if (typeof module === "object" && module.exports) {
    module.exports = api;
  } else {
    root.PickupApi = api;
  }
})(typeof window !== "undefined" ? window : globalThis);
