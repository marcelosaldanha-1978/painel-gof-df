#!/usr/bin/env node
/**
 * Roda as funções PURAS de ponte/PonteTG.gs fora do Apps Script (Node, sem dependências), para o CI e a conferência local.
 * Uso:
 *   node rodar.js config  <config.gs>                          -> JSON {problemas, config}
 *   node rodar.js emissao <csv> <cortar|mascarar> <pasta_saida> -> grava emissao_sem_pessoa.tsv (+ favorecido_por_ne.tsv)
 *   node rodar.js pessoa  <csv> <chave> <cortar|mascarar> <arquivo_saida> [dispensa]
 *   node rodar.js chamar  <config.gs> <função pura> '<args JSON>'  -> JSON ("$CONFIG" e "$FERIADOS" viram os da ponte)
 * O CSV pode vir em UTF-16 (assinatura do TG) ou Latin-1 (exportação manual), como em ponteTGTexto_.
 * `parseCsv` imita Utilities.parseCsv: aspas duplas, aspas dobradas, quebra de linha dentro de aspas, LF ou CRLF.
 */
'use strict';
const fs = require('fs');
const path = require('path');
const vm = require('vm');

const GS = path.join(__dirname, '..', 'PonteTG.gs');

function carregar(configGs) {
  const ctx = { Logger: { log: () => {} } };
  vm.createContext(ctx);
  vm.runInContext(fs.readFileSync(GS, 'utf8'), ctx, { filename: 'PonteTG.gs' });
  if (configGs) vm.runInContext(fs.readFileSync(configGs, 'utf8'), ctx, { filename: path.basename(configGs) });
  return ctx;
}

function texto(arquivo) {
  const b = fs.readFileSync(arquivo);
  if (b.length >= 2 && b[0] === 0xff && b[1] === 0xfe) return b.slice(2).toString('utf16le');
  if (b.length >= 2 && b[0] === 0xfe && b[1] === 0xff) {
    const c = Buffer.from(b.slice(2));
    c.swap16();
    return c.toString('utf16le');
  }
  if (b.length >= 3 && b[0] === 0xef && b[1] === 0xbb && b[2] === 0xbf) return b.slice(3).toString('utf8');
  try { return new TextDecoder('utf-8', { fatal: true }).decode(b); } catch (e) { return b.toString('latin1'); }  // como ponteTGTexto_ v1.3
}

function parseCsv(t, sep) {
  const linhas = [];
  let linha = [], campo = '', aspas = false, i = 0;
  while (i < t.length) {
    const ch = t[i];
    if (aspas) {
      if (ch === '"') {
        if (t[i + 1] === '"') { campo += '"'; i += 2; continue; }
        aspas = false; i++; continue;
      }
      campo += ch; i++; continue;
    }
    if (ch === '"') { aspas = true; i++; continue; }
    if (ch === sep) { linha.push(campo); campo = ''; i++; continue; }
    if (ch === '\r' && t[i + 1] === '\n') { i++; continue; }
    if (ch === '\n') { linha.push(campo); linhas.push(linha); linha = []; campo = ''; i++; continue; }
    campo += ch; i++;
  }
  if (campo !== '' || linha.length) { linha.push(campo); linhas.push(linha); }
  return linhas;
}

function main(argv) {
  const op = argv[0];
  if (op === 'config') {
    const ctx = carregar(argv[1]);
    const c = vm.runInContext('PONTE_TG_CONFIG', ctx);
    const problemas = vm.runInContext('ponteTGConferirConfig_(PONTE_TG_CONFIG)', ctx);
    process.stdout.write(JSON.stringify({ problemas: Array.from(problemas), config: JSON.parse(JSON.stringify(c)) }));
    return;
  }
  if (op === 'chamar') {  // node rodar.js chamar <config.gs> <função PURA> '<args em JSON>' -> JSON do resultado (v1.5, vigia)
    const ctx = carregar(argv[1]);
    const a = argv[3] || '[]';
    ctx.__args = JSON.parse(a.charAt(0) === '@' ? fs.readFileSync(a.slice(1), 'utf8') : a);  // @arquivo: argumentos longos
    ctx.__fn = argv[2];
    if (!/^ponteTG[A-Za-z]+_$/.test(ctx.__fn)) throw new Error('só função pura ponteTG…_');
    const r = vm.runInContext('this[__fn].apply(null, __args.map(function (a) { return a === "$CONFIG" ? PONTE_TG_CONFIG : a === "$FERIADOS" ? PONTE_TG_FERIADOS : a; }))', ctx);
    process.stdout.write(JSON.stringify(r === undefined ? null : r));
    return;
  }
  const ctx = carregar(null);
  if (op === 'copiar') {
    const saida = vm.runInContext('ponteTGCopiarTexto_', ctx)(texto(argv[1]));
    fs.writeFileSync(argv[2], saida, 'utf8');
    process.stdout.write(JSON.stringify({ caracteres: saida.length }));
    return;
  }
  if (op === 'info') {
    ctx.__linhas = parseCsv(texto(argv[1]), ',');
    const linhas = vm.runInContext('ponteTGInfo_(__linhas)', ctx);
    fs.writeFileSync(argv[2], ctx.ponteTGTsv_(linhas), 'utf8');
    process.stdout.write(JSON.stringify({ linhas: linhas.length }));
    return;
  }
  ctx.__linhas = parseCsv(texto(argv[1]), '\t');
  if (op === 'emissao') {
    ctx.__modo = argv[2];
    const r = vm.runInContext('ponteTGEmissao_(__linhas, __modo)', ctx);
    fs.mkdirSync(argv[3], { recursive: true });
    fs.writeFileSync(path.join(argv[3], 'emissao_sem_pessoa.tsv'), ctx.ponteTGTsv_(r.semPessoa), 'utf8');
    if (r.favorecidos) fs.writeFileSync(path.join(argv[3], 'favorecido_por_ne.tsv'), ctx.ponteTGTsv_(r.favorecidos), 'utf8');
    process.stdout.write(JSON.stringify({ nNe: r.nNe, cortadas: Array.from(r.cortadas), favorecidos: r.favorecidos ? r.favorecidos.length : null }));
    return;
  }
  if (op === 'pessoa') {
    ctx.__chave = argv[2];
    ctx.__modo = argv[3];
    ctx.__dispensa = argv[5] === 'dispensa';
    const r = vm.runInContext('ponteTGComPessoa_(__linhas, PONTE_TG_TIPOS[__chave], __modo, __dispensa)', ctx);
    fs.writeFileSync(argv[4], ctx.ponteTGTsv_(r.linhas), 'utf8');
    process.stdout.write(JSON.stringify({ linhas: r.linhas.length, cortadas: Array.from(r.cortadas), descricao: r.descricao }));
    return;
  }
  throw new Error('operação desconhecida: ' + op);
}

module.exports = { carregar, texto, parseCsv };

if (require.main === module) {
  try {
    main(process.argv.slice(2));
  } catch (e) {
    process.stderr.write(String(e && e.message || e) + '\n');
    process.exit(2);
  }
}
