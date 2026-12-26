# Import from CopyQ

Export the tabs you want from CopyQ to an **unencrypted** file. Omit settings and commands. The file can contain private content, so keep it in a local folder you control. Import into a separate profile first.

In **Settings → Data → Migrate history**, choose **CopyQ file…** or **CopyQ folder…** to merge into the active profile. For a trial import, run these PowerShell commands from the folder containing the CLI. On Linux and macOS use the [native CLI path](MIGRATION.md) and the same flags.

```powershell
.\dittors-cli.exe import-copyq .\tabs.cpq --out .\preview --limit 100
.\dittors-cli.exe import-copyq .\tabs.cpq --out .\preview
```

The first command inspects up to 100 items. Keep the input unchanged for the second command. Check `existing`, `imported` and `skipped` in the report. The [reader](../crates/clip-migrate/src/copyq.rs) assigns descending timestamps starting at the latest modification time among the selected files. Sampling and resuming an unchanged export preserves the same newest-first order as a full import. Original copy dates cannot be inferred from these timestamps.

- The reader accepts unencrypted CopyQ v1–v4 archives, including compressed items. It flattens tabs into ordinary history, maps UTF-8 text, HTML, RTF, PNG, notes and owner titles, and keeps other public MIME payloads under their format names. It never runs imported commands or applies preferences.
- For a folder, select a directory containing **only exports**. The reader visits regular files in name order without recursion, including plain `*_tab_*.dat` streams, `.cpq`, `.json`, `.jsonl` and `.txt`. Use a tab export for a live profile, encrypted data or tabs that keep attachments in separate files.
- UTF-8 text uses one clip per line. JSON accepts a string, an object like `{"text":"example","note":"sample"}`, a list of these, or an object with an `items` list. MIME keys such as `text/plain` can also hold strings. JSONL uses one string or item object per line. These are script-friendly inputs, separate from CopyQ's binary format.
- The limit is 25 MiB per decoded binary item, text line, JSONL row or entire JSON document. Hidden and secret items, external `FILE:` references and damaged payloads are skipped. Corrupt framing can prevent recovery of the rest of a tab. Unknown container types and encrypted v5 exports are rejected.

A truncated array or an impossible Qt length cannot turn an end-of-file marker into an allocation request. An empty compressed value is distinct from a damaged stream. The [decoder tests](../crates/clip-migrate/src/copyq/tests.rs) also cover invalid QVariant values and private records.

The reader follows CopyQ's [archive layout](https://github.com/hluk/CopyQ/blob/d2f24b4082aa52955a8ee9cbe9b3ca0ef04d59ae/src/gui/mainwindow.cpp#L2295-L2392), [item stream](https://github.com/hluk/CopyQ/blob/d2f24b4082aa52955a8ee9cbe9b3ca0ef04d59ae/src/item/serialize.cpp#L527-L600) and [MIME names](https://github.com/hluk/CopyQ/blob/d2f24b4082aa52955a8ee9cbe9b3ca0ef04d59ae/src/common/mimetypes.cpp).
