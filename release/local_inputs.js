// The public host never receives the selected inputs. OJS only starts once
// every local file matches the reviewed edition. URLs die with this page.
async function openLocalEdition(expected, start) {
  const {assets, verifiedCloud} = await import(new URL("../../helpers/atlasCloud.js", location.href));
  const held = Object.keys(expected).filter(path => !Object.hasOwn(assets, path));
  if (Object.keys(assets).some(path => assets[path].sha256 !== expected[path]))
    throw Error("Data manifest differs from reviewed edition.");
  if (!held.length) {
    window._ojs.runtime.setLocalResolver(await verifiedCloud());
    return start();
  }
  const dialog = document.createElement('dialog');
  dialog.id = 'atlas-review';
  dialog.setAttribute('aria-labelledby', 'atlas-review-title');
  dialog.innerHTML = `
    <style>
    #atlas-review{border:0;border-radius:12px;max-width:min(520px,92vw);margin:auto;
      padding:clamp(18px,4vw,36px);background:#fff;color:#12394b;font:16px/1.5 system-ui}
    #atlas-review::backdrop{background:#12394bed}
    #atlas-review h2{color:inherit;font-size:24px;line-height:1.25;margin:0 0 1rem;padding:0;border:none}
    #atlas-review a{color:#03675f;font-weight:600}
    #atlas-review input{display:block;width:100%;margin-top:1rem}
    #atlas-review input::file-selector-button{background:#00695d;color:white;border:0;border-radius:5px;padding:10px 14px;cursor:pointer}
    #atlas-review [role=status]{color:#8b371e;min-height:1.5em;margin:.6rem 0}
    </style>
    <h2 id="atlas-review-title">Kenya ENSO Explorer · Full review</h2>
    <p>For the complete county and national notebook, select all ${held.length} authorized input files together. They stay in this tab. Closing it clears access.</p>
    <p>Only select files on a trusted Atlas build. You can also run the notebook on your own computer.</p>
    <input type="file" multiple aria-label="Select local review files">
    <div role="status"></div>
    <a href="../../index.html">Explore county rainfall and national trade without local files →</a>`;
  document.body.appendChild(dialog);
  dialog.addEventListener('cancel', e => { e.preventDefault(); location.replace('../../index.html'); });
  dialog.showModal();
  const picker = dialog.querySelector('input');
  const status = dialog.querySelector('[role=status]');
  picker.onchange = async () => {
    picker.disabled = true;
    try {
      if (!window.crypto.subtle) throw Error('Open over HTTPS or localhost to verify the data.');
      const files = new Map(Array.from(picker.files, file => [file.name, file]));
      if (picker.files.length !== held.length || files.size !== picker.files.length)
        throw Error('Select the complete set of review files together.');
      status.textContent = 'Verifying this edition…';
      const verified = {};
      for (const [path, digest] of Object.entries(expected)) {
        if (Object.hasOwn(assets, path)) continue;
        const file = files.get(path.split('/').pop());
        if (!file) throw Error('A required input is missing. Check your review folder.');
        const bytes = await file.arrayBuffer();
        const hash = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes));
        if (Array.from(hash, b => b.toString(16).padStart(2, '0')).join('') !== digest)
          throw Error('At least one file belongs to another edition. Select the matching set.');
        verified['/' + path] = new Blob([bytes], {type: file.type || 'application/octet-stream'});
      }
      const urls = Object.fromEntries(Object.entries(verified).map(([k,b]) => [k,URL.createObjectURL(b)]));
      window._ojs.runtime.setLocalResolver({...await verifiedCloud(), ...urls});
      picker.value = '';
      dialog.close();
      dialog.remove();
      start();
    } catch (error) {
      status.textContent = error.message;
      picker.value = '';
      picker.disabled = false;
    }
  };
}
