# Мини-банк

Консольная программа на Java 17 ведёт два учебных счёта, A и B. Она принимает пополнения и переводы в целых копейках, показывает остатки и историю. Новый запуск открывает оба счёта с нулевым балансом.

## Материалы для сдачи

- [Скачать отчёт PDF](https://github.com/am-i-right/mini-bank/raw/refs/heads/main/submission/MiniBank_Report.pdf)
- [Скачать проверенный проект ZIP](https://github.com/am-i-right/mini-bank/raw/refs/heads/main/submission/MiniBank.zip)
- [Журнал запросов и решений](docs/journal.md) · [Результаты запусков](evidence/final/summary.tsv) · [Матрица требований](docs/traceability_matrix.md) · [Акт приёмки](docs/acceptance.md)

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
