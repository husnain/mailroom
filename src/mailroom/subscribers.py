def read_subscribers(path):
    text = open(path, encoding="utf-8").read()
    lines = text.splitlines()
    rows = []
    for line in lines[1:]:
        if line.strip() != "":
            rows.append(line.split(","))
    return rows


def count_total(rows):
    return len(rows)


def count_by_group(rows):
    counts = {}
    for row in rows:
        group = row[3]
        if group in counts:
            counts[group] = counts[group] + 1
        else:
            counts[group] = 1
    return counts
