"""Verify a PDF/ZIP pair against the workspace and rebuild/test a clean extraction."""
import argparse
import csv
from datetime import datetime
import hashlib
from pathlib import Path
import re
import subprocess
import tempfile
from zipfile import ZipFile

from build_submission import LINK, ROOT, members, validate


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def hash_list(root, name):
    lines = (root/name).read_text(encoding='utf-8').splitlines()
    for line in lines:
        digest, member = line.split(maxsplit=1)
        require(sha(root/member) == digest, f'Не совпадает SHA-256 {member}')
    return len(lines)


def pdf_check(pdf, source, root):
    import fitz
    with fitz.open(pdf) as doc:
        headings = re.findall(r'^# (.+)$', source, re.M)
        require([entry[1] for entry in doc.get_toc()] == headings, 'Закладки PDF не совпадают с разделами')
        targets = {v[2:] if v.startswith('./') else v for _,v in LINK.findall(source)}
        targets = {(root/'docs'/v).resolve().relative_to(root).as_posix() for v in targets}
        actual, fonts, text = set(), set(), []
        for n, page in enumerate(doc, 1):
            require(abs(page.rect.width-595.28) < 1 and abs(page.rect.height-841.89) < 1, 'Неверный формат страницы')
            text.append(page.get_text())
            require(re.search(rf'\b{n}\s*$', text[-1]) is not None or
                    any(w[4] == str(n) and w[1] > 765 for w in page.get_text('words')), 'Нет номера страницы')
            for link in page.get_links():
                target = link.get('uri') or link.get('file')
                if target:
                    actual.add(target)
            for block in page.get_text('dict')['blocks']:
                for line in block.get('lines', ()):
                    for span in line['spans']:
                        x0,y0,x1,y1 = span['bbox']
                        require(38 < x0 < x1 < 556 and 36 < y0 < y1 < 820, f'Текст выходит за поля, страница {n}')
                        fonts.add(span['font'])
        require(targets <= actual, 'Пропали ссылки PDF: '+str(targets-actual))
        require(all('DejaVuSans' in f for f in fonts), 'В тексте смешаны гарнитуры')
        require('\ufffd' not in ''.join(text), 'В PDF символ замены')
        return len(doc), len(headings), len(actual)


def check(root, pdf, archive, final, log):
    names = set(members(root, final))
    validate(root, final, names)
    report = (root/'docs/report.md').read_text(encoding='utf-8')
    pages, headings, links = pdf_check(pdf, report, root)
    logs = [datetime.now().astimezone().isoformat(timespec='seconds'), 'PDF pages '+str(pages),
            'PDF outline '+str(headings), 'PDF evidence targets '+str(links)]
    def run(cwd, name, args, stdin=None):
        p = subprocess.run(args, cwd=cwd, input=stdin, capture_output=True, timeout=180)
        for end, data in (('stdout.txt', p.stdout), ('stderr.txt', p.stderr), ('exit.txt', str(p.returncode).encode()+b'\n')):
            (log/(name+'.'+end)).write_bytes(data)
        logs.append(' '.join(args)+' -> '+str(p.returncode))
        require(p.returncode == 0, 'Ошибка выполнения '+name)
        return p
    with tempfile.TemporaryDirectory() as tmp, ZipFile(archive) as z:
        extract = Path(tmp)
        require(z.testzip() is None, 'Нарушена CRC')
        require(len(z.namelist()) == len(set(z.namelist())) and set(z.namelist()) == names, 'Состав ZIP расходится с комплектом')
        for n in names:
            require(z.read(n) == (root/n).read_bytes(), 'Файл ZIP отличается от источника '+n)
        z.extractall(extract)
        logs.append(f'CRC and equality with workspace: {len(names)} files')
        logs.append('Protected source hashes: '+str(hash_list(extract, 'evidence/final/sources.sha256')))
        logs.append('Frozen fixtures: '+str(hash_list(extract, 'evidence/design/testset.sha256')))
        (extract/'out').mkdir()
        run(extract,'compile',['javac','--release','17','-encoding','UTF-8','-d','out','src/Main.java','src/Bank.java'])
        cmd = ['java','-cp','out','Main']
        result = run(extract, 'readme',cmd,b'deposit A 125\ntransfer A B 100\nbalance A\nhistory B\nexit\n')
        require(result.stdout.replace(b'\r\n',b'\n') == b'OK\nOK\nBALANCE 25\nIN A 100\nBYE\n' and not result.stderr,
                'Вывод примера README.txt отличается')
        if not final:
            result = run(extract, 'instruction',cmd,(extract/'docs/manual_session.stdin.txt').read_bytes())
            require(result.stdout.replace(b'\r\n',b'\n') == (extract/'docs/manual_session.expected.txt').read_bytes()
                    and not result.stderr, 'Ошибка в примере инструкции')
        result = run(extract, 'runner',['java','tests/Verify.java'])
        output = result.stdout.decode('utf-8')
        require(output.startswith('Evidence ') and 'V01 PASS, V02 PASS' in output, 'Получены необычные результаты раннера')
        directory = extract/output.splitlines()[0].removeprefix('Evidence ')
        with (directory/'summary.tsv').open(encoding='utf-8') as f:
            rows = list(csv.DictReader(f, delimiter='\t'))
        cases = [f'T{i:02}' for i in range(1,18)]+['T01-restart']
        require([row['case'] for row in rows] == cases, 'Состав прогонов не совпал')
        for row in rows:
            require(row['status']=='PASS' and row['exit']=='0', 'Неуспешный прогон '+row['case'])
            for col in ('stdout','stderr'):
                name = row['case']+'.'+col+'.txt'
                require((directory/name).read_bytes().replace(b'\r\n',b'\n') ==
                        (extract/'evidence/final'/name).read_bytes().replace(b'\r\n',b'\n'), 'Расхождение потока '+name)
        for name in ('summary.tsv','V01.txt','V02.txt','run.txt','sources.sha256'):
            (log/name).write_bytes((directory/name).read_bytes())
        logs.append('Distinct scenarios 17/17; restart 1/1; V01/V02 PASS; stdout/stderr/exit agree with frozen evidence')
    (log/'check.txt').write_text('\n'.join(logs)+'\n',encoding='utf-8')
    print('\n'.join(logs))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path, default=ROOT)
    parser.add_argument('--final',action='store_true')
    parser.add_argument('--log',required=True,type=Path,help='Новая папка для протокола вне поставки')
    args=parser.parse_args()
    args.log.mkdir(parents=True,exist_ok=False)
    root=args.root.resolve()
    suffix='' if args.final else '_DRAFT'
    pdf=root/'submission'/('MiniBank_Report'+suffix+'.pdf')
    archive=root/'submission'/('MiniBank'+suffix+'.zip')
    check(root,pdf,archive,args.final,args.log)
    sums=''.join(sha(p)+'  '+p.name+'\n' for p in (pdf,archive))
    (args.log/'pair.sha256').write_text(sums,encoding='utf-8')
    print(sums,end='')


if __name__ == '__main__':
    main()
