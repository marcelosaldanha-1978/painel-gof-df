/**
 * PonteTG.gs (v1.4, 02dez2026: a máscara só troca CPF com DV válido (o resto do texto vem igual ao TG); objeto das NE de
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
 * Origem: PonteTG_DF v0.9 (26nov2026) da DF e PonteTG v1.2 (01dez2026) da BaApLog, unificadas. Diferenças de fundo:
 *   - o favorecido da Emissão sai pelo NOME do cabeçalho («NE CCor - Favorecido» e a coluna companheira sem rótulo,
 *     que traz o CPF/CNPJ), não mais pela posição (slice(0,3)+slice(5)); sem a coluna, nada é gravado (P-090);
 *   - o corte pelo cabeçalho leva também as colunas companheiras (cabeçalho vazio logo à direita do rótulo de pessoa);
 *   - o leiaute da Emissão sem pessoa é conferido antes de gravar (UG, nome, NE, dia e as 7 contas na ordem do motor);
 *   - REGRA do favorecido: os dados seguem como vêm do TG, só com o CPF mascarado (***.ddd.ddd-**, padrão do Portal da
 *     Transparência; decisão do usuário, 01/12/2026: o painel é ferramenta de gestão de quem o opera). É o modo
 *     «mascarar», que vale sem o campo FAVORECIDO; «cortar» (sai de tudo) é exceção declarada, com MOTIVO_CORTAR;
 *     na Emissão, com «mascarar», o favorecido vai num arquivo à parte porque o motor lê o par no leiaute de 11 colunas;
 *   - trava de isolamento genérica: a configuração declara as outras OM da mesma conta Google, e a ponte recusa
 *     rodar se pasta, prefixo, repositório ou conta de serviço colidirem; todo assunto tem o prefixo da OM e versão fixa.
 *
 * Cadeia:  assinaturas do Tesouro Gerencial (e-mail do SERPRO, ~03h)
 *       -> ponteTG() (acionador diário 06h e 11h, nesta conta Google)
 *       -> pasta PRIVADA do Drive (PONTE_TG_CONFIG.PASTA), compartilhada SÓ com a conta de serviço de leitura do painel:
 *            <AAAA-MM-DD>_emissao_sem_pessoa.tsv    (favorecido REMOVIDO aqui, antes de gravar)
 *            <AAAA-MM-DD>_info_complementar.tsv     (CPF mascarado no texto livre do «Item Informação»)
 *            <AAAA-MM-DD>_favorecido_por_ne.tsv     (só com FAVORECIDO = 'mascarar'; CPF mascarado)
 *            <AAAA-MM-DD>_<chave>.csv|.zip          (crédito e régua: CSV com CPF mascarado; ZIP como veio)
 *            <AAAA-MM-DD>_rpnp_por_ne.csv           (com «mascarar»: como veio do TG, só com o CPF mascarado; com «cortar»: sem favorecido)
 *            <AAAA-MM-DD>_a_liquidar_natureza.csv   (idem; com «cortar», sem a coluna nada é gravado, salvo DISPENSA_CORTE)
 *       -> workflow «Montagem e publicação» do repositório da OM (disparo por evento «csv-chegou» e agenda).
 * <AAAA-MM-DD> = dia da ENTREGA do e-mail (dados até o dia útil anterior). Idempotente: arquivo já gravado = nada a fazer.
 *
 * Instalação (UMA vez por OM): colar este arquivo e o PonteTG_config.gs da OM num projeto do Apps Script PRÓPRIO,
 * executar ponteTGTestarTrava() e depois ponteTGInstalar() no editor (autorizar leitura do Gmail e do Drive).
 * As funções marcadas PURA não usam serviço do Google e são testadas no CI (tests/test_ponte_padrao.py).
 */

var PONTE_TG_VERSAO = 'PonteTG v1.4 (02dez2026)';
var PONTE_TG_REMETENTE = 'naoresponda@serpro.gov.br';
var PONTE_TG_FUSO = 'America/Sao_Paulo';
/** Rótulos de pessoa no cabeçalho do TG. Igual ao RE_PESSOA do motor (gof_rp_por_ano.py). */
var PONTE_TG_RE_PESSOA = /favorecido|credor|\bcpf\b|\bcnpj\b|raz[aã]o social/i;
/** Handlers de versões anteriores, removidos na instalação (a DF usava v2PonteTGDF; a BaApLog, v2PonteTG). */
var PONTE_TG_HANDLERS_ANTIGOS = ['v2PonteTGDF', 'v2PonteTG'];
/** Leiaute da Emissão SEM pessoa que o motor lê (gof_ponte_tg.agregar_emissao): 11 colunas. */
var PONTE_TG_EMISSAO_CONTAS = ['522920101', '522920102', '522920104', '622920101', '622920102', '622920103', '622920104'];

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

/** PURA: índice da 1ª linha de cabeçalho (a que tem ao menos 2 contas contábeis de 9 dígitos); -1 se não houver. */
function ponteTGCabecalho_(linhas) {
  for (var i = 0; i < linhas.length; i++) {
    var n = linhas[i].filter(function (c) { return /^\s*"?\d{9}"?\s*$/.test(String(c)); }).length;
    if (n >= 2) return i;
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
 *  semPessoa: leiaute de 11 colunas do motor (UG, nome da UG, NE, dia, 3 contas 5229, 4 contas 6229), conferido aqui.
 *  favorecidos: [[NE, favorecido, documento]] com CPF mascarado, só com modo 'mascarar' (senão null). */
function ponteTGEmissao_(linhas, modo) {
  var r = ponteTGCortarPessoa_(linhas), h = r.cabecalho;
  if (!r.cortadas.length) throw new Error('Emissão: coluna do favorecido não encontrada no cabeçalho; nada gravado');
  var cab = r.linhas[h].map(function (c) { return String(c).trim(); });
  var esperado = ['UG Executora', '', 'NE CCor', ''].concat(PONTE_TG_EMISSAO_CONTAS);
  var achado = cab.slice(0, 3).concat(['']).concat(cab.slice(4));
  // a coluna 3 (dia) tem rótulo «Conta Contábil» na 1ª linha do cabeçalho e «NE - Dia Emissão» na 3ª: não se confere
  if (cab.length !== 11 || JSON.stringify(achado) !== JSON.stringify(esperado)) {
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
  if (!!vistas.emissao !== !!vistas.info) m.push('emissão e informação complementar andam juntas (par do B1)');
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
  pasta.createFile(Utilities.newBlob(conteudo, tipoMime, nome));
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
  var minimo = PONTE_TG_CONFIG.MIN_NE || 100;
  if (r.nNe < minimo || linhasInf.length < minimo) return ponteTGLog_('anexos de ' + dEm + ' pequenos demais (NE ' + r.nNe + ', linhas ' + linhasInf.length + '); nada gravado');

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
    pasta.createFile(u.anexo.copyBlob().setName(nome));
    return s.chave + ': gravado ' + dia + ' (ZIP como veio, sem máscara)';
  }
  pasta.createFile(Utilities.newBlob(ponteTGCopiarTexto_(ponteTGTexto_(u.anexo)), 'text/csv', nome).setName(nome));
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
  pasta.createFile(Utilities.newBlob(ponteTGTsv_(linhas), 'text/tab-separated-values', nome).setName(nome));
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
  pasta.createFile(Utilities.newBlob(ponteTGTsv_(r.linhas), 'text/csv', nome).setName(nome));
  return s.chave + ': gravado ' + dia + ' (' + r.descricao + ')';
}

/** Execução diária. Se gravou algo novo, aciona a montagem. */
function ponteTG() {
  ponteTGTravar_();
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
  var novo = r1.indexOf('gravado o par') === 0 || r2.indexOf(': gravado ') >= 0;
  var r3 = novo ? ponteTGDisparar_() : 'montagem: nada novo, sem disparo';
  return ponteTGLog_(r1 + ' | ' + r2 + ' | ' + r3);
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

/** Instala (idempotente): trava, pasta e compartilhamento, acionadores 06h e 11h (removendo os de versões
 *  anteriores, que chamavam funções que não existem mais); roda uma vez. */
function ponteTGInstalar() {
  ponteTGTravar_();
  ponteTGPasta_();
  var nomes = ['ponteTG'].concat(PONTE_TG_HANDLERS_ANTIGOS);
  ScriptApp.getProjectTriggers().forEach(function (t) {
    if (nomes.indexOf(t.getHandlerFunction()) >= 0) ScriptApp.deleteTrigger(t);
  });
  ScriptApp.newTrigger('ponteTG').timeBased().everyDays(1).atHour(6).inTimezone(PONTE_TG_FUSO).create();
  ScriptApp.newTrigger('ponteTG').timeBased().everyDays(1).atHour(11).inTimezone(PONTE_TG_FUSO).create();
  return ponteTG();
}

/** Teste manual da trava (executar no editor antes de instalar). */
function ponteTGTestarTrava() {
  return ponteTGLog_(ponteTGConferir_() || 'isolamento ok (' + PONTE_TG_VERSAO + ')');
}

/** Teste manual do disparo (executar no editor depois de colar o token). */
function ponteTGTestarDisparo() {
  ponteTGTravar_();
  return ponteTGLog_(ponteTGDisparar_());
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
