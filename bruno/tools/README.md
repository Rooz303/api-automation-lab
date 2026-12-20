# Bruno tools

Helper tools for the Bruno collection. Nothing in this folder is a request, so `bru run` ignores it.

## invalid-items-generator.html

A visual builder for `test-data/items/invalid-items.json`, the data file that drives `Data-Driven/POST invalid item`.

### Open it

Double-click `invalid-items-generator.html`, or from the repo root:

```bash
open bruno/tools/invalid-items-generator.html
```

It runs entirely in the browser. Nothing is sent anywhere. Your work is remembered in the browser between visits.

### Use it

1. **Start from the current file.** Use **Import JSON** and choose `test-data/items/invalid-items.json`, or click **Load current 7** for the original seven cases.
2. **Add cases.** Pick one from **Add a preset case** (missing price, price is true, negative quantity, two unknown fields, empty body, and so on), or click **New blank case**.
3. **Edit the payload.** Each field has a name, a JSON type and a value:
   - **text**: sent as a JSON string, e.g. `"5"`. The *len* box fills the value with that many `x` characters (e.g. 101 for "name too long").
   - **number**: written into the file exactly as typed, e.g. `1.5` or `-1`.
   - **true / false**, **null**: sent as JSON `true`/`false`/`null`.
   - **raw JSON**: anything else, e.g. `[1, 2]` or `{"a": 1}`.
   To test a *missing* field, leave it out. Don't add it empty.
4. **Set the expectation.** Fill in the expected status (400) and error text, or click **Use API's message**.
5. **Check the verdict** under each case:
   - ✓ means the Bruno test for that case would pass.
   - ✗ means it wouldn't, with the reason: the error text doesn't match, the API would *accept* the payload (put it in `valid-items.csv` instead), the case name is a duplicate, or a value isn't valid JSON.
6. **Export.** Use **Copy JSON** and paste it over `test-data/items/invalid-items.json`, or **Download** it and move it there. Field order and two-space indentation match the existing file, so `git diff` only shows real changes.
7. **Run it:**

```bash
cd bruno
npx bru run "Data-Driven/POST invalid item.yml" --env local \
  --json-file-path ../test-data/items/invalid-items.json
```

### Limits

- The ✓/✗ check uses a copy of `validate_item` from `src/app.py` as it was in Stage 1. If you change the API's validation or messages, update the `predict()` function in the HTML too. Otherwise its verdicts will be wrong. The Bruno run is always the real test.
- Numbers inside **raw JSON** lose their exact formatting (`1.0` becomes `1`). Use the **number** type when the formatting matters, e.g. `2.0` for "decimal quantity".
- Import turns `1.50` into `1.5`, because JSON numbers don't keep trailing zeros.
- The page loads its fonts from Google Fonts. Offline, it falls back to system fonts.
