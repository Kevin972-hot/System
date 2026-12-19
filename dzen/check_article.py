#!/usr/bin/env python3
"""Проверка редакционного формата PETS без сетевых запросов."""

import argparse
import re
import sys
from pathlib import Path


PROFILES = ("guide", "case")
TITLE_LENGTH = (65, 95)
BODY_LENGTH = (5500, 7500)
CASE_QUOTE_SHARE = (20, 35)
MARKUP = re.compile(r"[*#_`]|---|(?m:^[ \t]*(?:[-+]\s|\d+[.)]\s|>))|\[[^\]\n]+\]\([^)\n]+\)")
DASH_RANGE = re.compile(r"(?<=\d)[ \t]*–[ \t]*(?=\d)")
PLACEHOLDER = re.compile(r"\[(?:ТЕМА|ЛИЧНЫЙ ЯКОРЬ|ИСТОЧНИК|УТОЧНИТЬ|НУЖЕН ИСТОЧНИК)\]|\{\{[^\n]+?\}\}", re.I)
LABEL = re.compile(r"(?mi)^[ \t]*(?:заголовок(?:\s+\d+)?|статья|текст(?: статьи)?|заметки(?: редактору)?|метки|теги|закрепл[её]нный комментарий|промпты для обложек?|альтернативные заголовки|шаг\s+\d+|ошибка\s+\d+)\s*[:.]")
QUOTES = re.compile(r"«([^«»\n]+)»")
CLICHES = re.compile(r"\b(?:стоит отметить|важно понимать|в современном мире|четвероногий друг|преданные глаза|если честно|после этого)\b", re.I)
DIMINUTIVES = re.compile(r"\b(?:лапк[аиоуы]|носик|глазк[аиоуы]|мордочк[аиоуы]|ушк[аиоуы]|хвостик|ш[её]рстк[аиоуы]|животик)\w*\b", re.I)


def check(text, mode):
    """Return errors, warnings and measurements for a title plus article body."""
    errors, warnings = [], []
    first, _, rest = text.partition("\n")
    title, body = first.strip(), rest.strip()
    if not title or not rest.startswith("\n") or not body:
        errors.append("Нужны заголовок на первой строке, пустая строка и тело статьи.")
    if not TITLE_LENGTH[0] <= len(title) <= TITLE_LENGTH[1]:
        errors.append(f"Заголовок: {len(title)} знаков; нужно 65–95.")
    if not BODY_LENGTH[0] <= len(body) <= BODY_LENGTH[1]:
        errors.append(f"Тело: {len(body)} знаков; нужно 5 500–7 500.")
    public_text = f"{title}\n{body}"
    if MARKUP.search(public_text):
        errors.append("Уберите Markdown из текста для переноса.")
    if LABEL.search(public_text) or PLACEHOLDER.search(public_text):
        errors.append("Уберите служебные подписи и заполните поля перед выпуском.")
    if "—" in public_text:
        errors.append("Уберите длинное тире; проверьте пунктуацию после правки.")
    if public_text.count("–") > 5 or "–" in DASH_RANGE.sub("", public_text):
        errors.append("Среднее тире допускается только между числами, максимум пять раз.")
    if re.search(r"""["'“”„‘’]""", public_text) or re.search("[«»]", QUOTES.sub("", public_text)):
        errors.append("Проверьте кавычки: используйте парные «ёлочки» без вложения.")
    paragraphs = [
        " ".join(p.casefold().split()) for p in re.split(r"\n[ \t]*\n", body) if p.strip()
    ]
    if len(set(paragraphs)) != len(paragraphs):
        errors.append("В тексте повторяются абзацы.")
    if any(len(line) > 500 for line in body.splitlines()):
        warnings.append("Есть строки длиннее 500 знаков: проверьте чтение с телефона.")
    cliches = sorted({m.group().casefold() for m in CLICHES.finditer(body)})
    if cliches:
        warnings.append("Проверьте обороты: " + ", ".join(cliches) + ".")
    if len(DIMINUTIVES.findall(body)) > 2:
        warnings.append("Больше двух уменьшительных слов: проверьте тон.")
    quoted = sum(len(match) for match in QUOTES.findall(body))
    share = 100 * quoted / len(body) if body else 0
    if mode == "case" and not CASE_QUOTE_SHARE[0] <= share <= CASE_QUOTE_SHARE[1]:
        warnings.append(
            f"Доля текста в кавычках {share:.1f}%; ориентир для кейса 20–35%. "
            "Не добавляйте вымышленные реплики."
        )
    return errors, warnings, share


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("article", type=Path, help="Файл UTF-8: заголовок, пустая строка, тело.")
    parser.add_argument("--mode", choices=PROFILES, required=True, help="guide: разбор; case: личный кейс.")
    args = parser.parse_args()
    try:
        text = args.article.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as error:
        parser.exit(2, f"Не удалось прочитать файл: {error}\n")
    errors, warnings, share = check(text, args.mode)
    for error in errors:
        print(f"Ошибка: {error}")
    for warning in warnings:
        print(f"Проверьте: {warning}")
    if args.mode == "case":
        print(f"Доля текста в кавычках: {share:.1f}%.")
    if not errors:
        print("Формальных ошибок не найдено. Проверьте факты и пройдите чек-лист выпуска.")
    return bool(errors)


if __name__ == "__main__":
    sys.exit(main())
