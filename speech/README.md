# Speech and sign

- `docs/data/sounds.json`: speech sounds of about 2,100 languages, from PHOIBLE.
- `item.schema.json`: one format for spoken items and one for signed items, with consent built in.
- `collections.json`: open and restricted collections, with licences. Links only.

**With the optional `speech` extra, `faster-whisper` turns audio into text, and the existing checks compare it with a script. Whisper does the listening, not PANINI. Speech is not tested yet.** Install with `pip install ".[speech]"`, then run `langrules listen recording.wav script.txt --language hi`. The first run downloads a Whisper model from Hugging Face. The project still does not recognise signs; nothing here has been tested for that.

**Sign languages are full languages.** They are not gestures for spoken words, and differ from country to country. A gloss, such as `BOOK`, is only a label. Deaf signers of the language should lead and approve any sign work.

**Consent:** say how the recording may be used and how the person can withdraw. If someone withdraws, remove the link and tell known users. Copies already downloaded cannot be recalled, so say this before asking. A face or voice identifies a person, so names alone do not decide privacy.
