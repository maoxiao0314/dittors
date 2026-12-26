# Clipboard managers in Windows Sandbox

[Linux release comparisons](benchmarks/v0.11.0.md) cover DittoRs import, search and memory at larger scales. The [measurement guide](PERFORMANCE.md) explains how to repeat those checks.

## Windows x64 desktop

26 December 2026 · Core i7-14700HX · 31.8 GiB host memory · Windows 11 build 26300 · Windows Sandbox 0.8.114.0. Two fresh offline guests ran build 10.0.26100.0 with 28 logical processors. Both used the official DittoRs x64 portable ZIP with the default preloaded window. [Raw timings, versions and SHA-256 digests](benchmarks/windows-v0.11.0.json) omit diagnostic text, window titles and process IDs.

**Read pairs as first run / repeat.** The runs started at 14:16:48 and 14:25:44 UTC. A single number means both observations agree at the displayed precision. Each tool's package digest, extracted byte count and history byte count matched exactly across runs.

### Files and startup

Sizes are MiB (1,048,576 bytes). Startup and popup times are milliseconds. In each guest the tools ran once in the order below. OS caches were left intact. Scheduling, display acceleration and guest startup can affect the numbers.

| Product | Download | Extracted | 10k history | First start | Restart with 10k | Open history |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| DittoRs v0.11.0 | 6.89 | 14.77 | 4.40 | 211.64 / 187.90 | 30.31 / 29.81 | 19.31 / 21.37 |
| Ditto 3.25.113.0 | 4.88 | 12.95 | 4.43 | 109.40 / 95.40 | 33.91 / 15.77 | 119.95 / 104.01 |
| CopyQ v17.0.0 | 23.97 | 64.10 | 0.78 | 1923.80 / 1554.48 | 1130.40 / 960.01 | 153.06 / 136.10 |
| EcoPaste v2.3.0 | 14.10 | 26.37 | 4.76 | 1214.07 / 782.96 | 568.42 / 429.01 | 24.92 / 17.72 |
| ClipboardX v0.8.24 | 15.97 | 42.47 | 7.11 | 626.76 / 608.59 | 44.67 / 39.74 | 2.91 / 3.49 |

- **First start and restart** run from process start to the first GUI input-idle signal, on an empty and then a populated profile. Input idle can precede the first usable frame.
- **Open history** starts after the populated process has settled. It runs from the trigger key to the first visible, uncloaked window of that process at least 100 × 60 pixels intersecting a monitor. The keys are Ctrl + backtick for DittoRs and Ditto, Alt+C for EcoPaste and Alt+V for ClipboardX. CopyQ uses `copyq show Benchmark` and includes the CLI round trip. This does not time frame presentation, result selection or paste.
- **Extracted** sums file lengths before first launch. EcoPaste uses the embedded ZIP in its installer. Windows components, installer registration and filesystem allocation overhead are excluded. **History** includes indexes, assets and remaining database journals after the app stops. For Ditto we measure growth of its program tree and for CopyQ growth of its config directory. The others use separate profiles. Applications can create different metadata or background files.

**Clean-start check (v0.11.0).** In both guests the blank DittoRs profile had no visible popup at the two-second checks after each of three hotkey attempts. A second launch made the window visible. In both runs `doctor` exited 0 and the app loaded no `vcruntime140*.dll`. The table's 19.31 and 21.37 ms observations cover a settled, populated restart. They cannot establish first-run shortcut reliability.

**Activation regression (v0.11.1).** In a separate Windows Sandbox check with fresh profiles, Windows returned no foreground window on three v0.11.0 launches. None opened history on the first shortcut. The hotkey handler now opens history without a paste target in that case and never sends keystrokes to an unknown window. In two independent nine-launch regression runs, all 18 fresh profiles had an active, visible popup at the two-second check. Each run included three shortcuts immediately after input idle and one in daemon mode. In each run one shortcut was sent with no foreground window and eight with the taskbar in front. An earlier exploratory run had one popup lose focus before the check. These samples do not guarantee focus retention when other applications activate. This tests activation only. The timing and resource tables still describe v0.11.0.

We excluded an interrupted guest and a trial in which CopyQ lost its control connection. For both complete runs the harness set the CopyQ item limit before launch. The JSON holds the first run at the top level, the second under `repeat` and the separate activation samples under `hotkey_probe`.

### How soon can I open history?

A separate DittoRs-only run at 14:20:50 UTC used the same ZIP in a fresh guest with a blank WinForms window in the foreground. On an empty profile the process reached input idle in 203.49 ms. The startup trace first reported the hidden window ready at about 796 ms after launch. After the seven-second settling period the first hotkey opened it in 28.38 ms. This check succeeded without a second launch. It does not isolate the cause of the two failed hotkey checks.

For each of three trials the harness imported the same 10,000 clips into two new profiles. One process received a hotkey immediately after input idle. The other received it seven seconds later, then again ten seconds after returning focus to the blank window. All nine popups gained focus and hid on Escape. Times are milliseconds.

| Hotkey timing | Trigger to visible, in trial order | Median | Median to selectable row | Median to next frame |
| --- | --- | ---: | ---: | ---: |
| Immediately after input idle | 491.542, 480.955, 466.994 | 480.955 | 483.533 | 484.181 |
| After settling | 12.302, 12.370, 13.580 | 12.370 | 22.727 | 24.661 |
| Reopen | 4.950, 5.687, 5.828 | 5.687 | 6.367 | 6.530 |

The last two columns use the application's own clock, starting at the open request. They end when a row is selectable and when GPUI runs its next-frame callback. Neither measures physical display latency. A shortcut pressed at input idle can still wait for startup work.

### Process trees

At each checkpoint we wait five seconds, then sample CPU over five seconds and collect memory and handles at the end. The idle checkpoint precedes opening history. For the second checkpoint the harness types `09999` with the history window active, waits a second and hides it. Both checkpoints require a hidden window.

| Product | Phase | Processes | Working set MiB | Private MiB | Handles | CPU % |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| DittoRs | idle | 1 | 1.09 | 48.85 / 48.75 | 485 / 484 | 0.0223 / 0.0000 |
| DittoRs | after | 1 | 1.20 / 1.14 | 50.75 / 50.59 | 539 / 541 | 0.0111 / 0.0000 |
| Ditto | idle | 1 | 15.47 / 15.46 | 3.39 / 3.45 | 205 | 0.0000 |
| Ditto | after | 1 | 26.88 / 26.92 | 6.52 / 6.50 | 307 | 0.0000 |
| CopyQ | idle | 2 | 73.96 / 73.97 | 24.16 / 24.11 | 668 | 0.0000 |
| CopyQ | after | 2 | 89.85 / 89.73 | 35.42 / 35.20 | 729 / 725 | 0.0000 |
| EcoPaste | idle | 1 | 76.14 / 75.93 | 103.38 / 102.14 | 615 / 619 | 0.0111 |
| EcoPaste | after | 1 | 105.95 / 107.88 | 125.64 / 127.71 | 815 / 830 | 0.0000 / 0.0112 |
| ClipboardX | idle | 1 | 35.67 / 37.39 | 90.52 / 90.55 | 536 / 540 | 0.0000 |
| ClipboardX | after | 1 | 43.06 / 44.72 | 96.26 / 96.20 | 569 / 573 | 0.0112 / 0.0000 |

The totals include live descendants, including renderer processes when present. Shared pages can count more than once in a sum of working sets. Windows can trim resident pages without freeing private allocations. Compare both columns. CPU is the change in process CPU time divided by elapsed time and logical processor count. Short-lived processes between snapshots can be missed. Zero means no measurable CPU time in that interval.

### Search on 10,000 clips

The harness verifies 10,000 retained items including 1,000 images. Each query has one warm-up and nine timed repetitions per guest. The table gives the two medians. The two CLI rows use the application's internal query timer. The other rows describe a storage scan or a scripting operation, so the table cannot rank interactive search speed.

| Product | Operation | Median ms |
| --- | --- | ---: |
| DittoRs | SQLite instr | 0.5126 / 0.4358 |
| Ditto | SQLite instr | 0.8300 / 0.6621 |
| CopyQ | CopyQ ItemSelection | 7 / 5 |
| EcoPaste | SQLite instr | 1.7923 / 1.3940 |
| ClipboardX | SQLite instr | 1.9653 / 1.7667 |
| DittoRs | CLI `09999` | 0.385 / 0.426 |
| DittoRs | CLI `剪贴` | 0.198 / 0.186 |

- **SQLite** uses one embedded Python build and a read-only connection after shutdown. The query scans the stored text field with `instr(column, '09999')` and checks the exact matching text. The columns are `clips.preview_text`, `Main.mText`, `clipboard_items.search_text` and `clip_items.search_text`. These scans bypass the applications' search engines.
- **CopyQ** runs `ItemSelection().select(/09999/)` on the populated tab and checks for one match. Its clock resolves whole milliseconds.
- **DittoRs** runs `dittors-cli search 09999` and `dittors-cli search 剪贴` on the same profile. The first returns one clip. The second asks for the first page of a common two-character term. The CLI reports the short query as `LIKE` even when a posting list can serve it. Process launch and profile opening are excluded.

## Reproduce

Use PowerShell 7 on a Windows x64 machine with Windows Sandbox, `wsb.exe` and an unlocked desktop. Close any previous benchmark sandbox normally. Download and [verify](SIGNING.md) the release ZIP. Run at the repository root, keep the guest connected and do not type into it.

```powershell
.\scripts\Run-SandboxBench.ps1 -PortableZip .\dittors-v0.11.0-x86_64-pc-windows-msvc.zip -Report .\run-1.json
.\scripts\Run-SandboxBench.ps1 -PortableZip .\dittors-v0.11.0-x86_64-pc-windows-msvc.zip -Report .\run-2.json
python scripts/sandbox/report.py .\run-1.json .\run-2.json
```

The [launcher](../scripts/Run-SandboxBench.ps1) checks GitHub release digests and a pinned Python 3.13.12 archive before staging. It disables networking and host clipboard redirection in the guest. Only the kit (read-only) and a new report directory are mapped. Programs run in the guest. Wait for the guest to close before starting the next run. Each run needs a fresh report path. To regenerate the published tables directly, run `python scripts/sandbox/report.py docs/benchmarks/windows-v0.11.0.json`.

By default the launcher resolves the latest stable competitor releases. For a pinned replay pass `-PackageCache DIR` containing the exact archives, the Python ZIP and the GitHub release JSON for each version saved as `Ditto-latest.json`, `CopyQ-latest.json`, `EcoPaste-latest.json` and `ClipboardX-latest.json`. Compare hashes to the published report before comparing runs.

The [generator](../scripts/sandbox/Corpus.py) makes 9,000 bilingual strings and 1,000 distinct 64 × 64 PNGs. The [guest script](../scripts/sandbox/Guest.ps1) populates history before the measured restart.

| Product | Input route |
| --- | --- |
| DittoRs | Convert the synthetic CopyQ tab to JSONL via a scratch profile, then import it into an empty profile. |
| Ditto | Populate the newly created Main and Data tables while the app is stopped. |
| CopyQ | Raise the item limit to 15,000, acknowledge the guest's screen-capture warning, import the CPQ file and verify the Benchmark tab after restart. |
| EcoPaste | Populate the empty SQLite database and image assets offline. |
| ClipboardX | Populate the empty SQLite tables and write the matching image blobs offline. |

These paths test browsing populated histories. They do not measure live capture throughput, retention under rapid copying or import speed across tools. For additional DittoRs-only activation trials use `-ProfileDittoRs -InteractionTrials 3` with a separate report. Keep failed runs out of the comparison and report any missing measurements.
