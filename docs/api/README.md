# Free language data

Free files for any app or AI. Once GitHub Pages is on, they are at `https://devanshnegi.github.io/panini-for-every-language/api/v1/`.

| File | What it holds |
|---|---|
| `summary.json` | Totals, sources, and project data that fits no single language |
| `index.json` | One short row for every entry |
| `names.json` | Native and other names |
| `codes.json` | Finds the right files from a code such as `hin` or `hi` |
| `languages/garh1243.json` | Facts about one language, by Glottocode |
| `grammar/hin.json` | What we have for one language: scores, word order, rulebook, sources and gaps |
| `grammar/index.json` | The languages that have a grammar file |
| `rules/hin.json` | The learned word rules, how to apply them, and examples to test your own code |
| `schema/` | JSON Schema for each kind of file |

AI systems should read [llms.txt](../llms.txt) first.

```python
import json, urllib.request
base = "https://devanshnegi.github.io/panini-for-every-language/api/v1/"
hindi = json.load(urllib.request.urlopen(base + "grammar/hin.json"))
print(hindi["gaps"])
```

These files are generated. Change the data in `languages/` or `docs/data/`, then run `python tools/build_api.py`.

`null` means unknown or not available. It never means "no". `best_published_description` says what exists in print somewhere, not what is in this project. The layout may still change before version 1 is released.

**Licences differ.** Each grammar and rules file names its own. Learned rules are CC BY-SA 3.0, except one CC BY 4.0 language, so share changes to those under the same terms.

**Registry credit:** Hammarstrom, Forkel, Haspelmath and Bank, 2026, [Glottolog 5.4](https://glottolog.org), CC BY 4.0. Changed: fields selected, renamed and combined with this project's data. Script data: Unicode CLDR, under the [Unicode License](UNICODE-LICENSE.txt). ISO codes are those listed by Glottolog; the ISO 639-3 table itself is not copied.
