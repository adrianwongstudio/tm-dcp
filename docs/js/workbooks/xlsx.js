/* ---------- a very small .xlsx writer ----------
   Enough of the OOXML package to emit a genuine workbook from the browser
   with no library: a ZIP of stored (uncompressed) parts. The rest of this
   page has no external JS and no build step; this keeps it that way. */
const CRCT=(()=>{const t=new Uint32Array(256);
  for(let n=0;n<256;n++){let c=n;for(let k=0;k<8;k++)c=(c&1)?(0xEDB88320^(c>>>1)):(c>>>1);t[n]=c>>>0;}
  return t;})();
const crc32=u8=>{let c=0xFFFFFFFF;
  for(let i=0;i<u8.length;i++)c=CRCT[(c^u8[i])&0xFF]^(c>>>8);return (c^0xFFFFFFFF)>>>0;};
const U8=s=>new TextEncoder().encode(s);

function zipStore(files){
  const chunks=[],cd=[];let off=0;
  files.forEach(f=>{
    const nm=U8(f.name),crc=crc32(f.data),sz=f.data.length;
    const lh=new Uint8Array(30+nm.length),lv=new DataView(lh.buffer);
    lv.setUint32(0,0x04034b50,true);lv.setUint16(4,20,true);lv.setUint16(6,0,true);
    lv.setUint16(8,0,true);lv.setUint16(10,0,true);lv.setUint16(12,0x2821,true);
    lv.setUint32(14,crc,true);lv.setUint32(18,sz,true);lv.setUint32(22,sz,true);
    lv.setUint16(26,nm.length,true);lv.setUint16(28,0,true);lh.set(nm,30);
    chunks.push(lh,f.data);
    const ch=new Uint8Array(46+nm.length),cv=new DataView(ch.buffer);
    cv.setUint32(0,0x02014b50,true);cv.setUint16(4,20,true);cv.setUint16(6,20,true);
    cv.setUint16(8,0,true);cv.setUint16(10,0,true);cv.setUint16(12,0,true);
    cv.setUint16(14,0x2821,true);cv.setUint32(16,crc,true);cv.setUint32(20,sz,true);
    cv.setUint32(24,sz,true);cv.setUint16(28,nm.length,true);cv.setUint16(30,0,true);
    cv.setUint16(32,0,true);cv.setUint16(34,0,true);cv.setUint16(36,0,true);
    cv.setUint32(38,0,true);cv.setUint32(42,off,true);ch.set(nm,46);
    cd.push(ch); off+=lh.length+sz;
  });
  const cdSize=cd.reduce((n,b)=>n+b.length,0);
  const end=new Uint8Array(22),ev=new DataView(end.buffer);
  ev.setUint32(0,0x06054b50,true);ev.setUint16(4,0,true);ev.setUint16(6,0,true);
  ev.setUint16(8,files.length,true);ev.setUint16(10,files.length,true);
  ev.setUint32(12,cdSize,true);ev.setUint32(16,off,true);ev.setUint16(20,0,true);
  const all=[...chunks,...cd,end];
  const out=new Uint8Array(all.reduce((n,b)=>n+b.length,0));
  let q=0; all.forEach(b=>{out.set(b,q);q+=b.length;});
  return out;
}

const xe=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&apos;'}[c]));
const colName=n=>{let s='';n++;while(n>0){const m=(n-1)%26;s=String.fromCharCode(65+m)+s;n=(n-m-1)/26;}return s;};
// styles: 0 plain, 1 bold, 2 met(green), 3 short(pink), 4 closed(grey), 5 header, 6 title
export const H=v=>({v,s:5}), B=v=>({v,s:1}), TTL=v=>({v,s:6});

function sheetXml(rows,widths){
  const cols=widths&&widths.length?'<cols>'+widths.map((w,i)=>
    `<col min="${i+1}" max="${i+1}" width="${w}" customWidth="1"/>`).join('')+'</cols>':'';
  const body=rows.map((r,ri)=>{
    const cells=r.map((c,ci)=>{
      if(c==null||c==='')return '';
      const o=(typeof c==='object'&&c!==null&&'v' in c)?c:{v:c};
      const ref=colName(ci)+(ri+1), st=o.s?` s="${o.s}"`:'';
      return (typeof o.v==='number'&&isFinite(o.v))
        ? `<c r="${ref}"${st}><v>${o.v}</v></c>`
        : `<c r="${ref}"${st} t="inlineStr"><is><t xml:space="preserve">${xe(o.v)}</t></is></c>`;
    }).join('');
    return `<row r="${ri+1}">${cells}</row>`;
  }).join('');
  return `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">${cols}<sheetData>${body}</sheetData></worksheet>`;
}

/* ---------- sheet names ----------
   Excel's own limits, applied where every workbook passes rather than at each
   call site. Three of these names arrive translated (the table titles in
   standing.js), and a catalogue is edited by someone with no way to know Excel
   stops at 31 characters. French already sits on the line: "Renouvellements
   des cotisations" is exactly 31 and the officer-list name is 30, so the next
   wording change to either would have been cut mid-word with nothing on screen
   to show it had happened. Excel also refuses to open a workbook whose sheet
   names collide, which a truncation can cause by itself, so the names are made
   unique here too.

   scripts/i18n_extract.py --check fails on a translation over the limit, which
   is where a too-long name belongs: a name that has to be cut is a name the
   reader does not get. This keeps the file openable if one ever gets past. */
const SHEETCAP=31;
function sheetName(raw,taken){
  // : \ / ? * [ ] are refused outright, as is a leading or trailing apostrophe
  let s=String(raw==null?'':raw).replace(/[:\\/?*[\]]/g,' ')
    .replace(/\s+/g,' ').trim().replace(/^'+|'+$/g,'').trim();
  if(s.length>SHEETCAP){
    const cut=s.slice(0,SHEETCAP), sp=cut.lastIndexOf(' ');
    /* Cut at a word boundary when the limit lands inside a word, so the name
       reads as a clipped phrase rather than as a misspelling. Chinese has no
       spaces to find and falls back to the plain cut, which is academic there:
       those names run to seven characters. */
    s=(s[SHEETCAP]!==' '&&sp>SHEETCAP-12?cut.slice(0,sp):cut).trim();
  }
  if(!s) s='Sheet';
  // Excel compares sheet names without case. A suffix that would not fit eats
  // into the name rather than past the limit.
  let out=s,n=2;
  while(taken.has(out.toLowerCase())){
    const tag=` (${n++})`;
    out=(s.length+tag.length>SHEETCAP?s.slice(0,SHEETCAP-tag.length).trim():s)+tag;
  }
  taken.add(out.toLowerCase());
  return out;
}

export function buildXlsx(sheets){
  const STYLES=`<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
<fonts count="4"><font><sz val="11"/><name val="Calibri"/></font>
<font><b/><sz val="11"/><name val="Calibri"/></font>
<font><b/><color rgb="FFFFFFFF"/><sz val="11"/><name val="Calibri"/></font>
<font><b/><sz val="14"/><name val="Calibri"/></font></fonts>
<fills count="6"><fill><patternFill patternType="none"/></fill>
<fill><patternFill patternType="gray125"/></fill>
<fill><patternFill patternType="solid"><fgColor rgb="FFD6EBDA"/><bgColor indexed="64"/></patternFill></fill>
<fill><patternFill patternType="solid"><fgColor rgb="FFFBE0DD"/><bgColor indexed="64"/></patternFill></fill>
<fill><patternFill patternType="solid"><fgColor rgb="FFE4E9ED"/><bgColor indexed="64"/></patternFill></fill>
<fill><patternFill patternType="solid"><fgColor rgb="FF004165"/><bgColor indexed="64"/></patternFill></fill></fills>
<borders count="1"><border/></borders>
<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
<cellXfs count="7">
<xf xfId="0"/>
<xf xfId="0" fontId="1" applyFont="1"/>
<xf xfId="0" fillId="2" applyFill="1"/>
<xf xfId="0" fillId="3" applyFill="1"/>
<xf xfId="0" fillId="4" applyFill="1"/>
<xf xfId="0" fontId="2" fillId="5" applyFont="1" applyFill="1"/>
<xf xfId="0" fontId="3" applyFont="1"/>
</cellXfs>
<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>`;
  const ct=`<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>
${sheets.map((_,i)=>`<Override PartName="/xl/worksheets/sheet${i+1}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>`).join('')}
<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/></Types>`;
  const rels=`<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>`;
  const taken=new Set(), names=sheets.map(s=>sheetName(s.name,taken));
  const wb=`<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
<sheets>${names.map((n,i)=>`<sheet name="${xe(n)}" sheetId="${i+1}" r:id="rId${i+1}"/>`).join('')}</sheets></workbook>`;
  const wbr=`<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
${sheets.map((_,i)=>`<Relationship Id="rId${i+1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet${i+1}.xml"/>`).join('')}
<Relationship Id="rId${sheets.length+1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>`;
  const files=[{name:'[Content_Types].xml',data:U8(ct)},{name:'_rels/.rels',data:U8(rels)},
    {name:'xl/workbook.xml',data:U8(wb)},{name:'xl/_rels/workbook.xml.rels',data:U8(wbr)},
    {name:'xl/styles.xml',data:U8(STYLES)}];
  sheets.forEach((s,i)=>files.push({name:`xl/worksheets/sheet${i+1}.xml`,
    data:U8(sheetXml(s.rows,s.widths))}));
  return zipStore(files);
}

export function saveBlob(bytes,name,mime){
  const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([bytes],{type:mime}));
  a.download=name;document.body.appendChild(a);a.click();a.remove();
  setTimeout(()=>URL.revokeObjectURL(a.href),4000);
}
