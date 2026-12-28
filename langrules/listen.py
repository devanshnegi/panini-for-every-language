"""Optional speech add-on: faster-whisper turns audio into text, then checks.check() compares it with a script."""

from . import checks

TESTED_LANGUAGES = frozenset()

WHISPER_LANGUAGES = frozenset("""
en zh de es ru ko fr ja pt tr pl ca nl ar sv it id hi fi vi he uk el ms cs ro da hu ta no th ur hr bg lt la mi ml cy sk te fa lv bn sr az sl kn et mk br eu is hy ne mn bs kk sq sw gl mr pa si km sn yo so af oc ka be tg sd gu am yi lo uz fo ht ps tk nn mt sa lb my bo tl mg as tt haw ln ha ba jw su yue
""".split())


# Whisper uses short codes such as hi. The checks use long ones such as hin.
LONG_CODES = dict(pair.split(":") for pair in """
en:eng zh:cmn de:deu es:spa ru:rus ko:kor fr:fra ja:jpn pt:por tr:tur pl:pol ca:cat
nl:nld ar:ara sv:swe it:ita id:ind hi:hin fi:fin vi:vie he:heb uk:ukr el:ell ms:msa
cs:ces ro:ron da:dan hu:hun ta:tam no:nob th:tha ur:urd hr:hrv bg:bul lt:lit la:lat
mi:mri ml:mal cy:cym sk:slk te:tel fa:fas lv:lav bn:ben sr:srp az:aze sl:slv kn:kan
et:est mk:mkd br:bre eu:eus is:isl hy:hye ne:nep mn:mon bs:bos kk:kaz sq:sqi sw:swa
gl:glg mr:mar pa:pan si:sin km:khm sn:sna yo:yor so:som af:afr oc:oci ka:kat be:bel
tg:tgk sd:snd gu:guj am:amh yi:yid lo:lao uz:uzb fo:fao ht:hat ps:pus tk:tuk nn:nno
mt:mlt sa:san lb:ltz my:mya bo:bod tl:tgl mg:mlg as:asm tt:tat haw:haw ln:lin ha:hau
ba:bak jw:jav su:sun yue:yue
""".split())


def short_code(language):
    """Accept hi or hin and return the code Whisper uses."""
    if language in WHISPER_LANGUAGES:
        return language
    return next((short for short, long in LONG_CODES.items() if long == language), language)


def language_label(language):
    if language not in WHISPER_LANGUAGES:
        return "Not supported"
    if language in TESTED_LANGUAGES:
        return "Tested"
    return "Not tested"


def _default_transcribe(audio_path, language=None, model="small"):
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise RuntimeError(
            'faster-whisper is not installed. Install it with: pip install ".[speech]"'
        ) from exc
    model_obj = WhisperModel(model)
    segments, info = model_obj.transcribe(str(audio_path), language=language)
    text = "".join(segment.text for segment in segments).strip()
    detected = language or getattr(info, "language", None)
    return {"text": text, "language": detected}


def transcribe(audio_path, language=None, model="small", transcriber=None):
    if transcriber is None:
        return _default_transcribe(audio_path, language, model)
    result = transcriber(audio_path, language=language, model=model)
    if isinstance(result, str):
        return {"text": result, "language": language}
    return {
        "text": result.get("text", ""),
        "language": result.get("language", language),
    }


def listen(audio_path, script_text, language=None, model="small", transcriber=None):
    language = short_code(language)
    if language is not None and language not in WHISPER_LANGUAGES:
        return {
            "transcript": "",
            "language": language,
            "label": "Not supported",
            "check": None,
        }
    result = transcribe(audio_path, language, model, transcriber)
    detected = short_code(result.get("language") or language)
    label = language_label(detected)
    if label == "Not supported":
        return {
            "transcript": result["text"],
            "language": detected,
            "label": label,
            "check": None,
        }
    comparison = checks.check(script_text, result["text"], LONG_CODES[detected], LONG_CODES[detected])
    return {
        "transcript": result["text"],
        "language": detected,
        "label": label,
        "check": comparison,
    }
