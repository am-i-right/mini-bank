# Самостоятельная контрольная проверка автора

Эта дополнительная проверка проводится после основной цепочки A–F. Технический результат ранее получен Codex. Личный прогон пока ожидается. Поле наблюдений заполняется один раз в разделе 4 AUTHOR_INPUT.md. Авторское свидетельство для отчёта — [АВТОР-20: Личные наблюдения при контрольном запуске].

Распакуйте черновой ZIP в новую личную папку, откройте в ней терминал. Просмотрите src/Main.java, src/Bank.java, docs/requirements_v1.1.md, tests/inputs и tests/expected для T06, T07, T08 и T14. Используйте JDK 17. При повторной попытке сохраните предыдущие протоколы и возьмите новую распаковку. Проверочный раннер принимает два позиционных аргумента — каталог исходников и новый либо пустой каталог протоколов.

## Windows PowerShell

Сначала сохраните сведения о системе и соберите исходники.

```powershell
New-Item -ItemType Directory -Force out/author,evidence/author_session | Out-Null
(Get-Date).ToString('o') | Set-Content -Encoding utf8 evidence/author_session/date.txt
[Environment]::OSVersion.VersionString | Set-Content -Encoding utf8 evidence/author_session/os.txt
cmd /d /c 'java -version > evidence\author_session\java.txt 2>&1'
cmd /d /c 'javac -version > evidence\author_session\javac.txt 2>&1'
cmd /d /c 'javac --release 17 -encoding UTF-8 -d out/author src/Main.java src/Bank.java > evidence\author_session\compile.stdout.txt 2> evidence\author_session\compile.stderr.txt'
$compileStatus = $LASTEXITCODE
$compileStatus | Set-Content -Encoding utf8 evidence/author_session/compile.exit.txt
if ($compileStatus -ne 0) { throw 'Сохраните протокол ошибки компиляции' }
```

Запустите программу, введите команды из раздела «Ручной сеанс» ниже, заканчивая exit. Команда Tee-Object сохранит увиденный вывод.

```powershell
java -cp out/author Main 2> evidence/author_session/manual.stderr.txt | Tee-Object -FilePath evidence/author_session/manual.stdout.txt
$LASTEXITCODE | Set-Content -Encoding utf8 evidence/author_session/manual.exit.txt
java tests/Verify.java src evidence/author_verification
$LASTEXITCODE | Set-Content -Encoding utf8 evidence/author_session/runner.exit.txt
```

## Linux или macOS · Bash

```bash
mkdir -p out/author evidence/author_session
date '+%Y-%m-%dT%H:%M:%S%z' > evidence/author_session/date.txt
uname -sr > evidence/author_session/os.txt
java -version > evidence/author_session/java.txt 2>&1
javac -version > evidence/author_session/javac.txt 2>&1
javac --release 17 -encoding UTF-8 -d out/author src/Main.java src/Bank.java > evidence/author_session/compile.stdout.txt 2> evidence/author_session/compile.stderr.txt
echo "$?" > evidence/author_session/compile.exit.txt
cat evidence/author_session/compile.exit.txt
```

При результате 0 запустите ручной сеанс и введите команды. Если сборка дала ошибку, сохраните диагностику и укажите расхождение в поле 20.

```bash
java -cp out/author Main 2> evidence/author_session/manual.stderr.txt | tee evidence/author_session/manual.stdout.txt
echo "${PIPESTATUS[0]}" > evidence/author_session/manual.exit.txt
java tests/Verify.java src evidence/author_verification
echo "$?" > evidence/author_session/runner.exit.txt
```

## Ручной сеанс

Команды ниже вводятся в работающий Main, по одной на строку. Вход также сохранён в docs/manual_session.stdin.txt.

```text
deposit A 100
transfer A B 40
transfer A B 60
transfer A B 1
transfer B B 1
deposit B -1
balance A
balance B
history A
history B
exit
```

Ожидаемый stdout до личного запуска, также в docs/manual_session.expected.txt.

```text
OK
OK
OK
ERR_FUNDS
ERR_SAME_ACCOUNT
ERR_AMOUNT
BALANCE 0
BALANCE 100
DEPOSIT 100
OUT B 40
OUT B 60
IN A 40
IN A 60
BYE
```

Первый перевод оставляет 60 копеек на A. Следующий перевод именно этих 60 обнуляет A. Вслед за ним должны наблюдаться три разных отказа, остатки 0 и 100 и записи обеих сторон. Сравните их со своим выводом. Передайте каталоги evidence/author_session/ и evidence/author_verification/ в личном канале вместе с формой. Из date.txt, os.txt, java.txt, javac.txt, compile.exit.txt, manual.stdout.txt, runner.exit.txt, run.txt, sources.sha256 и summary.tsv извлекаются дата, среда, результат сборки и ручного примера, число различных PASS/FAIL, повтор T01 и расхождения. Сохраните и неуспешный результат. Личного протокола в публичном черновике нет.
