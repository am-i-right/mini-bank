# Мини-банк

Консольная программа на Java 17 ведёт два учебных счёта, A и B. Она принимает пополнения и переводы в целых копейках, показывает остатки и историю. Новый запуск открывает оба счёта с нулевым балансом.

## Итоговый комплект для сдачи

- [Скачать проект MiniBank.zip](https://raw.githubusercontent.com/am-i-right/mini-bank/refs/heads/main/submission/final/MiniBank.zip)
- [Скачать редактируемый отчёт Word (.docx)](https://raw.githubusercontent.com/am-i-right/mini-bank/refs/heads/main/submission/final/MiniBank_Report.docx)
- [Открыть все файлы распакованного проекта](submission/final/MiniBank/)

В Word можно менять текст, заголовки и таблицы. Для сдачи в PDF выберите «Файл» → «Сохранить как» → «PDF».

## Материалы подготовки

Ниже сохранены предварительная редакция и история разработки. Личный прогон на Windows с JDK 17.0.12 и итоговый вердикт входят в [акт приёмки итогового комплекта](submission/final/MiniBank/docs/acceptance.md).

- [Скачать отчёт DRAFT (PDF)](https://github.com/am-i-right/mini-bank/raw/refs/heads/main/submission/MiniBank_Report_DRAFT.pdf) · [Скачать проект DRAFT (ZIP)](https://github.com/am-i-right/mini-bank/raw/refs/heads/main/submission/MiniBank_DRAFT.zip)
- [Семь действий автора](AUTHOR_TODO.md) · [Единая форма](AUTHOR_INPUT.md) · [Инструкция для PowerShell и Bash](docs/author_verification.md)
- [Журнал фактических запросов](docs/journal.md) · [Матрица R01–R12](docs/traceability_matrix.md) · [Акт приёмки](docs/acceptance.md)
- [Семь замечаний к документации](docs/documentation_review.md) · [Сверка 32 критериев](docs/grading_checklist.md) · [Источник PDF](docs/report.md)
- [Проверка распакованного архива](evidence/documentation_review/release_check.md) · [SHA-256 распространяемых файлов](submission/DRAFT_CHECK.md) · [Приватная персонализация](docs/finalization.md)

Предыдущая поставка с именами без DRAFT сохранена в [коммите 771f7d2](https://github.com/am-i-right/mini-bank/tree/771f7d2b9062905383f05399461fe635b7eaa386/submission). Она фиксирует первоначальную техническую приёмку.

## Запуск

Выполните из корня проекта на JDK 17.

```sh
mkdir out
javac --release 17 -encoding UTF-8 -d out src/Main.java src/Bank.java
java -cp out Main
```

| Ввод | Ответ |
|---|---|
| `deposit A 125` | `OK` |
| `transfer A B 100` | `OK` |
| `balance A` | `BALANCE 25` |
| `history B` | `IN A 100` |
| `exit` | `BYE` |

## Проверка

```sh
java tests/Verify.java
```

Проверено на OpenJDK 17.0.19. Прошли 17 различных сценариев, включая 8 граничных, и отдельный повтор для проверки сброса состояния. В двух исходниках приложения 112 значимых строк. Подробные команды и расположение доказательств приведены в [инструкции](README.txt).
