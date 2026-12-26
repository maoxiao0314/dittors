# Reporting a security issue

Please report bugs that disclose clipboard contents, bypass a privacy rule, damage a profile or trigger an unsolicited update request privately. Use **Security → Report a vulnerability** in the repository if available. Otherwise open a public issue requesting a private contact channel and omit the details until one is arranged.

Include the release or commit, OS version, architecture, affected feature and reproduction steps using invented data. On Linux specify X11 or Wayland. For a privacy rule, identify the category, expected action and which synthetic format reached the wrong destination. For a background-process issue, specify whether you started with `--daemon` or configured `idle_unload_ui_secs`. For an update check, mention whether **Settings → About → Check once a day** was enabled and whether you requested a manual check.

Review any diagnostic summary, log excerpt or screenshot before sharing it. Keep databases, payload packs, search indexes, JSONL exports, backups, credentials, vaults, actual rule values and real clipboard contents out of issues and pull requests.

For a suspected package mismatch, stop before installing. Follow the [verification guide](docs/SIGNING.md) and report the package filename, release tag and observed digest.

See the [privacy policy](PRIVACY.md) for local storage, text exceptions, system flags and optional GitHub requests.
