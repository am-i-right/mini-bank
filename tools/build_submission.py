"""Build the PDF from docs/report.md and the matching flat-root submission ZIP."""
import argparse
import os
from pathlib import Path
import re
import tempfile
from xml.sax.saxutils import escape, quoteattr
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
FOLDERS = ('docs', 'src', 'tests', 'prompts', 'evidence', 'tools')
ROOT_FILES = ('.gitattributes', 'README.txt', 'AUTHOR_INPUT.md', 'AUTHOR_TODO.md')
FINAL_OMIT = {'AUTHOR_INPUT.md', 'AUTHOR_TODO.md', 'docs/author_verification.md',
              'docs/finalization.md'}
SLOT = re.compile(r'\[АВТОР-(\d{2}): [^\]\n]+\]')
ANSWER = re.compile(r'<!-- answer (\d{2}) (required|optional) -->\s*(.*?)\s*<!-- /answer -->', re.S)
LINK = re.compile(r'\[([^\[\]]+)\]\(([^()]+)\)')
LIVE = ('docs/report.md', 'docs/acceptance.md', 'docs/audit_decisions.md', 'docs/defect_D01.md',
        'docs/reflection.md', 'docs/grading_checklist.md', 'docs/documentation_review.md')
EXCLUDED_DIRS = {'.git', 'out', '__pycache__', '.idea', '.vscode'}
PERSONAL = {'author_session', 'author_verification', 'author_response'}
ALLOWED_EXTENSIONS = {'.java', '.md', '.txt', '.tsv', '.diff', '.sha256', '.py'}


def members(root, final=False):
    for name in ROOT_FILES:
        if not (final and name in FINAL_OMIT):
            yield name
    for folder in FOLDERS:
        if final and folder == 'tools':
            continue
        for path in sorted((root / folder).rglob('*')):
            rel = path.relative_to(root)
            if set(rel.parts) & EXCLUDED_DIRS or path.is_dir():
                continue
            if (not final and set(rel.parts) & PERSONAL) or (final and rel.as_posix() in FINAL_OMIT):
                continue
            if path.name.startswith('.') or path.suffix not in ALLOWED_EXTENSIONS:
                continue
            if path.is_symlink() or any(parent.is_symlink() for parent in path.parents if parent != root):
                raise ValueError(f'Недопустимая ссылка в комплекте: {rel}')
            yield rel.as_posix()


def validate(root, final, names):
    report = (root / 'docs/report.md').read_text(encoding='utf-8')
    headings = re.findall(r'^# (\d+)\. ', report, re.M)
    if headings != [str(i) for i in range(1, 10)]:
        raise ValueError('Ожидаются девять разделов отчёта в согласованном порядке.')
    for _, target in LINK.findall(report):
        rel = (root / 'docs' / target).resolve().relative_to(root).as_posix()
        if rel not in names:
            raise ValueError(f'Ссылка отчёта отсутствует в ZIP: {target}')
    if not final:
        form = (root / 'AUTHOR_INPUT.md').read_text(encoding='utf-8')
        entries = ANSWER.findall(form)
        ids = [f'{n:02}' for n in range(1, 25)]
        if [entry[0] for entry in entries] != ids or any(
            SLOT.fullmatch(value) is None or SLOT.fullmatch(value)[1] != number
            for number, _, value in entries
        ):
            raise ValueError('Публичная сборка принимает только исходную пустую форму.')
        expected = {value for _, _, value in entries}
        if {m[0] for m in SLOT.finditer(report)} != expected:
            raise ValueError('Поля отчёта расходятся с формой.')
        for name in LIVE + ('docs/author_verification.md',):
            found = {m[0] for m in SLOT.finditer((root / name).read_text(encoding='utf-8'))}
            if not found <= expected:
                raise ValueError(f'Незарегистрированное поле в {name}')
        return
    if any((parent / '.git').is_file() or (parent / '.git/HEAD').is_file() for parent in (root, *root.parents)):
        raise ValueError('Персональная сборка выполняется в отдельной приватной копии вне Git.')
    for name in ('docs/personal_run.md', 'evidence/author_response/form.md',
                 'evidence/author_session/manual.stdout.txt', 'evidence/author_verification/summary.tsv'):
        if name not in names:
            raise ValueError(f'Нет фактического личного материала: {name}')
    for name in LIVE:
        value = (root / name).read_text(encoding='utf-8')
        if SLOT.search(value):
            raise ValueError(f'Осталось авторское поле в {name}')
    if 'personal_run.md' not in {v for _, v in LINK.findall(report)}:
        raise ValueError('Укажите в отчёте фактический протокол docs/personal_run.md.')
    for name in ('docs/report.md', 'docs/acceptance.md', 'README.txt'):
        value = (root / name).read_text(encoding='utf-8')
        if any(word in value for word in ('DRAFT', 'MiniBank_DRAFT', 'Личный запуск на системе студента ожидается')):
            raise ValueError(f'Состояние черновика в {name}. Требуется сверка редактора.')


def render_pdf(root, output, final, font_dir):
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_LEFT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    for name, file in (('ReportSans', 'DejaVuSans.ttf'), ('ReportSansB', 'DejaVuSans-Bold.ttf')):
        pdfmetrics.registerFont(TTFont(name, str(font_dir / file)))
    pdfmetrics.registerFontFamily('ReportSans', normal='ReportSans', bold='ReportSansB')
    ink, accent = '#202938', '#25496c'

    def style(name, size, leading, bold=False, **kw):
        return ParagraphStyle(name, fontName='ReportSansB' if bold else 'ReportSans',
                              fontSize=size, leading=leading, textColor=colors.HexColor(ink),
                              alignment=TA_LEFT, splitLongWords=True, **kw)

    body = style('Body', 10.4, 15.3, spaceAfter=8)
    major = style('Section', 19, 23, True, spaceBefore=3, spaceAfter=11, keepWithNext=True)
    minor = style('Subsection', 14, 18, True, spaceBefore=4, spaceAfter=8, keepWithNext=True)
    cell = style('Cell', 9.0, 12.7)
    head = style('TableHead', 9.0, 12.7, True)
    source = style('Source', 8.8, 12.4, spaceBefore=3, spaceAfter=6)
    code = style('Code', 9.2, 14, leftIndent=9, spaceAfter=0)
    width = A4[0] - 42 * mm - 12
    widths = {'Реквизит': (.25, .75), '№': (.08, .92), 'Замечание': (.16, .40, .44),
              'Запрос': (.16, .37, .47), 'Вход T07': (.29, .33, .38),
              'ID и вид': (.16, .31, .245, .285), 'Правило': (.14, .23, .17, .46)}

    def inline(value):
        def link(match):
            target = (root / 'docs' / match[2]).resolve().relative_to(root).as_posix()
            return '<link color="' + accent + '" href=' + quoteattr(target) + '>' + match[1] + '</link>'
        value = LINK.sub(link, escape(value.replace(r'\|', '|')))
        value = SLOT.sub(lambda m: '<font color="' + accent + '"><b>' + m[0] + '</b></font>', value)
        return re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', value).replace(chr(96), '')

    class Report(SimpleDocTemplate):
        def afterFlowable(self, flow):
            if isinstance(flow, Paragraph) and flow.style.name == 'Section':
                title = flow.getPlainText()
                key = 'section-' + title.split('.')[0]
                self.canv.bookmarkPage(key)
                self.canv.addOutlineEntry(title, key, level=0)

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont('ReportSans', 8)
        canvas.setFillColor(colors.HexColor('#506071'))
        canvas.drawString(21 * mm, 13 * mm, 'Мини-банк  /  Java 17' + ('' if final else '  /  Предварительный отчёт'))
        canvas.drawRightString(A4[0]-21 * mm, 13 * mm, str(doc.page))
        canvas.restoreState()

    lines = (root / 'docs/report.md').read_text(encoding='utf-8').splitlines()
    story = []
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        i += 1
        if not line:
            continue
        if line == '<!-- page -->':
            story.append(PageBreak())
        elif line.startswith('<!--'):
            continue
        elif line.startswith('#'):
            level, title = line.split(' ', 1)
            story.append(Paragraph(inline(title), major if level == '#' else minor))
        elif line.startswith(chr(96)*3):
            while i < len(lines) and not lines[i].startswith(chr(96)*3):
                story.append(Paragraph(escape(lines[i]) or '&#160;', code))
                i += 1
            i += 1
            story.append(Spacer(1, 8))
        elif line.startswith('|'):
            rows = [line]
            while i < len(lines) and lines[i].startswith('|'):
                rows.append(lines[i])
                i += 1
            data = [[s.strip() for s in re.split(r'(?<!\\)\|', row.strip('|'))]
                    for row in rows if not re.fullmatch(r'[| :\-]+', row)]
            first = data[0][0]
            fractions = widths.get(first)
            if first == 'ID':
                fractions = (.10, .90) if len(data[0]) == 2 else (.10, .44, .46)
            if first == 'Шаг':
                fractions = (.21, .17, .62) if data[0][1] == 'Отправки' else (.10, .40, .50)
            if fractions is None:
                fractions = [1/len(data[0])] * len(data[0])
            cells = [[Paragraph(inline(s), head if j == 0 else cell) for s in row] for j, row in enumerate(data)]
            table = Table(cells, colWidths=[v*width for v in fractions], repeatRows=1, hAlign='LEFT')
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e5ebf0')),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f6f8fa')]),
                ('LINEBELOW', (0, 0), (-1, 0), .65, colors.HexColor('#8290a1')),
                ('LINEBELOW', (0, -1), (-1, -1), .45, colors.HexColor('#b2bcc5')),
                ('LEFTPADDING', (0, 0), (-1, -1), 5), ('RIGHTPADDING', (0, 0), (-1, -1), 5),
                ('TOPPADDING', (0, 0), (-1, -1), 4.5), ('BOTTOMPADDING', (0, 0), (-1, -1), 4.5)]))
            story.extend([table, Spacer(1, 9)])
        else:
            story.append(Paragraph(inline(line), source if line.startswith('Подтверждения —') else body))
    doc = Report(str(output), pagesize=A4, leftMargin=21 * mm, rightMargin=21 * mm,
                 topMargin=19 * mm, bottomMargin=23 * mm, invariant=1,
                 title='Мини-банк. Отчёт по учебному проекту', author='Учебный проект')
    doc.build(story, onFirstPage=footer, onLaterPages=footer)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--final', action='store_true', help='Собрать проверенную приватную редакцию.')
    parser.add_argument('--font-dir', type=Path, default=Path(os.environ.get(
        'REPORT_FONT_DIR', '/usr/share/fonts/truetype/dejavu')))
    args = parser.parse_args()
    root = args.root.resolve()
    names = sorted(members(root, args.final))
    validate(root, args.final, set(names))
    dest = root / 'submission'
    dest.mkdir(exist_ok=True)
    suffix = '' if args.final else '_DRAFT'
    with tempfile.TemporaryDirectory(dir=dest) as tmp:
        pdf = Path(tmp) / ('MiniBank_Report'+suffix+'.pdf')
        archive = Path(tmp) / ('MiniBank'+suffix+'.zip')
        render_pdf(root, pdf, args.final, args.font_dir)
        with ZipFile(archive, 'w') as bundle:
            for name in names:
                info = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                bundle.writestr(info, (root / name).read_bytes(), compress_type=ZIP_DEFLATED,
                                compresslevel=9)
        for file in (pdf, archive):
            file.replace(dest / file.name)
            print(dest / file.name)
    print(f'Файлов в архиве: {len(names)}')


if __name__ == '__main__':
    main()
