/**
 * PonteTG.gs (v1.8, 25dez2026: Emissão com as contas 5229201xx/6229201xx que vierem, em qualquer ordem e quantidade,
 *   sem recusar conta nova (P-019, virada do exercício: 622920105/106/107), e MIN_NE baixo respeitado; v1.7, 03dez2026: alerta da troca de etiqueta por e-mail privado ao dono — opção ETIQUETA da OM; confere
 *   em ordem cada entrega nova do «Crédito e empenho por UG PI ND e UGR» contra a anterior, célula UG × UGR × PI × GND,
 *   desvio = item 15 − item 19 − item 23; PAINEL GOF DF, LOG-200 a 203; v1.6, 03dez2026: o lote anterior que faltou e não foi coberto segue em alarme no dia seguinte — sem falso
 *   «voltou ao normal» na segunda depois de um sábado sem lote; PAINEL GOF DF, LOG-194; v1.5, 03dez2026: VIGIA ÚNICO dentro da ponte — acionador de hora em hora com janela 05h–13h no código,
 *   busca curta no Gmail com marca pelos IDs das mensagens, disparo só com o lote completo (ou na hora da passada completa) e até 3
 *   tentativas, estados da cadeia com e-mail só na mudança e «OK» diário, batimento vigia_estado.json lido pela página,
 *   registro de chegadas; decisões D-1 a D-4 do PAINEL GOF DF, LOG-186 e 189 a 191; v1.4, 02dez2026: a máscara só troca CPF com DV válido (o resto do texto vem igual ao TG); objeto das NE de
 *   RPNP (assinatura «rpnp_info» -> <dia>_rpnp_info.tsv); v1.3, 02dez2026: auditoria às cegas do LOG-142 — a máscara não usa tabulação nem quebra de linha como
 *   separador e não toca valor decimal ddddddddd.dd; CSV sem BOM em UTF-8 válido é lido como UTF-8; v1.2, 02dez2026: CPF mascarado também no texto livre — «Item Informação» da informação complementar e
 *   «NC - Descrição» dos relatórios copiados (régua e crédito) —, e ponteTGSanearPasta() para regravar os arquivos já
 *   gravados; P-022 do PAINEL GOF DF; v1.1, 01dez2026: correções da auditoria independente — A liquidar exige o corte, erro na Emissão não
 *   derruba as outras assinaturas, linha de largura diferente do cabeçalho recusa o arquivo, UTF-16 sem BOM, trava de
 *   OUTRAS_OM e de pasta duplicada, documento do favorecido escolhido pelo conteúdo; v1.0, 01dez2026) — PONTE DO TG PADRÃO dos painéis GOF. CÓDIGO ÚNICO, IDÊNTICO EM TODAS AS OM.
 * O que muda de uma OM para outra fica SÓ no arquivo de configuração do projeto do Apps Script
 * (`PonteTG_config.gs`, cópia de `ponte/config/<om>.gs` deste repositório), que define PONTE_TG_CONFIG.
 * Um projeto do Apps Script por OM (LOG-028 do PAINEL GOF DF): nunca duas OM no mesmo projeto.
 *
 * Origem: PonteTG_DF v0.9 (26nov2026) da DF e PonteTG v1.2 (01dez2026) da BaApLog, unificadas em 01/12. A ponte própria
 * da BaApLog seguiu até a v1.5 (02/12; GCALC, LOG-317 a 322) e foi trocada por esta. Diferenças de fundo:
 *   - o favorecido da Emissão sai pelo NOME do cabeçalho («NE CCor - Favorecido» e a coluna companheira sem rótulo,
 *     que traz o CPF/CNPJ), não mais pela posição (slice(0,3)+slice(5)); sem a coluna, nada é gravado (P-090);
 *   - o corte pelo cabeçalho leva também as colunas companheiras (cabeçalho vazio logo à direita do rótulo de pessoa);
 *   - o leiaute da Emissão sem pessoa é conferido antes de gravar (UG, nome, NE, dia e as contas, pelo código; v1.8);
 *   - REGRA do favorecido: os dados seguem como vêm do TG, só com o CPF mascarado (***.ddd.ddd-**, padrão do Portal da
 *     Transparência; decisão do usuário, 01/12/2026: o painel é ferramenta de gestão de quem o opera). É o modo
 *     «mascarar», que vale sem o campo FAVORECIDO; «cortar» (sai de tudo) é exceção declarada, com MOTIVO_CORTAR;
 *     na Emissão, com «mascarar», o favorecido vai num arquivo à parte porque o motor lê o par no leiaute sem pessoa;
 *   - trava de isolamento genérica: a configuração declara as outras OM da mesma conta Google, e a ponte recusa
 *     rodar se pasta, prefixo, repositório ou conta de serviço colidirem; todo assunto tem o prefixo da OM e versão fixa.
 *
 * Cadeia:  assinaturas do Tesouro Gerencial (e-mail do SERPRO, ~03h)
 *       -> ponteTGPassada() (acionador de hora em hora; janela PONTE_TG_CONFIG.VIGIA.JANELA, 05h–13h; v1.5)
 *       -> pasta PRIVADA do Drive (PONTE_TG_CONFIG.PASTA), compartilhada SÓ com a conta de serviço de leitura do painel:
 *            <AAAA-MM-DD>_emissao_sem_pessoa.tsv    (favorecido REMOVIDO aqui, antes de gravar)
 *            <AAAA-MM-DD>_info_complementar.tsv     (CPF mascarado no texto livre do «Item Informação»)
 *            <AAAA-MM-DD>_favorecido_por_ne.tsv     (só com FAVORECIDO = 'mascarar'; CPF mascarado)
 *            <AAAA-MM-DD>_<chave>.csv|.zip          (crédito e régua: CSV com CPF mascarado; ZIP como veio)
 *            <AAAA-MM-DD>_rpnp_por_ne.csv           (com «mascarar»: como veio do TG, só com o CPF mascarado; com «cortar»: sem favorecido)
 *            <AAAA-MM-DD>_a_liquidar_natureza.csv   (idem; com «cortar», sem a coluna nada é gravado, salvo DISPENSA_CORTE)
 *       -> workflow «Montagem e publicação» do repositório da OM (disparo por evento «csv-chegou» e agenda).
 *       -> vigia (mesma passada): confere Gmail, pasta e a página publicada; e-mail ao dono na mudança de estado;
 *            grava vigia_estado.json na pasta (a montagem o lê e mostra a hora no rodapé) e chegadas.csv.
 *       -> alerta da troca de etiqueta (mesma passada; só com PONTE_TG_CONFIG.ETIQUETA; v1.7): e-mail PRIVADO ao dono
 *            quando o desvio de alguma célula muda; nada vai para a pasta, o motor ou a página.
 * <AAAA-MM-DD> = dia da ENTREGA do e-mail (dados até o dia útil anterior). Idempotente: arquivo já gravado = nada a fazer.
 *
 * Instalação (UMA vez por OM): colar este arquivo e o PonteTG_config.gs da OM num projeto do Apps Script PRÓPRIO,
 * executar ponteTGTestarTrava() e depois ponteTGInstalar() no editor (autorizar Gmail, Drive, envio de e-mail ao dono e
 * chamada externa). Conferência sem efeito: vigiarSimulado('AAAA-MM-DD HH:mm').
 * As funções marcadas PURA não usam serviço do Google e são testadas no CI (tests/test_ponte_padrao.py e, as do vigia,
 * tests/test_vigia_ponte.py; as do alerta da etiqueta, tests/test_etiqueta_ponte.py). O CI confere também que a
 * versão do topo deste cabeçalho é a de PONTE_TG_VERSAO (tests/test_ponte_padrao.py).
 */

var PONTE_TG_VERSAO = 'PonteTG v1.8 (25dez2026)';
var PONTE_TG_REMETENTE = 'naoresponda@serpro.gov.br';
var PONTE_TG_FUSO = 'America/Sao_Paulo';
/** Rótulos de pessoa no cabeçalho do TG. Igual ao RE_PESSOA do motor (gof_rp_por_ano.py). */
var PONTE_TG_RE_PESSOA = /favorecido|credor|\bcpf\b|\bcnpj\b|raz[aã]o social/i;
/** Handlers de versões anteriores, removidos na instalação (a DF usava v2PonteTGDF; a BaApLog, v2PonteTG; até a v1.4, o
 *  próprio ponteTG às 06h e 11h). */
var PONTE_TG_HANDLERS_ANTIGOS = ['v2PonteTGDF', 'v2PonteTG', 'ponteTG'];
/** Leiaute da Emissão SEM pessoa que o motor lê (gof_ponte_tg.agregar_emissao): UG, nome da UG, NE, dia e uma coluna
 *  por conta 5229201xx/6229201xx, em qualquer ordem e quantidade. O motor lê cada conta pelo CÓDIGO do cabeçalho (P-019):
 *  o TG só traz coluna de conta com valor, e no encerramento do exercício aparecem as 622920105, 106 e 107. */
var PONTE_TG_RE_CONTA_EMISSAO = /^[56]229201\d{2}$/;

/** O que a ponte faz com cada chave. A chave é o contrato com o motor (nome do arquivo na pasta). */
var PONTE_TG_TIPOS = {
  emissao: { modo: 'par' },                                    // empenho e liquidação, com «info»
  info: { modo: 'par' },
  regua_por_ug: { modo: 'copiar' },                            // R1 (régua): sem coluna de pessoa; cópia com CPF mascarado
  credito_por_nc: { modo: 'copiar' },
  credito_movimento: { modo: 'copiar' },
  rpnp_por_ne: { modo: 'pessoa', segueConfig: true, exigeCorte: true },    // bloco rp_por_ano
  a_liquidar_natureza: { modo: 'pessoa', segueConfig: true, exigeCorte: true, dispensavel: true }, // aviso 8 (vedados_rpnp)
  rpnp_info: { modo: 'texto', arquivo: 'rpnp_info.tsv' }      // objeto das NE de RPNP (N8 2023-2025, LOG-146): lista por NE
};

/* ===================================== FUNÇÕES PURAS ===================================== */

/** PURA: CPF de 11 dígitos, com ou sem separador (ponto, espaço, travessão; hífen, ponto ou barra antes do DV)
 *  -> ***.ddd.ddd-** ; CNPJ não é tocado. Igual a gof_config.mascarar_cpf do motor. */
function ponteTGMascararCpf_(texto) {
  // separador só espaço, ponto ou travessão (v1.3: nunca tabulação nem quebra de linha, que juntariam células vizinhas no
  // texto inteiro); 11 dígitos sem separador e com ponto antes dos 2 últimos é valor decimal (123456789.01), não CPF
  return String(texto).replace(/(^|[^\d*])(\d{3})([ .–—]?)(\d{3})([ .–—]?)(\d{3})([ .\-–—\/]?)(\d{2})(?![\d*])/g,
    function (m, pre, a, s1, b, s2, c, s3) {
      if (!s1 && !s2 && s3 === '.') return m;
      return pre + '***.' + b + '.' + c + '-**';
    });
}

/** PURA: TEXTO LIVRE (objeto da NE, descrição da NC) -> só os CPF de verdade (DV válido) viram ***.ddd.ddd-**; códigos e
 *  números de 11 dígitos que não são CPF ficam como vieram do TG (v1.4, decisão do usuário: «só CPF mascarado»). Campos de
 *  pessoa (favorecido, documento) seguem com ponteTGMascararCpf_, que mascara sempre. */
function ponteTGMascararCpfTexto_(texto) {
  // como gof_config.mascarar_cpf_dv do motor: hífen também entre os grupos e «ddddddddd.dd» conta, porque aqui o DV decide
  // (auditoria às cegas de 02/12); sem DV de CPF, nada muda
  return String(texto).replace(/(^|[^\d*])(\d{3})([ .\-–—]?)(\d{3})([ .\-–—]?)(\d{3})([ .\-–—\/]?)(\d{2})(?![\d*])/g,
    function (m, pre, a, s1, b, s2, c, s3, d) {
      if (!ponteTGCpfValido_(a + b + c + d)) return m;
      return pre + '***.' + b + '.' + c + '-**';
    });
}

/** PURA: 11 dígitos com os dois dígitos verificadores de CPF certos (sequência repetida não conta). */
function ponteTGCpfValido_(s) {
  if (!/^\d{11}$/.test(s) || /^(\d)\1{10}$/.test(s)) return false;
  for (var n = 9; n <= 10; n++) {
    var soma = 0;
    for (var i = 0; i < n; i++) soma += Number(s[i]) * (n + 1 - i);
    if ((soma * 10) % 11 % 10 !== Number(s[n])) return false;
  }
  return true;
}

/** PURA: linhas -> TSV com todos os campos entre aspas (aspas internas dobradas). */
function ponteTGTsv_(linhas) {
  return linhas.map(function (r) {
    return r.map(function (c) { return '"' + String(c).replace(/"/g, '""') + '"'; }).join('\t');
  }).join('\n') + '\n';
}

/** PURA: índice da 1ª linha de cabeçalho (duas contas ou Emissão com uma conta de execução); -1 se não houver. */
function ponteTGCabecalho_(linhas) {
  for (var i = 0; i < linhas.length; i++) {
    var n = linhas[i].filter(function (c) { return /^\s*"?\d{9}"?\s*$/.test(String(c)); }).length;
    if (n >= 2 || (n === 1 && String(linhas[i][2]).trim() === 'NE CCor' &&
        linhas[i].some(function (c) { return /^6229201\d{2}$/.test(String(c).trim()); }))) return i;
  }
  return -1;
}

/** PURA: colunas de pessoa pelo NOME do cabeçalho (linhas h a h+2), mais as companheiras: colunas logo à direita
 *  de um rótulo de pessoa com cabeçalho vazio nas três linhas (no TG, «NE CCor - Favorecido» ocupa duas colunas:
 *  nome e CPF/CNPJ, e só a primeira tem rótulo). */
function ponteTGColunasPessoa_(linhas, h) {
  var fim = Math.min(h + 3, linhas.length), largura = linhas[h].length, cortar = {};
  function vazio(j) {
    for (var k = h; k < fim; k++) if (String(linhas[k][j] === undefined ? '' : linhas[k][j]).trim()) return false;
    return true;
  }
  for (var k = h; k < fim; k++) {
    linhas[k].forEach(function (c, j) { if (PONTE_TG_RE_PESSOA.test(String(c))) cortar[j] = true; });
  }
  Object.keys(cortar).map(Number).forEach(function (j) {
    for (var x = j + 1; x < largura && vazio(x); x++) cortar[x] = true;
  });
  return Object.keys(cortar).map(Number).sort(function (a, b) { return a - b; });
}

/** PURA: linhas da tabela -> {linhas sem as colunas de pessoa, cortadas: [índices], cabecalho}.
 *  Lança erro se não houver cabeçalho com as contas (falha fechada). Título e filtro, antes do cabeçalho, ficam. */
function ponteTGCortarPessoa_(linhas) {
  var h = ponteTGCabecalho_(linhas);
  if (h < 0) throw new Error('cabeçalho com as contas não encontrado; nada gravado');
  var idx = ponteTGColunasPessoa_(linhas, h), cortar = {};
  idx.forEach(function (j) { cortar[j] = true; });
  var largura = linhas[h].length;
  var out = linhas.map(function (r, i) {
    if (i < h) return r;  // título e filtro
    if (r.length <= 1 && !String(r[0] || '').trim()) return r;  // linha em branco
    // linha com largura diferente do cabeçalho: o corte por coluna não vale para ela (falha fechada)
    if (r.length !== largura) throw new Error('linha ' + (i + 1) + ' com ' + r.length + ' colunas e cabeçalho com ' + largura + '; nada gravado');
    return r.filter(function (c, j) { return !cortar[j]; });
  });
  return { linhas: out, cortadas: idx, cabecalho: h };
}

/** PURA: aplica a máscara de CPF a todas as células (segunda barreira). */
function ponteTGMascararTudo_(linhas) {
  return linhas.map(function (l) { return l.map(function (c) { return ponteTGMascararCpf_(c); }); });
}

/** PURA: «NE Informação Complementar» (vírgula) -> linhas a gravar, com a máscara de CPF em todas as células.
 *  O «Item Informação» é texto livre e traz nome e CPF inteiro de pessoa física (medido em 02/12/2026: 22 CPF em
 *  52 linhas); a chave (17 dígitos + UASG) não casa com a máscara e segue intacta para a ligação NE-processo. */
function ponteTGInfo_(linhas) {
  return linhas.map(function (l) { return l.map(function (c) { return ponteTGMascararCpfTexto_(c); }); });
}

/** PURA: texto de um relatório «sem pessoa» copiado como veio (régua, crédito por NC, crédito movimento) -> o mesmo
 *  texto com a máscara de CPF. A «NC - Descrição» é texto livre e traz CPF inteiro (medido em 02/12/2026: 197
 *  ocorrências, 60 CPF, no crédito movimento). A máscara não cruza vírgula nem tabulação; número da NC (6 dígitos),
 *  datas e valores não casam com ela. Saída em UTF-8 (o motor lê UTF-8, UTF-16 e cp1252). */
function ponteTGCopiarTexto_(texto) {
  return ponteTGMascararCpfTexto_(texto);
}

/** PURA: Emissão 5229 x execução 6229 (linhas lidas do CSV) -> {semPessoa, favorecidos, nNe, cortadas}.
 *  semPessoa: leiaute do motor (UG, nome da UG, NE, dia e as contas 5229201xx/6229201xx que vierem), conferido aqui:
 *  as 3 primeiras colunas pelo rótulo, e da 5ª em diante só código de conta, sem repetição e com ao menos uma 6229201xx.
 *  Conta nova não é recusada (v1.8, P-019): quem decide se a soma fecha é a conferência com o item 23, no motor.
 *  favorecidos: [[NE, favorecido, documento]] com CPF mascarado, só com modo 'mascarar' (senão null). */
function ponteTGEmissao_(linhas, modo) {
  var r = ponteTGCortarPessoa_(linhas), h = r.cabecalho;
  if (!r.cortadas.length) throw new Error('Emissão: coluna do favorecido não encontrada no cabeçalho; nada gravado');
  var cab = r.linhas[h].map(function (c) { return String(c).trim(); });
  // a coluna 3 (dia) tem rótulo «Conta Contábil» na 1ª linha do cabeçalho e «NE - Dia Emissão» na 3ª: não se confere
  var contas = cab.slice(4), vistas = {};
  var contasOk = contas.length > 0 && contas.every(function (c) {
    var ok = PONTE_TG_RE_CONTA_EMISSAO.test(c) && !vistas[c];
    vistas[c] = true;
    return ok;
  }) && contas.some(function (c) { return c.indexOf('6229201') === 0; });
  if (JSON.stringify(cab.slice(0, 3)) !== JSON.stringify(['UG Executora', '', 'NE CCor']) || !contasOk) {
    throw new Error('Emissão: leiaute sem pessoa diferente do esperado pelo motor (' + JSON.stringify(cab) + '); nada gravado');
  }
  var semPessoa = ponteTGMascararTudo_(r.linhas);
  var nNe = semPessoa.filter(function (l) { return /^\d{15}NE\d{6}$/.test(String(l[2] || '').trim()); }).length;
  var favorecidos = null;
  if (modo === 'mascarar') {
    // documento = coluna cortada que tem só dígito e pontuação na maioria das linhas de NE; nome = a primeira das outras
    var dados = linhas.slice(h + 1).filter(function (l) { return /^\d{15}NE\d{6}$/.test(String(l[2] || '').trim()); });
    var eDoc = function (j) {
      var n = dados.filter(function (l) { return /^[\d.\/\-\s]{11,18}$/.test(String(l[j] || '').trim()); }).length;
      return dados.length > 0 && n * 2 > dados.length;
    };
    var docs = r.cortadas.filter(eDoc), nomes = r.cortadas.filter(function (j) { return !eDoc(j); });
    if (!nomes.length) throw new Error('Emissão: coluna do nome do favorecido não encontrada; nada gravado');
    var jn = nomes[0], jd = docs.length ? docs[0] : -1, f = {};
    linhas.forEach(function (l, i) {
      if (i <= h) return;
      var ne = String(l[2] || '').trim(), nome = String(l[jn] || '').trim();
      if (/^\d{15}NE\d{6}$/.test(ne) && nome && !f[ne]) {
        f[ne] = [ne, ponteTGMascararCpf_(nome), ponteTGMascararCpf_(jd >= 0 ? String(l[jd] || '').trim() : '')];
      }
    });
    favorecidos = Object.keys(f).sort().map(function (k) { return f[k]; });
  }
  return { semPessoa: semPessoa, favorecidos: favorecidos, nNe: nNe, cortadas: r.cortadas };
}

/** PURA: assinatura com favorecido (RPNP por NE, A liquidar por natureza) -> {linhas a gravar, cortadas, descricao}.
 *  segueConfig = o favorecido segue a configuração ('mascarar' mantém a coluna com CPF mascarado); senão, sempre cortado.
 *  exigeCorte = o leiaute sabidamente traz o favorecido: sem a coluna para cortar, nada é gravado (a OM pode dispensar,
 *  em DISPENSA_CORTE, só a assinatura marcada «dispensavel», cujo relatório pode existir sem a coluna). */
function ponteTGComPessoa_(linhas, tipo, modo, dispensa) {
  if (tipo.segueConfig && modo === 'mascarar') {
    var h = ponteTGCabecalho_(linhas);
    if (h < 0) throw new Error('cabeçalho com as contas não encontrado; nada gravado');
    return { linhas: ponteTGMascararTudo_(linhas), cortadas: [], descricao: 'com favorecido; CPF mascarado' };
  }
  var r = ponteTGCortarPessoa_(linhas);
  if (tipo.exigeCorte && !(dispensa && tipo.dispensavel) && !r.cortadas.length) throw new Error('coluna do favorecido não encontrada no cabeçalho; nada gravado');
  return { linhas: ponteTGMascararTudo_(r.linhas), cortadas: r.cortadas,
           descricao: 'sem favorecido; colunas cortadas ' + JSON.stringify(r.cortadas) };
}

/** PURA: projeto do Google Cloud de uma conta de serviço (…@<projeto>.iam.gserviceaccount.com), em minúsculas. */
function ponteTGProjetoSa_(sa) {
  var m = /@([a-z0-9-]+)\.iam\.gserviceaccount\.com$/.exec(String(sa).toLowerCase());
  return m ? m[1] : '';
}

/** PURA: piso de NE do par do B1. MIN_NE declarado (inteiro de 1 em diante) vale como está, inclusive baixo (janeiro,
 *  com a Emissão do exercício novo; v1.8); sem o campo, 100. Valor inválido é recusado pela trava de configuração. */
function ponteTGMinNe_(c) {
  var v = c && c.MIN_NE;
  return (typeof v === 'number' && isFinite(v) && v >= 1 && Math.floor(v) === v) ? v : 100;
}

/** PURA: contar notas distintas, sem confundir títulos, totais, -9 ou linhas de movimento com notas.
 *  A ponte só transporta. O motor decide pelo item 23 por NE e também pela régua da entrega. */
function ponteTGParSuficiente_(c, em, info) {
  function ne(linhas, i) {
    var vistas = {};
    linhas.forEach(function (r) {
      var chave = String(r[i] || '').trim();
      if (/^\d{15}NE\d{6}$/.test(chave)) vistas[chave] = true;
    });
    return Object.keys(vistas).length;
  }
  var a = ne(em, 2), b = ne(info, 5), minimo = ponteTGMinNe_(c);
  if (a || b) return a >= minimo && b >= minimo;
  if (c.ZERO_COM_TOTAIS !== true || minimo !== 1) return false;
  function zero(x) { return /^0(?:,0{1,2})?$/.test(String(x).trim()); }
  var totais = em.filter(function (r) { return String(r[2]).trim() === 'Total'; });
  var finalInfo = info.filter(function (r) { return String(r[0]).trim() === 'Total'; });
  return totais.length > 0 && totais.every(function (r) {
    return /^\d{6}$/.test(String(r[0]).trim()) && r.length > 4 && r.slice(4).every(zero);
  }) && finalInfo.length === 1 && zero(finalInfo[0][8]);
}

/** PURA: TRAVA DE ISOLAMENTO E DE CONFIGURAÇÃO. Devolve [] se a configuração está completa e separada das outras OM
 *  da mesma conta Google; senão, a lista de motivos. Roda na instalação e em cada execução. */
function ponteTGConferirConfig_(c) {
  var m = [];
  if (!c || typeof c !== 'object') return ['PONTE_TG_CONFIG ausente'];
  ['OM', 'PASTA', 'CONTA_SERVICO', 'PREFIXO', 'REPO', 'EXIGE_REPO', 'EXIGE_SA'].forEach(function (k) {
    if (!c[k] || String(c[k]).indexOf('A_PREENCHER') >= 0) m.push('campo ' + k + ' não preenchido');
  });
  if (!Array.isArray(c.OUTRAS_OM)) m.push('OUTRAS_OM tem de ser declarada (lista vazia se a conta Google só tem esta OM)');
  (c.DISPENSA_CORTE || []).forEach(function (k) {
    if (!PONTE_TG_TIPOS[k] || !PONTE_TG_TIPOS[k].dispensavel) m.push('DISPENSA_CORTE só vale para assinatura dispensável: ' + k);
  });
  if (m.length) return m;
  if (c.FAVORECIDO !== undefined && ['cortar', 'mascarar'].indexOf(c.FAVORECIDO) < 0) m.push('FAVORECIDO tem de ser «cortar» ou «mascarar»');
  // a regra é «mascarar»; «cortar» é exceção e tem de dizer por quê (decisão de quem responde pela OM)
  if (c.FAVORECIDO === 'cortar' && !String(c.MOTIVO_CORTAR || '').trim()) m.push('FAVORECIDO «cortar» é exceção: declarar MOTIVO_CORTAR');
  var sa = String(c.CONTA_SERVICO).toLowerCase(), proj = ponteTGProjetoSa_(sa);
  if (!proj) m.push('conta de serviço sem o formato …@<projeto>.iam.gserviceaccount.com');
  if (!new RegExp(c.EXIGE_SA).test(sa)) m.push('conta de serviço fora do padrão da OM (' + c.EXIGE_SA + ')');
  var repo = (String(c.REPO).split('/')[1] || '').toLowerCase();
  if (!repo) m.push('REPO tem de ser «dono/repositório»');
  if (!new RegExp(c.EXIGE_REPO).test(repo)) m.push('repositório fora do padrão da OM (' + c.EXIGE_REPO + ')');
  (c.OUTRAS_OM || []).forEach(function (o) {
    if (o.PASTA && o.PASTA === c.PASTA) m.push('pasta da OM ' + o.OM);
    if (o.PREFIXO && (c.PREFIXO.indexOf(o.PREFIXO) === 0 || o.PREFIXO.indexOf(c.PREFIXO) === 0)) m.push('prefixo colide com o da OM ' + o.OM);
    if (o.REPO && repo === String(o.REPO).split('/').pop().toLowerCase()) m.push('repositório da OM ' + o.OM);
    if (o.SA && sa.indexOf(String(o.SA).toLowerCase()) === 0) m.push('conta de serviço da OM ' + o.OM);
    if (o.PROJETO_CLOUD && proj === String(o.PROJETO_CLOUD).toLowerCase()) m.push('projeto do Google Cloud da OM ' + o.OM);
  });
  var vistas = {};
  (c.ASSINATURAS || []).forEach(function (s) {
    if (!PONTE_TG_TIPOS[s.chave]) m.push('chave desconhecida: ' + s.chave);
    if (vistas[s.chave]) m.push('chave repetida: ' + s.chave);
    vistas[s.chave] = true;
    if (String(s.assunto).indexOf(c.PREFIXO) !== 0) m.push('assunto sem o prefixo da OM: ' + s.assunto);
    // versão fixa: o assunto termina em «(vN.N»; casa só a versão vigente, não a de teste nem a superada
    if (!/\(v\d+\.\d+$/.test(String(s.assunto))) m.push('assunto sem versão fixa «(vN.N»: ' + s.assunto);
  });
  if (c.ZERO_COM_TOTAIS !== undefined && typeof c.ZERO_COM_TOTAIS !== 'boolean') m.push('ZERO_COM_TOTAIS tem de ser booleano');
  if (c.MIN_NE !== undefined && ponteTGMinNe_(c) !== c.MIN_NE) m.push('MIN_NE tem de ser número inteiro de 1 em diante');
  if (!!vistas.emissao !== !!vistas.info) m.push('emissão e informação complementar andam juntas (par do B1)');
  // vigia (v1.5): a página vigiada é a do repositório da OM, e os blocos vigiados vêm de assinaturas da OM
  if (!/^https:\/\/\S+\/dados\.json$/.test(String(c.SITE_DADOS || ''))) m.push('SITE_DADOS tem de ser o endereço https do dados.json publicado');
  else if (repo && String(c.SITE_DADOS).toLowerCase().indexOf('/' + repo + '/') < 0) m.push('SITE_DADOS não é a página do repositório da OM');
  var vg = c.VIGIA || {};
  Object.keys(vg.BLOCOS || {}).forEach(function (k) {
    if (!vistas[k]) m.push('VIGIA.BLOCOS: chave fora das ASSINATURAS: ' + k);
    if (!Array.isArray(vg.BLOCOS[k]) || !vg.BLOCOS[k].length) m.push('VIGIA.BLOCOS: ' + k + ' sem lista de blocos');
  });
  // alerta da troca de etiqueta (v1.7): opção explícita da OM, ligada a uma assinatura «Crédito e empenho por UG PI ND e UGR»
  if (c.ETIQUETA !== undefined) {
    var et = c.ETIQUETA || {};
    if (!et.CHAVE || !vistas[et.CHAVE]) m.push('ETIQUETA.CHAVE tem de ser uma chave das ASSINATURAS');
    else if (!PONTE_TG_TIPOS[et.CHAVE] || PONTE_TG_TIPOS[et.CHAVE].modo !== 'copiar') m.push('ETIQUETA.CHAVE tem de ser assinatura copiada (CSV)');
    else if (String(ponteTGAssunto_(c, et.CHAVE)).indexOf('Credito e empenho por UG PI ND e UGR') < 0)
      m.push('ETIQUETA.CHAVE tem de ser a assinatura «Credito e empenho por UG PI ND e UGR» (o alerta lê os itens 15, 19 e 23 dela)');
    if (!Array.isArray(et.UGS) || !et.UGS.length || et.UGS.some(function (u) { return !/^\d{6}$/.test(String(u)); })) m.push('ETIQUETA.UGS tem de ser a lista das UG (6 dígitos)');
  }
  if (vg.JANELA && !(vg.JANELA.length === 2 && vg.JANELA[0] >= 0 && vg.JANELA[0] <= vg.JANELA[1] && vg.JANELA[1] <= 23)) m.push('VIGIA.JANELA tem de ser [início, fim] em horas');
  return m;
}

/** A OM dispensou o corte obrigatório desta assinatura? */
function ponteTGDispensa_(chave) {
  return (PONTE_TG_CONFIG.DISPENSA_CORTE || []).indexOf(chave) >= 0;
}

/** PURA: modo do favorecido. REGRA (decisão do usuário, 01/12/2026): os dados seguem como vêm do TG, só com o CPF
 *  mascarado como no Portal da Transparência — o painel é ferramenta de gestão de quem o opera. Sem o campo, vale a regra. */
function ponteTGModo_(c) {
  return c.FAVORECIDO || 'mascarar';
}

/** PURA: assunto de uma chave na configuração (ou null). */
function ponteTGAssunto_(c, chave) {
  var s = (c.ASSINATURAS || []).filter(function (x) { return x.chave === chave; })[0];
  return s ? s.assunto : null;
}

/* ===================================== APPS SCRIPT ===================================== */

function ponteTGLog_(msg) {
  Logger.log('PONTE_TG [' + PONTE_TG_CONFIG.OM + ']: ' + msg);
  return msg;
}

/** Trava completa: configuração (pura) + a pasta gravada nas propriedades deste projeto tem o nome da OM. */
function ponteTGConferir_() {
  var m = ponteTGConferirConfig_(typeof PONTE_TG_CONFIG === 'undefined' ? null : PONTE_TG_CONFIG);
  if (m.length) return m.join('; ');
  var id = PropertiesService.getScriptProperties().getProperty('PONTE_TG_PASTA');
  if (id) {
    try {
      var nome = DriveApp.getFolderById(id).getName();
      if (nome !== PONTE_TG_CONFIG.PASTA) m.push('a propriedade PONTE_TG_PASTA aponta para a pasta «' + nome + '»: este projeto não é o da OM ' + PONTE_TG_CONFIG.OM);
    } catch (e) { ponteTGLog_('aviso: a pasta da propriedade PONTE_TG_PASTA não abriu (' + e + '); será recriada'); }
  }
  return m.join('; ');
}

function ponteTGTravar_() {
  var t = ponteTGConferir_();
  if (t) throw new Error('TRAVA DE ISOLAMENTO: ' + t + '; nada lido, nada gravado, nada disparado');
}

/** Pasta da ponte (cria e compartilha com a conta de serviço na primeira vez). */
function ponteTGPasta_() {
  var props = PropertiesService.getScriptProperties();
  var id = props.getProperty('PONTE_TG_PASTA');
  if (id) {
    try { return DriveApp.getFolderById(id); } catch (e) { /* apagada: recria */ }
  }
  // propriedade vazia e pasta com o nome já existente: projeto novo colado por engano (a montagem pararia com duas pastas)
  if (DriveApp.getFoldersByName(PONTE_TG_CONFIG.PASTA).hasNext()) {
    throw new Error('já existe pasta «' + PONTE_TG_CONFIG.PASTA + '» e este projeto não tem a propriedade PONTE_TG_PASTA: confira se é o ' +
                    'projeto da OM ' + PONTE_TG_CONFIG.OM + ' e grave nela o id da pasta; nada criado');
  }
  var pasta = DriveApp.createFolder(PONTE_TG_CONFIG.PASTA);
  pasta.setDescription('Ponte do TG do painel ' + PONTE_TG_CONFIG.OM + '. Arquivos sem favorecido (ou com CPF mascarado, se a OM o publica). ' +
                       'Não mover, não renomear, não compartilhar com outra conta de serviço.');
  pasta.addViewer(PONTE_TG_CONFIG.CONTA_SERVICO);
  props.setProperty('PONTE_TG_PASTA', pasta.getId());
  return pasta;
}

/** Mensagem mais recente (últimos 4 dias) cujo assunto COMEÇA pelo assunto dado, com anexo do tipo pedido. */
function ponteTGUltima_(assunto, reAnexo) {
  var q = 'from:' + PONTE_TG_REMETENTE + ' subject:"' + assunto + '" has:attachment newer_than:4d';
  var melhor = null;
  GmailApp.search(q, 0, 20).forEach(function (t) {
    t.getMessages().forEach(function (m) {
      if (m.getSubject().indexOf(assunto) !== 0) return;
      var a = m.getAttachments().filter(function (x) { return reAnexo.test(x.getName()); });
      if (a.length && (!melhor || m.getDate() > melhor.data)) melhor = { data: m.getDate(), anexo: a[0] };
    });
  });
  return melhor;
}

/** Texto do anexo: UTF-16 (assinatura do TG), UTF-8 com BOM ou Latin-1 (exportação manual). */
function ponteTGTexto_(blob) {
  var b = blob.getBytes();
  if (b.length >= 2 && ((b[0] & 255) === 0xFF && (b[1] & 255) === 0xFE || (b[0] & 255) === 0xFE && (b[1] & 255) === 0xFF)) {
    return blob.getDataAsString('UTF-16');
  }
  if (b.length >= 3 && (b[0] & 255) === 0xEF && (b[1] & 255) === 0xBB && (b[2] & 255) === 0xBF) return blob.getDataAsString('UTF-8');
  if (b.length >= 4 && b[0] !== 0 && b[1] === 0 && b[2] !== 0 && b[3] === 0) return blob.getDataAsString('UTF-16LE'); // UTF-16 sem BOM
  // sem BOM: UTF-8 se decodificar sem caractere inválido (v1.3); senão Latin-1 (exportação manual do TG)
  var u = blob.getDataAsString('UTF-8');
  return u.indexOf('\uFFFD') < 0 ? u : blob.getDataAsString('ISO-8859-1');
}

function ponteTGDia_(data) {
  return Utilities.formatDate(data, PONTE_TG_FUSO, 'yyyy-MM-dd');
}

function ponteTGGravar_(pasta, nome, conteudo, tipoMime) {
  var velhos = pasta.getFilesByName(nome);
  while (velhos.hasNext()) velhos.next().setTrashed(true);
  ponteTGCriar_(pasta, Utilities.newBlob(conteudo, tipoMime, nome));
}

/** Arquivos gravados na passada em curso (v1.5): o disparo e o registro de chegadas saem daqui, não do texto do log. */
var PONTE_TG_GRAVADOS = [];

function ponteTGCriar_(pasta, blob) {
  var f = pasta.createFile(blob);
  PONTE_TG_GRAVADOS.push({ nome: f.getName(), bytes: blob.getBytes().length });
  return f;
}

/** Empenho e liquidação: par «Emissão 5229 x execução 6229» + «NE Informação Complementar», do mesmo dia. */
function ponteTGEmpenho_() {
  var aEm = ponteTGAssunto_(PONTE_TG_CONFIG, 'emissao'), aInf = ponteTGAssunto_(PONTE_TG_CONFIG, 'info');
  if (!aEm) return 'par: não configurado';
  var em = ponteTGUltima_(aEm, /\.csv$/i), inf = ponteTGUltima_(aInf, /\.csv$/i);
  if (!em || !inf) return ponteTGLog_('sem as duas assinaturas nos últimos 4 dias (emissão ' + !!em + ', informação ' + !!inf + ')');
  var dEm = ponteTGDia_(em.data), dInf = ponteTGDia_(inf.data);
  if (dEm !== dInf) return ponteTGLog_('entregas de dias diferentes (emissão ' + dEm + ', informação ' + dInf + '); aguarda o par');
  var pasta = ponteTGPasta_();
  var nEm = dEm + '_emissao_sem_pessoa.tsv', nInf = dEm + '_info_complementar.tsv', nFav = dEm + '_favorecido_por_ne.tsv';
  if (pasta.getFilesByName(nEm).hasNext() && pasta.getFilesByName(nInf).hasNext()) return ponteTGLog_('par de ' + dEm + ' já gravado');

  var r = ponteTGEmissao_(Utilities.parseCsv(ponteTGTexto_(em.anexo.copyBlob()), '\t'), ponteTGModo_(PONTE_TG_CONFIG));
  // Informação complementar: vírgula, sem coluna de favorecido, mas o «Item Informação» é texto livre com CPF: máscara.
  var linhasInf = ponteTGInfo_(Utilities.parseCsv(ponteTGTexto_(inf.anexo.copyBlob()), ','));
  if (!ponteTGParSuficiente_(PONTE_TG_CONFIG, r.semPessoa, linhasInf)) return ponteTGLog_('anexos de ' + dEm + ' pequenos demais (NE ' + r.nNe + ', linhas ' + linhasInf.length + '); nada gravado');

  // grava primeiro o favorecido e a informação e por último a emissão (a montagem só usa o par completo)
  var arquivos = [];
  if (r.favorecidos) arquivos.push([nFav, ponteTGTsv_(r.favorecidos)]);
  arquivos.push([nInf, ponteTGTsv_(linhasInf)], [nEm, ponteTGTsv_(r.semPessoa)]);
  arquivos.forEach(function (a) { ponteTGGravar_(pasta, a[0], a[1], 'text/tab-separated-values'); });
  ponteTGLimpar_(pasta);
  return ponteTGLog_('gravado o par de ' + dEm + ' (' + r.nNe + ' linhas de NE; favorecido ' + ponteTGModo_(PONTE_TG_CONFIG) + ', colunas ' + JSON.stringify(r.cortadas) + ')');
}

/** Crédito e régua: CSV gravado com a máscara de CPF (v1.2); ZIP fica ZIP, como veio (descompactado passa de 50 MB,
 *  limite do Apps Script) — sem máscara, e o log diz isso; na DF os três chegam em CSV (medido em 02/12/2026). */
function ponteTGCopiar_(s) {
  var u = ponteTGUltima_(s.assunto, /\.(csv|zip)$/i);
  if (!u) return s.chave + ': sem e-mail';
  var ext = /\.zip$/i.test(u.anexo.getName()) ? '.zip' : '.csv';
  var dia = ponteTGDia_(u.data), nome = dia + '_' + s.chave + ext, pasta = ponteTGPasta_();
  if (pasta.getFilesByName(nome).hasNext()) return s.chave + ': ' + dia + ' já gravado';
  if (ext === '.zip') {
    ponteTGCriar_(pasta, u.anexo.copyBlob().setName(nome));
    return s.chave + ': gravado ' + dia + ' (ZIP como veio, sem máscara)';
  }
  ponteTGCriar_(pasta, Utilities.newBlob(ponteTGCopiarTexto_(ponteTGTexto_(u.anexo)), 'text/csv', nome).setName(nome));
  return s.chave + ': gravado ' + dia + ' (CPF mascarado)';
}

/** Texto livre por NE (objeto das NE de RPNP, v1.4): CSV do TG (vírgula) -> <dia>_<arquivo>, TSV UTF-8 com a máscara de CPF,
 *  no mesmo leiaute da informação complementar (o motor o lê com ler_info). */
function ponteTGTextoLivre_(s) {
  var u = ponteTGUltima_(s.assunto, /\.(csv)$/i);
  if (!u) return s.chave + ': sem e-mail';
  var dia = ponteTGDia_(u.data), nome = dia + '_' + PONTE_TG_TIPOS[s.chave].arquivo, pasta = ponteTGPasta_();
  if (pasta.getFilesByName(nome).hasNext()) return s.chave + ': ' + dia + ' já gravado';
  var linhas = ponteTGInfo_(Utilities.parseCsv(ponteTGTexto_(u.anexo.copyBlob()), ','));
  ponteTGCriar_(pasta, Utilities.newBlob(ponteTGTsv_(linhas), 'text/tab-separated-values', nome).setName(nome));
  return s.chave + ': gravado ' + dia + ' (CPF mascarado; ' + linhas.length + ' linhas)';
}

/** RPNP por NE e A liquidar por natureza: favorecido cortado ou mascarado pelo nome do cabeçalho (falha fechada). */
function ponteTGPessoa_(s) {
  var u = ponteTGUltima_(s.assunto, /\.(csv|zip)$/i);
  if (!u) return s.chave + ': sem e-mail';
  var dia = ponteTGDia_(u.data), nome = dia + '_' + s.chave + '.csv', pasta = ponteTGPasta_();
  if (pasta.getFilesByName(nome).hasNext()) return s.chave + ': ' + dia + ' já gravado';
  var blob = u.anexo;
  if (/\.zip$/i.test(blob.getName())) blob = Utilities.unzip(blob)[0];
  var r = ponteTGComPessoa_(Utilities.parseCsv(ponteTGTexto_(blob), '\t'), PONTE_TG_TIPOS[s.chave], ponteTGModo_(PONTE_TG_CONFIG),
                            ponteTGDispensa_(s.chave));
  ponteTGCriar_(pasta, Utilities.newBlob(ponteTGTsv_(r.linhas), 'text/csv', nome).setName(nome));
  return s.chave + ': gravado ' + dia + ' (' + r.descricao + ')';
}

/** Passada completa da ponte (sem disparo): lê todas as assinaturas e grava o que for novo.
 *  -> {texto, novo (gravou arquivo de dados), dias (dias de entrega gravados), limpo (nenhum erro nem espera)}. */
function ponteTGCompleta_() {
  ponteTGTravar_();
  PONTE_TG_GRAVADOS = [];
  var r1, out = [];
  try { r1 = ponteTGEmpenho_(); } catch (e) { r1 = ponteTGLog_('par: erro ' + e); }  // não derruba as outras assinaturas
  (PONTE_TG_CONFIG.ASSINATURAS || []).forEach(function (s) {
    var t = PONTE_TG_TIPOS[s.chave];
    try {
      if (t.modo === 'copiar') out.push(ponteTGCopiar_(s));
      else if (t.modo === 'pessoa') out.push(ponteTGPessoa_(s));
      else if (t.modo === 'texto') out.push(ponteTGTextoLivre_(s));
    } catch (e) {
      out.push(s.chave + ': erro ' + e);
    }
  });
  var r2 = out.join('; ');
  var dias = ponteTGDiasGravados_(PONTE_TG_GRAVADOS.map(function (g) { return g.nome; }));
  return { texto: r1 + ' | ' + r2, novo: dias.length > 0, dias: dias, limpo: ponteTGResultadoLimpo_(r1 + ' | ' + r2) };
}

/** Execução manual (editor, «Executar»): passada completa e disparo imediato do que for novo, como até a v1.4. */
function ponteTG() {
  var trava = LockService.getScriptLock();
  if (!trava.tryLock(30000)) return ponteTGLog_('passada do acionador em curso; tente de novo em um minuto');
  try {
    var c = ponteTGCompleta_();
    var r3 = 'montagem: nada novo, sem disparo';
    if (c.novo) {
      ponteTGMarcarPendente_(c.dias);
      r3 = ponteTGTentarDisparo_(ponteTGPendente_(), new Date());
    }
    ponteTGRegistrarChegadas_([]);
    return ponteTGLog_(c.texto + ' | ' + r3);
  } finally {
    trava.releaseLock();
  }
}

/** Aciona a montagem por evento (repository_dispatch «csv-chegou»). Token: propriedade do script
 *  GITHUB_DISPATCH_TOKEN (fine-grained, só o repositório da OM), colada pelo usuário; nunca no código.
 *  Sem token: não faz nada (fica a agenda do GitHub). */
function ponteTGDisparar_() {
  var tok = PropertiesService.getScriptProperties().getProperty('GITHUB_DISPATCH_TOKEN');
  if (!tok) return 'montagem: sem token, fica a agenda';
  try {
    var r = UrlFetchApp.fetch('https://api.github.com/repos/' + PONTE_TG_CONFIG.REPO + '/dispatches', {
      method: 'post', contentType: 'application/json', muteHttpExceptions: true,
      headers: { Authorization: 'Bearer ' + tok, Accept: 'application/vnd.github+json' },
      payload: JSON.stringify({ event_type: 'csv-chegou', client_payload: { origem: 'ponteTG', om: PONTE_TG_CONFIG.OM } })
    });
    var c = r.getResponseCode();
    return c === 204 ? 'montagem: acionada' : 'montagem: falha HTTP ' + c + ' (fica a agenda)';
  } catch (e) {
    return 'montagem: erro ' + e + ' (fica a agenda)';
  }
}

/** Mantém só os últimos MANTER_DIAS dias de arquivos (lixeira, não exclusão definitiva). */
function ponteTGLimpar_(pasta) {
  var dias = PONTE_TG_CONFIG.MANTER_DIAS || 15;
  var limite = Utilities.formatDate(new Date(Date.now() - dias * 864e5), PONTE_TG_FUSO, 'yyyy-MM-dd');
  var it = pasta.getFiles();
  while (it.hasNext()) {
    var f = it.next(), m = /^(\d{4}-\d{2}-\d{2})_/.exec(f.getName());
    if (m && m[1] < limite) f.setTrashed(true);
  }
}

/** Instala (idempotente): trava, pasta e compartilhamento, UM acionador de hora em hora para ponteTGPassada (a janela
 *  05h–13h fica no código, porque o minuto do acionador não se escolhe; estudo de horários v0.3), removendo os de
 *  versões anteriores (06h e 11h); roda uma passada já. Ao instalar, no editor: Acionadores › aviso de falha
 *  «imediatamente». */
function ponteTGInstalar() {
  ponteTGTravar_();
  ponteTGPasta_();
  var nomes = ['ponteTGPassada'].concat(PONTE_TG_HANDLERS_ANTIGOS);
  ScriptApp.getProjectTriggers().forEach(function (t) {
    if (nomes.indexOf(t.getHandlerFunction()) >= 0) ScriptApp.deleteTrigger(t);
  });
  ScriptApp.newTrigger('ponteTGPassada').timeBased().everyHours(1).inTimezone(PONTE_TG_FUSO).create();
  // vigia recomeça limpo: estado antigo geraria «voltou ao normal» falso; a marca da versão de teste não serve mais
  var props = PropertiesService.getScriptProperties();
  ['VIGIA_ESTADO', 'VIGIA_OK_DIA', 'VIGIA_LEMBRETE_DIA', 'PONTE_TG_MARCA'].forEach(function (k) { props.deleteProperty(k); });
  return ponteTGPassada(true);
}

/** Teste manual da trava (executar no editor antes de instalar). */
function ponteTGTestarTrava() {
  return ponteTGLog_(ponteTGConferir_() || 'isolamento ok (' + PONTE_TG_VERSAO + ')');
}

/** Teste manual do disparo (executar no editor depois de colar o token). */
function ponteTGTestarDisparo() {
  ponteTGTravar_();
  var pend = ponteTGPendente_();  // v1.5: pendência em aberto: o teste conta como tentativa (204 limpa o DISPARO_RECUSADO)
  return ponteTGLog_(pend && pend.estado !== 'feito' ? ponteTGTentarDisparo_(pend, new Date()) : ponteTGDisparar_());
}

/** PURA: nome de arquivo da pasta que a v1.2 mascara (texto livre com CPF) -> 'utf8' (TSV gravado pela ponte), 'tg' (cópia
 *  do TG, codificação pelo BOM) ou null (os demais já saem mascarados ou sem pessoa). */
function ponteTGSanearTipo_(nome) {
  if (/^\d{4}-\d{2}-\d{2}_(info_complementar|rpnp_info)\.tsv$/.test(nome)) return 'utf8';
  if (/^\d{4}-\d{2}-\d{2}_(regua_por_ug|credito_por_nc|credito_movimento)\.csv$/.test(nome)) return 'tg';
  return null;
}

/** Manutenção (executar no editor, uma vez, depois de publicar a v1.2): regrava com a máscara de CPF os arquivos já
 *  gravados na pasta por versões anteriores (informação complementar e relatórios copiados), no mesmo arquivo (mesmo
 *  id e nome), e atualiza a descrição da pasta. Idempotente: arquivo sem CPF inteiro não é tocado. Cópia .zip não é
 *  aberta (limite de 50 MB). Não dispara a montagem. */
function ponteTGSanearPasta() {
  ponteTGTravar_();
  var pasta = ponteTGPasta_(), it = pasta.getFiles(), feitos = [], intactos = 0;
  pasta.setDescription('Ponte do TG do painel ' + PONTE_TG_CONFIG.OM + '. Arquivos sem favorecido (ou com CPF mascarado, se a OM o publica). ' +
                       'Não mover, não renomear, não compartilhar com outra conta de serviço.');
  while (it.hasNext()) {
    var f = it.next(), nome = f.getName();
    var tipo = ponteTGSanearTipo_(nome);
    if (!tipo) continue;
    var texto = tipo === 'utf8' ? f.getBlob().getDataAsString('UTF-8') : ponteTGTexto_(f.getBlob());
    var mascarado = ponteTGCopiarTexto_(texto);
    if (mascarado === texto) { intactos++; continue; }
    f.setContent(mascarado);
    feitos.push(nome);
  }
  return ponteTGLog_('saneamento: ' + feitos.length + ' regravados com CPF mascarado ' + JSON.stringify(feitos) +
                     '; ' + intactos + ' já sem CPF inteiro');
}

/** Teste manual no editor: para cada assinatura com pessoa e para a Emissão, mostra o que seria cortado, sem gravar. */
function ponteTGTestarCortes() {
  ponteTGTravar_();
  var aEm = ponteTGAssunto_(PONTE_TG_CONFIG, 'emissao');
  if (aEm) {
    var em = ponteTGUltima_(aEm, /\.csv$/i);
    if (!em) ponteTGLog_('emissao: sem e-mail');
    else try {
      var r = ponteTGEmissao_(Utilities.parseCsv(ponteTGTexto_(em.anexo.copyBlob()), '\t'), ponteTGModo_(PONTE_TG_CONFIG));
      ponteTGLog_('emissao: colunas cortadas ' + JSON.stringify(r.cortadas) + '; NE ' + r.nNe + '; favorecidos ' +
                  (r.favorecidos ? r.favorecidos.length : 'não gravados') + '; 2 primeiros bytes ' + JSON.stringify(em.anexo.getBytes().slice(0, 2)));
    } catch (e) { ponteTGLog_('emissao: erro ' + e); }
  }
  (PONTE_TG_CONFIG.ASSINATURAS || []).forEach(function (s) {
    if (PONTE_TG_TIPOS[s.chave].modo !== 'pessoa') return;
    var u = ponteTGUltima_(s.assunto, /\.(csv|zip)$/i);
    if (!u) { ponteTGLog_(s.chave + ': sem e-mail'); return; }
    var blob = /\.zip$/i.test(u.anexo.getName()) ? Utilities.unzip(u.anexo)[0] : u.anexo;
    try {
      var r2 = ponteTGComPessoa_(Utilities.parseCsv(ponteTGTexto_(blob), '\t'), PONTE_TG_TIPOS[s.chave], ponteTGModo_(PONTE_TG_CONFIG),
                                 ponteTGDispensa_(s.chave));
    } catch (e) { ponteTGLog_(s.chave + ': erro ' + e); return; }
    ponteTGLog_(s.chave + ': ' + r2.descricao + '; linhas ' + r2.linhas.length);
  });
}

/* ===================================== VIGIA (v1.5) ===================================== */
/* Desenho: PAINEL GOF DF, DESENHO_VIGIA_UNICO_PAINEIS_GOF v0.2 e ESTUDO_HORARIOS_PONTE_E_VIGIA v0.3 (decisões D-1 a D-4).
 * Substitui o vigia.yml + gof_vigia.py do repositório e a tarefa da nuvem que o disparava. Um vigia por ponte (por OM). */

/** Feriados nacionais: os de 2026 são IGUAIS a gof_config.feriados_ano() do motor (conferido na CI); os de 2027 vão já
 *  (mesmo critério: nacionais, Carnaval e Corpus Christi; Páscoa de 2027 em 28/03) para a virada não alarmar à toa.
 *  Virada do ano: conferir junto com o calendário do motor (o lembrete de janeiro avisa). */
var PONTE_TG_FERIADOS = ['2026-01-01', '2026-02-16', '2026-02-17', '2026-04-03', '2026-04-21', '2026-05-01', '2026-06-04',
                         '2026-09-07', '2026-10-12', '2026-11-02', '2026-11-15', '2026-11-20', '2026-12-25',
                         '2027-01-01', '2027-02-08', '2027-02-09', '2027-03-26', '2027-04-21', '2027-05-01', '2027-05-27',
                         '2027-09-07', '2027-10-12', '2027-11-02', '2027-11-15', '2027-11-20', '2027-12-25'];
/** Valores do vigia quando a configuração da OM não os traz (estudo de horários v0.3). */
var PONTE_TG_VIGIA_PADRAO = { JANELA: [5, 13], HORA_COMPLETA: 7, HORA_LIMITE: 7, PRAZO_MONTAGEM_MIN: 25,
                              MIN_SEM_ARQUIVO: 60, TENTATIVAS: 3, FONTES: { contratos: 2, portal: 10 } };
/** Estados em ordem de prioridade: o primeiro que valer é o da passada. */
var PONTE_TG_ESTADOS = {
  PAGINA_INACESSIVEL: ['FALHA', 'abrir a página; ver o GitHub Pages do repositório'],
  DISPARO_RECUSADO: ['FALHA', 'trocar o GITHUB_DISPATCH_TOKEN (Configurações do projeto › Propriedades do script); a agenda do GitHub segue como reserva'],
  MONTAGEM_ATRASADA: ['FALHA', 'ver a última execução da «Montagem e publicação» no GitHub (na BaApLog, uma queda do PNCP derruba a montagem inteira)'],
  BLOCO_PARADO: ['FALHA', 'ver, no log da montagem, o passo do bloco nomeado (falha que manteve o arquivo anterior)'],
  PONTE_NAO_GRAVOU: ['FALHA', 'ver Execuções do Apps Script desta ponte (trava de isolamento, leiaute recusado, erro de leitura)'],
  TG_NAO_ENTREGOU: ['FALHA', 'TG › Minhas assinaturas: conferir se estão ativas e usar «Enviar agora»'],
  AGUARDANDO_TG: ['AVISO', 'nada: o lote do TG ainda está no prazo'],
  AGUARDANDO_MONTAGEM: ['AVISO', 'nada: a montagem do lote ainda está no prazo (ou o disparo ainda será tentado)'],
  TG_INCOMPLETO: ['AVISO', 'conferir no TG a assinatura nomeada («Enviar agora»)'],
  DISPARO_SEM_TOKEN: ['AVISO', 'colar o GITHUB_DISPATCH_TOKEN nas propriedades do script; até lá a página sai pela agenda, horas depois'],
  FONTE_PARADA: ['AVISO', 'nada no dia; se repetir, ver o passo da fonte no log da montagem'],
  OK: ['OK', '']
};
/** Estados que não mandam e-mail nem contam como «saída» de um alarme. */
var PONTE_TG_SILENCIOSOS = ['AGUARDANDO_TG', 'AGUARDANDO_MONTAGEM'];

/** PURA: parâmetros do vigia da OM, com os padrões. */
function ponteTGVigiaCfg_(c) {
  var v = (c && c.VIGIA) || {}, r = {};
  Object.keys(PONTE_TG_VIGIA_PADRAO).forEach(function (k) { r[k] = v[k] !== undefined ? v[k] : PONTE_TG_VIGIA_PADRAO[k]; });
  r.BLOCOS = v.BLOCOS || {};
  return r;
}

/** PURA: 'AAAA-MM-DD' + n dias. */
function ponteTGSomarDias_(iso, n) {
  var p = String(iso).split('-').map(Number);
  return new Date(Date.UTC(p[0], p[1] - 1, p[2] + n)).toISOString().slice(0, 10);
}

/** PURA: dia da semana (0 = domingo). */
function ponteTGDiaSemana_(iso) {
  var p = String(iso).split('-').map(Number);
  return new Date(Date.UTC(p[0], p[1] - 1, p[2])).getUTCDay();
}

/** PURA: dia útil = segunda a sexta fora da lista de feriados. */
function ponteTGDiaUtil_(iso, feriados) {
  var w = ponteTGDiaSemana_(iso);
  return w !== 0 && w !== 6 && (feriados || []).indexOf(iso) < 0;
}

/** PURA: data do DADO de uma entrega, como o motor (gof_ponte_tg.dia_util_anterior: só pula sábado e domingo). */
function ponteTGDataDoDado_(entrega) {
  var d = ponteTGSomarDias_(entrega, -1);
  while (ponteTGDiaSemana_(d) === 0 || ponteTGDiaSemana_(d) === 6) d = ponteTGSomarDias_(d, -1);
  return d;
}

/** PURA: dias úteis no intervalo (de, ate]. Datas com hora («2026-12-01T06:00») contam pelo dia. */
function ponteTGDiasUteis_(de, ate, feriados) {
  de = String(de).slice(0, 10); ate = String(ate).slice(0, 10);
  if (!/^\d{4}-\d{2}-\d{2}$/.test(de) || !/^\d{4}-\d{2}-\d{2}$/.test(ate)) return 0;
  var n = 0, d = de;
  while (d < ate) { d = ponteTGSomarDias_(d, 1); if (ponteTGDiaUtil_(d, feriados)) n++; }
  return n;
}

/** PURA: o TG manda o lote hoje? Medido de 04/11 a 03/12/2026: há lote quando o dia anterior foi dia útil (estudo v0.3). */
function ponteTGLoteEsperado_(hoje, feriados) {
  return ponteTGDiaUtil_(ponteTGSomarDias_(hoje, -1), feriados);
}

/** PURA: último dia ANTES de hoje em que o TG devia mandar lote (até 10 dias atrás; '' se nenhum). */
function ponteTGLoteAnterior_(hoje, feriados) {
  for (var i = 1; i <= 10; i++) {
    var d = ponteTGSomarDias_(hoje, -i);
    if (ponteTGLoteEsperado_(d, feriados)) return d;
  }
  return '';
}

/** PURA: minutos entre dois instantes 'AAAA-MM-DD HH:mm' (b - a). */
function ponteTGMinutos_(a, b) {
  function ms(s) {
    var p = String(s).split(/[- :]/).map(Number);
    return Date.UTC(p[0], p[1] - 1, p[2], p[3] || 0, p[4] || 0);
  }
  return Math.round((ms(b) - ms(a)) / 60000);
}

/** PURA: nomes de arquivo que uma chave grava para o dia de entrega. */
function ponteTGArquivosDaChave_(chave, dia) {
  if (chave === 'emissao') return [dia + '_emissao_sem_pessoa.tsv'];
  if (chave === 'info') return [dia + '_info_complementar.tsv'];
  var t = PONTE_TG_TIPOS[chave];
  if (!t) return [];
  if (t.modo === 'texto') return [dia + '_' + t.arquivo];
  if (t.modo === 'copiar') return [dia + '_' + chave + '.csv', dia + '_' + chave + '.zip'];
  return [dia + '_' + chave + '.csv'];
}

/** PURA: a chave tem arquivo do dia na pasta? */
function ponteTGChaveGravada_(nomes, chave, dia) {
  return ponteTGArquivosDaChave_(chave, dia).some(function (n) { return nomes.indexOf(n) >= 0; });
}

/** PURA: chaves da configuração sem arquivo do dia. */
function ponteTGFaltam_(nomes, c, dia) {
  return (c.ASSINATURAS || []).map(function (s) { return s.chave; })
    .filter(function (k) { return !ponteTGChaveGravada_(nomes, k, dia); });
}

/** PURA: dia de entrega mais novo com arquivo da chave na pasta ('' se nenhum). */
function ponteTGUltimaEntrega_(nomes, chave) {
  var melhor = '';
  nomes.forEach(function (n) {
    var m = /^(\d{4}-\d{2}-\d{2})_/.exec(n);
    if (m && m[1] > melhor && ponteTGArquivosDaChave_(chave, m[1]).indexOf(n) >= 0) melhor = m[1];
  });
  return melhor;
}

/** PURA: dias de entrega (sem repetição, em ordem) dos arquivos de dados gravados. */
function ponteTGDiasGravados_(nomes) {
  var d = {};
  nomes.forEach(function (n) { var m = /^(\d{4}-\d{2}-\d{2})_/.exec(n); if (m) d[m[1]] = true; });
  return Object.keys(d).sort();
}

/** PURA: trecho de erro de assinatura no texto da passada completa (vira erro da ponte para o vigia), ou null. */
function ponteTGErroDoTexto_(texto) {
  // «pequenos demais» é recusa de propósito (MIN_NE; janeiro pode ter Emissão pequena): segura a marca, não é falha
  var partes = String(texto).split(/ \| |; /).filter(function (s) { return /: erro /i.test(s); });
  return partes.length ? partes.join('; ').slice(0, 300) : null;
}

/** PURA: passada completa sem erro e sem espera (só então a marca da busca curta avança). */
function ponteTGResultadoLimpo_(texto) {
  return !/erro|aguarda|pequenos demais|sem as duas|nada gravado/i.test(String(texto));
}

/** PURA: mensagens ainda não processadas (busca curta por ID, que não depende da data do cabeçalho; v1.5). */
function ponteTGNovas_(msgs, vistos) {
  var v = {};
  (vistos || []).forEach(function (id) { v[id] = true; });
  return (msgs || []).filter(function (m) { return !v[m.id]; });
}

/** PURA: IDs a guardar depois de uma passada limpa: os vistos nela (a busca já é dos últimos 2 dias, então a lista não
 *  cresce sem limite). */
function ponteTGVistosApos_(msgs) {
  return (msgs || []).map(function (m) { return m.id; }).sort();
}

/** PURA: endereço do dono, tirado do destinatário dos e-mails do TG (quem assinou os relatórios): o mais frequente
 *  entre as mensagens (o primeiro de cada campo «Para»; o de dentro de <...> quando houver). Sem o escopo
 *  userinfo.email (03/12/2026). -> 'a@b.c' ou ''. Só preenche VIGIA_PARA quando ela está vazia. */
function ponteTGDestinatario_(msgs) {
  var conta = {}, melhor = '', n = 0;
  (msgs || []).forEach(function (m) {
    var s = String(m.para || ''), dentro = s.match(/<([^<>@\s]+@[^<>\s]+\.[A-Za-z]{2,})>/);
    var e = dentro ? dentro[1] : (s.match(/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/) || [''])[0];
    if (!e) return;
    e = e.toLowerCase();
    conta[e] = (conta[e] || 0) + 1;
    if (conta[e] > n) { n = conta[e]; melhor = e; }
  });
  return melhor;
}

/** PURA: decide se a passada tenta o disparo. Pendente da entrega de HOJE só dispara com o lote completo ou a partir
 *  da hora da passada completa (07h, com o que houver); entrega de outro dia (envio manual tardio) dispara já. */
function ponteTGDeveDisparar_(pend, nomes, c, hoje, hora) {
  var v = ponteTGVigiaCfg_(c);
  if (!pend || !pend.entrega || pend.estado === 'feito') return false;
  if ((pend.tentativas || 0) >= v.TENTATIVAS) return false;
  if (pend.entrega !== hoje || hora >= v.HORA_COMPLETA) return true;
  return ponteTGFaltam_(nomes, c, hoje).length === 0;
}

/** PURA: pendência depois de uma tentativa de disparo (texto devolvido por ponteTGDisparar_). */
function ponteTGAposDisparo_(pend, resultado, agora) {
  var p = JSON.parse(JSON.stringify(pend || {}));
  p.ultimo = String(resultado);
  if (/acionada/.test(resultado)) { p.estado = 'feito'; p.hora = agora; }
  else if (/sem token/.test(resultado)) { p.estado = 'sem_token'; }
  else { p.estado = 'recusado'; p.tentativas = (p.tentativas || 0) + 1; }
  return p;
}

/** PURA: CLASSIFICAÇÃO DO VIGIA. Entrada:
 *  { agora: 'AAAA-MM-DD HH:mm', config, feriados, nomes: [arquivos da pasta],
 *    pagina: {ok, erro, fontes: {bloco: data_dado}, data_portal, contratos_coleta},
 *    gmailHoje: [{assunto, minutos}] (e-mails do SERPRO de hoje com o prefixo da OM; minutos desde a chegada),
 *    ponteErro: texto ou null, disparo: {entrega, estado, tentativas, hora} ou null }
 *  -> {estado, nivel, detalhe, acao}. Ordem fixa: o primeiro estado que valer. */
function ponteTGVigiaClassificar_(e) {
  var c = e.config, v = ponteTGVigiaCfg_(c), fer = e.feriados || [], nomes = e.nomes || [];
  var hoje = e.agora.slice(0, 10), hora = Number(e.agora.slice(11, 13));
  var pg = e.pagina || {}, d = e.disparo || null;
  // ref = dia do lote (ou da entrega) a que o alarme se refere: falha nova em outro lote é mudança e gera e-mail
  function r(estado, detalhe, ref) {
    var o = { estado: estado, nivel: PONTE_TG_ESTADOS[estado][0], detalhe: detalhe || '', acao: PONTE_TG_ESTADOS[estado][1] };
    if (ref) o.ref = ref;
    return o;
  }
  if (!pg.ok) return r('PAGINA_INACESSIVEL', 'dados.json: ' + (pg.erro || 'sem resposta'));
  // recusado de vez, salvo se a agenda do GitHub já montou o dado dessa entrega
  var montadoPelaAgenda = d && ((pg.fontes || {}).execucao_tg || '') >= ponteTGDataDoDado_(d.entrega || '0000-00-00');
  if (d && d.estado === 'recusado' && (d.tentativas || 0) >= v.TENTATIVAS && !montadoPelaAgenda) {
    return r('DISPARO_RECUSADO', 'entrega ' + d.entrega + ': ' + (d.tentativas || 0) + ' tentativa(s) recusada(s); última: ' + (d.ultimo || ''), d.entrega);
  }
  // montagem e blocos: cada bloco contra a entrega mais nova da assinatura que o alimenta
  var julgados = [], atrasados = [], emEspera = [], refMontagem = '';
  Object.keys(v.BLOCOS).forEach(function (chave) {
    var entrega = ponteTGUltimaEntrega_(nomes, chave);
    if (!entrega) return;
    var coberto = d && d.estado === 'feito' && d.entrega >= entrega && d.hora;
    // sem disparo feito que cubra a entrega (pendente, recusado, sem token): só se julga no dia seguinte, depois da janela
    var maduro = coberto ? ponteTGMinutos_(d.hora, e.agora) > v.PRAZO_MONTAGEM_MIN : entrega < hoje && hora >= v.JANELA[1];
    var esperado = ponteTGDataDoDado_(entrega);
    if (!maduro) {
      // ainda no prazo: se a página já tem o dado, o bloco está em dia; senão, espera em silêncio
      var emDia = v.BLOCOS[chave].every(function (b) { var dd = (pg.fontes || {})[b]; return dd && dd >= esperado; });
      if (!emDia) emEspera.push(chave);
      return;
    }
    if (entrega > refMontagem) refMontagem = entrega;
    v.BLOCOS[chave].forEach(function (b) {
      julgados.push(b);
      var dd = (pg.fontes || {})[b];
      if (!dd || dd < esperado) atrasados.push(b + ' (dado ' + (dd || 'ausente') + ', esperado ' + esperado + ')');
    });
  });
  // o TG que faltou hoje explica bloco parado (a régua exige o trio; o B1, o par): vai junto no detalhe
  var esperadoHoje = ponteTGLoteEsperado_(hoje, fer), faltamHoje = esperadoHoje ? ponteTGFaltam_(nomes, c, hoje) : [];
  var causaTG = faltamHoje.length && faltamHoje.length < (c.ASSINATURAS || []).length && hora >= v.HORA_LIMITE
    ? '; faltam do TG hoje: ' + faltamHoje.join(', ') : '';
  if (julgados.length && atrasados.length === julgados.length) return r('MONTAGEM_ATRASADA', atrasados.join('; ') + causaTG, refMontagem);
  if (atrasados.length) return r('BLOCO_PARADO', atrasados.join('; ') + causaTG, refMontagem);
  // ponte: erro da passada, ou e-mail do dia com assunto da configuração e sem arquivo do dia depois do prazo
  if (e.ponteErro) return r('PONTE_NAO_GRAVOU', 'erro da ponte: ' + e.ponteErro);  // erro persistente é a mesma falha: um aviso só
  function chegouHa(chave, minutos) {
    var s = (c.ASSINATURAS || []).filter(function (x) { return x.chave === chave; })[0];
    return !!s && (e.gmailHoje || []).some(function (m) { return m.assunto.indexOf(s.assunto) === 0 && m.minutos > minutos; });
  }
  var semArquivo = (c.ASSINATURAS || []).filter(function (s) {
    // par do B1: sem o parceiro do dia, a ponte espera de propósito (é TG incompleto, não falha da ponte)
    var parceiro = s.chave === 'emissao' ? 'info' : s.chave === 'info' ? 'emissao' : null;
    if (parceiro && !chegouHa(parceiro, -1)) return false;
    return chegouHa(s.chave, v.MIN_SEM_ARQUIVO) && !ponteTGChaveGravada_(nomes, s.chave, hoje);
  }).map(function (s) { return s.chave; });
  if (semArquivo.length) return r('PONTE_NAO_GRAVOU', 'e-mail de hoje sem arquivo na pasta: ' + semArquivo.join(', '), hoje);
  // TG: só cobra quando o lote é esperado hoje
  if (esperadoHoje) {
    var faltam = faltamHoje, total = (c.ASSINATURAS || []).length;
    if (faltam.length && hora < v.HORA_LIMITE) {
      return r('AGUARDANDO_TG', faltam.length === total ? 'lote de ' + hoje + ' ainda não chegou' : 'lote de ' + hoje + ' chegando: faltam ' + faltam.join(', '));
    }
    if (faltam.length === total) return r('TG_NAO_ENTREGOU', 'nenhuma das ' + total + ' assinaturas chegou até ' + e.agora.slice(11), hoje);
    if (faltam.length) return r('TG_INCOMPLETO', 'faltam ' + faltam.length + ' de ' + total + ': ' + faltam.join(', '), hoje);
  }
  // lote anterior que faltou e não foi coberto por entrega mais nova: segue em alarme (sem falso «voltou ao normal»
  // na segunda depois de um sábado sem lote; LOG-194)
  var antes = ponteTGLoteAnterior_(hoje, fer);
  if (antes) {
    var total2 = (c.ASSINATURAS || []).length;
    var naoCobertas = (c.ASSINATURAS || []).map(function (s) { return s.chave; })
      // chave sem nenhuma entrega na pasta (assinatura recém-acrescentada à configuração) não acusa lote antigo
      .filter(function (k) { var u = ponteTGUltimaEntrega_(nomes, k); return u !== '' && u < antes; });
    if (total2 && naoCobertas.length === total2) {
      return r('TG_NAO_ENTREGOU', 'lote de ' + antes + ' não está na pasta (nenhuma das ' + total2 + ' assinaturas) e nenhum lote mais novo o cobriu; se o e-mail do TG chegou naquele dia, a ponte não gravou: ver Execuções do Apps Script', antes);
    }
    if (naoCobertas.length) return r('TG_INCOMPLETO', 'lote de ' + antes + ': faltam ' + naoCobertas.length + ' de ' + total2 + ': ' + naoCobertas.join(', '), antes);
  }
  if (d && d.estado === 'sem_token') return r('DISPARO_SEM_TOKEN', 'entrega ' + d.entrega + ' gravada; montagem fica para a agenda', d.entrega);
  // montagem ainda no prazo, ou disparo ainda a tentar: silêncio (nem «OK» provisório, que viraria «voltou ao normal»)
  if (emEspera.length) return r('AGUARDANDO_MONTAGEM', 'aguardando a montagem de: ' + emEspera.join(', '));
  var paradas = [];
  if (v.FONTES.contratos && pg.contratos_coleta && ponteTGDiasUteis_(pg.contratos_coleta, hoje, fer) > v.FONTES.contratos) {
    paradas.push('contratos coletados em ' + pg.contratos_coleta);
  }
  if (v.FONTES.portal && pg.data_portal && ponteTGDiasUteis_(pg.data_portal, hoje, fer) > v.FONTES.portal) {
    paradas.push('Portal com dado de ' + pg.data_portal);
  }
  if (paradas.length) return r('FONTE_PARADA', paradas.join('; '));
  return r('OK', 'página com o dado até ' + ((pg.fontes || {}).execucao_tg || '?'));
}

/** PURA: o que avisar. anterior = estado gravado na passada anterior; okDia = dia do último «OK» diário enviado.
 *  -> {tipo: 'mudanca' | 'normal' | 'ok_diario' | '', gravarEstado} */
function ponteTGVigiaAvisar_(anterior, atual, okDia, agora, feriados, c) {
  var v = ponteTGVigiaCfg_(c), hoje = agora.slice(0, 10), hora = Number(agora.slice(11, 13));
  var silencioso = PONTE_TG_SILENCIOSOS.indexOf(atual.estado) >= 0;
  // anterior gravado como «ESTADO@dia» (v1.6) ou só «ESTADO» (até a v1.5): o mesmo alarme em outro lote também é mudança
  var antEstado = String(anterior || '').split('@')[0];
  if (ponteTGVigiaChave_(atual) !== String(anterior || '') && !silencioso) {
    if (atual.estado !== 'OK') return { tipo: 'mudanca', gravarEstado: true };
    var vinhaDeAlarme = antEstado && antEstado !== 'OK' && PONTE_TG_SILENCIOSOS.indexOf(antEstado) < 0;
    if (vinhaDeAlarme) return { tipo: 'normal', gravarEstado: true };
  }
  if (atual.estado === 'OK' && okDia !== hoje && ponteTGDiaUtil_(hoje, feriados) && hora >= v.HORA_LIMITE) {
    return { tipo: 'ok_diario', gravarEstado: true };
  }
  return { tipo: '', gravarEstado: !silencioso };
}

/** PURA: chave do estado gravada em VIGIA_ESTADO: «ESTADO» ou «ESTADO@dia do lote» (v1.6). */
function ponteTGVigiaChave_(r) {
  return r.estado + (r.ref ? '@' + r.ref : '');
}

/** PURA: lembretes de calendário que vão no «OK» diário. */
function ponteTGLembretes_(hoje) {
  var mes = hoje.slice(5, 7), dia = Number(hoje.slice(8, 10)), out = [];
  if (mes === '10') out.push('Outubro: recadastrar as assinaturas do TG antes do cancelamento anual da STN em 31/10.');
  if (mes === '12' && (dia === 23 || dia === 30)) {
    out.push('Fim de ano: o vigia espera lote do TG em ' + (dia === 23 ? '25/12' : '01/01') + ' (dia seguinte a dia útil; em 20/11/2026, feriado, o TG entregou às 03h). Se não vier, conferir as assinaturas e usar «Enviar agora» no TG no dia útil seguinte; o alarme fica aberto até um lote mais novo cobrir o que faltou.');
  }
  if (mes === '01' && dia <= 9) {
    out.push('Virada do ano: trocar o ano nos assuntos «RPNP por NE» e «A liquidar» (P-017), conferir a Emissão pelas contas 105, 106 e 107 (P-019) e os feriados do vigia (PONTE_TG_FERIADOS).');
  }
  return out;
}

/** PURA: assunto e corpo do e-mail do vigia. */
function ponteTGVigiaMensagem_(c, r, tipo, agora, lembretes) {
  var hm = agora.slice(11, 16).replace(':', 'h');
  var nivel = tipo === 'normal' ? 'VOLTOU AO NORMAL' : tipo === 'ok_diario' ? 'OK' : tipo === 'lembrete' ? 'LEMBRETE' : r.nivel;
  var assunto = '[Painel GOF ' + c.OM + '] ' + nivel + ' – vigia das ' + hm;
  var linhas = ['Vigia das ' + hm + ' de ' + agora.slice(8, 10) + '/' + agora.slice(5, 7) + '/' + agora.slice(0, 4) + ' (' + PONTE_TG_VERSAO + ')',
                'Estado: ' + r.estado + (r.detalhe ? ' – ' + r.detalhe : '')];
  if (r.acao) linhas.push('O que fazer: ' + r.acao);
  (lembretes || []).forEach(function (l) { linhas.push('Lembrete: ' + l); });
  linhas.push('Página: ' + (c.SITE_DADOS || '').replace(/dados\.json$/, ''));
  return { assunto: assunto, texto: linhas.join('\n') };
}

/** PURA: conteúdo do batimento gravado na pasta (lido pela montagem e mostrado no rodapé da página). */
function ponteTGBatimento_(c, r, agora) {
  return JSON.stringify({ om: c.OM, versao: PONTE_TG_VERSAO, hora: agora, estado: r.estado, nivel: r.nivel, detalhe: r.detalhe });
}

/** PURA: o que a página publicada diz, para o vigia. */
function ponteTGLerDadosPagina_(texto) {
  var d = JSON.parse(texto), f = {};
  ((d.meta || {}).fontes || []).forEach(function (x) { f[x.nome] = x.data_dado; });
  function dia(x) { var s = String(x || '').slice(0, 10); return /^\d{4}-\d{2}-\d{2}$/.test(s) ? s : ''; }
  Object.keys(f).forEach(function (k) { f[k] = dia(f[k]); });
  return { ok: true, fontes: f, data_portal: dia((d.meta || {}).data_portal), contratos_coleta: dia((d.contratos || {}).data_coleta) };
}

/* ---------- vigia: parte do Apps Script ---------- */

function ponteTGAgora_(data) {
  return Utilities.formatDate(data, PONTE_TG_FUSO, 'yyyy-MM-dd HH:mm');
}

/** E-mails do SERPRO com o prefixo da OM nos últimos 2 dias: [{assunto, data}]. Uma busca só (busca curta). */
function ponteTGMensagens_() {
  var out = [], corte = Date.now() - 48 * 3600 * 1000;
  GmailApp.search('from:' + PONTE_TG_REMETENTE + ' subject:"' + PONTE_TG_CONFIG.PREFIXO + '" newer_than:2d', 0, 60).forEach(function (t) {
    // a conversa pode juntar semanas de relatórios de assunto igual: só as mensagens das últimas 48 h (a lista de IDs
    // vistos cabe na propriedade do script)
    t.getMessages().forEach(function (m) {
      if (m.getDate().getTime() >= corte && m.getSubject().indexOf(PONTE_TG_CONFIG.PREFIXO) === 0) out.push({ id: m.getId(), assunto: m.getSubject(), data: m.getDate(), para: m.getTo() });
    });
  });
  return out;  // [{id, assunto, data, para}]
}

function ponteTGPendente_() {
  var s = PropertiesService.getScriptProperties().getProperty('PONTE_TG_DISPARO');
  return s ? JSON.parse(s) : null;
}

function ponteTGGravarPendente_(p) {
  PropertiesService.getScriptProperties().setProperty('PONTE_TG_DISPARO', JSON.stringify(p));
}

/** Gravou arquivo novo: abre (ou renova) a pendência de disparo da entrega mais nova. */
function ponteTGMarcarPendente_(dias) {
  var entrega = dias[dias.length - 1], p = ponteTGPendente_();
  if (p && p.entrega > entrega) entrega = p.entrega;
  ponteTGGravarPendente_({ entrega: entrega, estado: 'pendente', tentativas: 0 });
}

function ponteTGTentarDisparo_(pend, data) {
  var r = ponteTGDisparar_();
  ponteTGGravarPendente_(ponteTGAposDisparo_(pend, r, ponteTGAgora_(data)));
  return r;
}

function ponteTGNomesPasta_(pasta) {
  var it = pasta.getFiles(), out = [];
  while (it.hasNext()) out.push(it.next().getName());
  return out;
}

/** Grava (ou reescreve no lugar) um arquivo de controle da pasta: vigia_estado.json, chegadas.csv. */
function ponteTGControle_(pasta, nome, conteudo, acrescentar) {
  var it = pasta.getFilesByName(nome);
  if (it.hasNext()) {
    var f = it.next();
    var novo = acrescentar ? f.getBlob().getDataAsString('UTF-8') + conteudo : conteudo;
    if (acrescentar) {  // registro de chegadas: fica com as últimas 3000 linhas
      var ls = novo.split('\n');
      if (ls.length > 3001) novo = ls[0] + '\n' + ls.slice(ls.length - 3000).join('\n');
    }
    f.setContent(novo);
    return;
  }
  pasta.createFile(Utilities.newBlob((acrescentar ? 'tipo;hora;nome;bytes\n' : '') + conteudo, 'text/plain', nome));
}

/** Registro de chegadas: e-mails novos (hora do SERPRO) e arquivos gravados nesta passada. */
function ponteTGRegistrarChegadas_(emails) {
  var agora = ponteTGAgora_(new Date()), linhas = [];
  emails.forEach(function (m) { linhas.push(['email', ponteTGAgora_(m.data), m.assunto.replace(/;/g, ','), ''].join(';')); });
  PONTE_TG_GRAVADOS.forEach(function (g) { linhas.push(['arquivo', agora, g.nome, g.bytes].join(';')); });
  if (linhas.length) ponteTGControle_(ponteTGPasta_(), 'chegadas.csv', linhas.join('\n') + '\n', true);
}

/** Lê o dados.json publicado (SITE_DADOS da configuração). */
function ponteTGLerPagina_() {
  var erro = '';
  for (var i = 0; i < 2; i++) {  // duas tentativas: um soluço da rede não vira alarme
    try {
      var r = UrlFetchApp.fetch(PONTE_TG_CONFIG.SITE_DADOS + '?v=' + Date.now(), { muteHttpExceptions: true, followRedirects: true });
      if (r.getResponseCode() === 200) return ponteTGLerDadosPagina_(r.getContentText('UTF-8'));
      erro = 'HTTP ' + r.getResponseCode();
    } catch (e) {
      erro = String(e);
    }
    if (i === 0) Utilities.sleep(5000);
  }
  return { ok: false, erro: erro };
}

/** PASSADA (acionador de hora em hora). Fora da janela sai na primeira linha. `forcar` (instalação) ignora a janela. */
function ponteTGPassada(forcar) {
  var data = new Date(), agora = ponteTGAgora_(data), hora = Number(agora.slice(11, 13));
  var v = ponteTGVigiaCfg_(typeof PONTE_TG_CONFIG === 'undefined' ? {} : PONTE_TG_CONFIG);
  if (forcar !== true && (hora < v.JANELA[0] || hora > v.JANELA[1])) return 'fora da janela';
  var trava = LockService.getScriptLock();
  if (!trava.tryLock(10000)) return ponteTGLog_('outra passada em curso; nada feito');
  try {
    var ponte = ponteTGPassadaPonte_(data, agora, hora, v);
    return ponteTGVigiar_(data, ponte, false);
  } finally {
    trava.releaseLock();
  }
}

/** Parte da ponte na passada: busca curta, passada completa quando há e-mail novo (ou na hora da passada completa),
 *  disparo quando o lote do dia está completo. Erro aqui vira estado do vigia, nunca derruba a passada. */
function ponteTGPassadaPonte_(data, agora, hora, v) {
  var props = PropertiesService.getScriptProperties(), out = { erro: null, msgs: [], texto: '' };
  try {
    ponteTGTravar_();
    out.msgs = ponteTGMensagens_();
    var vistosTxt = props.getProperty('PONTE_TG_VISTOS');
    var novas = ponteTGNovas_(out.msgs, vistosTxt ? JSON.parse(vistosTxt) : []);
    PONTE_TG_GRAVADOS = [];
    if (vistosTxt === null || novas.length || hora === v.HORA_COMPLETA) {
      var c = ponteTGCompleta_();
      out.texto = c.texto;
      out.erro = ponteTGErroDoTexto_(c.texto);
      if (c.novo) ponteTGMarcarPendente_(c.dias);
      // a marca (IDs já processados) só avança com passada limpa; senão a próxima passada refaz tudo
      if (c.limpo) props.setProperty('PONTE_TG_VISTOS', JSON.stringify(ponteTGVistosApos_(out.msgs)));
    } else {
      out.texto = 'busca curta: nenhum e-mail novo';
    }
    ponteTGRegistrarChegadas_(novas);
    var pend = ponteTGPendente_(), nomes = ponteTGNomesPasta_(ponteTGPasta_());
    if (ponteTGDeveDisparar_(pend, nomes, PONTE_TG_CONFIG, agora.slice(0, 10), hora)) out.texto += ' | ' + ponteTGTentarDisparo_(pend, data);
    else if (pend && pend.estado === 'pendente') out.texto += ' | disparo da entrega ' + pend.entrega + ' aguarda o lote completo';
    out.texto += ponteTGEtiquetaPassada_(out.msgs, agora);
  } catch (e) {
    out.erro = String(e);
    out.travado = /TRAVA DE ISOLAMENTO/.test(out.erro);
  }
  ponteTGLog_('ponte: ' + (out.erro ? 'ERRO ' + out.erro + ' | ' : '') + out.texto);
  return out;
}

/** Parte do vigia: classifica, avisa por e-mail na mudança, grava o batimento. `simulado`: só classifica e devolve. */
function ponteTGVigiar_(data, ponte, simulado, agoraFixo) {
  var agora = agoraFixo || ponteTGAgora_(data), hoje = agora.slice(0, 10);
  // trava de isolamento recusou: nada de pasta (nem ler, nem criar, nem gravar batimento); só o e-mail ao dono
  var pasta = ponte.travado ? null : ponteTGPasta_();
  var gmailHoje = (ponte.msgs || []).filter(function (m) { return ponteTGAgora_(m.data).slice(0, 10) === hoje; })
    .map(function (m) { return { assunto: m.assunto, minutos: ponteTGMinutos_(ponteTGAgora_(m.data), agora) }; });
  var e = { agora: agora, config: PONTE_TG_CONFIG, feriados: PONTE_TG_FERIADOS, nomes: pasta ? ponteTGNomesPasta_(pasta) : [],
            pagina: ponteTGLerPagina_(), gmailHoje: gmailHoje, ponteErro: ponte.erro, disparo: ponteTGPendente_() };
  var r = ponteTGVigiaClassificar_(e);
  if (simulado) return ponteTGLog_('SIMULAÇÃO ' + agora + ': ' + JSON.stringify(r));
  var props = PropertiesService.getScriptProperties();
  var a = ponteTGVigiaAvisar_(props.getProperty('VIGIA_ESTADO'), r, props.getProperty('VIGIA_OK_DIA'), agora, PONTE_TG_FERIADOS, PONTE_TG_CONFIG);
  // batimento primeiro: falha no envio do e-mail não pode deixar a página sem a hora do vigia
  var semPasta = '';
  try {  // falha do Drive não pode calar o e-mail
    if (pasta) ponteTGControle_(pasta, 'vigia_estado.json', ponteTGBatimento_(PONTE_TG_CONFIG, r, agora), false);
  } catch (err) {
    semPasta = '; batimento NÃO gravado (' + err + ')';
  }
  var lembretes = ponteTGLembretes_(hoje), hora = Number(agora.slice(11, 13)), v = ponteTGVigiaCfg_(PONTE_TG_CONFIG);
  var lembrar = lembretes.length && props.getProperty('VIGIA_LEMBRETE_DIA') !== hoje &&
                ponteTGDiaUtil_(hoje, PONTE_TG_FERIADOS) && hora >= v.HORA_LIMITE;
  var tipo = a.tipo || (lembrar ? 'lembrete' : ''), enviado = '';
  if (tipo) {
    try {
      var msg = ponteTGVigiaMensagem_(PONTE_TG_CONFIG, r, tipo, agora, lembrar ? lembretes : []);
      // destinatário dos e-mails do TG (guardado para os dias sem e-mail). Sem a conta do script: ler o endereço dela exige o
      // escopo userinfo.email, que obrigaria nova autorização no editor
      // o guardado vale primeiro; o lido do TG só preenche a propriedade vazia (um e-mail com cópia não desvia o aviso)
      var para = props.getProperty('VIGIA_PARA') || ponteTGDestinatario_(ponte.msgs) || '';
      if (!para) throw new Error('endereço do dono desconhecido (nenhum e-mail do TG nos últimos 2 dias)');
      if (props.getProperty('VIGIA_PARA') !== para) props.setProperty('VIGIA_PARA', para);
      GmailApp.sendEmail(para, msg.assunto, msg.texto);
      if (tipo === 'ok_diario') props.setProperty('VIGIA_OK_DIA', hoje);
      if (lembrar) props.setProperty('VIGIA_LEMBRETE_DIA', hoje);
      enviado = '; e-mail ' + tipo;
    } catch (err) {
      enviado = '; e-mail ' + tipo + ' NÃO enviado (' + err + ')';
      // aviso de mudança perdido: não grava o estado, para a próxima passada tentar de novo
      if (tipo === 'mudanca' || tipo === 'normal') a.gravarEstado = false;
    }
  }
  if (a.gravarEstado) props.setProperty('VIGIA_ESTADO', ponteTGVigiaChave_(r));
  return ponteTGLog_('vigia ' + agora + ': ' + r.estado + (r.detalhe ? ' (' + r.detalhe + ')' : '') + enviado + semPasta);
}

/** Conferência sem efeito (editor): classifica a cadeia real como se fosse a hora dada. Sem e-mail, sem gravar estado,
 *  sem rodar a ponte. Ex.: vigiarSimulado('2026-12-04 07:30'). */
function vigiarSimulado(agora) {
  ponteTGTravar_();
  if (!/^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$/.test(String(agora || ''))) throw new Error("use vigiarSimulado('AAAA-MM-DD HH:mm')");
  return ponteTGVigiar_(new Date(), { erro: null, msgs: ponteTGMensagens_() }, true, agora);
}

/* ============== ALERTA DA TROCA DE ETIQUETA (v1.7; PAINEL GOF DF, LOG-073 e LOG-200) ==============
 * Controle diário pedido pelo titular: por célula UG × UGR × PI × GND (1º dígito da ND), desvio = item 15 (provisão
 * recebida) − item 19 (crédito disponível) − item 23 (empenhado). Quando o desvio de alguma célula MUDA de uma entrega
 * para a seguinte, e-mail ao dono com os três itens de antes e de agora. Só com PONTE_TG_CONFIG.ETIQUETA (opção da OM).
 * Privado: roda no Apps Script e escreve só no Gmail do dono; nada vai para a pasta, o motor ou a página pública.
 * Mudança de desvio nem sempre é empenho com outra etiqueta (anulação e devolução também mexem): por isso os três itens. */

/** PURA: valor do TG em centavos (inteiro). «1.234,56», «-1,00», «(1,00)», vazio ou «-» = 0. */
function ponteTGCentavos_(s) {
  s = String(s === undefined || s === null ? '' : s).replace(/"/g, '').trim();
  if (s === '' || s === '-') return 0;
  var neg = s.charAt(0) === '(' || s.charAt(0) === '-';
  var v = Number(s.replace(/[()\-\s]/g, '').replace(/\./g, '').replace(',', '.'));
  if (isNaN(v)) throw new Error('valor ilegível no CSV da etiqueta: ' + s);
  return (neg ? -1 : 1) * Math.round(v * 100);
}

/** PURA: centavos -> «1.234,56» (com sinal). */
function ponteTGReais_(c) {
  var neg = c < 0, a = Math.abs(c), int = String(Math.floor(a / 100)), dec = String(a % 100);
  return (neg ? '−' : '') + int.replace(/\B(?=(\d{3})+(?!\d))/g, '.') + ',' + (dec.length < 2 ? '0' + dec : dec);
}

/** PURA: separador do CSV (tabulação ou vírgula), pela contagem nas 20 primeiras linhas, como o script do LOG-073. */
function ponteTGSeparador_(texto) {
  var a = String(texto).split('\n').slice(0, 20).join('\n');
  return (a.match(/\t/g) || []).length > (a.match(/,/g) || []).length ? '\t' : ',';
}

function ponteTGSemAcento_(s) {
  return String(s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/"/g, '').trim().toLowerCase();
}

/** PURA: linhas do CSV «Crédito e empenho por UG PI ND e UGR» -> {celulas: {'ug|ugr|pi|gnd': [i15, i19, i23]}, n, erro}.
 *  Colunas pelo CÓDIGO do cabeçalho (regra 9 do projeto), nunca pela posição; cabeçalho fora do esperado = erro. */
function ponteTGEtiquetaCelulas_(linhas, ugs) {
  var col = {}, it = {}, ini = -1;
  // âncora: a linha com «UG Executora»; o cabeçalho é ela e as 2 seguintes (o título do e-mail fica fora da busca)
  for (var h = 0; h < Math.min(linhas.length, 15) && ini < 0; h++) {
    if (linhas[h].some(function (c) { return ponteTGSemAcento_(c) === 'ug executora'; })) ini = h;
  }
  if (ini < 0) return { celulas: {}, n: 0, erro: 'cabeçalho fora do esperado (falta ug)' };
  for (var i = ini; i < Math.min(linhas.length, ini + 3); i++) {
    linhas[i].forEach(function (c, j) {
      var t = ponteTGSemAcento_(c);
      if (t === 'ug executora' && col.ug === undefined) col.ug = j;
      if (t === 'natureza despesa' && col.nd === undefined) col.nd = j;
      if (t === 'pi' && col.pi === undefined) col.pi = j;
      if (/^ug respons.?.?vel$/.test(t) && col.ugr === undefined) col.ugr = j;  // tolera acento perdido na conversão
      if ((t === '15' || t === '19' || t === '23') && it[t] === undefined) it[t] = j;
    });
  }
  var falta = ['ug', 'nd', 'pi', 'ugr'].filter(function (k) { return col[k] === undefined; })
    .concat(['15', '19', '23'].filter(function (k) { return it[k] === undefined; }).map(function (k) { return 'item ' + k; }));
  if (falta.length) return { celulas: {}, n: 0, erro: 'cabeçalho fora do esperado (falta ' + falta.join(', ') + ')' };
  var quer = {}, cel = {}, n = 0, semNd = 0, semUg = 0, valor = {};
  valor[it['15']] = valor[it['19']] = valor[it['23']] = true;
  (ugs || []).forEach(function (u) { quer[String(u)] = true; });
  linhas.slice(ini + 1).forEach(function (r) {  // linha de cabeçalho não tem UG da lista: cai no filtro abaixo
    var ug = String(r[col.ug] || '').replace(/"/g, '').trim();
    if (!ug && [it['15'], it['19'], it['23']].some(function (j) { return /^[-(]?[\d.]+,\d+\)?$/.test(String(r[j] || '').trim()); })) semUg++;  // só linha com valor (não os rótulos do cabeçalho)
    if (!quer[ug]) return;
    // «Total» em qualquer coluna que não seja de valor (rótulo do TG pode cair no nome da UG, do PI ou da UGR)
    if (r.some(function (c, j) { return !valor[j] && /^total/i.test(String(c).trim()); })) return;
    var nd = String(r[col.nd] || '').trim(), gnd = /^\d/.test(nd) ? nd.charAt(0) : '?';
    if (gnd === '?') semNd++;
    var k = [ug, String(r[col.ugr] || '').trim(), String(r[col.pi] || '').trim(), gnd].join('|');
    if (!cel[k]) { cel[k] = [0, 0, 0]; n++; }
    cel[k][0] += ponteTGCentavos_(r[it['15']]);
    cel[k][1] += ponteTGCentavos_(r[it['19']]);
    cel[k][2] += ponteTGCentavos_(r[it['23']]);
  });
  if (!n) return { celulas: {}, n: 0, erro: 'nenhuma linha das UG configuradas' };
  return { celulas: cel, n: n, erro: null, semNd: semNd, semUg: semUg };
}

/** PURA: células cujo desvio (15 − 19 − 23) mudou entre duas entregas, em ordem de chave. Célula ausente vale zero. */
function ponteTGEtiquetaComparar_(antes, agora) {
  var zero = [0, 0, 0], ks = {}, out = [];
  Object.keys(antes || {}).concat(Object.keys(agora || {})).forEach(function (k) { ks[k] = true; });
  Object.keys(ks).sort().forEach(function (k) {
    var a = (antes || {})[k] || zero, b = (agora || {})[k] || zero;
    var da = a[0] - a[1] - a[2], db = b[0] - b[1] - b[2];
    if (da !== db) {
      var p = k.split('|');
      out.push({ chave: k, ug: p[0], ugr: p[1], pi: p[2], gnd: p[3], antes: a.slice(), agora: b.slice(), desvioAntes: da, desvioAgora: db });
    }
  });
  return out;
}

/** PURA: entregas da chave na pasta -> {dias: [CSV, em ordem], semCsv: [dias que só têm a chave em outro formato]}. */
function ponteTGEtiquetaArquivos_(nomes, chave) {
  var re = new RegExp('^(\\d{4}-\\d{2}-\\d{2})_' + chave + '\\.([A-Za-z0-9]+)$'), dias = [], outros = [];
  (nomes || []).forEach(function (n) {
    var m = re.exec(n);
    if (!m) return;
    var lista = m[2].toLowerCase() === 'csv' ? dias : outros;
    if (lista.indexOf(m[1]) < 0) lista.push(m[1]);
  });
  dias.sort();
  return { dias: dias, semCsv: outros.filter(function (d) { return dias.indexOf(d) < 0; }).sort() };
}

/** PURA: pares a conferir, em ordem, desde a última entrega conferida (feito). Nenhuma entrega intermediária é pulada.
 *  -> {pares: [[antes, depois], ...], base: dia que vira base sem comparação (ou null), aviso: texto (ou null)}.
 *  Sem «feito» (1ª vez): compara só as duas mais recentes. «feito» fora da pasta (apagado pela limpeza): parte da entrega
 *  mais nova anterior a ele, com aviso. */
function ponteTGEtiquetaPares_(dias, feito) {
  var out = { pares: [], base: null, aviso: null };
  if (!dias.length) return out;
  var novos = dias.filter(function (d) { return !feito || d > feito; });
  if (!novos.length) return out;
  var antes = !feito ? null : dias.filter(function (d) { return d <= feito; }).pop() || null;
  if (!feito) {
    if (dias.length === 1) { out.base = dias[0]; return out; }
    antes = dias[dias.length - 2]; novos = [dias[dias.length - 1]];
  } else if (!antes) {
    out.base = antes = novos.shift();
    out.aviso = 'a entrega conferida por último (' + feito + ') saiu da pasta; ' + out.base + ' virou base sem comparação';
  } else if (antes !== feito) {
    out.aviso = 'a entrega conferida por último (' + feito + ') saiu da pasta; comparado a partir de ' + antes;
  }
  novos.forEach(function (d) { if (antes) out.pares.push([antes, d]); antes = d; });
  return out;
}

/** PURA: assunto e corpo do e-mail do alerta. */
function ponteTGEtiquetaMensagem_(c, anterior, atual, mud) {
  var br = function (iso) { return iso.slice(8, 10) + '/' + iso.slice(5, 7); };
  var dA = ponteTGDataDoDado_(anterior), dB = ponteTGDataDoDado_(atual), MAX = 40;
  var assunto = '[Painel GOF ' + c.OM + '] ALERTA – troca de etiqueta: ' + mud.length + ' célula(s) mudaram (dados até ' + br(dB) + ')';
  var t = ['Alerta da troca de etiqueta (' + PONTE_TG_VERSAO + '). Entrega de ' + br(atual) + ' (dados até ' + br(dB) +
           ') comparada com a de ' + br(anterior) + ' (dados até ' + br(dA) + ').',
           'Por célula UG × UGR × PI × GND: desvio = item 15 (provisão recebida) − item 19 (crédito disponível) − item 23 (empenhado).',
           'Positivo: crédito saiu da célula sem empenho nela. Negativo: empenho na célula sem crédito dela. Leia os três itens antes de',
           'concluir: anulação de empenho e devolução de crédito também mudam o desvio, e nem sempre é empenho com outra etiqueta.', ''];
  mud.slice(0, MAX).forEach(function (x) {
    var dp = /(DIAR|PASS)$/.test(x.pi) ? ' (diárias/passagens)' : '';
    t.push('UG ' + x.ug + ' · UGR ' + x.ugr + ' · PI ' + x.pi + dp + ' · GND ' + x.gnd);
    t.push('  desvio: ' + ponteTGReais_(x.desvioAntes) + ' → ' + ponteTGReais_(x.desvioAgora) + ' (variação ' + ponteTGReais_(x.desvioAgora - x.desvioAntes) + ')');
    ['item 15 provisão recebida', 'item 19 crédito disponível', 'item 23 empenhado'].forEach(function (nome, i) {
      var mudou = x.antes[i] !== x.agora[i];
      t.push('  ' + nome + ': ' + ponteTGReais_(x.antes[i]) + ' → ' + ponteTGReais_(x.agora[i]) + (mudou ? '  (mudou)' : '  (igual)'));
    });
  });
  if (mud.length > MAX) t.push('', '… e mais ' + (mud.length - MAX) + ' célula(s); ver o CSV da entrega na pasta da ponte.');
  t.push('', 'Próximo passo (no PC, com o token A3): localizar as NE no TG, «Empenho por NE com UGR e NC de origem (v1.0)», pela célula alterada.');
  return { assunto: assunto, texto: t.join('\n') };
}

/** Passo da passada: confere, em ordem, cada entrega ainda não conferida contra a anterior (nenhuma é pulada, mesmo que
 *  duas cheguem entre passadas bem-sucedidas); e-mail só se mudou. Falha não derruba a ponte: vira texto do log e um e-mail
 *  de falha por dia. Estado: ETIQUETA_DIA (última entrega conferida, avança par a par, só depois do e-mail do par). */
function ponteTGEtiquetaPassada_(msgs, agora) {
  var e = PONTE_TG_CONFIG.ETIQUETA;
  if (!e) return '';
  var props = PropertiesService.getScriptProperties();
  try {
    var pasta = ponteTGPasta_(), a = ponteTGEtiquetaArquivos_(ponteTGNomesPasta_(pasta), e.CHAVE);
    var feito = props.getProperty('ETIQUETA_DIA');
    var avisos = [], log = [];
    var semCsv = a.semCsv.filter(function (d) { return !feito || d > feito; });
    // dia que veio em outro formato não trava as seguintes: a próxima entrega em CSV é comparada com a anterior em CSV
    if (semCsv.length) avisos.push('entrega de ' + semCsv.join(', ') + ' sem CSV (outro formato): pulada; conferir à mão');
    if (!a.dias.length) return ' | etiqueta: sem entrega na pasta' + (avisos.length ? ' (AVISO ' + avisos.join('; ') + ')' : '');
    var p = ponteTGEtiquetaPares_(a.dias, feito);
    if (p.aviso) avisos.push(p.aviso);
    if (p.base) { props.setProperty('ETIQUETA_DIA', p.base); log.push(p.base + ' é a base'); }
    var ler = function (dia) {
      var t = pasta.getFilesByName(dia + '_' + e.CHAVE + '.csv').next().getBlob().getDataAsString('UTF-8');
      var r = ponteTGEtiquetaCelulas_(Utilities.parseCsv(t, ponteTGSeparador_(t)), e.UGS);
      if (r.erro) throw new Error(dia + ': ' + r.erro);
      return r;
    };
    var para = function () {
      var x = props.getProperty('VIGIA_PARA') || ponteTGDestinatario_(msgs) || '';
      if (!x) throw new Error('endereço do dono desconhecido');
      return x;
    };
    var seq = p.pares.length ? [p.pares[0][0]].concat(p.pares.map(function (q) { return q[1]; })) : [];
    var ant = seq.length ? { dia: seq[0], r: ler(seq[0]) } : null, enviados = 0;
    seq.slice(1).forEach(function (dia, k, resto) {
      var y;
      try { y = ler(dia); } catch (errDia) {
        // entrega ilegível: a última segura a conferência (tenta de novo, e-mail de falha por dia); as do meio são puladas
        if (k === resto.length - 1) throw errDia;
        avisos.push('entrega ilegível pulada (' + errDia.message + '); a seguinte foi comparada com ' + ant.dia);
        return;
      }
      var mud = ponteTGEtiquetaComparar_(ant.r.celulas, y.celulas);
      if (mud.length) {
        var msg = ponteTGEtiquetaMensagem_(PONTE_TG_CONFIG, ant.dia, dia, mud);
        if (avisos.length && !enviados) msg.texto = 'ATENÇÃO: ' + avisos.join('; ') + '.\n\n' + msg.texto;
        GmailApp.sendEmail(para(), msg.assunto, msg.texto);
        enviados++;
      }
      props.setProperty('ETIQUETA_DIA', dia);  // só depois do e-mail do par: falha no envio refaz deste par em diante
      var extra = (y.semNd ? '; ' + y.semNd + ' linha(s) sem ND' : '') + (y.semUg ? '; ' + y.semUg + ' linha(s) sem UG' : '');
      log.push(dia + ' × ' + ant.dia + ': ' + (mud.length ? 'ALERTA, ' + mud.length + ' célula(s), e-mail enviado' : 'sem mudança (' + y.n + ' células)') + extra);
      ant = { dia: dia, r: y };
    });
    if (avisos.length) {
      log.unshift('AVISO ' + avisos.join('; '));
      // aviso que não saiu junto de um alerta vai num e-mail próprio, uma vez por texto (não repete a cada passada)
      var txt = avisos.join('; ');
      if (!enviados && props.getProperty('ETIQUETA_AVISADO') !== txt) {
        GmailApp.sendEmail(para(), '[Painel GOF ' + PONTE_TG_CONFIG.OM + '] AVISO – alerta da troca de etiqueta',
                           'Alerta da troca de etiqueta (' + PONTE_TG_VERSAO + '): ' + txt + '.\nA conferência segue nas próximas entregas.');
      }
      props.setProperty('ETIQUETA_AVISADO', txt);
    }
    if (!log.length) return ' | etiqueta: ' + a.dias[a.dias.length - 1] + ' já conferida';
    return ' | etiqueta: ' + log.join('; ');
  } catch (err) {
    var hoje = String(agora).slice(0, 10), aviso = '';
    if (props.getProperty('ETIQUETA_ERRO_DIA') !== hoje) {
      try {
        var para2 = props.getProperty('VIGIA_PARA') || ponteTGDestinatario_(msgs) || '';
        if (para2) {
          GmailApp.sendEmail(para2, '[Painel GOF ' + PONTE_TG_CONFIG.OM + '] FALHA – alerta da troca de etiqueta',
                             'O alerta da troca de etiqueta não rodou (' + PONTE_TG_VERSAO + '): ' + err +
                             '\nA ponte segue normal; a conferência da etiqueta tenta de novo na próxima passada.');
          props.setProperty('ETIQUETA_ERRO_DIA', hoje);
          aviso = '; e-mail de falha enviado';
        }
      } catch (e2) { aviso = '; e-mail de falha NÃO enviado (' + e2 + ')'; }
    }
    return ' | etiqueta: ERRO ' + err + aviso;
  }
}
