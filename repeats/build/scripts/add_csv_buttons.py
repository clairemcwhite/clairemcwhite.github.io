"""Add a 'Download CSV' button to every table on repeats/highlights.html.
Each button exports the rows that match the table's current filters (all of
them, not only the rows drawn on screen), with plain-text columns."""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()
if 'function dlCSV' in s:
    sys.exit('already patched')

def rep(old, new, n=1):
    global s
    c = s.count(old)
    assert c == n, (c, old[:80])
    s = s.replace(old, new)

# CSS
rep('</style>', '.ctl .csvbtn{margin-left:auto;white-space:nowrap}\n</style>', n=s.count('</style>'))
# only keep the rule once: undo extras after the first
first = s.find('.ctl .csvbtn{')
s = s[:first+10] + s[first+10:].replace('.ctl .csvbtn{margin-left:auto;white-space:nowrap}\n', '')

# helpers
rep("const qm=t=>", r"""/* ── CSV download for each table ── */
const csvQ=v=>{v=v==null?'':String(v);return /[",\r\n]/.test(v)?'"'+v.replace(/"/g,'""')+'"':v};
function dlCSV(name,head,rows){const t='﻿'+[head,...rows].map(r=>r.map(csvQ).join(',')).join('\r\n');
  const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([t],{type:'text/csv;charset=utf-8'}));a.download=name;document.body.appendChild(a);a.click();setTimeout(()=>{URL.revokeObjectURL(a.href);a.remove()},1000)}
const csvBtn=id=>`<button type="button" class="btn csvbtn" id="${id}" title="Download every row that matches the current filters as a CSV file">Download CSV</button>`;
const orthTxt=fid=>{const o=ORTH[fid];return o?ORTH_L[o[0]]:'Not checked (structured context)'};
const ctxTxt=x=>(CTX[x]||{l:x}).l;
const grpTxt=fid=>{const g=DATA.grp&&DATA.grp[fid],k=FREG[fid]?'freg':g?['known','newocc','novel','other'][g[0]]:null;return k?HL_GROUPS[k].label:''};
const ensureAcc=()=>getCatalog().then(c=>{if(!accOK){c.forEach(p=>{if(p.a)SEQACC[p.id]=p.a});accOK=true}}).catch(()=>{});
const qm=t=>""")

# ── 1. known motif in a new place (NEWOCCSET)
rep('<span id="noN" style="color:var(--gray)"></span></div>', '<span id="noN" style="color:var(--gray)"></span>${csvBtn(\'noCsv\')}</div>')
rep("""  K.forEach(r=>r[8]=orthOrd(r[0]));
  const draw=()=>{const q=$('#noQ').value.toLowerCase(),x=$('#noX').value;""",
"""  K.forEach(r=>r[8]=orthOrd(r[0]));let noRows=K;
  const draw=()=>{const q=$('#noQ').value.toLowerCase(),x=$('#noX').value;""")
rep("    $('#noN').textContent=", "    noRows=rows;$('#noN').textContent=")
rep("  $('#noQ').addEventListener('input',draw);",
"""  $('#noCsv').onclick=()=>dlCSV('repeats_known_motif_new_place.csv',['Array ID','Gene','UniProt','Consensus','Copies','Unit (aa)','Context','Spacing','Vertebrate check'],
    noRows.map(r=>[r[0],r[2],r[1],r[3],r[4],r[5],r[6]==='d'?'Disordered':'Mixed',r[7],orthTxt(r[0])]));
  $('#noQ').addEventListener('input',draw);""")

# ── 2. known repeat arrays (KNOWNSET)
rep('<span id="ksN" style="color:var(--gray)"></span></div>', '<span id="ksN" style="color:var(--gray)"></span>${csvBtn(\'ksCsv\')}</div>')
rep("  K.forEach(r=>r[10]=orthOrd(r[0]));", "  K.forEach(r=>r[10]=orthOrd(r[0]));let ksRows=K;")
rep("    $('#ksN').textContent=", "    ksRows=rows;$('#ksN').textContent=")
rep("  $('#ksQ').addEventListener('input',draw);",
"""  $('#ksCsv').onclick=()=>dlCSV('repeats_known_arrays.csv',['Array ID','Gene','UniProt','Consensus','Copies','Unit (aa)','Context','Spacing','Basis','Reference or ELM class','Reference link','Vertebrate check'],
    ksRows.map(r=>{const c=r[8]===2&&X2.cites[r[9]];return [r[0],r[2],r[1],r[3],r[4],r[5],r[6]==='d'?'Disordered':'Mixed',r[7],BL[r[8]],c?c.c:r[8]===1?String(r[9]).replace(/;/g,'; '):'',c?c.u:'',orthTxt(r[0])]}));
  $('#ksQ').addEventListener('input',draw);""")

# ── 3. novel repeat arrays (DATA.novelset)
rep('<span id="nsN" style="color:var(--gray)"></span></div>', '<span id="nsN" style="color:var(--gray)"></span>${csvBtn(\'nsCsv\')}</div>')
rep("  DATA.novelset.forEach(r=>r[13]=orthOrd(r[0]));", "  DATA.novelset.forEach(r=>r[13]=orthOrd(r[0]));let nsRows=DATA.novelset;")
rep("    $('#nsN').textContent=", "    nsRows=rows;$('#nsN').textContent=")
rep("  $('#nsQ').addEventListener('input',draw);",
"""  $('#nsCsv').onclick=()=>dlCSV('repeats_novel_arrays.csv',['Array ID','Gene','UniProt','Consensus','Copies','Unit (aa)','Context','Spacing','Invariant positions','Anchored','Vertebrate check'],
    nsRows.map(r=>[r[0],r[2],r[1],r[3],r[4],r[5]===r[6]?r[5]:r[5]+'-'+r[6],ctxTxt(r[7]),r[8],r[9],r[11]?'yes':'no',orthTxt(r[0])]));
  $('#nsQ').addEventListener('input',draw);""")

# ── 4. repeat classes shared between proteins (X2.classes)
rep('<span id="clN" style="color:var(--gray)"></span></div>', '<span id="clN" style="color:var(--gray)"></span>${csvBtn(\'clCsv\')}</div>')
rep("  const clOpen=new Set();", "  const clOpen=new Set();let clRows=X2.classes;")
rep("    $('#clN').textContent=", "    clRows=rows;$('#clN').textContent=")
rep("  $('#clQ').addEventListener('input',drawC);",
"""  $('#clCsv').onclick=async()=>{await ensureAcc();dlCSV('repeats_shared_classes.csv',['Class','Representative consensus','Proteins','Gene families','Repeat arrays','Copies','Spans two or more gene families','Member genes','Member UniProt','Member array IDs'],
    clRows.map(c=>[c[0],c[6],c[3],c[4],c[2],c[5],c[1]?'yes':'no',c[7].map(m=>m[0]).join('; '),c[7].map(m=>accFor(m[1])).join('; '),c[7].map(m=>m[1]).join('; ')]))};
  $('#clQ').addEventListener('input',drawC);""")

# ── 5. fixed-position modifications (X2.fix)
rep('<span id="pfN" style="color:var(--gray)"></span></div>', '<span id="pfN" style="color:var(--gray)"></span>${csvBtn(\'pfCsv\')}</div>')
rep("  const drawF=()=>{", "  let pfRows=F;const drawF=()=>{")
rep("    $('#pfN').textContent=", "    pfRows=rows;$('#pfN').textContent=")
rep("  ['#pfQ','#pfX','#pfC'].forEach(",
"""  $('#pfCsv').onclick=async()=>{await ensureAcc();dlCSV('repeats_fixed_position_modifications.csv',['Array ID','Gene','UniProt','Modification','Modification detail','Unit (aa)','Unit position','Copies modified there','Copies','Percent of copies','Context','Group','Vertebrate check'],
    pfRows.map(r=>{const g=HL_GROUPS[FREG[r[0]]?'freg':GK[r[9]]];return [r[0],r[1],accFor(r[0]),PTM_CLASS[r[2]]||r[2],r[3],r[4],r[6],r[7],r[5],Math.round(100*r[7]/r[5]),ctxTxt(CK[r[8]]),g.label,orthTxt(r[0])]}))};
  ['#pfQ','#pfX','#pfC'].forEach(""")

# ── 6. functional regions (X2.freg)
rep('<span id="frN" style="color:var(--gray)"></span></div>', '<span id="frN" style="color:var(--gray)"></span>${csvBtn(\'frCsv\')}</div>')
rep("""  const draw=()=>{const q=$('#frQ').value.toLowerCase()""", """  let frRows=F;const draw=()=>{const q=$('#frQ').value.toLowerCase()""")
rep("    $('#frN').textContent=", "    frRows=rows;$('#frN').textContent=")
rep("  ['#frQ','#frK','#frX','#frC'].forEach(",
"""  $('#frCsv').onclick=()=>dlCSV('repeats_functional_regions.csv',['Array ID','Gene','UniProt','Consensus','Copies in the region','Copies','UniProt region','Kind of region','Context','Class','Reference','Reference link','Vertebrate check'],
    frRows.map(r=>{const c=r[10]&&X2.cites[r[10]];return [r[0],r[2],r[1],r[3],r[5],r[4],r[8],FREG_KIND[r[9]]||'',ctxTxt(CK[r[7]]),c?HL_GROUPS.known.label:r[11]===4?'':HL_GROUPS[FC[r[11]]].label,c?c.c:'',c?c.u:'',orthTxt(r[0])]}));
  ['#frQ','#frK','#frX','#frC'].forEach(""")

# ── 7. full catalog (catalog.json), one row per repeat array
rep('<span class="count" id="catCount"></span>', '<span class="count" id="catCount"></span><button type="button" class="btn csvbtn" id="catCsv" title="Download every repeat array in the proteins that match the current filters as a CSV file">Download CSV</button>')
rep("  $('#moreBtn').onclick=()=>renderCatalog(false);",
"""  $('#moreBtn').onclick=()=>renderCatalog(false);
  $('#catCsv').onclick=async()=>{const cat=await getCatalog().catch(()=>null);if(!cat)return;const P=filterCatalog(cat),R=[];
    P.forEach(p=>p.m.forEach(m=>{const k=`${p.id}_F${m.f}`;R.push([k,p.g||'',p.a||'',p.d||'',p.L,m.c,m.i.length,m.u,m.sp||'',ctxTxt(m.x),m.cf||'',grpTxt(k),ORTH[k]?ORTH_L[ORTH[k][0]]:'',m.i.map(x=>x[0]+'-'+x[1]).join('; ')])}));
    dlCSV('repeats_catalog.csv',['Array ID','Gene','UniProt','Protein','Length','Consensus','Copies','Unit (aa)','Spacing','Context','Confidence','Group','Vertebrate check','Copy positions'],R)};""")

open(p, 'w', encoding='utf-8').write(s)
print('patched')
