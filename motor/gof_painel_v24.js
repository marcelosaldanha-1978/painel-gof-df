// ---------- blocos do encerramento (config «blocos»), injetados por render_html
// Restos a pagar por ano de inscrição (rp_por_ano) e contratos vigentes (contratos). Favorecido e NE só quando o
// config da OM permite (dados_pessoais.favorecido); sem isso, os dados não trazem esses campos e nada aparece.
(function(){var nv=document.getElementById("nav"),mainEl=document.querySelector("main");
function rspHTML(k){var L=k.responsaveis;if(!L)return '';
 return '<span class="rsp">'+L.map(function(x){return '<span class="rl"><i>'+esc(x.papel)+'</i> · '+(x.nome?esc(x.nome):'<b class="nc '+(x.falta==='red'?'red':'grey')+'">'+esc(x.motivo||'não cadastrado')+'</b>')+(x.subst&&x.subst.length?' <i>(subst. '+x.subst.map(esc).join(', ')+')</i>':'')+(x.bi?'<em>'+esc(x.bi)+'</em>':'')+'</span>';}).join('')+'</span>';}
// Lei, natureza, termo vigente, tempo de vigência e limite legal (30/11/2026). Quatro linhas fixas em todo contrato;
// o limite fica vermelho/laranja quando, ao fim do termo, só resta a excepcional ou contratação nova.
function vigHTML(k){var V=k.vigencia;if(!V)return '';var como=V.lei_como?'<em>'+esc(V.lei_como)+'</em>':'';
 var lim=V.limite?'<span class="rl"><i>Limite</i> · <b class="lim '+(V.cor||'')+'">'+esc(V.limite)+'</b>'+(V.situacao?'<em class="'+(V.acao?V.cor:'')+'">'+esc(V.situacao.charAt(0).toUpperCase()+V.situacao.slice(1))+'</em>':'')+(V.base?'<em>'+esc(V.base)+'</em>':'')+'</span>':'';
 return '<span class="rsp vig"><span class="rl"><i>Lei</i> · '+esc(V.lei.replace(/^Lei /,''))+(V.natureza?' · '+esc(V.natureza):'')+como+'</span>'+(V.alerta?'<span class="sf">'+esc(V.alerta)+'</span>':'')
 +'<span class="rl"><i>Termo vigente</i> · '+esc(V.termo.charAt(0).toUpperCase()+V.termo.slice(1))+'</span>'
 +'<span class="rl"><i>Vigência</i> · desde '+esc(V.inicio)+' · '+n(V.meses_corridos)+' de '+n(V.meses_total)+' meses</span>'+lim
 +(V.conferir?'<em class="cf">Conferir: '+esc(/^[A-ZÀ-Ú][a-zà-ú]/.test(V.conferir)?V.conferir.charAt(0).toLowerCase()+V.conferir.slice(1):V.conferir)+'</em>':'')+'</span>';}
function sec(id,tid){var s=document.createElement("section");s.id=id;s.setAttribute("aria-labelledby",tid);mainEl.appendChild(s);return s;}
// Número curto da NE: UG…AANE000000; os 2 dígitos do ano distinguem NE de mesmo número (decisão do usuário, 02/12/2026).
// Lista de NE recolhida, padrão Apple (02/12/2026): uma linha por NE, do maior saldo a liquidar para o menor; um toque
// (ou Enter/Espaço) abre o detalhe, uma NE aberta por vez. <button aria-expanded aria-controls>; o detalhe só é montado
// na 1ª abertura (549 NE não pesam no carregamento). rp = restos a pagar (inscrito, cancelado, bloqueado; sem dia de emissão).
var LD={},nLD=0;
function neCurta(ne){ne=String(ne||'');return ne.length>14?ne.slice(0,6)+'\u2026'+ne.slice(-10):ne;}
function listaDisc(L,rp){var id='ld'+(++nLD),R=L.slice().sort(function(a,b){return (b.a_liquidar||0)-(a.a_liquidar||0)||(a.ne<b.ne?-1:1);});LD[id]={L:R,rp:rp};
 return '<div class="nel" id="'+id+'">'+R.map(function(x,i){var p=id+'-'+i,cor=rp?'':(x.dias>90?'red':(x.dias>60?'orange':'')),meta=rp?'inscrito em '+esc(x.ano):n(x.dias)+'\u00a0dias';
  return '<div class="ner"><button type="button" class="neb" id="'+p+'b" aria-expanded="false" aria-controls="'+p+'"><span class="nen">'+esc(neCurta(x.ne))+'</span><span class="neo">'+esc(NOME[x.omds]||x.omds)+'</span><span class="nef">'+esc(x.favorecido||'')+'</span><span class="ned '+cor+'">'+meta+'</span><span class="nev">'+rs(x.a_liquidar)+'</span><svg class="nec" viewBox="0 0 12 12" aria-hidden="true" focusable="false"><path d="M4.5 2.5 8 6l-3.5 3.5" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg></button><div class="nep" id="'+p+'" role="region" aria-labelledby="'+p+'b"><div class="nei"></div></div></div>';}).join('')+'</div>';}
function neDet(x,rp){function li(k,v){return v==null||v===''?'':'<div class="ndr"><dt>'+k+'</dt><dd>'+v+'</dd></div>';}
 function vv(v){return v==null?null:rs(v);}
 var din=rp?[li('Inscrito em',esc(x.ano)),li('Inscrito + reinscrito',vv(x.inscrito)),li('Liquidado',vv(x.liquidado)),li('Cancelado',vv(x.cancelado)),li('Bloqueado',vv(x.bloqueado))]
  :[li('Emissão',esc(x.dia)),li('Dias desde a emissão','<span class="'+(x.dias>90?'red':(x.dias>60?'orange':''))+'">'+n(x.dias)+'</span>'),li('Empenhado',rs((x.a_liquidar||0)+(x.liquidado||0))),li('Liquidado',rs(x.liquidado))];
 return '<div class="ndb"><p class="nob">'+(x.objeto?esc(x.objeto):'<i>objeto não disponível</i>')+'</p><dl class="ndl">'+li('NE',esc(x.ne))+li('OMDS · UG',esc(NOME[x.omds]||x.omds)+' · '+esc(x.ug))+li('Processo / chave',x.chave?esc(x.chave):null)+li('Modalidade',x.modalidade?esc(x.modalidade):null)+din.join('')+li('A liquidar','<b>'+rs(x.a_liquidar)+'</b>')+li('Favorecido',x.favorecido?esc(x.favorecido):'—')+li('Documento',x.documento?esc(x.documento):null)+'</dl></div>';}
function neFecha(b,sem){var p=document.getElementById(b.getAttribute('aria-controls'));if(sem&&p){p.style.transition='none';requestAnimationFrame(function(){p.style.transition='';});}b.setAttribute('aria-expanded','false');b.parentNode.classList.remove('open');}
document.addEventListener('click',function(ev){var b=ev.target&&ev.target.closest?ev.target.closest('.neb'):null;if(!b)return;var l=b.closest('.nel'),reg=l&&LD[l.id];if(!reg)return;
 if(b.getAttribute('aria-expanded')==='true'){neFecha(b);return;}
 // fecha a outra aberta sem animação e segura a linha tocada no mesmo lugar da tela
 var y0=b.getBoundingClientRect().top;l.querySelectorAll('.neb[aria-expanded="true"]').forEach(function(o){neFecha(o,true);});var dy=b.getBoundingClientRect().top-y0;if(Math.abs(dy)>1)window.scrollBy(0,dy);
 var p=document.getElementById(b.getAttribute('aria-controls')),k=p.id.split('-'),inn=p.firstChild;if(!inn.innerHTML)inn.innerHTML=neDet(reg.L[+k[1]],reg.rp);
 b.setAttribute('aria-expanded','true');b.parentNode.classList.add('open');});
var tb='style="width:100%;border-collapse:collapse;font-size:13px;min-width:560px"',th='style="text-align:right;padding:4px 6px;border-bottom:1px solid currentColor;white-space:nowrap"',td='style="text-align:right;padding:4px 6px;white-space:nowrap"',tl='style="text-align:left;padding:4px 6px"';
var RP=D.rp_por_ano;
if(RP!==undefined){var el=sec("rpano","trpano");
 var h='<p class="kicker">Restos a pagar · Diretriz e Dec. 93.872/1986, art. 68</p><h2 id="trpano">Restos a pagar por ano de inscrição</h2>';
 if(!RP||RP.ausente){h+='<div class="card"><p class="note orange">'+esc((RP&&RP.ressalva)||"Leitura do TG por NE ainda não disponível.")+'</p></div>';}
 else{h+='<p class="sub">Dados do TG até '+dbr(RP.data_dado)+'. Índice = (liquidado + cancelado) ÷ (inscrito + reinscrito). Conferido: soma por NE = restos a pagar da régua, UG a UG. Cada ano abre nas duas UG da OMDS (160 e 167); a UG sem restos a pagar no ano aparece zerada.</p>';
  function alertaRP(a){return '<p class="note '+(a.evento==="cancelamento"?"red":"orange")+'" style="margin:16px 0 0"><b>UG '+esc(a.ug)+' · '+esc(a.ano)+':</b> '+esc(a.texto)+' — '+rs(a.saldo)+'</p>';}  // alerta vai ao fim do quadro da própria OM (26/11)
  // com os avisos do encerramento (gof_avisos) o alerta antigo sairia em dobro: só aparece se eles faltarem (26/11)
  var AL=(D.avisos&&D.avisos.por_omds)?[]:(RP.alertas||[]);
  var por={};(RP.por_omds||[]).forEach(function(x){(por[x.omds]=por[x.omds]||[]).push(x);});
  AL.filter(function(a){return !por[a.omds];}).forEach(function(a){h+='<div class="card">'+alertaRP(a).replace(' style="margin:16px 0 0"','')+'</div>';});
  Object.keys(por).forEach(function(o){var L=por[o];
   h+='<div class="card"><h3 class="cb">'+brasao(o,"brm")+'<span>'+esc(L[0].rotulo||o)+'</span></h3><div class="rpt" style="overflow-x:auto"><table '+tb+'><thead><tr><th '+tl.replace("padding","font-weight:600;padding")+'>Ano</th><th '+th+'>Inscrito + reinscrito</th><th '+th+'>Liquidado</th><th '+th+'>Cancelado</th><th '+th+'>A liquidar</th><th '+th+'>Bloqueado</th><th '+th+'>Índice</th><th '+th+'>Prazo legal</th></tr></thead><tbody>';
   // cada ano (e o total) aberto nas UG da OMDS, 160xxx e 167xxx (pedido do usuário, 26/11)
   var U=(RP.por_ug||[]).filter(function(u){return u.omds===o;}),ugs=[];U.forEach(function(u){if(ugs.indexOf(u.ug)<0)ugs.push(u.ug);});Object.keys((((D.regua||{}).por_omds||{})[o]||{}).por_ug||{}).forEach(function(g){if(ugs.indexOf(g)<0)ugs.push(g);});ugs.sort();
   function linhaUG(u,rot){var s='style="text-align:right;padding:2px 6px 4px;white-space:nowrap;font-size:12px;opacity:.75"';
    return '<tr><td style="text-align:left;padding:2px 6px 4px 18px;font-size:12px;opacity:.75;white-space:nowrap">'+rot+'</td><td '+s+'>'+rs(u.inscrito)+'</td><td '+s+'>'+rs(u.liquidado)+'</td><td '+s+'>'+rs(u.cancelado)+'</td><td '+s+'>'+rs(u.a_liquidar+(u.em_liquidacao||0))+'</td><td '+s+'>'+rs(u.bloqueado)+'</td><td '+s+'>'+(ix(u)==null?"—":pc(ix(u)))+'</td><td '+s+'></td></tr>';}
   function somaUG(ug){var z={inscrito:0,liquidado:0,cancelado:0,a_liquidar:0,em_liquidacao:0,bloqueado:0};U.forEach(function(u){if(u.ug===ug)for(var k in z)z[k]+=u[k]||0;});
    z.indice=z.inscrito>0.005?Math.round((z.liquidado+z.cancelado)/z.inscrito*1000)/10:null;return z;}
   function ix(x){return x.inscrito>0.005?(x.liquidado+x.cancelado)/x.inscrito*100:null;}
   L.forEach(function(x){x.indice=ix(x);});
   L.forEach(function(x){var tot=x.ano==="total";
    h+='<tr'+(tot?' style="font-weight:600"':'')+'><td '+tl+'>'+(tot?"Total":esc(x.ano))+'</td><td '+td+'>'+rs(x.inscrito)+'</td><td '+td+'>'+rs(x.liquidado)+'</td><td '+td+'>'+rs(x.cancelado)+'</td><td '+td+'>'+rs(x.a_liquidar+(x.em_liquidacao||0))+'</td><td '+td+'>'+rs(x.bloqueado)+'</td><td '+td+'>'+(x.indice==null?"—":pc(x.indice))+'</td><td '+td+'>'+(tot?"":"bloq. "+esc(String(x.bloqueio).split("-").reverse().join("/"))+"<br>canc. "+esc(String(x.cancelamento).split("-").reverse().join("/")))+'</td></tr>';
    if(ugs.length){if(tot)ugs.forEach(function(g){h+=linhaUG(somaUG(g),'UG '+esc(g));});
     else ugs.forEach(function(g){var u=U.filter(function(z){return z.ano===x.ano&&z.ug===g;})[0]||{inscrito:0,liquidado:0,cancelado:0,a_liquidar:0,em_liquidacao:0,bloqueado:0,indice:null};h+=linhaUG(u,'UG '+esc(g));});}});
   h+='</tbody></table></div>';
   // celular (30/11): só o total da OMDS; um toque abre cada ano e, dentro dele, as UG 160 e 167
   var cam=[['Inscrito + reinscrito','inscrito'],['Liquidado','liquidado'],['Cancelado','cancelado'],['A liquidar',null],['Bloqueado','bloqueado']];
   function val(x,k){return k?x[k]:x.a_liquidar+(x.em_liquidacao||0);}
   function linhas(x,cl){return cam.map(function(c){return '<div class="avr'+cl+'"><span>'+c[0]+'</span><span class="vl">'+rs(val(x,c[1]))+'</span></div>';}).join('')+'<div class="avr'+cl+'"><span>Índice</span><span class="vl">'+(x.indice==null?"—":pc(x.indice))+'</span></div>';}
   function vazio(){return {inscrito:0,liquidado:0,cancelado:0,a_liquidar:0,em_liquidacao:0,bloqueado:0,indice:null};}
   var T=L.filter(function(x){return x.ano==="total";})[0],A=L.filter(function(x){return x.ano!=="total";});
   if(T){h+='<div class="rpm">'+cam.map(function(c){return '<div class="kv"><span>'+c[0]+'</span><b>'+rs(val(T,c[1]))+'</b></div>';}).join('')+'<div class="kv"><span>Índice</span><b>'+(T.indice==null?"—":pc(T.indice))+'</b></div>';
    // o que abre no toque (reanálise de 30/11): cada ano só com o prazo e as UG que têm saldo, sem repetir o total do ano;
    // a UG sem restos no ano fica numa linha; o total por UG só aparece quando o saldo está em mais de uma UG
    function corA(x){if(val(x,null)<0.005||!x.cancelamento)return '';var d=Math.round((new Date(x.cancelamento+"T00:00:00")-hoje)/864e5);return d<=90?'red':(d<=180?'orange':'');}
    function dt(v){return esc(String(v).split("-").reverse().join("/"));}
    function tem(u){return u.inscrito>0.005||val(u,null)>0.005;}
    function blocoUG(par){return tem(par[1])?'<p class="rpu">UG '+esc(par[0])+'</p>'+linhas(par[1],' rps'):'<p class="rpu">UG '+esc(par[0])+' <i>· sem restos a pagar</i></p>';}
    h+='<details class="rpd"><summary>Ver por ano e por UG</summary><div class="avd ctr">';
    A.forEach(function(x){var c=corA(x);
     var P=ugs.map(function(g){var u=U.filter(function(z){return z.ano===x.ano&&z.ug===g;})[0]||vazio();u.indice=ix(u);return [g,u];});
     h+='<details class="ctc"><summary><div class="cth"><span class="ne">'+esc(x.ano)+'</span><span class="vl">'+rs(val(x,null))+'</span></div><small>a liquidar · índice '+(x.indice==null?"—":pc(x.indice))+'</small><small class="'+c+'">cancelamento em '+dt(x.cancelamento)+'</small></summary><div class="ctb"><div class="avr"><span>Bloqueio</span><span class="vl">'+dt(x.bloqueio)+'</span></div>'+P.filter(function(z){return tem(z[1]);}).concat(P.filter(function(z){return !tem(z[1]);})).map(blocoUG).join('')+'</div></details>';});
    var PT=ugs.map(function(g){var u=somaUG(g);return [g,u];}),comT=PT.filter(function(z){return tem(z[1]);});
    if(comT.length>1)h+='<details class="ctc"><summary><div class="cth"><span class="ne">Total por UG</span><span class="vl">'+rs(val(T,null))+'</span></div><small>a liquidar · índice '+(T.indice==null?"—":pc(T.indice))+'</small></summary><div class="ctb">'+PT.map(blocoUG).join('')+'</div></details>';
    else if(comT.length===1)h+='<p class="rpn">Todo o saldo da OM está na UG '+esc(comT[0][0])+(PT.length>1?'; a UG '+PT.filter(function(z){return !tem(z[1]);}).map(function(z){return esc(z[0]);}).join(', ')+' não tem restos a pagar':'')+'.</p>';
    h+='</div></details></div>';}
   h+=(L.some(function(x){return x.excetuado>0.005;})?'<p class="note">Inclui saldo excetuado do cancelamento (Lei 14.133/2021, art. 105).</p>':'')+AL.filter(function(a){return a.omds===o;}).map(alertaRP).join("")+'</div>';});
  if(RP.por_ne&&RP.por_ne.length){h+='<div class="card"><details><summary>Restos a pagar a liquidar por NE e favorecido ('+n(RP.por_ne.length)+' NE)</summary>'+listaDisc(RP.por_ne,true)+'</details></div>';}}
 el.innerHTML=h;if(nv)nv.innerHTML+='<a href="#rpano">Restos a pagar</a>';}
var LQ=D.liquidacao;
if(LQ&&LQ.por_ne){var el2=sec("aliqne","taliqne");
 var q='<p class="kicker">Execução do exercício · TG, contas 6229201xx</p><h2 id="taliqne">Empenhos a liquidar por favorecido</h2><p class="sub">Dados até '+dbr(LQ.data_dado)+'. CPF de pessoa física mascarado.</p>'+((LQ.ressalva_favorecido||(LQ.fonte_favorecido&&LQ.fonte_favorecido.ressalva))?'<p class="note orange">'+esc(LQ.ressalva_favorecido||LQ.fonte_favorecido.ressalva)+'</p>':'');
 if(!LQ.por_ne.length){q+='<div class="card"><p class="note">Nenhum empenho do exercício a liquidar.</p></div>';}
 else{q+='<div class="card"><details><summary>Ver as '+n(LQ.por_ne.length)+' NE</summary>'+listaDisc(LQ.por_ne,false)+'</details></div>';}
 el2.innerHTML=q;if(nv)nv.innerHTML+='<a href="#aliqne">A liquidar por favorecido</a>';}
var CT=D.contratos;
if(CT!==undefined){var ec=sec("contratos","tcontratos");
 var c='<p class="kicker">Contratos · Contratos.gov.br</p><h2 id="tcontratos">Contratos vigentes</h2>';
 if(!CT||CT.ausente){c+='<div class="card"><p class="note orange">'+esc((CT&&CT.ressalva)||"Coleta de contratos ainda não disponível.")+'</p></div>';}
 else{c+='<p class="sub">Coleta de '+dbr(CT.data_coleta)+'. Valor global é o teto do instrumento, não o executado. A execução de cada contrato vem do TG.</p>';
  (CT.ressalvas||[]).forEach(function(r){c+='<p class="note orange">'+esc(r)+'</p>';});
  (CT.por_omds||[]).forEach(function(o){c+='<div class="card"><h3 class="cb">'+brasao(o.omds||o.rotulo,"brm")+'<span>'+esc(o.rotulo)+' <span class="un">· UG '+esc(o.ug)+'</span></span></h3>';
   if(o.indisponivel){c+='<p class="note orange">Fonte indisponível na coleta.</p></div>';return;}
   var semF=(o.contratos||[]).filter(function(k){return (k.alertas_resp||[]).length>0;}).length,limR=(o.contratos||[]).filter(function(k){var V=k.vigencia||{};return V.acao&&V.cor==='red';}).length,limL=(o.no_limite||0)-limR;
   c+='<div class="kv"><span>Vigentes</span><b>'+n(o.quantidade)+'<small>teto '+mi(o.teto_total)+'</small></b></div>'+(semF?'<div class="kv"><span>Sem gestor ou fiscal titular</span><b class="red">'+n(semF)+'</b></div>':'')+(o.no_limite?'<div class="kv"><span>No limite legal de vigência'+(limR&&limL?'<small class="kvs"><span class="red">'+n(limR)+' em até 90 dias</span> · <span class="orange">'+n(limL)+' depois</span></small>':'')+'</span><b class="'+(limR?'red':'orange')+'">'+n(o.no_limite)+'</b></div>':'')+'<p class="lbl ctl">Vencem em até</p><div class="ctv">'+[[o.vencem_90,'90 dias','red'],[o.vencem_180,'180 dias','orange'],[o.vencem_365,'365 dias','']].map(function(z){return '<div><b class="'+(z[0]>0?z[2]:'')+'">'+n(z[0])+'</b><span>'+z[1]+'</span></div>';}).join('')+'</div>';
   if(o.contratos&&o.contratos.length){c+='<details><summary>Ver os '+n(o.contratos.length)+' contratos</summary><div class="avd ctr">';
    o.contratos.forEach(function(k){var d=k.dias_para_vencer,cor=d<=90?"red":(d<=180?"orange":"");var fim=String(k.vigencia_fim).split("-").reverse().join("/");var quem=[k.fornecedor,k.documento].filter(function(s){return s;}).map(esc).join(' · ');var V=k.vigencia||{},mk=[];if(V.acao)mk.push(['limite legal de vigência',V.cor||'orange']);if(V.alerta)mk.push(['amparo a conferir','red']);if(V.presumida)mk.push(['natureza presumida','orange']);
     c+='<details class="ctc"><summary><div class="cth"><span class="ne">'+esc(k.tipo||'Contrato')+' '+esc(k.numero)+'</span><span class="vl">'+rs(k.valor_global_teto)+'</span></div>'+(k.fornecedor?'<small class="ctf">'+esc(k.fornecedor)+'</small>':'')+'<small class="'+cor+'">vence em '+esc(fim)+' · '+(d<0?'vencido':'faltam\u00a0'+n(d)+'\u00a0dias')+'</small>'+(mk.length?'<small class="ctk">'+mk.map(function(z){return '<span class="'+z[1]+'">'+z[0]+'</span>';}).join(' · ')+'</small>':'')+'</summary><div class="ctb">'+(k.documento?'<small>'+esc(k.documento)+'</small>':'')+'<small class="cto">'+esc(k.objeto)+'</small>'+vigHTML(k)+rspHTML(k)+'</div></details>';});
    c+='</div></details>';}
   c+='</div>';});}
 ec.innerHTML=c;if(nv)nv.innerHTML+='<a href="#contratos">Contratos</a>';}
})();
// a frase de dado pessoal do rodapé vem do config (meta.rodape.dado_pessoal, gof_config.frase_dado_pessoal)

// celular: tabela larga vira lista empilhada (padrão Apple), rótulos do cabeçalho
(function(){if(window.innerWidth>700)return;document.querySelectorAll('main table').forEach(function(t){var w=t.parentElement;if(t.scrollWidth<=w.clientWidth+2)return;var H=[].map.call(t.querySelectorAll('thead th'),function(x){return x.textContent;});t.classList.add('pilha');t.querySelectorAll('tbody tr').forEach(function(r){[].forEach.call(r.children,function(c,i){if(i>0)c.setAttribute('data-l',H[i]||'');});});});})();
