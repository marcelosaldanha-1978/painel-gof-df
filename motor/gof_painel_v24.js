// ---------- blocos do encerramento (config «blocos»), injetados por render_html
// Restos a pagar por ano de inscrição (rp_por_ano) e contratos vigentes (contratos). Favorecido e NE só quando o
// config da OM permite (dados_pessoais.favorecido); sem isso, os dados não trazem esses campos e nada aparece.
(function(){var nv=document.getElementById("nav"),mainEl=document.querySelector("main");
function rspHTML(k){var L=k.responsaveis;if(!L)return k.resp_nota?'<span class="rsp"><span class="rl"><i>Gestor e fiscais</i> · '+esc(k.resp_nota)+'</span></span>':'';
 return '<span class="rsp">'+L.map(function(x){return '<span class="rl"><i>'+esc(x.papel)+'</i> · '+(x.nome?esc(x.nome):'<b class="nc '+(x.falta==='red'?'red':'grey')+'">'+esc(x.motivo||'não cadastrado')+'</b>')+(x.subst&&x.subst.length?' <i>(subst. '+x.subst.map(esc).join(', ')+')</i>':'')+(x.bi?'<em>'+esc(x.bi)+'</em>':'')+'</span>';}).join('')+(k.resp_nota?'<em>'+esc(k.resp_nota)+'</em>':'')+(k.resp_data?'<em>Designações lidas em '+dbr(k.resp_data)+'</em>':'')+'</span>';}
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
 var din=rp?[li('Inscrito em',esc(x.ano)),li('Inscrito + reinscrito',vv(x.inscrito)),li('Liquidado',vv(x.liquidado)),li('Cancelado',x.sem_6319?'Não informado':vv(x.cancelado)),li('Bloqueado',x.sem_6315?'Não informado':vv(x.bloqueado)),li('Em liquidação',x.estado_6312||vv(x.em_liquidacao))]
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
function rpExtras(RP){
 var ctl=RP.controle||{},det=ctl.detalhe||[],z='<div class="card"><h3>O que compõe o saldo</h3>';
 z+='<p class="note">A tabela usa o total das contas 6311, 6312 e 6318. Não some novamente a parcela em liquidação ao item 43. O bloqueio pertence ao 47. Em Bloqueado, o traço indica ausência ou cobertura incompleta da conta 6315. Uma linha ausente não confirma saldo zero. Os totais reúnem apenas as linhas disponíveis.</p>';
 var extras=det.filter(function(t){return t.liquidado_a_pagar>0||t.bloqueado>0;});
 if(extras.length)z+='<details><summary>Notas com valor liquidado a pagar ou bloqueado ('+extras.length+')</summary>'+extras.map(function(t){
   return '<p><b>UG '+esc(t.ne.slice(0,6))+' · '+esc(t.ne.slice(11))+'</b><br>Liquidado a pagar (6313) · '+(t.liquidado_a_pagar==null?"Não informado":rs(t.liquidado_a_pagar))+
   '<br>Bloqueado (6315) · '+(t.bloqueado==null?"Não informado":rs(t.bloqueado))+'</p>';
 }).join("")+'</details>';
 if(D.regua&&D.regua.controle_rp){
  z+='<p class="note">Fonte das parcelas · '+esc(D.regua.controle_rp.fonte)+' · posição '+dbr(D.regua.data_dado)+'/'+esc(String(D.regua.data_dado).slice(0,4))+'. '+esc(RP.conferencia)+'</p><button type="button" id="csv-rp" style="font:inherit;font-size:14px;font-weight:500;min-height:36px;padding:8px 16px;cursor:pointer;border:0;background:var(--fill);color:var(--blue);border-radius:999px">Baixar parcelas por UG em CSV</button>';
 }
 return z+'</div>';
}
function exportaRP(){
 var g=D.regua,tab=[["UG","Posição","Fonte","26","43","45","47","48","Estado 26","Estado 43","Estado 45","Estado 47","Estado 48","Soma do 47","Par com R6","47 anterior","Corte anterior","Fonte anterior"]];
 function valor(v){return v==null?"":v.toFixed(2).replace(".",",");}
 Object.keys(g.por_omds).forEach(function(o){var ugs=g.por_omds[o].por_ug;Object.keys(ugs).forEach(function(u){
  var x=ugs[u],c=x.rp,a=c.anterior;
  tab.push([u,g.data_dado,g.controle_rp.fonte].concat([x.liquidado_a_pagar,x.rpnp_a_liquidar,x.rpnp_liquidado_a_pagar,x.rpnp_total_informado,x.rpnp_bloqueado].map(valor),
    ["26","43","45","47","48"].map(function(k){return c.estados[k];}),[c.conferencia,c.par_r6?"Sim":"Não verificável",a?valor(a.valores["47"]):"",a?a.corte:"",a?a.fonte:""]));
 });});
 var csv=tab.map(function(r){return r.map(function(v){return '"'+String(v).replace(/"/g,'""')+'"';}).join(";");}).join("\r\n");
 var url=URL.createObjectURL(new Blob(["\uFEFF",csv],{type:"text/csv;charset=utf-8"}));
 var link=document.createElement("a");link.href=url;link.download="restos-por-ug-"+g.data_dado+".csv";link.click();setTimeout(function(){URL.revokeObjectURL(url);},1500);
}
var RP=D.rp_por_ano;
if(RP!==undefined){var el=sec("rpano","trpano");
 var h='<p class="kicker">Restos a pagar · Diretriz e Dec. 93.872/1986, art. 68</p><h2 id="trpano">Restos a pagar não processados (RPNP) por ano de inscrição</h2>';
 if(!RP||RP.ausente){h+='<div class="card"><p class="note orange">'+esc((RP&&RP.ressalva)||"Leitura do TG por NE ainda não disponível.")+'</p></div>';}
 else{h+='<p class="sub">Dados do TG até '+dbr(RP.data_dado)+'. Índice = (liquidado + cancelado) ÷ (inscrito + reinscrito). A cobertura varia por UG e ano.</p>'+rpExtras(RP);
  function alertaRP(a){return '<p class="note '+(a.evento==="cancelamento"?"red":"orange")+'" style="margin:16px 0 0"><b>UG '+esc(a.ug)+' · '+esc(a.ano)+':</b> '+esc(a.texto)+' — '+rs(a.saldo)+'</p>';}  // alerta vai ao fim do quadro da própria OM (26/11)
  // com os avisos do encerramento (gof_avisos) o alerta antigo sairia em dobro: só aparece se eles faltarem (26/11)
  var AL=(D.avisos&&D.avisos.por_omds)?[]:(RP.alertas||[]);
  var por={};(RP.por_omds||[]).forEach(function(x){(por[x.omds]=por[x.omds]||[]).push(x);});
  AL.filter(function(a){return !por[a.omds];}).forEach(function(a){h+='<div class="card">'+alertaRP(a).replace(' style="margin:16px 0 0"','')+'</div>';});
  Object.keys(por).forEach(function(o){var L=por[o];
   h+='<div class="card"><h3 class="cb">'+brasao(o,"brm")+'<span>'+esc(L[0].rotulo||o)+'</span></h3><div class="rpt" style="overflow-x:auto"><table '+tb+'><thead><tr><th '+tl.replace("padding","font-weight:600;padding")+'>Ano</th><th '+th+'>Inscrito + reinscrito</th><th '+th+'>Liquidado</th><th '+th+'>Cancelado</th><th '+th+'>A liquidar</th><th '+th+'>Bloqueado</th><th '+th+'>Índice</th><th '+th+'>Prazo legal</th></tr></thead><tbody>';
   // cada ano (e o total) aberto nas UG da OMDS, 160xxx e 167xxx (pedido do usuário, 26/11)
   var U=(RP.por_ug||[]).filter(function(u){return u.omds===o;}),ugs=[];U.forEach(function(u){if(ugs.indexOf(u.ug)<0)ugs.push(u.ug);});Object.keys((((D.regua||{}).por_omds||{})[o]||{}).por_ug||{}).forEach(function(g){if(ugs.indexOf(g)<0)ugs.push(g);});ugs.sort();
   function exibeRP(x,k){var v=val(x,k);if((k==="bloqueado"&&x.sem_6315)||(k==="cancelado"&&x.sem_6319)||(!k&&x.sem_6311&&!(x.excetuado>0.005)))return v>0?rs(v)+" (parcial)":"—";return rs(v);}
   function linhaUG(u,rot){if(u.sem_linha)return '<tr><td style="padding-left:18px">'+rot+'</td><td colspan="7">Sem linha na fonte</td></tr>'; var s='style="text-align:right;padding:2px 6px 4px;white-space:nowrap;font-size:12px;opacity:.75"';
    return '<tr><td style="text-align:left;padding:2px 6px 4px 18px;font-size:12px;opacity:.75;white-space:nowrap">'+rot+'</td><td '+s+'>'+rs(u.inscrito)+'</td><td '+s+'>'+rs(u.liquidado)+'</td><td '+s+'>'+exibeRP(u,"cancelado")+'</td><td '+s+'>'+exibeRP(u,null)+'</td><td '+s+'>'+exibeRP(u,"bloqueado")+'</td><td '+s+'>'+(ix(u)==null?"—":pc(ix(u)))+'</td><td '+s+'></td></tr>';}
   function somaUG(ug){var z={inscrito:0,liquidado:0,cancelado:0,a_liquidar:0,em_liquidacao:0,excetuado:0,bloqueado:0};U.forEach(function(u){if(u.ug===ug)for(var k in z)z[k]+=u[k]||0;});
    ["6311","6319"].forEach(function(k){z["sem_"+k]=U.some(function(v){return v.ug===ug&&!v.sem_linha&&v["sem_"+k];});});z.sem_6315=U.some(function(v){return v.ug===ug&&!v.sem_linha&&v.sem_6315;});z.sem_linha=!U.some(function(u){return u.ug===ug&&!u.sem_linha;});z.indice=z.inscrito>0.005?Math.round((z.liquidado+z.cancelado)/z.inscrito*1000)/10:null;return z;}
   // ano cujo saldo a liquidar está todo na conta 6318: não será cancelado no prazo, então não leva a data nem o vermelho
   // saldo bloqueado é cancelado no prazo: ano com excetuado e bloqueado mantém a data (29/12/2026)
   function soExc(x){return (x.excetuado||0)>0.005&&x.a_liquidar+(x.em_liquidacao||0)+(x.bloqueado||0)<0.005;}
   function ix(x){return x.inscrito>0.005?(x.liquidado+x.cancelado)/x.inscrito*100:null;}
   L.forEach(function(x){x.indice=ix(x);});
   L.forEach(function(x){var tot=x.ano==="total";
    if(x.sem_linha){h+='<tr><td>'+(tot?"Total":esc(x.ano))+'</td><td colspan="7">Sem linha na fonte</td></tr>';return;}
    h+='<tr'+(tot?' style="font-weight:600"':'')+'><td '+tl+'>'+(tot?"Total":esc(x.ano))+'</td><td '+td+'>'+rs(x.inscrito)+'</td><td '+td+'>'+rs(x.liquidado)+'</td><td '+td+'>'+exibeRP(x,"cancelado")+'</td><td '+td+'>'+exibeRP(x,null)+'</td><td '+td+'>'+exibeRP(x,"bloqueado")+'</td><td '+td+'>'+(x.indice==null?"—":pc(x.indice))+'</td><td '+td+'>'+(tot?"":"bloq. "+esc(String(x.bloqueio).split("-").reverse().join("/"))+"<br>"+(soExc(x)?"excetuado do canc.":"canc. "+esc(String(x.cancelamento).split("-").reverse().join("/"))))+'</td></tr>';
    if(ugs.length){if(tot)ugs.forEach(function(g){h+=linhaUG(somaUG(g),'UG '+esc(g));});
     else ugs.forEach(function(g){var u=U.filter(function(z){return z.ano===x.ano&&z.ug===g;})[0]||{inscrito:0,liquidado:0,cancelado:0,a_liquidar:0,em_liquidacao:0,excetuado:0,bloqueado:0,indice:null};h+=linhaUG(u,'UG '+esc(g));});}});
   h+='</tbody></table></div>';
   // celular (30/11): só o total da OMDS; um toque abre cada ano e, dentro dele, as UG 160 e 167
   var cam=[['Inscrito + reinscrito','inscrito'],['Liquidado','liquidado'],['Cancelado','cancelado'],['A liquidar',null],['Bloqueado','bloqueado']];
   function val(x,k){return k?x[k]:x.a_liquidar+(x.em_liquidacao||0)+(x.excetuado||0);}
   function linhas(x,cl){return cam.map(function(c){return '<div class="avr'+cl+'"><span>'+c[0]+'</span><span class="vl">'+exibeRP(x,c[1])+'</span></div>';}).join('')+'<div class="avr'+cl+'"><span>Índice</span><span class="vl">'+(x.indice==null?"—":pc(x.indice))+'</span></div>';}
   function vazio(){return {inscrito:0,liquidado:0,cancelado:0,a_liquidar:0,em_liquidacao:0,excetuado:0,bloqueado:0,indice:null};}
   var T=L.filter(function(x){return x.ano==="total";})[0],A=L.filter(function(x){return x.ano!=="total";});
   if(T){h+='<div class="rpm">'+cam.map(function(c){return '<div class="kv"><span>'+c[0]+'</span><b>'+exibeRP(T,c[1])+'</b></div>';}).join('')+'<div class="kv"><span>Índice</span><b>'+(T.indice==null?"—":pc(T.indice))+'</b></div>';
    // o que abre no toque (reanálise de 30/11): cada ano só com o prazo e as UG que têm saldo, sem repetir o total do ano;
    // a UG sem restos no ano fica numa linha; o total por UG só aparece quando o saldo está em mais de uma UG
    function corA(x){if(val(x,null)<0.005||soExc(x)||!x.cancelamento)return '';var d=Math.round((new Date(x.cancelamento+"T00:00:00")-hoje)/864e5);return d<=90?'red':(d<=180?'orange':'');}
    function dt(v){return esc(String(v).split("-").reverse().join("/"));}
    function tem(u){return u.inscrito>0.005||val(u,null)>0.005;}
    function blocoUG(par){return !par[1].sem_linha?'<p class="rpu">UG '+esc(par[0])+'</p>'+linhas(par[1],' rps'):'<p class="rpu">UG '+esc(par[0])+' <i>· Sem linha na fonte</i></p>';}
    h+='<details class="rpd"><summary>Ver por ano e por UG</summary><div class="avd ctr">';
    A.forEach(function(x){var c=corA(x);
     var P=ugs.map(function(g){var u=U.filter(function(z){return z.ano===x.ano&&z.ug===g;})[0]||vazio();u.indice=ix(u);return [g,u];});
     h+='<details class="ctc"><summary><div class="cth"><span class="ne">'+esc(x.ano)+'</span><span class="vl">'+(x.sem_linha?'Sem linha na fonte':rs(val(x,null)))+'</span></div><small>a liquidar · índice '+(x.indice==null?"—":pc(x.indice))+'</small><small class="'+c+'">'+(soExc(x)?'excetuado do cancelamento automático':'cancelamento em '+dt(x.cancelamento))+'</small></summary><div class="ctb"><div class="avr"><span>Bloqueio</span><span class="vl">'+dt(x.bloqueio)+'</span></div>'+P.filter(function(z){return tem(z[1]);}).concat(P.filter(function(z){return !tem(z[1]);})).map(blocoUG).join('')+'</div></details>';});
    var PT=ugs.map(function(g){var u=somaUG(g);return [g,u];}),comT=PT.filter(function(z){return tem(z[1]);});
    if(PT.length)h+='<details class="ctc"><summary><div class="cth"><span class="ne">Total por UG</span><span class="vl">'+rs(val(T,null))+'</span></div><small>a liquidar · índice '+(T.indice==null?"—":pc(T.indice))+'</small></summary><div class="ctb">'+PT.map(blocoUG).join('')+'</div></details>';

    h+='</div></details></div>';}
   h+=(function(e){return e>0.005?'<p class="note">Em A liquidar, '+rs(e)+' excetuados do cancelamento automático (conta 6318).</p>':'';})(L.filter(function(x){return x.ano==="total";}).reduce(function(s,x){return s+(x.excetuado||0);},0))+AL.filter(function(a){return a.omds===o;}).map(alertaRP).join("")+'</div>';});
  if(RP.por_ne&&RP.por_ne.length){h+='<div class="card"><details><summary>RPNP com 6311 a liquidar por NE e favorecido ('+n(RP.por_ne.length)+' NE)</summary>'+listaDisc(RP.por_ne,true)+'</details></div>';}}
 el.innerHTML=h;var baixarRP=document.getElementById("csv-rp");if(baixarRP)baixarRP.addEventListener("click",exportaRP);if(nv)nv.innerHTML+='<a href="#rpano">Restos a pagar</a>';}
// triagem dos empenhos a liquidar (02/12/2026): onde está o saldo, o que pede ação, as NE que decidem o número, cada OMDS
function triagemLQ(LQ){
 var P=LQ.por_ne,TT=LQ.total||{},PO=LQ.por_omds||{},T=0,F={};
 P.forEach(function(x){T+=x.a_liquidar||0;F[x.documento||x.favorecido||"?"]=1;});
 if(!(T>0.005))return '<div class="card"><p class="note">'+n(P.length)+' NE na lista, sem saldo a liquidar.</p>'+'<details><summary>Ver as '+n(P.length)+' NE</summary>'+listaDisc(P,false)+'</details></div>';
 function sm(L){return L.reduce(function(s,x){return s+(x.a_liquidar||0);},0);}
 function mi(v){return "R$ "+(v/1e6).toLocaleString("pt-BR",{minimumFractionDigits:1,maximumFractionDigits:1})+" mi";}
 function vc(v){return v>=1e5?mi(v):v>=1e3?"R$ "+Math.round(v/1e3).toLocaleString("pt-BR")+" mil":rs(v);}
 function p0(v){return v>0&&v<0.5?"<1%":Math.round(v).toLocaleString("pt-BR")+"%";}
 function fx(d){return d<=30?0:d<=60?1:d<=90?2:3;}
 function cd(d){return d>90?"red":(d>60?"orange":"");}
 function parada(x){return x.dias>60&&!(x.liquidado>0.005);}
 function vence(x){return x.dias>=63&&x.dias<=90;}
 function curto(s,k){s=String(s||"").replace(/\s+(LTDA|S\.?A|EIRELI|ME)\.?$/i,"").trim();return s.length>k?s.slice(0,k-1)+"…":s;}
 function obj(o){o=String(o||"");var c=o.match(/(?:CTT|CONTRATO)\s*N?\S{0,2}\s*(\d+\/\d{4})/i);
  var t=o.replace(/^[\s\d.]+-\s*/,"").replace(/\s+/g," ").trim();t=t.length>64?t.slice(0,62).replace(/\s\S*$/,"")+"…":t;
  return esc(t)+(c&&t.indexOf(c[1])<0?' · Ctt '+esc(c[1]):'');}
 function bra(o,cls){var b=brasao(o,cls);return b?b.replace(/alt="[^"]*"/,'alt=""'):(cls==="brn"?'<i class="lqsb"></i>':'');}
 var IL=["até 30 dias","31 a 60","61 a 90","mais de 90"];
 function idade(L){var b=[0,0,0,0],q=[0,0,0,0];L.forEach(function(x){var i=fx(x.dias);b[i]+=x.a_liquidar||0;q[i]++;});return {v:b,q:q};}
 function barra(sg,t,alto){return '<div class="lqb'+(alto>=20?' lqbg':'')+'" role="img" aria-label="'+esc(sg.filter(function(s){return s.v>0;}).map(function(s){return s.l+' '+p0(100*s.v/t);}).join(', '))+'">'+sg.map(function(s){return s.v>0?'<span class="'+s.k+'" style="flex:'+(s.v/t).toFixed(5)+' 1 0">'+(alto>=20&&s.v/t>=0.12?p0(100*s.v/t):'')+'</span>':'';}).join('')+'</div>';}
 function legenda(sg,t){return '<div class="lql">'+sg.map(function(s){return '<div><i class="'+s.k+'"></i><span>'+esc(s.l)+'</span><b>'+vc(s.v)+'</b><small>'+(s.q!=null?n(s.q)+' NE · ':'')+p0(100*s.v/t)+'</small></div>';}).join('')+'</div>';}
 var G=P.filter(function(x){return x.a_liquidar>=1e6;}).sort(function(a,b){return b.a_liquidar-a.a_liquidar;}),M=G[0],vG=sm(G);
 var VIR=P.filter(vence),CAU=P.filter(function(x){return x.a_liquidar<1e4;}),PAR=P.filter(parada);
 var TO={};P.forEach(function(x){TO[x.omds]=(TO[x.omds]||0)+(x.a_liquidar||0);});
 var OM=Object.keys(TO).filter(function(o){return TO[o]>0;}).sort(function(a,b){return TO[b]-TO[a];});
 function porOM(L){return '<ul class="lqo">'+OM.map(function(o){var l=L.filter(function(x){return x.omds===o;});
  return '<li>'+bra(o,"brn")+'<span>'+esc(o)+'</span><b>'+(l.length?vc(sm(l)):'—')+'</b><small>'+n(l.length)+' NE</small></li>';}).join('')+'</ul>';}
 var h='';
 // 1. onde está o saldo
 h+='<div class="card"><p class="lbl">Saldo a liquidar</p><p class="big" style="margin:0">'+mi(T)+'</p><p class="note" style="margin:8px 0 0">'+n(P.length)+' NE · '+n(Object.keys(F).length)+' favorecidos · '+pc(TT.pct_liquidado)+' do empenhado já liquidado</p>';
 var SZ=[];
 if(M&&M.a_liquidar/T>=0.25){SZ.push({v:M.a_liquidar,q:1,l:'NE '+neCurta(M.ne).slice(-6).replace(/^0+/,"")+' ('+curto(M.favorecido,18)+')',k:'lqz0'});SZ.push({v:vG-M.a_liquidar,q:G.length-1,l:'outras NE acima de R$ 1 mi',k:'lqz1'});}
 else SZ.push({v:vG,q:G.length,l:'NE acima de R$ 1 mi',k:'lqz0'});
 SZ.push({v:T-vG,q:P.length-G.length,l:'demais NE',k:'lqz2'});
 h+='<p class="lqh">Por tamanho da NE</p>'+barra(SZ,T,24)+legenda(SZ,T);
 var I=idade(P),SI=I.v.map(function(v,i){return {v:v,q:I.q[i],l:IL[i],k:'lqi'+i};});
 h+='<p class="lqh">Por idade, em dias desde a emissão</p>'+barra(SI,T,24)+legenda(SI,T)+'</div>';
 // 2. o que pede ação
 h+='<div class="card"><h3 class="lq3">O que pede ação</h3><div class="lqa">';
 h+='<div class="ug"><p class="lbl red">Parado</p><p class="mid red">'+mi(sm(PAR))+'</p><p class="lqx">'+n(PAR.length)+' NE com mais de 60 dias e nada liquidado</p>'+porOM(PAR)+'</div>';
 var ate=(function(){var d=new Date(String(LQ.data_dado||"").slice(0,10)+"T12:00:00");if(isNaN(d.getTime()))return "";d.setDate(d.getDate()+28);return ("0"+d.getDate()).slice(-2)+"/"+("0"+(d.getMonth()+1)).slice(-2);})();
 h+='<div class="ug"><p class="lbl orange">Vence em 4 semanas</p><p class="mid orange">'+mi(sm(VIR))+'</p><p class="lqx">'+n(VIR.length)+' NE passam de 90 dias '+(ate?'até '+ate:'nas próximas 4 semanas')+'</p>'+porOM(VIR)+'</div>';
 h+='<div class="ug"><p class="lbl">Resíduo</p><p class="mid">'+n(CAU.length)+' NE</p><p class="lqx">abaixo de R$ 10 mil, somam '+vc(sm(CAU))+': liquidar ou anular antes da virada</p>'+porOM(CAU)+'</div>';
 h+='</div></div>';
 // 3. as NE que decidem o número
 if(G.length){h+='<div class="card"><h3 class="lq3">As '+n(G.length)+' NE que decidem o número</h3><p class="lqx" style="margin:4px 0 10px">Acima de R$ 1 mi: '+pc(100*vG/T)+' do saldo.</p>';
  var lin=function(x){var tg=[];if(parada(x))tg.push('<span class="tag red">parada</span>');else if(vence(x))tg.push('<span class="tag orange">vence em 4 semanas</span>');
   if(x.liquidado>0.005)tg.push('<span class="tag gray">liquidada em parte</span>');if(x.dias<=7)tg.push('<span class="tag blue">recente</span>');
   return '<div class="ngr"><span class="gn">'+bra(x.omds,"brn")+'<span>'+esc(neCurta(x.ne))+'</span></span><span class="gf"><b>'+esc(curto(x.favorecido,40))+'</b>'+tg.join('')+'<small>'+obj(x.objeto)+'</small></span><span class="gv">'+mi(x.a_liquidar)+'</span><span class="gd '+cd(x.dias)+'">'+n(x.dias)+' dias</span></div>';};
  h+='<div class="ngl">'+G.slice(0,6).map(lin).join('')+'</div>';
  if(G.length>6)h+='<details><summary>Mais '+n(G.length-6)+' NE acima de R$ 1 mi</summary><div class="ngl">'+G.slice(6).map(lin).join('')+'</div></details>';
  h+='</div>';}
 // 4. cada OMDS
 h+='<div class="ugs lqm3">';
 OM.forEach(function(o){var L=P.filter(function(x){return x.omds===o;}),t=sm(L);
  var f={},nm={};L.forEach(function(x){var k=x.documento||x.favorecido;f[k]=(f[k]||0)+x.a_liquidar;nm[k]=x.favorecido;});
  var top=Object.keys(f).sort(function(a,b){return f[b]-f[a];}).slice(0,3),v3=top.reduce(function(s,k){return s+f[k];},0);
  var vir=L.filter(vence),ve=L.filter(function(x){return x.dias>90;}),pa=L.filter(parada),ug=L.filter(function(x){return /^\d{6}$/.test(x.documento||"");});
  // diagnóstico: até duas etiquetas, da mais grave para a menos grave (decisão do usuário, 02/12/2026, opção c)
  var dg=[];if(ve.length/L.length>=0.3)dg.push(['red','Estoque antigo: '+n(ve.length)+' NE com mais de 90 dias']);
  if(sm(vir)/t>=0.25)dg.push(['orange','Vence em 4 semanas: '+p0(100*sm(vir)/t)+' do saldo']);
  if(v3/t>=0.9&&top.length>1)dg.push(['blue','Concentrado: '+n(top.length)+' favorecidos têm '+p0(100*v3/t)]);
  dg=dg.length?dg.slice(0,2):[['gray','Sem traço dominante']];
  var J=idade(L);
  h+='<div class="card lqm"><div class="lqmh">'+bra(o,"brm")+'<div><h3>'+esc(o)+'</h3><p>'+n(L.length)+' NE · '+n(Object.keys(f).length)+' favorecidos</p></div><b>'+mi(t)+'</b></div>';
  h+='<div class="lqdg">'+dg.map(function(d){return '<span class="tag '+d[0]+'">'+esc(d[1])+'</span>';}).join('')+'</div>'+barra(J.v.map(function(v,i){return {v:v,l:IL[i],k:'lqi'+i};}),t,20);
  h+='<p class="lqh">Maiores favorecidos</p>'+top.map(function(k){return '<div class="kv lqf"><span>'+esc(curto(nm[k],30))+'</span><b>'+vc(f[k])+'</b></div>';}).join('');
  h+='<p class="lqh">Atenção</p>';
  h+='<div class="kv"><span>Parado</span><b class="'+(pa.length?'red':'zero')+'">'+vc(sm(pa))+'<small>'+n(pa.length)+' NE</small></b></div>';
  h+='<div class="kv"><span>Vence em 4 semanas</span><b class="'+(vir.length?'orange':'zero')+'">'+vc(sm(vir))+'<small>'+n(vir.length)+' NE</small></b></div>';
  h+='<div class="kv"><span>Mais de 90 dias</span><b class="'+(ve.length?'red':'zero')+'">'+vc(sm(ve))+'<small>'+n(ve.length)+' NE</small></b></div>';
  if(ug.length)h+='<p class="note">'+n(ug.length)+' NE ('+vc(sm(ug))+') têm uma UG como favorecida.</p>';
  h+='</div>';});
 h+='</div>';
 h+='<div class="card"><details style="margin:0"><summary>Ver as '+n(P.length)+' NE</summary>'+listaDisc(P,false)+'</details><p class="note">Idade em dias corridos desde a emissão da NE; um reforço conta do zero. «Parada»: mais de 60 dias sem nenhuma liquidação. «Vence em 4 semanas»: entre 63 e 90 dias; a NE sem liquidação nessa faixa conta nos dois quadros.</p></div>';
 return h;}
var LQ=D.liquidacao;
if(LQ&&LQ.por_ne){var el2=sec("aliqne","taliqne");
 var q='<p class="kicker">Execução do exercício · TG, contas 6229201xx</p><h2 id="taliqne">Empenhos a liquidar por favorecido</h2><p class="sub">Dados até '+dbr(LQ.data_dado)+'. CPF de pessoa física mascarado.</p>'+((LQ.ressalva_favorecido||(LQ.fonte_favorecido&&LQ.fonte_favorecido.ressalva))?'<p class="note orange">'+esc(LQ.ressalva_favorecido||LQ.fonte_favorecido.ressalva)+'</p>':'')+(LQ.ressalva_contas?'<p class="note orange">Ressalva: '+esc(LQ.ressalva_contas)+'.</p>':'')+(LQ.ressalva_identidade?'<p class="note orange">Ressalva: '+esc(LQ.ressalva_identidade)+'.</p>':'');
 if(!LQ.por_ne.length){q+='<div class="card"><p class="note">Nenhum empenho do exercício a liquidar.</p></div>';}
 else{q+=triagemLQ(LQ);}
 el2.innerHTML=q;if(nv)nv.innerHTML+='<a href="#aliqne">A liquidar por favorecido</a>';}
var CT=D.contratos;
// Garantia: o vencimento mais distante do cadastro; empenhos: vínculo do cadastro, saldo a liquidar do TG (24/12/2026)
var NEV={};[(D.liquidacao||{}).por_ne,(D.rp_por_ano||{}).por_ne].forEach(function(L){(L||[]).forEach(function(x){NEV[x.ne]=(NEV[x.ne]||0)+(x.a_liquidar||0);});});
// Garantias: as que ainda valem, uma a uma, com valor e ano; dias contados da montagem. Sem nenhuma em vigor, a última (24/12/2026)
function garVer(k){var ref=CT.contado_em||CT.data_coleta,L=(k.garantias||[]).slice().sort(function(a,b){return a.fim<b.fim?-1:1;}),V=L.filter(function(g){return g.fim>=ref;}),ult=L[L.length-1];
 return {L:V.length?V:L.slice(-1),vencida:!!L.length&&!V.length,curta:!!ult&&!!k.vigencia_fim&&ult.fim<k.vigencia_fim,perto:V.filter(function(g){var d=garDias(g,ref);return d<=90&&!V.some(function(o){return o.fim>g.fim&&(o.valor||0)>=(g.valor||0);});}),ref:ref};}
function garDias(g,ref){return Math.round((Date.parse(g.fim)-Date.parse(ref))/864e5);}
function dataBR(s){return String(s||'').split('-').reverse().join('/');}
function garHTML(k){var G=garVer(k),E=k.empenhos||[],h='';
 if(G.L.length)h+='<span class="rl"><i>Garantia</i> · '+G.L.map(function(g){var d=garDias(g,G.ref);return esc(g.tipo)+(g.valor?' '+rs(g.valor):'')+' até '+dataBR(g.fim)+(G.perto.indexOf(g)>=0?' <b class="'+(d<=30?'red':'orange')+'">(vence em '+n(d)+' dia'+(d===1?'':'s')+')</b>':'');}).join('; ')+(G.vencida?'<em class="red">Vencida no cadastro'+(k.motivo?'':', com o contrato em vigor')+'</em>':G.curta?'<em class="orange">Vence antes do fim do contrato, pelo cadastro</em>':'')+'</span>';
 if(E.length){var S=E.map(function(e){return [e,NEV[e.ug+'00001'+e.ne]||0];}).filter(function(z){return z[1]>0;});h+='<span class="rl"><i>Empenhos vinculados</i> · '+n(E.length)+(S.length?'<em>A liquidar no TG: '+S.map(function(z){return esc(z[0].ug.slice(0,3)==='167'?z[0].ug+' '+z[0].ne:z[0].ne)+' '+rs(z[1]);}).join('; ')+'</em>':'<em>Sem saldo a liquidar identificado no detalhe disponível. A ausência de uma nota não confirma saldo zero.</em>')+'</span>';}
 return h?'<span class="rsp">'+h+'</span>':'';}
function ctrHTML(k){var d=k.dias_para_vencer,sp=d==null,cor=sp?"":d<=90?"red":(d<=180?"orange":"");var fim=String(k.vigencia_fim).split("-").reverse().join("/");var quem=[k.fornecedor,k.documento].filter(function(s){return s;}).map(esc).join(' · ');var V=k.vigencia||{},mk=[];if(V.acao)mk.push(['limite legal de vigência',V.cor||'orange']);if(V.alerta)mk.push(['amparo a conferir','red']);if(V.presumida)mk.push(['natureza presumida','orange']);if(k.valor_conferir)mk.push(['valor a conferir','red']);var GV=garVer(k);if(GV.vencida)mk.push(['garantia vencida no cadastro','orange']);else if(GV.perto.length)mk.push(['garantia a vencer','orange']);if(k.valor_cadastro!=null||k.valor_base)mk.push([(k.valor_cadastro!=null?'valor corrigido':'valor')+(k.valor_base?' '+esc(k.valor_base):''),'']);if(k.ne_acima)mk.push(['empenhado acima do valor','orange']);(k.marcas||[]).forEach(function(z){mk.push(z);});if(k.dou&&k.dou.conferir)mk.push(['DOU a conferir','orange']);
     return '<details class="ctc"><summary><div class="cth"><span class="ne">'+esc(k.tipo||'Contrato')+' '+esc(k.numero)+'</span><span class="vl'+(k.valor_conferir?' red':'')+'">'+rs(k.valor_global_teto)+'</span></div>'+(k.fornecedor?'<small class="ctf">'+esc(k.fornecedor)+'</small>':'')+'<small class="'+cor+'">'+(sp?esc(k.prazo_texto||'prazo indeterminado'):(d<0?'prazo até ':'vence em ')+esc(fim)+' · '+(d<0?'prazo vencido':'faltam\u00a0'+n(d)+'\u00a0dias'))+'</small>'+(mk.length?'<small class="ctk">'+mk.map(function(z){return '<span class="'+z[1]+'">'+z[0]+'</span>';}).join(' · ')+'</small>':'')+'</summary><div class="ctb">'+(k.documento?'<small>'+esc(k.documento)+'</small>':'')+'<small class="cto">'+esc(k.objeto)+'</small>'+(k.motivo?'<small class="cf">A conferir: '+esc(k.motivo)+'</small>':'')+(k.valor_conferir?'<small class="cf">'+esc(k.valor_conferir)+'</small>':'')+(k.conferido||[]).concat(k.notas||[]).map(function(t){return '<small>'+esc(t)+'</small>';}).join('')+(k.dou?'<small>'+esc(k.dou.texto)+'.</small>':'')+vigHTML(k)+garHTML(k)+rspHTML(k)+'</div></details>';}
if(CT!==undefined){var ec=sec("contratos","tcontratos");
 var c='<p class="kicker">Contratos · fontes públicas</p><h2 id="tcontratos">Contratos vigentes</h2>';
 if(!CT||CT.ausente){c+='<div class="card"><p class="note orange">'+esc((CT&&CT.ressalva)||"Coleta de contratos ainda não disponível.")+'</p></div>';}
 else{c+='<p class="sub">Situação, prazos, valores e aditivos: página pública do Contratos.gov.br, lida em '+dbr(CT.data_coleta)+'; conferência no Compras.gov.br e no PNCP.'+' Valor global é o teto do instrumento, não o executado; a execução vem do TG. Quando o contrato assinado prova outro valor ou prazo, vale o provado, e o cartão mostra os dois. O teto soma valores por contrato, por ano ou por mês, como cada instrumento fixa.</p>';
  // publicação no DOU: dia não lido é dito como «não lido», nunca como «nada publicado» (24/12/2026)
  var DO=CT.dou;if(DO){if(DO.estado!=='lido')c+='<p class="note orange">Diário Oficial (DOU): não lido nesta montagem.</p>';else{c+='<p class="sub">Diário Oficial (DOU), Seção 3. '+(DO.ultima_lida?'Última edição lida em '+dbr(DO.ultima_lida)+'. ':'')+'Janela consultada de '+dbr(DO.de)+' a '+dbr(DO.ate)+'.</p>';if((DO.nao_lidas||[]).length)c+='<p class="note orange">DOU não lido em: '+DO.nao_lidas.map(dbr).join(', ')+'.</p>';}}
  (CT.ressalvas||[]).forEach(function(r){c+='<p class="note orange">'+esc(r)+'</p>';});
  (CT.por_omds||[]).forEach(function(o){c+='<div class="card"><h3 class="cb">'+brasao(o.omds||o.rotulo,"brm")+'<span>'+esc(o.rotulo)+' <span class="un">· UG '+esc(o.ug)+'</span></span></h3>';
   if(o.indisponivel){c+='<p class="note orange">Fonte indisponível na coleta.</p></div>';return;}
   var semF=(o.contratos||[]).filter(function(k){return (k.alertas_resp||[]).length>0;}).length,limR=(o.contratos||[]).filter(function(k){var V=k.vigencia||{};return V.acao&&V.cor==='red';}).length,limL=(o.no_limite||0)-limR;
   c+='<div class="kv"><span>Vigentes'+(o.valor_a_conferir?'<small class="kvs orange">'+n(o.valor_a_conferir)+' com valor a conferir, fora do teto</small>':'')+'</span><b>'+n(o.quantidade)+'<small>teto '+mi(o.teto_total)+'</small></b></div>'+(semF?'<div class="kv"><span>Sem gestor ou fiscal titular'+(o.resp_data?'<small class="kvs">leitura de '+dbr(o.resp_data)+'</small>':'')+'</span><b class="red">'+n(semF)+'</b></div>':'')+(o.no_limite?'<div class="kv"><span>No limite legal de vigência'+(limR&&limL?'<small class="kvs"><span class="red">'+n(limR)+' em até 90 dias</span> · <span class="orange">'+n(limL)+' depois</span></small>':'')+'</span><b class="'+(limR?'red':'orange')+'">'+n(o.no_limite)+'</b></div>':'')+'<p class="lbl ctl">Vencem em até</p><div class="ctv">'+[[o.vencem_90,'90 dias','red'],[o.vencem_180,'180 dias','orange'],[o.vencem_365,'365 dias','']].map(function(z){return '<div><b class="'+(z[0]>0?z[2]:'')+'">'+n(z[0])+'</b><span>'+z[1]+'</span></div>';}).join('')+'</div>';
   if(o.contratos&&o.contratos.length){c+='<details><summary>Ver os '+n(o.contratos.length)+' contratos</summary><div class="avd ctr">';
    c+=o.contratos.map(ctrHTML).join('');
    c+='</div></details>';}
   // só aviso (24/12/2026): o que mudou no cadastro nos últimos 15 dias e a idade da leitura de gestor e fiscais
   var MU=(o.contratos||[]).concat(o.a_conferir||[]).filter(function(k){return (k.mudancas||[]).length>0;});if(MU.length)c+='<details><summary><span class="orange">Mudaram no cadastro nos últimos 15 dias: '+n(MU.length)+'</span></summary><div class="avd">'+MU.map(function(k){return '<p class="note">'+esc(k.numero)+': '+k.mudancas.map(function(m){return esc(m.texto)+' (vista em '+dbr(m.em)+')';}).join('; ')+'.</p>';}).join('')+'</div></details>';
   if(o.resp_antiga)c+='<p class="note orange">Gestor e fiscais: '+n(o.resp_antiga.quantidade)+' contrato'+(o.resp_antiga.quantidade>1?'s':'')+' com leitura de mais de 30 dias, a mais antiga de '+dbr(o.resp_antiga.de)+'.</p>';
   if((o.dou_sem_contrato||[]).length)c+='<p class="note orange">No DOU e fora desta lista: '+o.dou_sem_contrato.map(function(x){return esc(x.numero)+' ('+esc(x.texto)+')';}).join('; ')+'.</p>';
   if((o.so_no_compras||[]).length)c+='<p class="note orange">Em vigor no Compras.gov.br e fora da lista de ativos do Contratos.gov.br: '+o.so_no_compras.map(function(x){return esc(x.numero)+' (fim em '+dataBR(x.fim)+')';}).join('; ')+'.</p>';
   // fora das contagens: prazo vencido ou indeterminado com situação ainda ativa, rescisão sem baixa no cadastro (24/12/2026)
   var AC=o.a_conferir||[];if(AC.length)c+='<details><summary><span class="orange">A conferir, fora das contagens: '+n(AC.length)+'</span></summary><div class="avd ctr">'+AC.map(ctrHTML).join('')+'</div></details>';
   var FO=o.fora||[];if(FO.length)c+='<details><summary>Encerrados no cadastro nos últimos 60 dias: '+n(FO.length)+'</summary><div class="avd">'+FO.map(function(x){return '<p class="note">'+esc(x.numero)+': '+esc(x.prova)+(x.visto_em?', lida em '+dbr(x.visto_em):'')+'.</p>';}).join('')+'</div></details>';
   c+='</div>';});}
 ec.innerHTML=c;if(nv)nv.innerHTML+='<a href="#contratos">Contratos</a>';}
})();
// a frase de dado pessoal do rodapé vem do config (meta.rodape.dado_pessoal, gof_config.frase_dado_pessoal)

// celular: tabela larga vira lista empilhada (padrão Apple), rótulos do cabeçalho
(function(){if(window.innerWidth>700)return;document.querySelectorAll('main table').forEach(function(t){var w=t.parentElement;if(t.scrollWidth<=w.clientWidth+2)return;var H=[].map.call(t.querySelectorAll('thead th'),function(x){return x.textContent;});t.classList.add('pilha');t.querySelectorAll('tbody tr').forEach(function(r){[].forEach.call(r.children,function(c,i){if(i>0)c.setAttribute('data-l',H[i]||'');});});});})();
