"""Prepare a private working copy from real author answers and terminal evidence."""
import argparse
import csv
from datetime import datetime
import hashlib
from pathlib import Path
import re
import shutil
import tempfile

from build_submission import ANSWER, ROOT, SLOT, members

SESSION = ('date.txt', 'os.txt', 'java.txt', 'javac.txt', 'compile.exit.txt', 'compile.stdout.txt',
           'compile.stderr.txt', 'manual.exit.txt', 'manual.stdout.txt', 'manual.stderr.txt', 'runner.exit.txt')
CASES = [f'T{n:02}' for n in range(1, 18)] + ['T01-restart']
RUN_FILES = {'summary.tsv', 'run.txt', 'V01.txt', 'V02.txt', 'sources.sha256', 'compile.stdout.txt',
             'compile.stderr.txt', 'javac.txt', 'javac.stderr.txt', 'jdeps.stdout.txt', 'jdeps.stderr.txt'}
RUN_FILES.update(f'{case}.{ext}' for case in CASES for ext in ('stdout.txt', 'stderr.txt', 'diff'))


def read(path):
    data = path.read_bytes()
    encoding = 'utf-16' if data.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig'
    return data.decode(encoding).replace('\r\n', '\n').replace('\r', '\n')


def textfile(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value.rstrip()+'\n', encoding='utf-8')


def answers(form):
    parsed = ANSWER.findall(read(form))
    if [n for n, _, _ in parsed] != [f'{n:02}' for n in range(1, 25)]:
        raise ValueError('Нарушена структура формы. Сохраните все 24 блока ответов.')
    result, missing = {}, []
    for n, _, value in parsed:
        if not value.strip() or SLOT.search(value):
            if n not in {'02', '03', '04', '05'}:
                missing.append(n)
            value = ''
        result[n] = value.strip()
    if missing:
        raise ValueError('Не заполнены обязательные поля: '+', '.join(missing))
    return result


def gather(source, destination, allowed):
    destination.mkdir(parents=True, exist_ok=True)
    for name in sorted(allowed):
        file = source / name
        if file.is_symlink():
            raise ValueError(f'В личных материалах найдена символическая ссылка: {name}')
        if file.is_file():
            shutil.copyfile(file, destination / name)


def summarize(root, session, verification):
    def item(name):
        p = session / name
        return read(p).strip() if p.is_file() else 'не зафиксировано'

    for name in SESSION[:7]:
        if not (session / name).is_file():
            raise ValueError(f'Нет фактического свидетельства попытки сборки: {name}')
    observed, issues = [], []
    def check(ok, label):
        if not ok:
            issues.append(label)
        return 'совпадает' if ok else 'расхождение'

    observed.append('Дата личного сеанса — '+item('date.txt')+'. ОС — '+item('os.txt')+'.')
    for file in ('java.txt', 'javac.txt'):
        observed.append(file+' — '+item(file).split('\n')[0]+'.')
        check(bool(re.search(r'\b17(?:\.|\b)', item(file))), 'Версия 17 не подтверждена в '+file)
    check(item('compile.exit.txt') == '0', 'Компиляция не подтверждена кодом 0')
    observed.append('Код компиляции — '+item('compile.exit.txt')+'.')
    actual = session / 'manual.stdout.txt'
    manual = (actual.is_file() and read(actual) == read(root/'docs/manual_session.expected.txt')
              and (session/'manual.stderr.txt').is_file() and not read(session/'manual.stderr.txt')
              and item('manual.exit.txt') == '0')
    observed.append('Ручной сеанс — '+check(manual, 'Ручной вывод, stderr или код расходится с эталоном либо отсутствует')+
                    '. Код JVM — '+item('manual.exit.txt')+'.')
    summary = verification / 'summary.tsv'
    rows = list(csv.DictReader(read(summary).splitlines(), delimiter='\t')) if summary.is_file() else []
    by_case = {row['case']: row for row in rows}
    check([row['case'] for row in rows] == CASES, 'Состав или порядок случаев отличается от 17 сценариев и повтора')
    counts = {'PASS': 0, 'FAIL': 0, 'нет данных': 0}
    repeat = 'нет данных'
    for case in CASES:
        row = by_case.get(case)
        stdout, stderr = (verification / (case+ending) for ending in ('.stdout.txt', '.stderr.txt'))
        if row and stdout.is_file() and stderr.is_file():
            expected = root / 'tests/expected' / (case.split('-')[0]+'.txt')
            status = 'PASS' if read(stdout) == read(expected) and not read(stderr) and row['exit'] == '0' else 'FAIL'
            check(row['status'] == status, 'Статус summary не подтверждается потоками '+case)
        else:
            status = 'нет данных'
        check(status == 'PASS', case+' — '+status)
        if case == 'T01-restart':
            repeat = status
        else:
            counts[status] += 1
    observed.append('Различные сценарии по первичным потокам — '+', '.join(f'{k} {v}' for k,v in counts.items())+
                    '. Отдельный T01-restart — '+repeat+'. Код раннера — '+item('runner.exit.txt')+'.')
    check(item('runner.exit.txt') == '0', 'Код раннера 0 не подтверждён')
    hashes = verification / 'sources.sha256'
    expected_hashes = {f'src/{p.name}': hashlib.sha256(p.read_bytes()).hexdigest() for p in (root/'src').glob('*.java')}
    found = {}
    if hashes.is_file():
        for line in read(hashes).splitlines():
            digest, name = line.split(maxsplit=1)
            found[name.strip().replace(chr(92), '/')] = digest
    observed.append('SHA-256 исходников — '+check(found == expected_hashes, 'Снимок исходников не подтверждён')+'.')
    for key, tokens in (('V01.txt', ('compile exit 0',)), ('V02.txt', ('112', 'java.base', 'exit 0'))):
        path = verification / key
        check(path.is_file() and all(token in read(path) for token in tokens), 'Нет полного подтверждения '+key)
    log = verification / 'run.txt'
    if log.is_file() and read(log).splitlines():
        observed.append('Отметка раннера — '+read(log).splitlines()[0]+'.')
    else:
        issues.append('Файл времени запуска run.txt отсутствует')
    return observed, issues


def apply_fields(stage, result):
    for name in ('report', 'acceptance', 'reflection', 'audit_decisions', 'defect_D01', 'author_verification'):
        file = stage / f'docs/{name}.md'
        lines = []
        for line in read(file).splitlines():
            if line.startswith('|') and any(SLOT.search(line) and m[1] in {'02', '03', '04', '05'}
                                            and not result[m[1]] for m in SLOT.finditer(line)):
                continue
            def replace(match):
                value = result[match[1]]
                return ' '.join(value.splitlines()).replace('|',r'\|') if line.startswith('|') else value
            lines.append(SLOT.sub(replace, line))
        textfile(file, '\n'.join(lines))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('form', 'session', 'verification', 'output'):
        parser.add_argument('--'+name, required=True, type=Path)
    args = parser.parse_args()
    result = answers(args.form)
    dest = args.output.resolve()
    if dest.exists() or dest.is_relative_to(ROOT) or any(
        (p/'.git').is_file() or (p/'.git/HEAD').is_file() for p in dest.parents):
        raise SystemExit('Укажите новую приватную папку вне рабочих деревьев Git.')
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        stage = Path(tmp)/'private'
        for name in members(ROOT):
            target = stage / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target)
        session = stage/'evidence/author_session'
        verification = stage/'evidence/author_verification'
        gather(args.session, session, SESSION)
        gather(args.verification, verification, RUN_FILES)
        observations, issues = summarize(stage, session, verification)
        apply_fields(stage, result)
        now = datetime.now().astimezone().isoformat(timespec='seconds')
        form_hash = hashlib.sha256(args.form.read_bytes()).hexdigest()
        record = ('# Полученные ответы автора\n\nДата переноса — '+now+
                  '. SHA-256 предоставленного файла — '+form_hash+'.\n\n'+
                  '\n\n'.join('## Поле '+n+'\n\n'+v for n,v in result.items() if v))
        textfile(stage/'evidence/author_response/form.md', record)
        facts = '\n\n'.join(observations)
        limits = 'Расхождения по проверенным файлам не обнаружены.' if not issues else 'Зафиксированы ограничения. '+' · '.join(issues)+'.'
        textfile(stage/'docs/personal_run.md', '# Самостоятельная контрольная проверка\n\n'+facts+'\n\n'+limits+
                 '\n\nНаблюдения автора\n\n'+result['20']+'\n\nПервичные файлы — evidence/author_session/ и evidence/author_verification/.')
        report = stage/'docs/report.md'
        textfile(report, read(report).replace('<!-- verification-results -->',
                 facts+'\n\n'+limits+'\n\nПодтверждения — [docs/personal_run.md](personal_run.md).'))
        journal = stage/'docs/journal.md'
        textfile(journal, read(journal)+'\n## Получение личных материалов · '+now+
                 '\n\nАвтор передал форму и протоколы. Перенос выполнен по зарегистрированным полям. '+
                 'См. evidence/author_response/form.md и docs/personal_run.md.\n\n'+limits+
                 '\n\nДословный вердикт — '+result['23']+'. Обоснование автора — '+result['24'])
        stage.rename(dest)
    print('Подготовлена приватная рабочая копия:', dest)
    print(limits)
    print('Даты личного сеанса и переноса разделены. Сверка мнений, готовности и оценки описана в docs/finalization.md.')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, KeyError, OSError) as exc:
        raise SystemExit(str(exc))
