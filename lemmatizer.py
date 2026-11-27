
import re
from pathlib import Path
from collections import Counter, defaultdict
from pymystem3 import Mystem


BASE_DIR = Path(__file__).resolve().parent
MYSTEM_PATH = BASE_DIR / "mystem"

# Названия частей речи в грамматической разметке Mystem
POS_NAMES = {
    "S": "Существительные",
    "V": "Глаголы",
    "A": "Прилагательные",
    "ADV": "Наречия",
    "ADVPRO": "Местоименные наречия",
    "SPRO": "Местоимения",
    "APRO": "Местоименные прилагательные",
    "ANUM": "Порядковые числительные",
    "NUM": "Числительные",
    "PR": "Предлоги",
    "CONJ": "Союзы",
    "PART": "Частицы",
    "INTJ": "Междометия",
    "COM": "Компьютерные и иноязычные элементы",
    "UNKN": "Неопознанные единицы"
}

# Знаменательные части речи для отдельного лексического анализа
CONTENT_POS = {"S", "V", "A", "ADV", "ANUM", "NUM"}


def read_text():
    """Загрузка исходного текста."""

    filename = input("Введите название файла (.txt): ").strip()
    input_file = Path(filename).expanduser()

    if not input_file.is_absolute():
        input_file = BASE_DIR / input_file

    if not input_file.exists():
        raise FileNotFoundError(f"Файл не найден: {input_file}")

    text = input_file.read_text(encoding="utf-8")

    if not text.strip():
        raise ValueError("Исходный файл пуст.")

    return text, input_file.stem


def preprocess_text(text):
    """
    Минимальная предобработка.
    Сохраняем пунктуацию, чтобы не разрушать
    границы предложений и контекст анализа Mystem.
    """

    text = text.casefold()
    text = re.sub(r"\d+", " ", text)
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def is_word_token(surface):
    """Проверка, является ли единица русским словесным токеном."""

    return bool(
        re.fullmatch(r"[а-яё]+(?:-[а-яё]+)*", surface.casefold())
    )


def get_pos(grammar):
    """Извлечение обозначения части речи из разметки Mystem."""

    if not grammar:
        return "UNKN"

    return grammar.split(",")[0].split("=")[0].strip()


def analyze_text(text):
    """Морфологический анализ и лемматизация средствами Mystem."""

    mystem = Mystem(
        mystem_bin=str(MYSTEM_PATH),
        disambiguation=True
    )

    analysis = mystem.analyze(text)

    records = []

    for item in analysis:
        surface = item.get("text", "").strip()

        if not surface or not is_word_token(surface):
            continue

        variants = item.get("analysis", [])

        if variants:
            selected = variants[0]

            lemma = selected.get("lex", surface).casefold()
            grammar = selected.get("gr", "")
            pos = get_pos(grammar)
            ambiguous = len(variants) > 1

        else:
            lemma = surface.casefold()
            grammar = "не определено"
            pos = "UNKN"
            ambiguous = False

        records.append({
            "form": surface,
            "lemma": lemma,
            "grammar": grammar,
            "pos": pos,
            "ambiguous": ambiguous
        })

    return records


def calculate_statistics(records):
    """Расчёт частотных и лексических показателей."""

    total = len(records)

    forms = Counter(record["form"].casefold() for record in records)
    lemmas = Counter(record["lemma"] for record in records)

    pos_counter = Counter(record["pos"] for record in records)

    content_records = [
        record for record in records
        if record["pos"] in CONTENT_POS
    ]

    content_lemmas = Counter(
        record["lemma"] for record in content_records
    )

    word_forms = defaultdict(Counter)

    for record in records:
        word_forms[record["lemma"]][record["form"]] += 1

    hapax = sum(1 for count in lemmas.values() if count == 1)

    lexical_diversity = (
        len(lemmas) / total if total else 0
    )

    content_ratio = (
        len(content_records) / total if total else 0
    )

    ambiguous_count = sum(
        1 for record in records if record["ambiguous"]
    )

    unknown_count = pos_counter.get("UNKN", 0)

    return {
        "total": total,
        "forms": forms,
        "lemmas": lemmas,
        "pos": pos_counter,
        "content_records": content_records,
        "content_lemmas": content_lemmas,
        "word_forms": word_forms,
        "unique_forms": len(forms),
        "unique_lemmas": len(lemmas),
        "hapax": hapax,
        "lexical_diversity": lexical_diversity,
        "content_ratio": content_ratio,
        "ambiguous": ambiguous_count,
        "unknown": unknown_count
    }


def relative_frequency(count, total):
    """Относительная частотность на 1000 токенов."""

    if not total:
        return 0

    return count / total * 1000


def make_frequency_table(counter, total, word_forms, pos_map=None):
    """Формирование частотной таблицы."""

    lines = []

    lines.append(
        f"{'ЛЕММА':<22} {'ЧАСТЬ РЕЧИ':<27} "
        f"{'АБС.ЧАСТ.':>10} {'НА 1000':>10}  СЛОВОФОРМЫ"
    )
    lines.append("-" * 115)

    for lemma, count in counter.most_common():
        pos = pos_map.get(lemma, "UNKN") if pos_map else "—"
        pos_name = POS_NAMES.get(pos, pos)

        forms = word_forms.get(lemma, Counter())
        examples = ", ".join(
            form for form, _ in forms.most_common(5)
        )

        rel = relative_frequency(count, total)

        lines.append(
            f"{lemma:<22} {pos_name:<27} "
            f"{count:>10} {rel:>10.2f}  {examples}"
        )

    return lines


def create_report(name, original_text, processed_text, records, stats):
    """Создание единого подробного лингвистического отчёта."""

    total = stats["total"]
    lemmas = stats["lemmas"]
    forms = stats["forms"]
    word_forms = stats["word_forms"]

    # Для каждой леммы сохраняем наиболее частую часть речи
    pos_map = {}

    for record in records:
        if record["lemma"] not in pos_map:
            pos_map[record["lemma"]] = record["pos"]

    report = []

    def add(text=""):
        report.append(str(text))

    add("=" * 115)
    add("ЛИНГВИСТИЧЕСКИЙ АНАЛИЗ РУССКОЙ НАРОДНОЙ СКАЗКИ")
    add("=" * 115)
    add(f"Название файла: {name}")
    add("Инструмент: MyStem 3.1 / pymystem3")
    add("Метод: автоматический морфологический анализ и лемматизация")
    add("Режим: disambiguation=True")
    add()

    # 1. Общая статистика

    add("=" * 115)
    add("1. КОЛИЧЕСТВЕННЫЕ ХАРАКТЕРИСТИКИ ТЕКСТА")
    add("=" * 115)

    sentence_count = len(
        re.findall(r"[.!?…]+", original_text)
    )

    add(f"Количество символов исходного текста: {len(original_text)}")
    add(f"Количество предложений (приблизительный подсчёт): {sentence_count}")
    add(f"Количество токенов: {total}")
    add(f"Количество уникальных словоформ: {stats['unique_forms']}")
    add(f"Количество уникальных лемм: {stats['unique_lemmas']}")
    add(f"Количество лемм, встретившихся один раз (hapax legomena): {stats['hapax']}")
    add()

    # 2. Предобработка

    add("=" * 115)
    add("2. ПРЕДОБРАБОТКА И ТОКЕНИЗАЦИЯ")
    add("=" * 115)

    add("Выполненные операции:")
    add("- нормализация регистра (case normalization);")
    add("- удаление числовых последовательностей;")
    add("- нормализация пробелов;")
    add("- сохранение пунктуации для обработки контекста Mystem.")
    add()
    add(
        "Токенизация: выделение отдельных словесных единиц "
        "из последовательности текста."
    )
    add(
        "Единица подсчёта: словоупотребление (token). "
        "Повторные употребления одного слова учитываются отдельно."
    )
    add()

    # 3. Лемматизация

    add("=" * 115)
    add("3. ЛЕММАТИЗАЦИЯ")
    add("=" * 115)

    add(
        "Лемматизация: приведение словоформ к начальной "
        "словарной форме (лемме)."
    )
    add(f"Всего обработано словоупотреблений: {total}")
    add(f"Получено уникальных лемм: {stats['unique_lemmas']}")
    add()

    add("ПРИМЕРЫ ПРЕОБРАЗОВАНИЯ СЛОВОФОРМ В ЛЕММЫ:")
    add("-" * 115)
    add(f"{'СЛОВОФОРМА':<25} {'ЛЕММА':<25} {'МОРФОЛОГИЧЕСКАЯ РАЗМЕТКА'}")
    add("-" * 115)

    seen = set()
    examples_added = 0

    for record in records:
        pair = (record["form"], record["lemma"])

        if pair not in seen:
            seen.add(pair)

            add(
                f"{record['form']:<25} "
                f"{record['lemma']:<25} "
                f"{record['grammar']}"
            )

            examples_added += 1

        if examples_added >= 30:
            break

    add()
    add(
        "Приведены первые 30 уникальных пар «словоформа — лемма» "
        "в порядке появления в тексте."
    )
    add()

    # 4. Морфологический анализ

    add("=" * 115)
    add("4. МОРФОЛОГИЧЕСКИЙ АНАЛИЗ")
    add("=" * 115)

    add(
        "Mystem выполняет морфологический анализ словоформ "
        "и присваивает им грамматическую разметку."
    )
    add(
        "Режим снятия неоднозначности: disambiguation=True. "
        "Для статистики используется выбранный Mystem вариант анализа."
    )
    add()
    add(f"{'ЧАСТЬ РЕЧИ':<40} {'КОЛИЧЕСТВО':>15} {'ДОЛЯ, %':>15}")
    add("-" * 75)

    for pos, count in stats["pos"].most_common():
        name_pos = POS_NAMES.get(pos, pos)
        percent = count / total * 100 if total else 0

        add(f"{name_pos:<40} {count:>15} {percent:>14.2f}")

    add("-" * 75)
    add(f"{'ВСЕГО':<40} {total:>15} {100 if total else 0:>14.2f}")
    add()
    add(
        f"Единиц с несколькими вариантами анализа до выбора: "
        f"{stats['ambiguous']}"
    )
    add(
        f"Единиц без найденного морфологического разбора: "
        f"{stats['unknown']}"
    )
    add()

    # 5. Частотный анализ

    add("=" * 115)
    add("5. ЧАСТОТНЫЙ АНАЛИЗ")
    add("=" * 115)

    add(
        "Абсолютная частотность (absolute frequency) — "
        "количество употреблений леммы."
    )
    add(
        "Относительная частотность (relative frequency) — "
        "количество употреблений на 1000 токенов."
    )
    add()
    add("ТОП-30 НАИБОЛЕЕ ЧАСТОТНЫХ ЛЕММ, ВКЛЮЧАЯ СЛУЖЕБНУЮ ЛЕКСИКУ:")
    add()

    for line in make_frequency_table(
        Counter(dict(lemmas.most_common(30))),
        total,
        word_forms,
        pos_map
    ):
        add(line)

    add()

    # 6. Знаменательная лексика

    add("=" * 115)
    add("6. ЧАСТОТНОСТЬ ЗНАМЕНАТЕЛЬНОЙ ЛЕКСИКИ")
    add("=" * 115)

    add(
        "Для тематического анализа отдельно рассматриваются "
        "существительные, глаголы, прилагательные, наречия "
        "и числительные."
    )
    add(
        "Служебные части речи не включаются в этот рейтинг, "
        "поскольку они не обозначают предметы, признаки и действия "
        "так же, как знаменательная лексика."
    )
    add()

    content_pos_map = {}

    for record in stats["content_records"]:
        if record["lemma"] not in content_pos_map:
            content_pos_map[record["lemma"]] = record["pos"]

    for line in make_frequency_table(
        stats["content_lemmas"],
        total,
        word_forms,
        content_pos_map
    )[:31]:
        add(line)

    add()

    # 7. Отдельные рейтинги по частям речи

    add("=" * 115)
    add("7. ЛЕКСИКО-ГРАММАТИЧЕСКИЕ ГРУППЫ")
    add("=" * 115)

    for pos in ["S", "V", "A", "ADV"]:
        pos_records = [
            record for record in records
            if record["pos"] == pos
        ]

        pos_lemmas = Counter(
            record["lemma"] for record in pos_records
        )

        add()
        add(POS_NAMES.get(pos, pos).upper())
        add("-" * 75)

        if not pos_lemmas:
            add("Единицы данной части речи не обнаружены.")
            continue

        add(f"{'ЛЕММА':<25} {'ЧАСТОТНОСТЬ':>15} {'НА 1000 ТОКЕНОВ':>20}")
        add("-" * 65)

        for lemma, count in pos_lemmas.most_common(20):
            add(
                f"{lemma:<25} {count:>15} "
                f"{relative_frequency(count, total):>20.2f}"
            )

    add()

    # 8. Лексическое разнообразие

    add("=" * 115)
    add("8. ЛЕКСИЧЕСКОЕ РАЗНООБРАЗИЕ")
    add("=" * 115)

    add(
        "Type-Token Ratio (TTR) — отношение числа различных "
        "лексических единиц к общему количеству словоупотреблений."
    )
    add(
        "В данном анализе показатель рассчитывается по леммам."
    )
    add(
        f"TTR = количество уникальных лемм / количество токенов"
    )
    add(
        f"TTR = {stats['unique_lemmas']} / {total} "
        f"= {stats['lexical_diversity']:.4f}"
    )
    add()
    add(
        f"Доля знаменательной лексики: "
        f"{stats['content_ratio'] * 100:.2f}%"
    )
    add(
        f"Hapax legomena: {stats['hapax']} "
        f"лемм с единственным употреблением."
    )
    add(
        f"Доля hapax legomena среди уникальных лемм: "
        f"{stats['hapax'] / stats['unique_lemmas'] * 100:.2f}%"
        if stats["unique_lemmas"] else
        "Доля hapax legomena не рассчитывается: леммы отсутствуют."
    )
    add()

    # 9. Полный частотный словарь

    add("=" * 115)
    add("9. ПОЛНЫЙ ЧАСТОТНЫЙ СЛОВАРЬ")
    add("=" * 115)

    add(
        "Леммы расположены в порядке убывания абсолютной частотности. "
        "Для каждой леммы указаны часть речи и обнаруженные словоформы."
    )
    add()

    for line in make_frequency_table(
        lemmas,
        total,
        word_forms,
        pos_map
    ):
        add(line)

    add()

    # 10. Интерпретация результатов

    add("=" * 115)
    add("10. КОЛИЧЕСТВЕННЫЕ НАБЛЮДЕНИЯ")
    add("=" * 115)

    add("Наиболее частотные знаменательные леммы:")

    for lemma, count in stats["content_lemmas"].most_common(10):
        add(
            f"- {lemma}: {count} употреблений "
            f"({relative_frequency(count, total):.2f} на 1000 токенов)"
        )

    add()

    noun_lemmas = Counter(
        record["lemma"] for record in records
        if record["pos"] == "S"
    )

    verb_lemmas = Counter(
        record["lemma"] for record in records
        if record["pos"] == "V"
    )

    adjective_lemmas = Counter(
        record["lemma"] for record in records
        if record["pos"] == "A"
    )

    add("Наиболее частотные лексико-грамматические группы:")

    for label, counter in [
        ("Существительные", noun_lemmas),
        ("Глаголы", verb_lemmas),
        ("Прилагательные", adjective_lemmas)
    ]:
        add(
            f"- {label}: {', '.join(lemma for lemma, _ in counter.most_common(5))}"
            if counter else f"- {label}: не обнаружены"
        )

    add()
    add(
        "Интерпретация: частотные существительные позволяют "
        "выявить повторяющиеся обозначения персонажей, объектов "
        "и пространства; глаголы — типичные действия и события; "
        "прилагательные — характеристики персонажей и предметов."
    )
    add(
        "Для установления конкретных тематических и ценностных "
        "категорий необходим дополнительный контекстуальный "
        "и семантический анализ."
    )

    add()
    add("=" * 115)
    add("КОНЕЦ ОТЧЁТА")
    add("=" * 115)

    report_file = BASE_DIR / f"{name}_LINGUISTIC_REPORT.txt"

    report_file.write_text(
        "\n".join(report),
        encoding="utf-8"
    )

    return report_file


def main():
    print("=" * 60)
    print("АВТОМАТИЧЕСКИЙ ЛИНГВИСТИЧЕСКИЙ АНАЛИЗ ТЕКСТА")
    print("=" * 60)

    try:
        original_text, name = read_text()

        print("\nВыполняется предобработка текста...")
        processed_text = preprocess_text(original_text)

        print("Выполняется морфологический анализ Mystem...")
        records = analyze_text(processed_text)

        if not records:
            raise ValueError(
                "Mystem не обнаружил словесных токенов в тексте."
            )

        print("Выполняется частотный анализ...")
        stats = calculate_statistics(records)

        print("Формируется итоговый лингвистический отчёт...")
        report_file = create_report(
            name,
            original_text,
            processed_text,
            records,
            stats
        )

        print("\nАНАЛИЗ ЗАВЕРШЁН")
        print("-" * 60)
        print("Количество токенов:", stats["total"])
        print("Уникальных словоформ:", stats["unique_forms"])
        print("Уникальных лемм:", stats["unique_lemmas"])
        print("Лексическое разнообразие:", round(
            stats["lexical_diversity"], 4
        ))
        print("\nСоздан один итоговый файл:")
        print(report_file.name)

    except Exception as error:
        print("\nОШИБКА:", error)


if __name__ == "__main__":
    main()
