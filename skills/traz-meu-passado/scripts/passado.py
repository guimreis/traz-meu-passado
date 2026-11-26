#!/usr/bin/env python3
"""Ferramenta da skill traz-meu-passado. Só usa a biblioteca padrão do Python (3.9 ou mais novo).

Guarda o passado em arquivos CSV dentro da pasta `passado/` da pasta de trabalho (ou a de
`--base`) e gera um dossiê por pessoa em `passado/pessoas/`. Os originais nunca são mexidos.

    python3 passado.py iniciar
    python3 passado.py inventario CAMINHO [CAMINHO ...]
    python3 passado.py importar-ofx EXTRATO.ofx --conta NOME [--documento ID]
    python3 passado.py conferir
    python3 passado.py saldo --em AAAA-MM-DD
    python3 passado.py linha-do-tempo
    python3 passado.py importar-whatsapp CONVERSA.txt [--conversa NOME] [--documento ID]
    python3 passado.py importar-email CAIXA.mbox|MENSAGEM.eml [--documento ID]
    python3 passado.py quem [--eu "Meu Nome|meu@email"]
    python3 passado.py conversa --pessoa ID [--de AAAA-MM-DD] [--ate AAAA-MM-DD]
    python3 passado.py dossie [--pessoa ID]

O separador dos CSV é ponto e vírgula e o valor usa vírgula decimal (abre direto no Excel em
português). Na leitura, aceita também ponto decimal.
"""
import argparse
import csv
import hashlib
import os
import re
import sys
from datetime import date, datetime

ARQUIVOS = {
    'documentos': ['id', 'arquivo', 'sha256', 'tipo', 'data', 'inicio', 'fim', 'origem',
                   'resumo', 'sobre', 'situacao'],
    'contas': ['conta', 'instituicao', 'titular', 'moeda', 'abertura_em'],
    'lancamentos': ['id_externo', 'conta', 'data', 'descricao', 'valor', 'ativo', 'quantidade',
                    'tipo', 'pessoa', 'documento'],
    'fechamentos': ['conta', 'data', 'saldo', 'documento'],
    'acordos': ['acordo', 'tipo', 'partes', 'assinado_em', 'inicio', 'substitui', 'resumo',
                'documento'],
    'parcelas': ['acordo', 'numero', 'vencimento', 'valor', 'cancelada_em', 'documento'],
    'pagamentos': ['id_externo', 'acordo', 'numero'],
    'valores': ['item', 'data', 'valor', 'moeda', 'fonte', 'documento'],
    'pessoas': ['pessoa', 'nome', 'apelidos', 'relacao', 'empresa', 'resumo'],
    'mensagens': ['id', 'canal', 'conversa', 'data', 'autor', 'para', 'assunto', 'texto', 'documento'],
    'fatos': ['data', 'pessoa', 'tipo', 'resumo', 'situacao', 'fonte', 'documento'],
}
TIPOS_FATO = {'conheceu', 'conversa', 'encontro', 'acordo', 'promessa-minha', 'promessa-dela',
              'pagamento', 'recebimento', 'pedido-meu', 'pedido-dela', 'problema', 'documento', 'marco', 'outro'}
SITUACOES = {'a ler', 'lido', 'faltando', 'perdido'}
EXTENSOES = {'.pdf', '.ofx', '.csv', '.xlsx', '.xls', '.txt', '.jpg', '.jpeg', '.png', '.heic',
             '.doc', '.docx', '.xml', '.html', '.eml', '.mbox', '.zip', '.opus', '.mp3', '.m4a'}


def base_dir(args):
    return os.path.abspath(os.path.join(args.base, 'passado'))


def caminho(args, nome):
    return os.path.join(base_dir(args), nome + '.csv')


def ler(args, nome):
    p = caminho(args, nome)
    if not os.path.exists(p):
        return []
    linhas = []
    with open(p, encoding='utf-8-sig', newline='') as f:
        leitor = csv.DictReader(f, delimiter=';')
        for linha in leitor:
            sobra = linha.pop(None, None)
            if sobra:  # ponto e vírgula solto no texto: devolve à última coluna, sem perder nada
                ultima = leitor.fieldnames[-1]
                linha[ultima] = ';'.join([linha.get(ultima) or ''] + sobra)
            linhas.append({k: (v or '').strip() for k, v in linha.items()})
    return linhas


def gravar(args, nome, linhas):
    os.makedirs(base_dir(args), exist_ok=True)
    with open(caminho(args, nome), 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=ARQUIVOS[nome], delimiter=';', extrasaction='ignore')
        w.writeheader()
        for linha in linhas:
            w.writerow({k: linha.get(k, '') for k in ARQUIVOS[nome]})


def num(texto):
    """'1.234,56' ou '1234.56' ou '-12,5' viram float. Vazio vira None."""
    t = (texto or '').strip().replace('R$', '').replace(' ', '')
    if not t:
        return None
    if ',' in t:
        t = t.replace('.', '').replace(',', '.')
    return float(t)


def fmt(v):
    return f'{v:,.2f}'.replace(',', 'X').replace('.', ',').replace('X', '.')


def dia(texto):
    t = (texto or '').strip()
    if not t:
        return None
    for formato in ('%Y-%m-%d', '%d/%m/%Y'):
        try:
            return datetime.strptime(t, formato).date()
        except ValueError:
            pass
    raise ValueError(f'data que não entendi: {t!r} (use AAAA-MM-DD)')


def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for bloco in iter(lambda: f.read(1 << 20), b''):
            h.update(bloco)
    return h.hexdigest()


# --- comandos ---------------------------------------------------------------------------

def cmd_iniciar(args):
    os.makedirs(base_dir(args), exist_ok=True)
    criados = []
    for nome in ARQUIVOS:
        if not os.path.exists(caminho(args, nome)):
            gravar(args, nome, [])
            criados.append(nome + '.csv')
    print(f'pasta: {base_dir(args)}')
    print('criados: ' + (', '.join(criados) if criados else 'nenhum, já existiam todos'))


def cmd_inventario(args):
    docs = ler(args, 'documentos')
    por_hash = {d['sha256']: d for d in docs if d['sha256']}
    novos, repetidos = [], []
    proximo = 1 + max([int(d['id'][4:]) for d in docs if re.fullmatch(r'doc-\d+', d['id'])] or [0])
    pasta_passado = base_dir(args)
    for raiz in args.caminhos:
        if os.path.isfile(raiz):
            arquivos = [raiz]
        else:
            arquivos = []
            for r, pastas, nomes in os.walk(raiz):
                pastas[:] = [p for p in sorted(pastas) if not p.startswith('.')
                             and os.path.abspath(os.path.join(r, p)) != pasta_passado]
                arquivos += [os.path.join(r, n) for n in sorted(nomes)]
        for p in arquivos:
            if os.path.splitext(p)[1].lower() not in EXTENSOES or os.path.basename(p).startswith('.'):
                continue
            h = sha256(p)
            rel = os.path.relpath(p, args.base)
            if h in por_hash:
                if por_hash[h]['arquivo'] != rel:
                    repetidos.append((rel, por_hash[h]['id']))
                continue
            d = {'id': f'doc-{proximo:04d}', 'arquivo': rel, 'sha256': h, 'situacao': 'a ler'}
            proximo += 1
            docs.append(d)
            por_hash[h] = d
            novos.append(d)
    gravar(args, 'documentos', docs)
    print(f'{len(novos)} documento(s) novo(s), marcados "a ler":')
    for d in novos:
        print(f'  {d["id"]}  {d["arquivo"]}')
    if repetidos:
        print(f'{len(repetidos)} cópia(s) de documento já registrado (mesmo conteúdo, ignoradas):')
        for rel, i in repetidos:
            print(f'  {rel} = {i}')


def cmd_importar_ofx(args):
    texto = open(args.arquivo, encoding='latin-1').read()
    banco = re.search(r'<BANKID>([^<\r\n]+)', texto)
    conta_banco = re.search(r'<ACCTID>([^<\r\n]+)', texto)
    prefixo = f"{banco.group(1).strip() if banco else 'ofx'}-{conta_banco.group(1).strip() if conta_banco else args.conta}"
    linhas = ler(args, 'lancamentos')
    ids = {l['id_externo'] for l in linhas}
    novos = 0
    vistos_no_dia = {}
    for bloco in re.findall(r'<STMTTRN>(.*?)</STMTTRN>', texto, flags=re.S | re.I):
        def campo(tag):
            m = re.search(rf'<{tag}>([^<\r\n]*)', bloco, flags=re.I)
            return m.group(1).strip() if m else ''
        d = datetime.strptime(campo('DTPOSTED')[:8], '%Y%m%d').date()
        fitid = campo('FITID')
        if not fitid:
            vistos_no_dia[d] = vistos_no_dia.get(d, 0) + 1
            fitid = f'{d.isoformat()}-{vistos_no_dia[d]}'
        ide = f'{prefixo}-{fitid}'
        if ide in ids:
            continue
        valor = float(campo('TRNAMT').replace(',', '.'))
        descricao = ' '.join(x for x in (campo('NAME'), campo('MEMO')) if x)
        linhas.append({'id_externo': ide, 'conta': args.conta, 'data': d.isoformat(),
                       'descricao': descricao, 'valor': fmt(valor).replace('.', ''),
                       'tipo': 'normal', 'documento': args.documento or ''})
        ids.add(ide)
        novos += 1
    fech = re.search(r'<LEDGERBAL>.*?<BALAMT>([^<\r\n]+).*?<DTASOF>(\d{8})', texto, flags=re.S | re.I)
    gravar(args, 'lancamentos', linhas)
    print(f'{novos} lançamento(s) novo(s) na conta {args.conta}; os que já existiam ficaram como estavam.')
    if fech:
        d = datetime.strptime(fech.group(2), '%Y%m%d').date().isoformat()
        print(f'o OFX informa saldo de {fech.group(1).strip()} em {d}: registre em fechamentos.csv '
              f'se for o saldo final do extrato, e rode "conferir".')
    print('lembre: a conta precisa de uma linha de saldo de abertura (tipo "abertura") no primeiro dia.')


def saldos_ate(lancamentos, conta, ate):
    total = 0.0
    for l in lancamentos:
        if l['conta'] == conta and l['data'] and dia(l['data']) <= ate:
            total += num(l['valor']) or 0.0
    return total


def cmd_conferir(args):
    problemas, avisos = [], []
    docs = {d['id']: d for d in ler(args, 'documentos')}
    lanc = ler(args, 'lancamentos')
    contas = {c['conta'] for c in ler(args, 'contas')} | {l['conta'] for l in lanc}

    for d in docs.values():
        if d['situacao'] not in SITUACOES:
            problemas.append(f'{d["id"]}: situação "{d["situacao"]}" (use: {", ".join(sorted(SITUACOES))})')
        if d['situacao'] == 'lido' and not d['sha256']:
            problemas.append(f'{d["id"]}: marcado "lido" sem SHA-256; só lê quem abriu o arquivo')
        if d['situacao'] == 'lido' and not (d['data'] or d['inicio']):
            avisos.append(f'{d["id"]}: lido, mas sem data nem período')
    a_ler = [d['id'] for d in docs.values() if d['situacao'] == 'a ler']
    if a_ler:
        avisos.append(f'{len(a_ler)} documento(s) ainda "a ler": {", ".join(a_ler[:10])}'
                      + (' ...' if len(a_ler) > 10 else ''))

    def doc_ok(nome, i, linha):
        ref = linha.get('documento', '')
        if not ref:
            problemas.append(f'{nome} {i}: sem documento de origem (todo número vem de um documento)')
        elif ref not in docs:
            problemas.append(f'{nome} {i}: documento {ref} não está em documentos.csv')

    vistos = {}
    for l in lanc:
        i = l['id_externo'] or '(sem id)'
        if not l['id_externo']:
            problemas.append(f'lançamento sem id_externo em {l["conta"]} {l["data"]}')
        elif l['id_externo'] in vistos:
            problemas.append(f'lançamento {i} aparece duas vezes')
        vistos[l['id_externo']] = l
        try:
            dia(l['data']) or problemas.append(f'lançamento {i}: sem data')
            num(l['valor'])
        except ValueError as e:
            problemas.append(f'lançamento {i}: {e}')
        doc_ok('lançamento', i, l)

    for conta in sorted(contas):
        linhas = sorted([l for l in lanc if l['conta'] == conta and l['data']], key=lambda l: l['data'])
        if not linhas:
            continue
        aberturas = [l for l in linhas if l['tipo'] == 'abertura']
        if not aberturas:
            problemas.append(f'conta {conta}: sem saldo de abertura (tipo "abertura"); nenhum saldo vai bater')
        elif aberturas[0]['data'] != linhas[0]['data']:
            problemas.append(f'conta {conta}: a abertura ({aberturas[0]["data"]}) não é a primeira linha ({linhas[0]["data"]})')
        # meses sem nenhum extrato
        meses_cobertos = set()
        for d in docs.values():
            if conta and d['sobre'] and conta in d['sobre'] and d['inicio'] and d['fim']:
                a, b = dia(d['inicio']), dia(d['fim'])
                m = date(a.year, a.month, 1)
                while m <= b:
                    meses_cobertos.add((m.year, m.month))
                    m = date(m.year + (m.month == 12), m.month % 12 + 1, 1)
        meses_com_linha = {(dia(l['data']).year, dia(l['data']).month) for l in linhas}
        primeiro, ultimo = dia(linhas[0]['data']), dia(linhas[-1]['data'])
        m, buracos = date(primeiro.year, primeiro.month, 1), []
        while m <= ultimo:
            if (m.year, m.month) not in meses_cobertos | meses_com_linha:
                buracos.append(f'{m.month:02d}/{m.year}')
            m = date(m.year + (m.month == 12), m.month % 12 + 1, 1)
        if buracos:
            avisos.append(f'conta {conta}: mês(es) sem extrato nem lançamento: {", ".join(buracos)} '
                          '(é buraco, não zero)')

    for f in ler(args, 'fechamentos'):
        try:
            esperado, quando = num(f['saldo']), dia(f['data'])
        except ValueError as e:
            problemas.append(f'fechamento {f["conta"]} {f["data"]}: {e}')
            continue
        calculado = saldos_ate(lanc, f['conta'], quando)
        dif = round(calculado - esperado, 2)
        if abs(dif) >= 0.01:
            problemas.append(f'conta {f["conta"]} em {quando.isoformat()}: o extrato diz {fmt(esperado)}, '
                             f'os lançamentos somam {fmt(calculado)} (diferença {fmt(dif)}): falta linha, '
                             'linha repetida ou abertura errada')
        else:
            print(f'ok  conta {f["conta"]} em {quando.isoformat()}: {fmt(esperado)} bate')

    acordos = {a['acordo']: a for a in ler(args, 'acordos')}
    for a in acordos.values():
        doc_ok('acordo', a['acordo'], a)
        if not a['assinado_em']:
            avisos.append(f'acordo {a["acordo"]}: sem dia de assinatura')
        if a['substitui'] and a['substitui'] not in acordos:
            problemas.append(f'acordo {a["acordo"]}: substitui {a["substitui"]}, que não está em acordos.csv')
    parcelas = {(p['acordo'], p['numero']): p for p in ler(args, 'parcelas')}
    for (ac, n), p in parcelas.items():
        if ac not in acordos:
            problemas.append(f'parcela {ac}/{n}: acordo não está em acordos.csv')
        doc_ok('parcela', f'{ac}/{n}', p)
    ligacoes = set()
    for g in ler(args, 'pagamentos'):
        chave = (g['id_externo'], g['acordo'], g['numero'])
        if chave in ligacoes:
            problemas.append(f'pagamento {g["id_externo"]} ligado duas vezes à parcela {g["acordo"]}/{g["numero"]}: contaria em dobro')
        ligacoes.add(chave)
        if g['id_externo'] not in vistos:
            problemas.append(f'pagamento {g["id_externo"]}: lançamento não existe')
        if (g['acordo'], g['numero']) not in parcelas:
            problemas.append(f'pagamento {g["id_externo"]}: parcela {g["acordo"]}/{g["numero"]} não existe')

    for v in ler(args, 'valores'):
        if v['fonte'] not in ('documento', 'estimativa'):
            problemas.append(f'valor de {v["item"]} em {v["data"]}: fonte "{v["fonte"]}" (use documento ou estimativa)')
        if v['fonte'] == 'documento':
            doc_ok('valor', v['item'], v)

    pessoas = {p['pessoa'] for p in ler(args, 'pessoas')}
    for p in ler(args, 'pessoas'):
        if not p['pessoa'] or ' ' in p['pessoa']:
            problemas.append(f'pessoa "{p["nome"]}": id vazio ou com espaço')
    for n, f in enumerate(ler(args, 'fatos'), 2):
        rot = f'fato linha {n} ({f["pessoa"]} {f["data"]})'
        if f['pessoa'] not in pessoas:
            problemas.append(f'{rot}: pessoa não está em pessoas.csv')
        if f['tipo'] not in TIPOS_FATO:
            problemas.append(f'{rot}: tipo "{f["tipo"]}" (use: {", ".join(sorted(TIPOS_FATO))})')
        if not (f['fonte'] or f['documento']):
            problemas.append(f'{rot}: sem fonte (todo fato tem fonte)')
        if f['documento'] and f['documento'] not in docs:
            problemas.append(f'{rot}: documento {f["documento"]} não está em documentos.csv')
        try:
            dia(f['data']) or problemas.append(f'{rot}: sem data')
        except ValueError as e:
            problemas.append(f'{rot}: {e}')
        if f['tipo'] in ('promessa-minha', 'promessa-dela', 'pedido-meu', 'pedido-dela') and not f['situacao']:
            avisos.append(f'{rot}: {f["tipo"]} sem situação (aberta, cumprida, cancelada, resolvida)')
    for l in lanc:
        if l.get('pessoa') and l['pessoa'] not in pessoas:
            problemas.append(f'lançamento {l["id_externo"]}: pessoa {l["pessoa"]} não está em pessoas.csv')
    for p in pessoas:
        if not any(f['pessoa'] == p for f in ler(args, 'fatos')):
            avisos.append(f'pessoa {p}: nenhum fato ainda')

    for a in avisos:
        print('aviso  ' + a)
    for p in problemas:
        print('ERRO   ' + p)
    print(f'\n{len(problemas)} erro(s), {len(avisos)} aviso(s).')
    sys.exit(1 if problemas else 0)


def cmd_saldo(args):
    quando = dia(args.em)
    lanc = ler(args, 'lancamentos')
    contas = sorted({l['conta'] for l in lanc if l['data'] and dia(l['data']) <= quando})
    print(f'Como estava em {quando.strftime("%d/%m/%Y")}, pelos documentos registrados:\n')
    print('Contas')
    for c in contas:
        print(f'  {c}: {fmt(saldos_ate(lanc, c, quando))}')
    ativos = {}
    for l in lanc:
        if l['ativo'] and l['data'] and dia(l['data']) <= quando:
            ativos[l['ativo']] = ativos.get(l['ativo'], 0.0) + (num(l['quantidade']) or 0.0)
    if any(abs(q) > 1e-9 for q in ativos.values()):
        print('Bens e investimentos (quantidade)')
        for a, q in sorted(ativos.items()):
            if abs(q) > 1e-9:
                print(f'  {a}: {q:g}')
    valores = {}
    for v in ler(args, 'valores'):
        if v['data'] and dia(v['data']) <= quando:
            k = (v['item'], v['fonte'])
            if k not in valores or v['data'] >= valores[k]['data']:
                valores[k] = v
    if valores:
        print('Último valor conhecido de cada bem')
        for (item, fonte), v in sorted(valores.items()):
            print(f'  {item}: {v["valor"]} {v["moeda"]} em {v["data"]} ({fonte})')
    acordos = {a['acordo']: a for a in ler(args, 'acordos')}
    substituidos = {a['substitui'] for a in acordos.values()
                    if a['substitui'] and a['assinado_em'] and dia(a['assinado_em']) <= quando}
    pagos = {}
    datas = {l['id_externo']: l['data'] for l in lanc}
    for g in ler(args, 'pagamentos'):
        if datas.get(g['id_externo']) and dia(datas[g['id_externo']]) <= quando:
            pagos[(g['acordo'], g['numero'])] = True
    dividas = {}
    for p in ler(args, 'parcelas'):
        a = acordos.get(p['acordo'])
        if not a or (a['assinado_em'] and dia(a['assinado_em']) > quando) or p['acordo'] in substituidos:
            continue
        if p['cancelada_em'] and dia(p['cancelada_em']) <= quando:
            continue
        if (p['acordo'], p['numero']) in pagos:
            continue
        venc = dia(p['vencimento'])
        d = dividas.setdefault(p['acordo'], {'vencido': 0.0, 'a_vencer': 0.0})
        d['vencido' if venc and venc < quando else 'a_vencer'] += num(p['valor']) or 0.0
    if dividas:
        print('Dívidas em aberto (parcelas não pagas)')
        for ac, d in sorted(dividas.items()):
            print(f'  {ac}: vencido {fmt(d["vencido"])}, a vencer {fmt(d["a_vencer"])}')
    print('\nSó conta o que está nos documentos. Rode "conferir" para ver os meses que faltam.')


def cmd_linha(args):
    eventos = []
    for l in ler(args, 'lancamentos'):
        eventos.append((l['data'], f'{l["conta"]}: {l["descricao"]} {l["valor"]}'
                        + (f' ({l["ativo"]} {l["quantidade"]})' if l['ativo'] else '')))
    for a in ler(args, 'acordos'):
        if a['assinado_em']:
            eventos.append((a['assinado_em'], f'assinado {a["tipo"]} {a["acordo"]}: {a["resumo"]}'
                            + (f' (substitui {a["substitui"]})' if a['substitui'] else '')))
    for p in ler(args, 'parcelas'):
        if p['cancelada_em']:
            eventos.append((p['cancelada_em'], f'cancelada parcela {p["acordo"]}/{p["numero"]}'))
    for v in ler(args, 'valores'):
        eventos.append((v['data'], f'{v["item"]} valia {v["valor"]} {v["moeda"]} ({v["fonte"]})'))
    eventos = sorted((e for e in eventos if e[0]), key=lambda e: e[0])
    saida = os.path.join(base_dir(args), 'linha-do-tempo.md')
    with open(saida, 'w', encoding='utf-8') as f:
        f.write('# Linha do tempo\n\nGerada de passado/*.csv. Do mais antigo para o mais novo.\n')
        ano_mes = None
        for d, texto in eventos:
            if d[:7] != ano_mes:
                ano_mes = d[:7]
                f.write(f'\n## {ano_mes[5:7]}/{ano_mes[:4]}\n\n')
            f.write(f'- {d[8:10]}/{d[5:7]}: {texto}\n')
    print(f'{len(eventos)} fato(s) em {saida}')


# --- pessoas e conversas -----------------------------------------------------------------

WA_LINHA = re.compile(
    r'^\[?(\d{1,2})/(\d{1,2})/(\d{2,4}),?\s+(\d{1,2}):(\d{2})(?::(\d{2}))?\s*(?:([AaPp])\.?\s?[Mm]\.?)?\]?\s*(?:-\s*)?(.*)$')


def _mid(*partes):
    return hashlib.sha256('\x1f'.join(partes).encode('utf-8')).hexdigest()[:16]


def _gravar_mensagens(args, novas):
    msgs = ler(args, 'mensagens')
    ids = {m['id'] for m in msgs}
    entraram = [m for m in novas if m['id'] not in ids]
    gravar(args, 'mensagens', msgs + entraram)
    return len(entraram), len(novas) - len(entraram)


def cmd_importar_whatsapp(args):
    """Conversa exportada pelo WhatsApp ("Exportar conversa", sem mídia ou com), Android ou iPhone."""
    nome = os.path.basename(args.arquivo)
    conversa = args.conversa or re.sub(r'^(Conversa do WhatsApp com |WhatsApp Chat with |_chat)', '',
                                       os.path.splitext(nome)[0]).strip() or nome
    texto = open(args.arquivo, encoding='utf-8-sig', errors='replace').read()
    texto = texto.replace('‎', '').replace(' ', ' ').replace(' ', ' ')
    novas, atual, repete = [], None, {}

    def fecha():
        if atual:
            chave = (atual['data'], atual['autor'], atual['texto'])
            repete[chave] = repete.get(chave, 0) + 1
            atual['id'] = 'wa-' + _mid(conversa, *chave, str(repete[chave]))
            novas.append(atual)

    for linha in texto.splitlines():
        m = WA_LINHA.match(linha)
        corpo = m.group(8) if m else None
        if m and corpo is not None and ': ' in corpo:
            fecha()
            d, mes, ano, h, mi, se, ampm = m.group(1, 2, 3, 4, 5, 6, 7)
            ano = int(ano) + (2000 if len(ano) == 2 else 0)
            h = int(h)
            if ampm:
                h = h % 12 + (12 if ampm.lower() == 'p' else 0)
            dd, mm = (int(mes), int(d)) if args.formato_eua else (int(d), int(mes))
            autor, txt = corpo.split(': ', 1)
            atual = {'canal': 'whatsapp', 'conversa': conversa,
                     'data': f'{ano:04d}-{mm:02d}-{dd:02d} {h:02d}:{mi}:{se or "00"}',
                     'autor': autor.strip(), 'para': '', 'assunto': '', 'texto': txt.strip(),
                     'documento': args.documento or ''}
        elif m and corpo is not None:
            fecha()
            atual = None  # aviso do sistema ("criptografia", "fulano entrou"), fica de fora
        elif atual is not None:
            atual['texto'] += '\n' + linha
    fecha()
    sistema = re.compile(r'criptografia de ponta a ponta|end-to-end encrypted|mensagens temporárias|'
                         r'disappearing messages|^Esta mensagem foi apagada|^This message was deleted', re.I)
    novas = [n for n in novas if not sistema.search(n['texto'])]
    entraram, ja = _gravar_mensagens(args, novas)
    print(f'conversa "{conversa}": {entraram} mensagem(ns) nova(s), {ja} já estavam.')
    if novas:
        print(f'de {novas[0]["data"][:10]} a {novas[-1]["data"][:10]}; autores: '
              + ', '.join(sorted({n["autor"] for n in novas})))


def _texto_email(msg):
    if msg.is_multipart():
        for parte in msg.walk():
            if parte.get_content_type() == 'text/plain' and not parte.get_filename():
                return parte.get_content() if hasattr(parte, 'get_content') else str(parte.get_payload(decode=True), 'utf-8', 'replace')
        for parte in msg.walk():
            if parte.get_content_type() == 'text/html':
                return re.sub(r'<[^>]+>', ' ', parte.get_content())
        return ''
    corpo = msg.get_content()
    return re.sub(r'<[^>]+>', ' ', corpo) if msg.get_content_type() == 'text/html' else corpo


def cmd_importar_email(args):
    """E-mails em .eml (um por arquivo) ou .mbox (exportação do Gmail pelo Google Takeout)."""
    import email
    import mailbox
    from email import policy
    from email.utils import parsedate_to_datetime
    if args.arquivo.lower().endswith('.mbox'):
        caixa = mailbox.mbox(args.arquivo, factory=lambda f: email.message_from_binary_file(f, policy=policy.default))
        mensagens = list(caixa)
    else:
        with open(args.arquivo, 'rb') as f:
            mensagens = [email.message_from_binary_file(f, policy=policy.default)]
    novas = []
    for msg in mensagens:
        try:
            quando = parsedate_to_datetime(msg['date']).strftime('%Y-%m-%d %H:%M:%S')
        except Exception:
            quando = ''
        try:
            corpo = _texto_email(msg) or ''
        except Exception:
            corpo = ''
        corpo = re.split(r'\n(?:Em .{5,80} escreveu:|On .{5,80} wrote:|-----Original Message-----|De: )', corpo)[0]
        corpo = re.sub(r'\s+\n', '\n', corpo).strip()[:2000]
        ide = 'em-' + _mid(str(msg['message-id'] or ''), quando, str(msg['from']), str(msg['subject']))
        novas.append({'id': ide, 'canal': 'email', 'conversa': str(msg['subject'] or '')[:120],
                      'data': quando, 'autor': str(msg['from'] or ''),
                      'para': ', '.join(str(x) for x in (msg['to'], msg['cc']) if x),
                      'assunto': str(msg['subject'] or ''), 'texto': corpo,
                      'documento': args.documento or ''})
    entraram, ja = _gravar_mensagens(args, novas)
    print(f'{entraram} e-mail(s) novo(s), {ja} já estavam.')


def _mapa_apelidos(pessoas):
    mapa = {}
    for p in pessoas:
        for a in [p['nome']] + p['apelidos'].split('|'):
            a = a.strip().lower()
            if a:
                mapa[a] = p['pessoa']
    return mapa


def _quem_e(mapa, texto):
    """Acha a pessoa de um autor: nome exato, ou e-mail/telefone contido no texto."""
    t = (texto or '').strip().lower()
    if t in mapa:
        return mapa[t]
    so_digitos = re.sub(r'\D', '', t)
    for apelido, pessoa in mapa.items():
        if '@' in apelido and apelido in t:
            return pessoa
        dig = re.sub(r'\D', '', apelido)
        if len(dig) >= 8 and so_digitos.endswith(dig[-8:]):
            return pessoa
    return None


def cmd_quem(args):
    """Quem aparece nas conversas, com quantas mensagens e de quando a quando."""
    pessoas = ler(args, 'pessoas')
    mapa = _mapa_apelidos(pessoas)
    eu = {x.strip().lower() for x in (args.eu or '').split('|') if x.strip()}
    vistos = {}
    for m in ler(args, 'mensagens'):
        autores = [m['autor']]
        if m['canal'] == 'email':
            autores += [x for x in re.split(r',\s*(?=[^,]*@)', m['para']) if x]
        for a in autores:
            al = a.strip().lower()
            if al in eu or any('@' in e and e in al for e in eu):
                continue
            v = vistos.setdefault(a, {'n': 0, 'de': m['data'], 'ate': m['data'], 'conversas': set()})
            v['n'] += 1
            v['de'] = min(v['de'], m['data']) if m['data'] else v['de']
            v['ate'] = max(v['ate'], m['data'])
            v['conversas'].add(m['conversa'])
    sem = [(a, v) for a, v in vistos.items() if not _quem_e(mapa, a)]
    com = [(a, v) for a, v in vistos.items() if _quem_e(mapa, a)]
    print(f'{len(vistos)} remetente(s); {len(com)} já ligados a uma pessoa, {len(sem)} sem pessoa.\n')
    for a, v in sorted(sem, key=lambda x: -x[1]['n'])[:args.limite]:
        print(f'  {v["n"]:5d}  {v["de"][:10]} a {v["ate"][:10]}  {a}  ({len(v["conversas"])} conversa(s))')
    print('\nPara ligar: ponha a pessoa em pessoas.csv e o texto do remetente em apelidos (separe com |).')


def cmd_conversa(args):
    """As mensagens de uma pessoa, em ordem, para ler e tirar os fatos."""
    pessoas = ler(args, 'pessoas')
    mapa = _mapa_apelidos(pessoas)
    p = next((x for x in pessoas if x['pessoa'] == args.pessoa or x['nome'].lower() == args.pessoa.lower()), None)
    nomes = {args.pessoa.lower()} | ({x.strip().lower() for x in [p['nome']] + p['apelidos'].split('|') if x.strip()} if p else set())
    pid = p['pessoa'] if p else None
    achadas = []
    for m in ler(args, 'mensagens'):
        envolvidos = [m['autor']] + (re.split(r',\s*(?=[^,]*@)', m['para']) if m['para'] else [])
        if m['conversa'].strip().lower() in nomes or (pid and any(_quem_e(mapa, a) == pid for a in envolvidos)):
            if (not args.de or m['data'][:10] >= args.de) and (not args.ate or m['data'][:10] <= args.ate):
                achadas.append(m)
    achadas.sort(key=lambda m: m['data'])
    for m in achadas[:args.limite] if args.limite else achadas:
        cab = f'[{m["data"][:16]}] {m["canal"]} "{m["conversa"]}" {m["autor"]}'
        print(cab + (f' -> {m["para"]}' if m['para'] else '') + ':')
        print('  ' + m['texto'].replace('\n', '\n  '))
    print(f'\n{len(achadas)} mensagem(ns).')


def _slug(texto):
    import unicodedata
    t = unicodedata.normalize('NFKD', texto).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', t).strip('-') or 'sem-nome'


def cmd_dossie(args):
    pessoas = ler(args, 'pessoas')
    if args.pessoa:
        pessoas = [p for p in pessoas if p['pessoa'] == args.pessoa or p['nome'].lower() == args.pessoa.lower()]
        if not pessoas:
            sys.exit(f'pessoa {args.pessoa!r} não está em pessoas.csv')
    mapa = _mapa_apelidos(ler(args, 'pessoas'))
    msgs = ler(args, 'mensagens')
    fatos = ler(args, 'fatos')
    lanc = ler(args, 'lancamentos')
    acordos = ler(args, 'acordos')
    parcelas = ler(args, 'parcelas')
    pagos = {(g['acordo'], g['numero']) for g in ler(args, 'pagamentos')}
    docs = ler(args, 'documentos')
    pasta = os.path.join(base_dir(args), 'pessoas')
    os.makedirs(pasta, exist_ok=True)
    hoje = date.today().isoformat()
    for p in pessoas:
        pid = p['pessoa']
        conversas = {}
        for m in msgs:
            envolvidos = [m['autor']] + ([x for x in re.split(r',\s*(?=[^,]*@)', m['para'])] if m['para'] else [])
            if any(_quem_e(mapa, a) == pid for a in envolvidos) or m['conversa'].strip().lower() in [
                    x.strip().lower() for x in [p['nome']] + p['apelidos'].split('|') if x.strip()]:
                c = conversas.setdefault((m['canal'], m['conversa']), {'n': 0, 'de': m['data'], 'ate': m['data'], 'anos': {}})
                c['n'] += 1
                c['de'], c['ate'] = min(c['de'], m['data']), max(c['ate'], m['data'])
                c['anos'][m['data'][:4]] = c['anos'].get(m['data'][:4], 0) + 1
        meus = sorted([f for f in fatos if f['pessoa'] == pid], key=lambda f: f['data'])
        dinheiro = [l for l in lanc if l.get('pessoa') == pid]
        seus_acordos = [a for a in acordos if pid in [x.strip() for x in a['partes'].split(',')]]
        seus_docs = [d for d in docs if pid in [x.strip() for x in d['sobre'].split(',')]]
        datas = [c['de'] for c in conversas.values()] + [c['ate'] for c in conversas.values()] + [f['data'] for f in meus]
        datas = sorted(d for d in datas if d)
        o = [f'# {p["nome"]}\n']
        linha = ' · '.join(x for x in (p['relacao'], p['empresa']) if x)
        if linha:
            o.append(f'_{linha}_\n')
        o.append(f'Dossiê gerado em {hoje} a partir de passado/. Cada fato tem a sua fonte.\n')
        o.append('## Quem é\n')
        o.append((p['resumo'] or '(ainda sem resumo: escreva em pessoas.csv, coluna resumo)') + '\n')
        o.append('## Em números\n')
        if datas:
            o.append(f'- Primeiro registro: {datas[0][:10]}; último: {datas[-1][:10]}')
        total = sum(c['n'] for c in conversas.values())
        if total:
            anos = {}
            for c in conversas.values():
                for a, n in c['anos'].items():
                    anos[a] = anos.get(a, 0) + n
            o.append(f'- Mensagens: {total} (' + ', '.join(f'{a}: {n}' for a, n in sorted(anos.items())) + ')')
            for (canal, nome), c in sorted(conversas.items(), key=lambda x: -x[1]['n']):
                o.append(f'  - {canal}, "{nome}": {c["n"]}, de {c["de"][:10]} a {c["ate"][:10]}')
        if dinheiro:
            ent = sum(num(l['valor']) or 0 for l in dinheiro if (num(l['valor']) or 0) > 0)
            sai = -sum(num(l['valor']) or 0 for l in dinheiro if (num(l['valor']) or 0) < 0)
            o.append(f'- Dinheiro: recebi {fmt(ent)}, paguei {fmt(sai)} ({len(dinheiro)} lançamento(s))')
        o.append('')
        abertas = [f for f in meus if f['tipo'] in ('promessa-minha', 'promessa-dela', 'pedido-meu', 'pedido-dela')
                   and f['situacao'] not in ('cumprida', 'cancelada', 'resolvida')]
        o.append('## Em aberto\n')
        if abertas:
            for f in abertas:
                quem = {'promessa-minha': 'eu prometi', 'promessa-dela': 'prometeu', 'pedido-meu': 'eu pedi', 'pedido-dela': 'pediu'}[f['tipo']]
                o.append(f'- {f["data"][:10]}: {quem}: {f["resumo"]} ({f["fonte"]})')
        for a in seus_acordos:
            faltam = [x for x in parcelas if x['acordo'] == a['acordo'] and not x['cancelada_em']
                      and (x['acordo'], x['numero']) not in pagos]
            if faltam:
                o.append(f'- acordo {a["acordo"]}: {len(faltam)} parcela(s) sem pagamento registrado, '
                         f'{fmt(sum(num(x["valor"]) or 0 for x in faltam))}')
        if o[-1] == '## Em aberto\n':
            o.append('- nada registrado em aberto')
        o.append('')
        o.append('## Linha do tempo\n')
        for f in meus:
            o.append(f'- **{f["data"][:10]}** · {f["tipo"]}: {f["resumo"]}'
                     + (f' _({f["situacao"]})_' if f['situacao'] else '') + f' · fonte: {f["fonte"] or f["documento"]}')
        if not meus:
            o.append('- (sem fatos ainda: leia as conversas e registre em fatos.csv)')
        if seus_acordos:
            o.append('\n## Acordos\n')
            for a in sorted(seus_acordos, key=lambda a: a['assinado_em']):
                o.append(f'- {a["assinado_em"]} · {a["tipo"]} {a["acordo"]}: {a["resumo"]}'
                         + (f' (substitui {a["substitui"]})' if a['substitui'] else '') + f' · {a["documento"]}')
        if dinheiro:
            o.append('\n## Dinheiro\n')
            for l in sorted(dinheiro, key=lambda l: l['data']):
                o.append(f'- {l["data"]} · {l["conta"]}: {l["descricao"]} {l["valor"]} · {l["documento"]}')
        if seus_docs:
            o.append('\n## Documentos\n')
            for d in sorted(seus_docs, key=lambda d: d['data'] or d['inicio']):
                o.append(f'- {d["id"]} · {d["tipo"]} {d["data"] or d["inicio"]}: {d["resumo"]} · `{d["arquivo"]}` ({d["situacao"]})')
        saida = os.path.join(pasta, _slug(p['nome']) + '.md')
        with open(saida, 'w', encoding='utf-8') as f:
            f.write('\n'.join(x for x in o if x is not None) + '\n')
        print(f'{saida}  ({len(meus)} fato(s), {total} mensagem(ns))')
    # índice
    with open(os.path.join(pasta, 'README.md'), 'w', encoding='utf-8') as f:
        f.write('# Pessoas\n\n| Pessoa | Relação | Último fato |\n|---|---|---|\n')
        for p in sorted(ler(args, 'pessoas'), key=lambda p: p['nome'].lower()):
            ult = max([x['data'] for x in fatos if x['pessoa'] == p['pessoa']] or [''])
            f.write(f'| [{p["nome"]}]({_slug(p["nome"])}.md) | {p["relacao"]} | {ult[:10]} |\n')


def main():
    ap = argparse.ArgumentParser(description='Ferramenta da skill traz-meu-passado')
    ap.add_argument('--base', default='.', help='pasta de trabalho (padrão: a atual)')
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('iniciar')
    s = sub.add_parser('inventario')
    s.add_argument('caminhos', nargs='+')
    s = sub.add_parser('importar-ofx')
    s.add_argument('arquivo')
    s.add_argument('--conta', required=True)
    s.add_argument('--documento')
    sub.add_parser('conferir')
    s = sub.add_parser('saldo')
    s.add_argument('--em', required=True)
    sub.add_parser('linha-do-tempo')
    s = sub.add_parser('importar-whatsapp')
    s.add_argument('arquivo')
    s.add_argument('--conversa', help='nome da conversa (padrão: tirado do nome do arquivo)')
    s.add_argument('--documento')
    s.add_argument('--formato-eua', action='store_true', help='datas mês/dia (celular em inglês dos EUA)')
    s = sub.add_parser('importar-email')
    s.add_argument('arquivo')
    s.add_argument('--documento')
    s = sub.add_parser('quem')
    s.add_argument('--eu', help='como você aparece nas conversas, para ficar de fora (separe com |)')
    s.add_argument('--limite', type=int, default=60)
    s = sub.add_parser('conversa')
    s.add_argument('--pessoa', required=True)
    s.add_argument('--de')
    s.add_argument('--ate')
    s.add_argument('--limite', type=int, default=0)
    s = sub.add_parser('dossie')
    s.add_argument('--pessoa', help='só esta pessoa (id ou nome); padrão: todas')
    args = ap.parse_args()
    {'iniciar': cmd_iniciar, 'inventario': cmd_inventario, 'importar-ofx': cmd_importar_ofx,
     'conferir': cmd_conferir, 'saldo': cmd_saldo, 'linha-do-tempo': cmd_linha,
     'importar-whatsapp': cmd_importar_whatsapp, 'importar-email': cmd_importar_email,
     'quem': cmd_quem, 'conversa': cmd_conversa, 'dossie': cmd_dossie}[args.cmd](args)


if __name__ == '__main__':
    main()
