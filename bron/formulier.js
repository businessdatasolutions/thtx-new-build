// Verstuurt de aanvraag zonder de pagina te verlaten. Zonder dit script doet de browser het zelf.
const f = document.querySelector('form.aanvraag');
const knop = f.querySelector('button'), fout = f.querySelector('.fout'), dank = f.nextElementSibling, tekst = knop.textContent;
f.addEventListener('submit', async ev => {
  ev.preventDefault();
  if (knop.disabled) return;
  const { wie, aantal } = f.elements;
  fout.textContent = '';
  if (wie.value === 'alleen') aantal.value = '';
  else if (!(Number.isInteger(+aantal.value) && +aantal.value >= 2 && +aantal.value <= +f.dataset.max)) {
    fout.textContent = `Vul in met hoeveel personen je komt: 2 tot en met ${f.dataset.max}.`;
    aantal.focus();
    return;
  }
  knop.disabled = true;
  knop.textContent = 'Bezig met versturen';
  try {
    const r = await fetch(f.action, { method: 'POST', body: new FormData(f), headers: { Accept: 'application/json' }, signal: AbortSignal.timeout(15000) });
    if (!r.ok) throw new Error(r.status);
    f.hidden = true;
    dank.hidden = false;
    dank.focus();
  } catch {
    fout.textContent = f.dataset.fout;
    knop.disabled = false;
    knop.textContent = tekst;
  }
});
