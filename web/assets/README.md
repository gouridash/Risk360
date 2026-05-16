# Risk360 Web Assets

The frontend intentionally stays build-free for the MVP, but assets are split
by responsibility so the code is easier to maintain.

```text
assets/
  css/
    styles.css      Shared layout, dashboard, drawer, report, and responsive UI styles
  js/
    app.js          Page rendering, event binding, and workflow orchestration
    config.js       Tenant labels, page labels, and integration playbook metadata
    utils.js        DOM helpers, API helper, formatting, escaping, and chart helpers
```

When the app becomes larger, the next clean split is to move each app page
renderer into `assets/js/pages/`.
