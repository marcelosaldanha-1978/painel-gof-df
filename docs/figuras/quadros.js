// node quadros.js <saida> <tempos|-> <svg...>
// Cada SVG vai dentro de <img> numa página a 1x. Quadros em tempo real (s) e três estáticos:
//   _rm   : sem movimento (cópia com o @media trocado: o bloco de animação não se aplica), fonte do sistema
//   _dv   : sem movimento e com a fonte trocada pela DejaVu Sans (a mais larga do Linux), para achar texto vazando
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
(async () => {
  const [,, saida, ts, ...svgs] = process.argv;
  fs.mkdirSync(saida, { recursive: true });
  const tmp = path.join(saida, '_src'); fs.mkdirSync(tmp, { recursive: true });
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 1240, height: 1000 }, deviceScaleFactor: 1 });
  const pagina = async (src) => {
    const nome = path.basename(src, '.svg');
    const html = path.join(tmp, nome + '_' + Math.random().toString(36).slice(2) + '.html');
    fs.writeFileSync(html, `<html><body style="margin:0;background:#888"><img id="i" src="file://${path.resolve(src)}"></body></html>`);
    const pg = await ctx.newPage(); await pg.goto('file://' + path.resolve(html)); await pg.waitForSelector('#i');
    await pg.waitForFunction(() => document.getElementById('i').complete);
    return pg;
  };
  // estáticos
  for (const s of svgs) {
    const nome = path.basename(s, '.svg');
    let t = fs.readFileSync(s, 'utf8').replace('prefers-reduced-motion:no-preference', 'prefers-reduced-motion:reduce');
    const rm = path.join(tmp, nome + '_rm.svg'); fs.writeFileSync(rm, t);
    const dv = path.join(tmp, nome + '_dv.svg');
    fs.writeFileSync(dv, t.replace(/\.f\{font-family:[^}]*\}/, '.f{font-family:"DejaVu Sans"}'));
    for (const [arq, suf] of [[rm, '_rm'], [dv, '_dv']]) {
      const pg = await pagina(arq); await pg.waitForTimeout(150);
      await (await pg.$('#i')).screenshot({ path: path.join(saida, nome + suf + '.png') }); await pg.close();
    }
  }
  if (ts !== '-') {
    const pgs = [];
    for (const s of svgs) pgs.push([path.basename(s, '.svg'), await pagina(s)]);
    const t0 = Date.now();
    for (const t of ts.split(',').map(Number)) {
      const falta = t * 1000 - (Date.now() - t0); if (falta > 0) await new Promise(r => setTimeout(r, falta));
      await Promise.all(pgs.map(async ([n, pg]) => (await pg.$('#i')).screenshot({ path: path.join(saida, `${n}_${String(t).padStart(2, '0')}.png`) })));
    }
  }
  await b.close();
})();
