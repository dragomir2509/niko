import sys, glob, re
sys.path.insert(0, 'pylib')
import pikepdf
ICC = open('icc/PSOcoated_v3.icc', 'rb').read()
for path in sorted(glob.glob('out/*.pdf')):
    pdf = pikepdf.open(path, allow_overwriting_input=True)
    prof = pdf.make_stream(ICC, N=4)
    intent = pikepdf.Dictionary(Type=pikepdf.Name.OutputIntent, S=pikepdf.Name('/GTS_PDFX'),
                                OutputConditionIdentifier='FOGRA51', OutputCondition='PSO Coated v3',
                                RegistryName='http://www.color.org', Info='PSO Coated v3 (FOGRA51)',
                                DestOutputProfile=prof)
    pdf.Root.OutputIntents = pikepdf.Array([pdf.make_indirect(intent)])
    ops = {}
    for page in pdf.pages:
        for operands, operator in pikepdf.parse_content_stream(page):
            op = str(operator)
            if op in ('k', 'K', 'rg', 'RG', 'g', 'G', 'cs', 'CS', 'sc', 'scn', 'Do', 'Tj', 'TJ'):
                key = op + ' ' + ' '.join(f'{float(o):.2f}' for o in operands) if op in ('k', 'K', 'rg', 'RG', 'g', 'G') else op
                ops[key] = ops.get(key, 0) + 1
    pdf.save(path, compress_streams=True)
    boxes = pdf.pages[0]
    print(path.split('/')[-1], '| pages', len(pdf.pages), '| trim', [round(float(v) / 72 * 25.4, 2) for v in boxes.TrimBox], '| ops', ops)
