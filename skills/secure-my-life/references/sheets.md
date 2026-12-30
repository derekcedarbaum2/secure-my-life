# Verified spreadsheet transfers

Use for a new synchronized tracker or moving a verified pair between private locations. Plain spreadsheet tracking works without Python. Do not run this procedure on an existing manual sheet as if it already had a checkpoint receipt.

## Before any transfer

For an older tracker, retain its original version while decoding and verifying the saved pair. [Upgrade a restored working copy](records.md) before a new interview or plan. Never change the version cell on a signed-off snapshot. For version 4 start with a fresh blank workbook and verify both new columns on Inventory, Answers and History. Resolve authority and consent before export. Until confirmation, keep any earlier work in the last verified tracker and save the unfinished upgrade as a separate private intake pause if authorized.

- Follow [the storage checks](records.md). Get approval for the specific source, destination and any local staging. Use the agreed private owner account and check the actual parent folder, link access, group access, publishing and owner before and after saving. Never use an automatic share action.
- Pick **one** primary record. If the owner requests a second copy, agree which one leads and keep the last verified revision of each privately. Read the latest revision and the current table contents before writing. If either changed unexpectedly, stop, keep both versions and reconcile by topic and event. Do not choose the newest timestamp automatically.
- A real household can use [private GitHub](github.md) or a spreadsheet independently. For both, commit one approved pair and write the matching spreadsheet snapshot. Verify each independently. If either save fails, report the exact unsynced destination and last verified date. Resume by checking what actually landed. Never repeat the underlying request, payment or device action.

## From the checkpoint to a sheet

1. Start from an authorized [checkpoint or intake pause](check-ins.md) in a private folder outside Git. Use a freshly created private copy of the [blank tracker](../assets/tracker.xlsx) for first setup. Keep the nine tab names, headers and original order. During intake keep Work and Plan empty. Preserve previous confirmed work separately when scope changes.
2. Run the offline [table converter](../scripts/sheet.py) privately. Its JSON output is sensitive. Keep it out of terminal logs and project files. The converter makes no network requests.

```sh
python3 scripts/sheet.py encode-native /absolute/private/checkpoint
```

3. Pass the resulting map of tab names to row arrays to the authorized spreadsheet tool. Inspect existing validations and table metadata. Excel conversion can leave a ten-row table with an untyped status column. Extend each table and its filters through every new row. Preserve styles and existing values. In Google Sheets use the existing table ID, extend its range and reapply finite dropdown choices to typed columns when necessary. Never insert a second overlapping table. Count the header in table bounds.
4. Check the rendered header on each tab. Google Sheets can import a table with white labels on a white background. If contrast is lost, set both the header fill and the text color explicitly across row 1 of each table. A light blue fill (`#DDEAF5`) with bold navy text (`#1D476C`) works. Extend wrapping to new rows and auto-fit row heights after writing.
5. Preserve the JSON types from `encode-native`. Write Review A2, Totals B2 onward and Visits B2 onward as whole numbers with format `0`. A text “0” can trigger a validation warning. Use literal strings for everything else, including dates and confirmation. Use raw mode or explicit `numberValue` and `stringValue` with no formula evaluation. The older `encode` command remains available for text-only exports.
6. Write only the intended cells in one coherent update. Keep aliases as aliases. Never resolve them to contacts. Do not remove safeguards, run scripts from cells, or copy files with macros. Preserve row order and use filter views.
7. Review E2 is the generated overview. Starting in row 3, optional [handoff rows](handoff.md) have labels in D and text in E. Unlabeled rows after those hold the checksum and field order in E. Preserve every row, including the receipt and its order. When the new range shrinks, clear only the old excess cells in the same approved update and check for leftovers. Plan actions include the current queue and timing. A previously verified item can now require maintenance. Use the last Visits date as the snapshot date. The Review date remains the original intake date.

## Read back and resume

Verify that all nine headers are readable and no valid counts have warning markers. Inspect actual cell types and dropdown choices even if the values look right. Fix display issues without altering history or disabling validation.

Read all nine used rectangles, including any extra data, hidden rows, the end of Review column E and the full history. Check cell types and use formula-preserving reads. Reject formulas even if their displayed results look correct. Preserve zeroes, accents, whitespace and the order of rows. Dates must be ISO text. Only the version, counts and event offsets may be whole numbers. Stop on unexplained coercion, duplicates, irregular gaps or extra columns. Preserve manual edits outside the generated copy for owner review.

With permission for local staging, save the exact map to `tabs.json` inside an approved private folder. Each value is a row array including the header. Supply an unused output path.

```sh
python3 scripts/sheet.py decode /absolute/private/input /absolute/private/recovered
python3 scripts/review.py restore /absolute/private/recovered /absolute/private/working
python3 scripts/review.py resume /absolute/private/working --as-of YYYY-MM-DD
```

Decode recomputes the derived view and the complete record checksum. It does not append a visit. On a transfer, compare both recovered files byte for byte to the approved source. Check the last verified revision separately. A checksum detects mismatches but cannot authenticate a writer or distinguish an intact old snapshot from the current one.

On an ordinary return, first validate the saved snapshot, then calculate what is due using today's local date. New evidence belongs in the working record. Make the next approved save from that record. Never treat a frozen spreadsheet view, a failed conversion or an old receipt as current proof. If tooling cannot verify the file, preserve the last good version and offer manual reconciliation.