# 🚀 Space Flight Widget

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)
[![API](https://img.shields.io/badge/API-The%20Space%20Devs-10b981)](https://thespacedevs.com/)
[![Built with Vanilla JS](https://img.shields.io/badge/JavaScript-Vanilla-f7df1e?logo=javascript&logoColor=black)](https://developer.mozilla.org/en-US/docs/Web/JavaScript)

Embed upcoming heavy-lift rocket launches directly into your forum or website. A lightweight, responsive countdown widget powered by [The Space Devs API](https://thespacedevs.com/).

### Previews
<p align="center">
  <a href="https://darkrain-nl.github.io/space-flight-widget/">
    <img src="assets/preview.gif?v=1.0.18" alt="Active Launch" width="700" />
  </a>
</p>

*Live Preview: [https://darkrain-nl.github.io/space-flight-widget/](https://darkrain-nl.github.io/space-flight-widget/)*


## ✨ Features
- **Multi-Language Support**: Fully translated interface and launch statuses in English (`en`), French (`fr`), Italian (`it`), German (`de`), Spanish (`es`), and Dutch (`nl`) (dynamic API-provided metadata like hold reasons and pad locations remains in English). English is the default.
- **BBCode Compatible**: Built entirely with inline styles and ES5 Javascript to bypass strict forum sanitizers and `[html]` tags.
- **Detailed Launch Metadata**: Displays launch status badges (e.g. *Go for Launch*, *TBD*, *Successful*, *On Hold*, *Postponed*, *Cancelled*), launch service provider, launch pad location, and weather launch probability (%).
- **Starship Catches**: Separate countdowns for the booster and ship tower catches, placed by time among the other launches.
- **Hold & Failure Alerts**: Dynamic warning alerts integrated directly into the widget to show critical launch updates like **Hold Reason**, **Failure Reason**, and **Weather Concerns** based on API updates.
- **Smart Logic**: Automatically displays a fallback message if there isn't a launch scheduled within the configured time window (default: 7 days, configurable via `data-days`).
- **Offline & Rate-Limit Resilient**: Caches launch data in `localStorage`. If the API hits rate limits (HTTP 429) or goes offline, the widget gracefully falls back to the cached data to keep the countdown ticking seamlessly.
- **Smart Auto-Refreshing**: Adapts refresh intervals based on launch proximity and rate limits, conserving API request budget while staying responsive.
- **Zero Dependencies**: Pure HTML and JavaScript. No external CSS stylesheets or libraries required.

## 🛠️ How to Embed
1. Visit the [live preview page](https://darkrain-nl.github.io/space-flight-widget/) to dynamically configure your language, rockets, and days ahead, then click **Copy Embed Code**.
2. Paste the generated code into your website or forum's HTML embed block (e.g., using `[html]...[/html]`).

*Alternatively, you can manually copy the raw code from [`dist/widget.min.html`](dist/widget.min.html) and edit the `data-lang`, `data-rockets`, and `data-days` attributes yourself.*

### ⚙️ Configuration Options

All configuration is done via `data-*` attributes on the widget's root `<div>`:

| Attribute | Description | Default | Example |
|---|---|---|---|
| `data-lang` | Display language (`en`, `fr`, `it`, `de`, `es`, `nl`) | `en` | `data-lang="nl"` |
| `data-rockets` | Comma-separated list of rocket names/families to track | All major rockets | `data-rockets="starship, falcon heavy"` |
| `data-days` | Number of days ahead to look for upcoming launches (positive integer) | `7` | `data-days="14"` |

**Example with all options:**
```html
<div id="space-countdown-widget" data-lang="en" data-rockets="starship, falcon heavy" data-days="14" ...>
```

### ⏱️ Display Behavior & Refresh Intervals

The widget uses smart logic to determine which launch to highlight, how to display its countdown state, and how frequently to fetch data from the API to conserve your request quota.

#### Display States & Visibility

| Launch Status / Precision | Timer Display | Visibility / Fallback Rules | Visual Styling & Behavior |
| :--- | :--- | :--- | :--- |
| **Go for Launch / Launch Pending** | `T-` Countdown (ticking) | Visible until NET (scheduled launch time). | Active countdown of days, hours, minutes, and seconds. Badge displays status and weather probability if available. |
| **In Flight / Launch in Flight** | `T+` Count-up (ticking) | Visible up to **12 hours** after liftoff. | Count-up timer with green `T+` badge that pulses on even seconds. |
| **On Hold** | `T- 00:00:00:00` (frozen) | Visible up to **60 minutes** past NET (unless resumed or scrubbed). | Frozen at zero. Displays an amber `T-` badge and shows a red warning alert box detailing the `holdReason`. |
| **Starship Catch** <br>*(booster and ship)* | `T-` Countdown, then `T+` Count-up | Only when a return to the launch site is planned. Visible up to **12 hours** after the catch time. | Listed as its own entry. Badge displays *Catch Planned*, *Awaiting Catch Result*, *Caught* or *Catch Failed*. |
| **Coarse Date** <br>*(TBD, Month, Quarter, Year)* | Static Date Text | Until updated with precise time or past scheduling window. | Hides the ticking timer and shows localized coarse date text (e.g. `"Q3 2026"`, `"Nov 2026"`). |
| **No upcoming launch** | None | Shown when no launch matches the rocket criteria within the configured time window. | Shows fallback message: `"No Launch Scheduled. Check back later."` |

*Note: By default the widget focuses on the launch or catch closest in time. Something that just happened stays in focus for at most **30 minutes**, or less when the next event is nearer. Users can still navigate to any entry with the control buttons, and the home button returns to automatic focus.*

#### Dynamic Cache & API Refresh Rates (TTL)

To prevent hitting the API request throttle, the widget caches data in `localStorage` and dynamically shifts its update frequency based on remaining API quota and launch proximity:

| Scenario / API Quota Status | Proximity to Launch | Refresh Interval (TTL) |
| :--- | :--- | :--- |
| **Launch is On Hold** | Any time | **2 minutes** *(or **5 minutes** when quota is low)* |
| **Post-Launch (NET has passed)** | Any time | **5 minutes** |
| **API Quota Healthy** <br>*(>3 requests remaining)* | `< 5 mins` to NET <br> `< 1 hour` to NET <br> `< 6 hours` to NET <br> `< 24 hours` to NET <br> Default / Fallback | **2 minutes** <br> **5 minutes** <br> **10 minutes** <br> **15 minutes** *(also for coarse launches)* <br> **30 minutes** |
| **API Quota Low** <br>*(1-3 requests remaining)* | `< 30 mins` to NET <br> `< 2 hours` to NET <br> `< 12 hours` to NET <br> Default / Fallback | **5 minutes** <br> **10 minutes** <br> **20 minutes** <br> **30 minutes** |
| **API Quota Depleted** <br>*(0 requests remaining)* | Any time | **10 minutes** |
| **Starship Landing Data** <br>*(1 extra request, only with >4 remaining)* | Before liftoff <br> In flight <br> Catch time passed, no result yet | **6 hours** <br> **30 minutes** <br> **10 minutes** |
| **Throttled (HTTP 429)** | Any time | Waits until the throttle period resets (+5 seconds safety margin) |

## 🤝 How to Contribute
We welcome contributions! Please see our [Contributing Guide](CONTRIBUTING.md) for important technical rules you need to follow when developing for this widget (like our strict BBCode parsing constraints).

### Quick Start
1. Fork the repo and clone it locally.
2. Make your edits in `src/widget.html`. **Do not edit `dist/widget.min.html` or `index.html` directly.**
3. Run the build script to compile and minify:
   ```bash
   python3 build.py
   ```
4. Open `index.html` in your browser to preview your changes.

## 📡 Automated Updates
This repository uses a GitHub Action to automatically monitor and update to the latest version of The Space Devs API. When the API updates, a Pull Request is automatically generated to update the widget. Please note that after an update is merged, you will still need to manually copy and paste the new code from `dist/widget.min.html` to update the widget on your forum or website.

## 📜 Attribution
Launch data is provided by [The Space Devs](https://thespacedevs.com/).

## ⚖️ License
MIT License. See `LICENSE` for more information.
