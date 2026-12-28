// Zes stappen naar één blad. De antwoorden staan alleen in de browser van de bezoeker: er gaat niets naar buiten.
{
const $=i=>document.getElementById(i), SLEUTEL='thtx-ai-voorstel';
const TEKST=['aanbod','last','signaal','waarom','zonder','weten','grens','bezwaar','besluit','stop'], KEUS=['plek','ruimte'];
const PLEK={v:'We verkennen: dit is bij ons nog niet bewezen.',b:'We benutten: dit werkt bij ons al.'};
const RUIMTE={Ask:'Ask: de AI leest mee, een mens beslist.',Assist:'Assist: de AI maakt een concept, een mens keurt het goed.',Automate:'Automate: de AI handelt duidelijke gevallen zelf af.'};
// Rollen die elke organisatie heeft. De deelnemer past ze aan vóór het kopiëren.
const KIJKERS='Iemand die over het geld gaat\nIemand die met de AI moet werken\nIemand voor wie jullie het werk doen\nDegene die het voorstel doet';
const leeg=()=>({...Object.fromEntries([...TEKST,...KEUS].map(k=>[k,''])),kijkers:KIJKERS});
let d=leeg(), laatst='', gevraagd=false;
const lees=b=>{for(const k in d)if(typeof b?.[k]==='string')d[k]=b[k]};
try{const n=JSON.parse(localStorage.getItem(SLEUTEL));
if(n){lees(n.d);laatst=n.laatst||'';gevraagd=!!n.gevraagd}}catch{}
const bewaar=()=>{try{localStorage.setItem(SLEUTEL,JSON.stringify({d,laatst,gevraagd}))}catch{}};
const punt=t=>/[.!?]$/.test(t)?t:t+'.';
const heeft=()=>[...TEKST,...KEUS].some(k=>d[k].trim());
function delen(){const w=k=>d[k].trim(),p=k=>w(k)&&punt(w(k)),r=(...x)=>x.filter(Boolean);return[
['Het voorstel',r(p('aanbod'))],
['Het probleem',r(p('last'),(w('last')||w('signaal'))&&'Signalen: '+(p('signaal')||'nog open.'),w('waarom')&&'Aanname over de oorzaak: '+p('waarom'))],
['Zonder AI',r(p('zonder'))],
['Wat we nog niet weten',r(PLEK[d.plek],p('weten'))],
['Wat de AI mag',r(RUIMTE[d.ruimte],w('grens')&&'Altijd naar een mens: '+p('grens'))],
['Het zwaarste bezwaar',r(p('bezwaar'))],
['Ons voorstel aan het MT',r(p('besluit'))],
['We stoppen als',r(p('stop'))]]}
const bladTekst=(zonder='')=>'AI-voorstel: wat doen we?\n\n'+delen().filter(x=>x[0]!==zonder).map(([k,r])=>k+'\n'+(r.join('\n')||'Nog open')).join('\n\n');
const kijkers=()=>{const x=d.kijkers.split('\n').map(t=>t.replace(/^\s*[-*•]\s*/,'').trim()).filter(Boolean);
return x.length?'Kijk vanuit deze mensen:\n'+x.map(t=>'- '+t).join('\n'):'Kies zelf drie mensen die met het voorstel te maken krijgen. Noem wie je kiest, en kijk vanuit hen.'};
const promptTekst=()=>`Mijn MT beslist binnenkort over een AI-voorstel. Hieronder staat mijn blad voor dat overleg. Spreek me tegen. Schrijf het blad niet voor me om. Staat er "Nog open", dan heb ik dat deel nog niet ingevuld.

${kijkers()}

1. Geef per persoon het sterkste bezwaar tegen mijn blad. Citeer de zin waar het over gaat.
2. Noem de aanname die het zwakst onderbouwd is. Hoe kan ik die met weinig geld toetsen?
3. Noem wat er op het blad ontbreekt en wat het MT zeker gaat vragen.

Weet je iets niet, zeg dat dan. Verzin geen cijfers of bronnen. Neem het besluit niet voor me.

MIJN BLAD
${bladTekst('Het zwaarste bezwaar')}`;
const el=(t,x,c)=>{const e=document.createElement(t);e.textContent=x;if(c)e.className=c;return e};
function teken(){$('vel').replaceChildren(el('h2','AI-voorstel: wat doen we?'),...delen().flatMap(([k,r])=>[el('h3',k),...(r.length?r.map(x=>el('p',x)):[el('p','Nog open','leeg')])]));$('prompt').textContent=promptTekst()}
// Na elke stap: wat we weten (eigen antwoorden), de conclusie, wat dat mogelijk maakt en de brug naar de volgende stap.
// De conclusie volgt uit wat er is ingevuld. De pagina beoordeelt de inhoud van een antwoord niet.
function stand(n){const w=k=>d[k].trim(),zin=(...x)=>x.filter(Boolean).join(' ');
if(n===1)return{weten:[['Het voorstel',w('aanbod')]],
conclusie:'Je hebt het voorstel in je eigen woorden geformuleerd. Of het een goed voorstel is, weten we nog niet.',
kan:'Daarmee kunnen we het voorstel gaan toetsen.',brug:'In de volgende stap zoeken we het probleem dat het moet oplossen.'};
if(n===2){const vermoed=!w('signaal')||/vermoed/i.test(w('signaal'));return{weten:[['Wie heeft last, en wat gaat er mis',w('last')],['Signalen',w('signaal')],['Aanname over de oorzaak',w('waarom')]],
conclusie:zin(!w('last')?'Er staat nog niet wie er last heeft. Dan kun je straks moeilijk zeggen of het voorstel helpt.':vermoed?'Het probleem is nog een vermoeden. Je MT kan vragen waaruit het blijkt.':'Je hebt een probleem, en je kunt aanwijzen waaraan je het ziet.',w('waarom')&&'De oorzaak is nog een aanname.'),
kan:w('last')?'Daarmee kunnen we het voorstel ergens aan afmeten.':'',brug:'In de volgende stap kijken we hoe je weet of dit voorstel het probleem oplost.'}}
if(n===3)return{weten:[['Zonder AI',w('zonder')],['Bewijs',PLEK[d.plek]||''],['Wat je eerst moet weten',w('weten')]],
conclusie:zin(d.plek==='v'?'Het voorstel is bij jullie nog niet bewezen. Een terugverdientijd is dan nog een gok.':d.plek==='b'?'Er ligt een uitkomst uit jullie eigen werk. Dan kun je om een gewone businesscase vragen.':'Je hebt nog niet gekozen of je verkent of benut.',w('zonder')&&'Ook moet het voorstel beter zijn dan jullie oplossing zonder AI.'),
kan:d.plek?'Daarmee kunnen we bepalen hoeveel je de AI nu toevertrouwt.':'',brug:'In de volgende stap kiezen we wat de AI zelf mag, en wat bij een mens blijft.'};
if(n===4)return{weten:[['Waar je begint',RUIMTE[d.ruimte]||''],['Altijd naar een mens',w('grens')]],
conclusie:zin(!d.ruimte?'Je hebt nog niet gekozen hoeveel de AI zelf mag.':d.ruimte==='Automate'&&d.plek==='v'?'Je verkent nog, en je laat de AI toch al zelf handelen. Verwacht daar vragen over.':'Je hebt gekozen waar je begint. Vraagt het voorstel iets anders, dan is dat een punt voor het gesprek.',w('grens')?'Ook ligt de grens vast.':'Er staat nog niet wat altijd naar een mens gaat.'),
kan:'Daarmee kunnen we een eerste versie van je blad laten toetsen.',brug:'In de volgende stap zoekt een AI de zwakke plekken in je antwoorden.'};
if(n===5){const open=delen().slice(0,5).filter(x=>!x[1].length).map(x=>x[0]);return{
leegKop:gevraagd?'Je hebt nog geen bezwaar opgeschreven':'Je hebt nog geen tegenspraak gevraagd',
leegTekst:gevraagd?'Je kunt teruggaan en het zwaarste bezwaar opschrijven, of zonder bezwaar verdergaan.':'Je kunt teruggaan en de prompt kopiëren, of zonder tegenspraak verdergaan.',
weten:[['Het zwaarste bezwaar tegen het voorstel',w('bezwaar')]],
conclusie:zin('Je MT kan dit bezwaar ook noemen. Houd er dus rekening mee in je besluit.',open.length&&'Op je blad staat nog open: '+open.join(', ')+'.'),
kan:'Daarmee kunnen we een eigen afweging maken.',brug:'In de volgende stap schrijf je op wat je voorstelt, en wanneer je stopt.'}}
const b=w('besluit'),t=w('stop');return{klaar:!!(b||t),leegKop:'Dit is je blad tot nu toe',leegTekst:'Je voorstel aan het MT staat nog open.',weten:[],
conclusie:b&&t?'Je weet wat je voorstelt, en wanneer je stopt.':b?'Je weet wat je voorstelt. Wanneer je stopt, staat nog open.':'Je weet wanneer je stopt. Wat je voorstelt, staat nog open.',
kan:'Daarmee kunnen we het overleg in.',brug:'Lees het blad eerst na als iemand uit je MT. Wat nog open staat, mag je laten staan.'}}
function tussenstand(n){const s=stand(n),klaar=s.klaar??s.weten.some(x=>x[1]),bak=(n===6?$('blad'):$('klaar-'+n)).querySelector('.inhoud');
$('g'+n).textContent=klaar?'Goed zo!':s.leegKop||'Deze stap staat nog open';
if(!klaar){bak.replaceChildren(el('p',s.leegTekst||'Je kunt verdergaan en later terugkomen. Op je blad staat dan “Nog open”.'),el('p',s.brug));return}
const v=document.createElement('div');v.className='weten';for(const[k,x]of s.weten){const p=el('p','');p.append(el('b',k+': '),x||'nog open');v.append(p)}
bak.replaceChildren(...(s.weten.length?[el('p','We weten nu dus het volgende:'),v]:[]),el('p',s.conclusie),el('p',[s.kan,s.brug].filter(Boolean).join(' ')))}
function vul(){for(const k of [...TEKST,'kijkers'])$(k).value=d[k];for(const e of document.querySelectorAll('input[type=radio]'))e.checked=d[e.name]===e.value;teken()}
document.addEventListener('input',e=>{const k=e.target.type==='radio'?e.target.name:e.target.id;if(k in d){d[k]=e.target.value;bewaar();teken()}});
const SCHERM=[...document.querySelectorAll('.scherm')].map(x=>x.id);
function toon(focus){let n=location.hash.slice(1);
if(focus&&n&&!SCHERM.includes(n))return; // een link als “Naar de inhoud” is geen scherm
if(!SCHERM.includes(n))n='start';
for(const x of SCHERM)$(x).classList.toggle('aan',x===n);
if(n!=='start'){laatst=n;bewaar()}
if(n==='blad')tussenstand(6);else if(n.startsWith('klaar-'))tussenstand(+n.slice(6));
$('waar').hidden=n==='start';$('m-blad').textContent=$('m-prompt').textContent='';
const verder=laatst&&heeft();for(const b of document.querySelectorAll('.begin')){b.dataset.naar=verder?laatst:'stap-1';b.textContent=verder?(laatst==='blad'?'Ga verder met je blad':(laatst.startsWith('klaar')?'Ga verder na stap ':'Ga verder bij stap ')+laatst.slice(-1)):'Begin met stap 1'}
if(focus){scrollTo(0,0);$(n).querySelector('h1,h2')?.focus({preventScroll:true})}}
addEventListener('hashchange',()=>toon(true));
document.addEventListener('click',e=>{const b=e.target.closest('[data-naar]');if(b)location.hash=b.dataset.naar});
let zeker=false;
$('wis').addEventListener('click',()=>{if(!zeker){zeker=true;$('wis').textContent='Wis alles';$('m-blad').textContent='Klik nog een keer om al je antwoorden te wissen.';return}
zeker=false;$('wis').textContent='Begin opnieuw';d=leeg();laatst='';gevraagd=false;bewaar();vul();location.hash='start'});
const kopieer=(t,m,ok)=>navigator.clipboard.writeText(t).then(()=>{$(m).textContent=ok},()=>{$(m).textContent='Kopiëren lukt hier niet. Selecteer de tekst en kopieer hem zelf.'});
$('kopieer-blad').addEventListener('click',()=>kopieer(bladTekst(),'m-blad','Gekopieerd. Plak het in je vergaderstuk.'));
$('kopieer-prompt').addEventListener('click',()=>{gevraagd=true;bewaar();kopieer(promptTekst(),'m-prompt','Gekopieerd. Plak de prompt in een nieuw gesprek met je AI.')});
vul();toon(false);
}
