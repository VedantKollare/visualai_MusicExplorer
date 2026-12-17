// Display the same standardized values and colour scale as the normal query fingerprint.
function gridFingerprint(root, rows) {
  root.className='grid-fingerprint';root.setAttribute('role','img');
  root.setAttribute('aria-label','Query handcrafted fingerprint: six standardized descriptor groups. Hover a cell for its measurement.');
  const groups=new Map();
  for(const row of rows) {
    if(!groups.has(row.Group)) groups.set(row.Group,[]);
    groups.get(row.Group).push(row);
  }
  for(const [name,cells] of groups) {
    const group=document.createElement('div'),label=document.createElement('span'),band=document.createElement('div');
    group.className='grid-fingerprint-group';label.textContent=name;band.className='grid-fingerprint-band';
    for(const row of cells) {
      const cell=document.createElement('span');
      const start=[38,54,61],end=row.Colour<0?[145,184,200]:[217,153,132],weight=Math.abs(row.Colour)/3;
      cell.style.background=row.Status==='Median-imputed'?'#687586':`rgb(${start.map((v,i)=>Math.round(v+(end[i]-v)*weight)).join(',')})`;
      cell.title=`${row.Descriptor}: ${row['Raw value']??'Missing'} ${row.Unit}; standardized ${row['Standardized value'].toFixed(3)}; ${row.Status}`;
      band.append(cell);
    }
    group.append(label,band);root.append(group);
  }
}
