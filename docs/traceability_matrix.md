# Матрица прослеживаемости

Финальные исходники версии 1.1 и SHA-256 указаны в evidence/final/sources.sha256. Основание — docs/requirements_v1.1.md. Файлы stdout и V01/V02 в таблице относятся к каталогу evidence/final/. Все входы и эталоны сопоставлены в evidence/final/summary.tsv.

| Требование | Проверки | Статус | Подтверждение | Наблюдение |
|---|---|---|---|---|
| R01 | V01, V02 | Пройдено | evidence/final/V01.txt, V02.txt и source_review.md | Компилятор и виртуальная машина версии 17. Подсчёт ограничен src/. |
| R02 | T01, T17 → T01-restart, V02 | Пройдено | evidence/final/T01-restart.stdout.txt и source_review.md | После непустой сессии новый процесс печатает два нуля и две пустые истории. |
| R03 | T01–T03, T10, T15, T17 | Пройдено | evidence/final/T15.stdout.txt | Команды учитывают регистр и число аргументов. Допускаются пробелы и табуляция. |
| R04 | T09, T10, T15 | Пройдено | evidence/final/T10.stdout.txt и T15.stdout.txt | Неверная арность проверяется до счёта, счёт — до суммы. |
| R05 | T02, T04–T06, T09, T11–T13, V02 | Пройдено | evidence/final/T11.stdout.txt и source_review.md | ASCII-цифры, знак, дроби, переполнение long, 0, 1, миллион и миллион плюс один. |
| R06 | T02, T03, T06, T12 | Пройдено | evidence/final/T02.stdout.txt и T12.stdout.txt | Пополнение меняет только целевой счёт. T06 отдельно проверяет согласованное 0001. |
| R07 | T03, T06, T07, T14, T17 | Пройдено | evidence/final/T07.stdout.txt и T17.stdout.txt | Перевод всего остатка допустим. Истории A и B отражают разные стороны операции. |
| R08 | T04, T05, T08–T15, V02 | Пройдено | evidence/final/T08.stdout.txt, T09.stdout.txt и T14.stdout.txt | Отклонённые команды сохраняют оба остатка и обе истории. |
| R09 | T06, T07, T12, T14 | Пройдено | evidence/final/T12.stdout.txt и T14.stdout.txt | Миллион достижим. Ошибка средств проверяется до переполнения получателя. |
| R10 | T01–T15 | Пройдено | evidence/final/T03.stdout.txt и T07.stdout.txt | Нулевой, промежуточный и предельный остатки выражены в копейках. |
| R11 | T01–T15, T17 | Пройдено | evidence/final/T06.stdout.txt и T17.stdout.txt | EMPTY, числовое значение, порядок и обе стороны перевода. |
| R12 | T01, T10, T11, T15–T17 | Пройдено | evidence/final/T15.stdout.txt и T16.stdout.txt, summary.tsv | Пустая строка, пустой EOF, EOF сразу после команды, обработка после ошибки, остановка по exit. |
