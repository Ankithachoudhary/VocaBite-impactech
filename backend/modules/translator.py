from googletrans import Translator
from langdetect import detect

translator = Translator()


def detect_language(text):
    """
    Detect if user is speaking Telugu or English
    """
    try:
        lang = detect(text)

        if lang == "te":
            return "te"

        return "en"

    except:
        return "en"


def translate_to_english(text):
    """
    Convert Telugu command → English
    """
    lang = detect_language(text)

    if lang == "te":
        try:
            translated = translator.translate(text, src="te", dest="en")
            return translated.text
        except:
            return text

    return text


def translate_response(response, lang):
    """
    Convert English response → Telugu
    """
    if lang == "te":
        try:
            translated = translator.translate(response, src="en", dest="te")
            return translated.text
        except:
            return response

    return response


def translate_text(text):
    """
    Compatibility function used by app.py
    """
    return translate_to_english(text)
