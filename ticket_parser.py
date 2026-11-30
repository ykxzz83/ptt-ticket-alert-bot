import re

def extract_details(text):
    patterns = {
        "date": r"(?:日期|演出日期|場次)\s*[:：]\s*((?:\d{4}[/.-])?\d{1,2}[/.-]\d{1,2})(?!\d)",
        "price": r"(?:票價|單價)\s*[:：]\s*(?:NT\$|\$)?\s*(\d[\d,]*)(?![\d,])",
        "quantity": r"(?:張數|數量)\s*[:：]\s*(\d+)\s*張?",
    }
    return {key: match.group(1) for key, pattern in patterns.items()
            if (match := re.search(pattern, text))}
