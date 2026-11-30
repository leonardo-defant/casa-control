// Folha de prévia: N quadros de cada cena, em tempos escolhidos (frações da duração), salvos como PNG reduzidos.
// Uso: node previa_folha.js <plano.json> <dados.json> <pasta_saida> <telas.html> [--cenas 0,3] [--fracoes 0.2,0.5,0.8,0.98]
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
(async () => {
  const [planoArq, dadosArq, saida, telas] = process.argv.slice(2, 6);
  const iC = process.argv.indexOf('--cenas'), iF = process.argv.indexOf('--fracoes');
  const plano = JSON.parse(fs.readFileSync(planoArq, 'utf8')), dados = JSON.parse(fs.readFileSync(dadosArq, 'utf8'));
  const quais = iC > 0 ? process.argv[iC + 1].split(',').map(Number) : plano.cenas.map((_, i) => i);
  const fr = iF > 0 ? process.argv[iF + 1].split(',').map(Number) : [0.25, 0.5, 0.75, 0.97];
  fs.mkdirSync(saida, { recursive: true });
  const nav = await chromium.launch();
  const pag = await nav.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  const erros = []; pag.on('pageerror', e => erros.push(String(e)));
  await pag.goto('file://' + path.resolve(__dirname, telas));
  await pag.evaluate(([d, p]) => { window.DADOS = d; window.PLANO = p; }, [dados, plano]);
  await pag.evaluate(() => document.fonts.ready);
  for (const i of quais) {
    const c = plano.cenas[i];
    for (const f of fr) {
      const t = Math.min(c.duracao - 0.02, c.duracao * f);
      try { await pag.evaluate(([i, t]) => window.desenhar(i, t), [i, t]); } catch (e) { erros.push(`cena ${i} t=${t.toFixed(1)}: ${e}`); }
      await pag.screenshot({ path: path.join(saida, `c${String(i).padStart(2, '0')}_${c.tipo}_${String(Math.round(f * 100)).padStart(3, '0')}.png`) });
    }
  }
  await nav.close();
  if (erros.length) { console.log('ERROS:', [...new Set(erros)].slice(0, 8).join('\n')); process.exit(2); }
  console.log('ok', quais.length, 'cenas');
})().catch(e => { console.error(e); process.exit(1); });
