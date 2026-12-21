/* Runs the widget script against a stub DOM, a controlled clock and a mocked API.
   Reads a scenario from stdin and prints the requests made and one snapshot per step. */
var fs = require("fs");
var vm = require("vm");
var path = require("path");

var scenario = JSON.parse(fs.readFileSync(0, "utf-8"));
var html = fs.readFileSync(path.join(__dirname, "..", "src", "widget.html"), "utf-8");
var clock = Date.parse(scenario.now);
var elements = {};
var requests = [];
var intervals = {};
var nextTimerId = 1;
var store = scenario.storage || {};

function FakeDate(value) {
  return arguments.length ? new Date(value) : new Date(clock);
}
FakeDate.now = function () { return clock; };

function element(id) {
  if (!elements[id]) {
    elements[id] = {
      style: {}, textContent: "",
      classList: { contains: function () { return false; } },
      removeAttribute: function (name) { delete this[name]; },
      querySelector: function () { return null; }
    };
  }
  return elements[id];
}

var root = {
  id: "space-countdown-widget",
  classList: { contains: function () { return false; } },
  getAttribute: function (name) { return (scenario.attrs || {})[name] || null; },
  querySelector: function (selector) { return element(selector.slice(1)); }
};

var sandbox = {
  Date: FakeDate,
  document: {
    hidden: false,
    getElementsByTagName: function () { return [{ parentNode: root }]; },
    addEventListener: function () {},
    body: { contains: function () { return true; } }
  },
  localStorage: {
    getItem: function (key) { return key in store ? store[key] : null; },
    setItem: function (key, value) { store[key] = String(value); },
    removeItem: function (key) { delete store[key]; }
  },
  setTimeout: function () { return nextTimerId++; },
  clearTimeout: function () {},
  setInterval: function (fn) { intervals[nextTimerId] = fn; return nextTimerId++; },
  clearInterval: function (id) { delete intervals[id]; },
  fetch: function (url) {
    requests.push(url.replace(/^.*\/2\.3\.0/, "").replace(/\?.*$/, ""));
    var body = url.indexOf("api-throttle") !== -1
      ? { your_request_limit: 15, current_use: scenario.used || 0, next_use_secs: 0 }
      : url.indexOf("/upcoming/") !== -1
        ? { results: scenario.launches }
        : (scenario.details || {})[url.split("/launches/")[1].replace("/", "")];
    return Promise.resolve({
      ok: Boolean(body), status: body ? 200 : 404,
      json: function () { return Promise.resolve(JSON.parse(JSON.stringify(body))); }
    });
  }
};
sandbox.window = sandbox;

function settle() {
  return new Promise(function (resolve) { setTimeout(resolve, 20); });
}

function snapshot() {
  return {
    title: element("space-title").textContent,
    name: element("space-name").textContent,
    status: element("space-status").textContent,
    place: element("space-provider-pad").textContent,
    index: element("space-nav-index").textContent,
    timer: ["sign", "d", "h", "m", "s"].map(function (k) { return element("space-" + k).textContent; }).join(" ")
  };
}

async function main() {
  vm.runInNewContext(html.slice(html.indexOf("<script>") + "<script>".length, html.lastIndexOf("</script>")), sandbox);
  await settle();
  var snapshots = [snapshot()];
  for (var step of scenario.steps || []) {
    if (step.launches) { scenario.launches = step.launches; }
    if (step.details) { scenario.details = step.details; }
    if (step.at) {
      clock = Date.parse(step.at);
      Object.keys(intervals).forEach(function (id) { if (intervals[id]) { intervals[id](); } });
    }
    if (step.click) { element("space-" + step.click + "-btn").onclick(); }
    await settle();
    snapshots.push(snapshot());
  }
  process.stdout.write(JSON.stringify({ requests: requests, snapshots: snapshots, storage: store }));
}

main();
