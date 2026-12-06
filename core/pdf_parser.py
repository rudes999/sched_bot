import re
import sys
import pymupdf


def parse_pdf(pdf_path):
    doc = pymupdf.open(pdf_path)
    text = "\n".join(page.get_text() for page in doc)
    doc.close()

    lines = [line.strip() for line in text.split("\n") if line.strip()]

    # Извлекаем дату
    date_str = None
    for line in lines:
        if "на" in line and "г." in line:
            m = re.search(r"на\s+(\d+)\s+([А-Яа-я]+)\s+(\d{4})", line)
            if m:
                day, month_str, year = (
                    int(m.group(1)),
                    m.group(2).lower(),
                    int(m.group(3)),
                )
                months = {
                    "январ": 1,
                    "феврал": 2,
                    "март": 3,
                    "апрел": 4,
                    "ма": 5,
                    "июн": 6,
                    "июл": 7,
                    "август": 8,
                    "сентябр": 9,
                    "октябр": 10,
                    "ноябр": 11,
                    "декабр": 12,
                }
                for k, v in months.items():
                    if month_str.startswith(k):
                        date_str = f"{year:04d}-{v:02d}-{day:02d}"
                        break
            break

    our_group = "СИС2А"
    changes = []
    in_our_group = False
    blacklist = [
        "Группа",
        "Пара",
        "Предмет по расписанию",
        "Изменения",
        "Аудит",
        "ИЗМЕНЕНИЯ",
        "в расписании",
        "Н/Б",
    ]

    i = 0
    while i < len(lines):
        line = lines[i]

        # Проверка на смену группы
        group_match = re.match(r"^([А-Яа-я]{2,5}\d[А-Яа-я])$", line)
        if group_match:
            in_our_group = group_match.group(1).upper().startswith(our_group)
            i += 1
            continue

        if in_our_group and re.match(r"^\d+(\s*-\s*\d+)?$", line):
            pair_num = line
            old_subj, new_subj, room = "", "", ""

            # Собираем данные до следующей пары или группы
            i += 1
            block = []
            while (
                i < len(lines)
                and not re.match(r"^\d+(\s*-\s*\d+)?$", lines[i])
                and not re.match(r"^([А-Яа-я]{2,5}\d[А-Яа-я])$", lines[i])
            ):
                if not any(b in lines[i] for b in blacklist):
                    block.append(lines[i])
                i += 1

            # Пытаемся распределить блок
            if len(block) >= 2:
                room = block[-1]  # Последняя строка обычно аудитория
                new_subj = " ".join(block[1:-1]) if len(block) > 2 else block[0]
                old_subj = block[0] if len(block) > 2 else ""

            if new_subj:
                changes.append(
                    {"pair": pair_num, "old": old_subj, "new": new_subj, "room": room}
                )
            continue
        i += 1

    return {"date": date_str, "changes": changes}
