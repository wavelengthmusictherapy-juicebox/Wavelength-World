from html.parser import HTMLParser
from pathlib import Path
import subprocess,tempfile
class Scripts(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=False);self.parts=[];self.current=None
 def handle_starttag(self,tag,attrs):
  if tag=='script' and dict(attrs).get('type','') not in ('application/json','application/ld+json'):self.current=[]
 def handle_data(self,data):
  if self.current is not None:self.current.append(data)
 def handle_endtag(self,tag):
  if tag=='script' and self.current is not None:self.parts.append(''.join(self.current));self.current=None
root=Path(__file__).resolve().parents[1];count=0
with tempfile.TemporaryDirectory() as tmp:
 for f in root.rglob('*.html'):
  parser=Scripts();parser.feed(f.read_text(encoding='utf-8'))
  for script in parser.parts:
   p=Path(tmp)/'check.js';p.write_text(script,encoding='utf-8');subprocess.run(['node','--check',str(p)],check=True);count+=1
print(f'PASS: {count} JavaScript syntax checks')
