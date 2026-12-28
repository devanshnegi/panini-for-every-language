# The method: Panini's Ashtadhyayi

`ashtadhyayi_3983_sutras_v2.csv` holds all 3,983 sutras with English meanings. Search it with `langrules sutra 1.4.2`.

**The sutras describe Sanskrit.** Other languages borrow the method, not the rules. A rule in any pack can name the sutra whose method it follows in its `method` field, and validation checks that the number exists.

| Idea | Sutra | In this project |
|---|---|---|
| Two forms can both be right | 1.1.44 | A rule may list several accepted forms |
| A heading governs the rules after it | 1.3.11 | Not built yet |
| When rules clash, the later one wins | 1.4.2 | We report the clash instead, because our rules have no meaningful order |
| Rules can be ordered in stages | 8.2.1 | Not built yet |
| A specific rule beats a general one | From the commentary tradition, not one sutra | Named words beat patterns; `overrides` handles the rest |

**Credit:** sutra text, types and carried-over words come from [ashtadhyayi-com/data](https://github.com/ashtadhyayi-com/data), which allows reuse with credit. The English is attributed there to S. C. Vasu. Ten meanings were corrected or summarised here (see `meaning_note`); four of those are our own summaries and need a scholar's review.
