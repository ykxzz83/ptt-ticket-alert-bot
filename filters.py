def matches_keywords(title, content, keywords):
    text = f"{title} {content}".casefold()
    return not keywords or any(word.casefold() in text for word in keywords)
